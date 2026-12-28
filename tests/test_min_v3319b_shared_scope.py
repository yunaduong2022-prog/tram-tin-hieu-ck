import datetime as dt
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import pandas as pd
import hose_public_v3310 as P
import hose_market_v3309 as H
import investor_home_v3300 as I
from security_master import evidence
from stock_catalog_v3153 import enriched_rows
from company_profile_sources_v3318f3e2e import basic
from listing_transfer_20261228 import CODES, CUTOVER
from min_eod_coverage_v3319 import summarize

class SharedScope(unittest.TestCase):
    def test_dated_catalog_and_transfer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); data=root/'data'
            codes={f'X{i:02d}' for i in range(100)}|{f'Y{i:02d}' for i in range(100)}|{'HPG'}
            payload={'code':'SUCCESS','data':[dict(symbol=c,type='S',exchange='HOSE') for c in codes]}
            now=dt.datetime(2026,12,26,18,tzinfo=P.VN)
            P.save(root,'catalog',P.public_catalog(payload,now))
            k=evidence(data,CUTOVER)
            self.assertEqual(set(k),codes|CODES)
            self.assertEqual(k['HPG']['evidence_date'],'2026-12-26')
            self.assertEqual(k['PVS']['evidence_date'],CUTOVER)
            self.assertNotIn('PVS',evidence(data,'2026-12-27'))
            self.assertNotIn('PVS',evidence(data,'2027-01-12'))
            rows=enriched_rows(['HPG','PVS'],CUTOVER,data)
            self.assertTrue(all(r['Sàn']=='HOSE' for r in rows))
            self.assertEqual(basic(data,'PVS',dt.date.fromisoformat(CUTOVER),{'stocks':{}})['exchange'],'HOSE')
            self.assertEqual(basic(data,'PVS',dt.date(2026,12,27),{'stocks':{}})['exchange'],'')
            raw=pd.DataFrame([{I.CODE:c,I.DAY:pd.Timestamp(d),I.CLOSE:10,I.VOL:1} for c in ('PVS','HPG','VNINDEX') for d in ('2026-12-25',CUTOVER)])
            with patch.object(I,'read_index',lambda x:(x,'fixture')):
                ctx=H.build(raw,CUTOVER,root,{})
            self.assertEqual(set(ctx['codes']),codes|CODES)
            self.assertFalse(ctx['catalog_complete'])
            self.assertIsNone(ctx['quotes']['PVS']['pct'])
            self.assertEqual(ctx['quotes']['PVS']['price'],10)
            self.assertIsNone(ctx['quotes']['IDC']['price'])
            self.assertEqual(ctx['quotes']['HPG']['pct'],0)
            with patch.object(I,'read_index',lambda x:(x,'fixture')):
                preview=H.build(raw,CUTOVER,root,{},observed_codes=['PVS','HPG','ZZZ'])
            self.assertEqual(preview['codes'],['HPG','PVS','ZZZ'])
            self.assertTrue(preview['preview_catalog'])
            self.assertFalse(preview['catalog_complete'])
            self.assertIsNone(preview['quotes']['PVS']['pct'])
            self.assertEqual(preview['quotes']['PVS']['price'],10)
            self.assertIsNone(preview['quotes']['ZZZ']['pct'])
            self.assertIn('B32',H.scope_caption(preview))
            with patch.object(I,'read_index',lambda x:(x,'fixture')):
                empty=H.build(raw,CUTOVER,root,{},observed_codes=[])
            self.assertEqual(empty['codes'],[])
            self.assertTrue(empty['preview_catalog'])
    def test_partial_roster_missing_eod(self):
        k={s:dict(exchange='HOSE',security_type='stock') for s in CODES|{'HPG'}}
        p={s:10 for s in CODES}; l={(CUTOVER,s):(CUTOVER,s,'HOSE',10,10.7,9.3,'fixture') for s in CODES}
        r=summarize(CUTOVER,[],k,p,l,True,dt.datetime(2026,12,28,18,tzinfo=P.VN))
        self.assertEqual(r['known_hose_count'],300)
        self.assertEqual(r['known_hose_eod_unresolved'],['HPG'])
        self.assertEqual(r['status'],'INCOMPLETE')

if __name__=='__main__':unittest.main()
