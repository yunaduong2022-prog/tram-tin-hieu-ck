import unittest, tempfile,json
from pathlib import Path
import pandas as pd
import hose_market_v3309 as hs
import investor_home_v3300 as h
from unittest.mock import patch
D=pd.bdate_range('2025-01-01',periods=252)
class HOSE(unittest.TestCase):
    def setUp(self):
        self.raw=pd.DataFrame([{h.CODE:c,h.DAY:d,h.CLOSE:100+i if c=='AAA' else 100,h.VOL:1000} for i,d in enumerate(D) for c in ['AAA','BBB','CCC','VNINDEX']])
        self.id={'AAA':{'Mã':'AAA','Sàn':'HOSE'},'BBB':{'Mã':'BBB','Sàn':'HNX'},'CCC':{'Mã':'CCC','Sàn':'HOSE','SecType':'ETF'}}
    def test_scope_no_hnx_etf_no_proxy(self):
        with tempfile.TemporaryDirectory() as t,patch.object(h,'read_index',lambda x:(x,'fixture')):
            r=hs.build(self.raw,D[-1],t,self.id)
        self.assertEqual(r['codes'],['AAA']);self.assertFalse(r['catalog_complete']);self.assertEqual(r['stats']['ma'][20],(1,1));self.assertNotIn('BBB',r['quotes']);self.assertIn('chưa xác minh đủ',hs.scope_caption(r))
    def test_no_members(self):
        with tempfile.TemporaryDirectory() as t,patch.object(h,'read_index',lambda x:(x,'fixture')):
            r=hs.build(self.raw,D[-1],t,{})
        self.assertFalse(r['codes']);self.assertFalse(r['stats']['ma'])
    def test_same_day_catalog_and_missing_tiles(self):
        with tempfile.TemporaryDirectory() as t,patch.object(h,'read_index',lambda x:(x,'fixture')):
            p=Path(t)/'data/hose_scope_v3309/catalog';p.mkdir(parents=True)
            stocks={f'X{i:02d}':{} for i in range(100)}|{f'Y{i:02d}':{} for i in range(100)}|{'AAA':{}}
            (p/(hs.day(D[-1])+'.json')).write_text(json.dumps(dict(schema=1,date=hs.day(D[-1]),market='HOSE',source='SSI FastConnect Securities',complete=True,stocks=stocks)))
            r=hs.build(self.raw,D[-1],t,self.id)
            self.assertEqual(len(r['codes']),201);self.assertTrue(r['catalog_complete']);self.assertIsNone(r['quotes']['X01']['pct']);self.assertEqual(r['quotes']['X01']['state'],'unknown')
            self.assertFalse(hs.build(self.raw,D[-2],t,self.id)['catalog_complete'])
    def test_readonly(self):
        a=self.raw.copy(deep=True)
        with tempfile.TemporaryDirectory() as t,patch.object(h,'read_index',lambda x:(x,'fixture')):hs.build(self.raw,D[-1],t,self.id)
        pd.testing.assert_frame_equal(a,self.raw)
    def test_numeric(self):
        self.assertIsNone(hs.num(float('nan')));self.assertIsNone(hs.num(True));self.assertEqual(hs.num(0),0)

class Collector(unittest.TestCase):
    def test_pagination_rejects_truncated(self):
        import hose_collect_v3309 as c
        with patch.object(c.time,'sleep',lambda *a:None):
            with self.assertRaises(ValueError):c.pages(lambda u,p:{'data':[{'Symbol':'AAA'}],'totalRecord':99},'DailyStockPrice',{})
    def test_catalog_scope(self):
        import hose_collect_v3309 as c
        rows=[{'Symbol':f'{prefix}{i:02d}','Exchange':'HOSE','SecType':'ST','ListedShare':'1000'} for prefix in 'XYZ' for i in range(100)]
        rows.append({'Symbol':'ETF001','Exchange':'HOSE','SecType':'EF'})
        r=c.parse_catalog(rows,{'02/01/2025'},'2025-01-02');self.assertEqual(len(r['stocks']),300)
        with self.assertRaises(ValueError):c.parse_catalog(rows,{'03/01/2025'},'2025-01-02')
    def test_exact_price_date(self):
        import hose_collect_v3309 as c
        rows=[{'Symbol':f'{prefix}{i:02d}','TradingDate':'02/01/2025','ClosePrice':'10000','RefPrice':'10000','ClosePriceAdjusted':'9000'} for prefix in 'XYZ' for i in range(100)]
        r=c.parse_prices(rows,'2025-01-02');self.assertEqual(r['rows']['X00']['adjusted'],9000)
        with self.assertRaises(ValueError):c.parse_prices(rows,'2025-01-03')

if __name__=='__main__':unittest.main()
