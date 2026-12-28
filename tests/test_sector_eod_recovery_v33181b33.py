import unittest, tempfile, datetime as dt
from pathlib import Path
import pandas as pd
import sector_eod_recovery_v33181b33 as R
import hose_public_v3310 as P
import hose_collect_v3309 as H
import sector_readiness_v33181b26 as B
import hose_breadth_daily as D

DATES=pd.bdate_range('2026-12-21',periods=6)
END=DATES[-1].date().isoformat()
def frame(rows):
    return pd.DataFrame([[c,d.strftime('%d/%m/%Y'),p,p,p,p,v] for c,d,p,v in rows],columns=R.COLS)

class Recovery(unittest.TestCase):
    def setUp(self):
        self.raw=frame([('AAA',d,10+i,100) for i,d in enumerate(DATES[:-1])]); self.candidate=frame([('AAA',d,10+i,100) for i,d in enumerate(DATES[2:],2)])
    def test_stage_append_no_overwrite(self):
        a,r=R.stage(self.raw,self.candidate,{'AAA'},DATES);self.assertEqual(len(a),1);self.assertEqual(a.iloc[0][R.CLOSE],15);self.assertEqual(r.iloc[0].status,'STAGED');self.assertEqual(len(self.raw),5)
    def test_mismatch_and_new_symbol(self):
        x=self.candidate.copy();x.loc[0,R.CLOSE]=11;x.loc[0,R.LOW]=11
        a,r=R.stage(self.raw,x,{'AAA'},DATES);self.assertTrue(a.empty);self.assertEqual(r.iloc[0].status,'PRICE_OR_VOLUME_BASIS_MISMATCH')
        a,r=R.stage(self.raw,self.candidate.assign(**{R.CODE:'BBB'}),{'BBB'},DATES);self.assertTrue(a.empty);self.assertEqual(r.iloc[0].status,'INSUFFICIENT_OVERLAP_REVIEW')
    def test_duplicate_and_off_calendar(self):
        x=self.candidate.copy();x.loc[0,R.VOL]=0;x=pd.concat([self.candidate,x.iloc[:1]])
        a,r=R.stage(self.raw,x,{'AAA'},DATES);self.assertEqual(r.iloc[0].status,'DUPLICATE_CONFLICT')
        x=self.candidate.copy();x.loc[0,R.DAY]='27/12/2026';a,r=R.stage(self.raw,x,{'AAA'},DATES);self.assertEqual(r.iloc[0].status,'INVALID_OR_OFF_CALENDAR')
    def test_audit_missing_and_transfer(self):
        doc={'observed_date':END,'rows':[{'symbol':c,'exchange':'HOSE'} for c in ['AAA','BBB']]}
        prev={'rows':[{'symbol':'AAA','exchange':'HNX'}]}
        a=R.audit(doc,self.raw,DATES,prev).set_index('symbol');self.assertEqual(a.loc['AAA','status'],'MISSING_EOD');self.assertEqual(a.loc['BBB','status'],'NO_VALID_HISTORY');self.assertEqual(a.loc['AAA','previous_board'],'HNX')
        x=frame([('AAA',DATES[-1],15,0)]);a=R.audit(doc,pd.concat([self.raw,x]),DATES).set_index('symbol');self.assertTrue(a.loc['AAA','endpoints_5']);self.assertTrue(a.loc['AAA','has_eod_volume']);self.assertTrue(a.loc['AAA','full_prices_5'])
    def test_conflict_not_resolved_by_guess(self):
        x=frame([('AAA',DATES[-2],18,100)]);doc={'observed_date':END,'rows':[{'symbol':'AAA','exchange':'HOSE'}]};a=R.audit(doc,pd.concat([self.raw,x]),DATES);self.assertEqual(a.iloc[0].conflicting_dates,1);self.assertEqual(a.iloc[0].price_sessions_252,4)
    def test_calendar(self):
        x=frame([('VNINDEX',d,1000,1) for d in DATES]);self.assertEqual(len(R.calendar(x,END)),6)
        with self.assertRaises(ValueError):R.calendar(x,'2026-12-29')

class Expanded(unittest.TestCase):
    def test_pre_cutover_archive_keeps_old_bound(self):
        import json
        old='2026-12-25'
        codes=[f'{p}{i:02d}' for p in 'ABCDEFGH' for i in range(100)][:711]
        cat=dict(schema=1,date=old,market='HOSE',source=P.BOARD_SOURCE,complete=False,
                 stocks={c:{'listed':None} for c in codes},retrieved=old+'T19:00:00+07:00')
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); folder=root/'hose_public_v3310'/'catalog'; folder.mkdir(parents=True)
            (folder/(old+'.json')).write_text(json.dumps(cat),encoding='utf8')
            a,_=B.hose_archive(root,dt.date.fromisoformat(END),set(codes))
            self.assertEqual(a['status'],'INVALID_ARCHIVE')
    def test_711_provider_and_archive(self):
        codes=[f'{p}{i:02d}' for p in 'ABCDEFGH' for i in range(100)][:711]
        now=dt.datetime.fromisoformat(END+'T19:00:00+07:00');cat={'code':'SUCCESS','data':[dict(symbol=c,type='S',exchange='HOSE') for c in codes]}
        board={'code':'SUCCESS','data':[dict(stockSymbol=c,tradingDate=END,nmTotalTradedQty=100,matchedPrice=10000,refPrice=10000,ceiling=10700,floor=9300) for c in codes]}
        x=P.public_catalog(cat,now);self.assertEqual(len(x['stocks']),711);self.assertFalse(x['complete']);y=P.public_board(cat,board,END,now);self.assertEqual(len(y['quotes']),711)
        with tempfile.TemporaryDirectory() as t:
            P.save(t,'catalog',x);P.save(t,'board',y);self.assertEqual(len(P.load_catalog(t,END)['stocks']),711);self.assertEqual(len(P.load(t,'board',END)['quotes']),711);a,_=B.hose_archive(Path(t)/'data',now.date(),set(codes));self.assertTrue(a['exact_match']);self.assertFalse(a['official_listing_verified'])
        r=H.parse_catalog([dict(Symbol=c,Exchange='HOSE',SecType='ST') for c in codes],{now.strftime('%d/%m/%Y')},END);self.assertEqual(len(r['stocks']),711)
        z=D.validate(dict(schema=1,date=END,market='HOSE',scope=D.SCOPE,source=D.SOURCE,source_url=D.url_for(END),index_close=1000,up=300,down=300,flat=111,ceiling=5,floor=5),END,1000);self.assertEqual(z['flat'],111)
        with self.assertRaises(ValueError):P.public_board(cat,{'code':'SUCCESS','data':board['data'][:300]},END,now)

if __name__=='__main__':unittest.main()
