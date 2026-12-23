import unittest,tempfile,datetime as dt
from pathlib import Path
import pandas as pd
from unittest.mock import patch
import hose_public_v3310 as p
import hose_market_v3309 as hs
import investor_home_v3300 as h
import investor_final_v3308 as f
DAY='2026-12-23'; NOW=dt.datetime(2026,12,23,20,tzinfo=p.VN)
CODES=[f'{a}{i:02d}' for a in 'XYZ' for i in range(100)]
def board():
    cat={'code':'SUCCESS','data':[dict(symbol=c,type='s',exchange='HOSE') for c in CODES]+[dict(symbol='ETF',type='ETF',exchange='HOSE'),dict(symbol='HNX',type='s',exchange='HNX')]}
    b={'code':'SUCCESS','data':[dict(stockSymbol=c,tradingDate=DAY,nmTotalTradedQty=100,matchedPrice=10000,refPrice=10000,ceiling=10700,floor=9300) for c in CODES]}
    return cat,b
class Public(unittest.TestCase):
    def test_board(self):
        cat,b=board();b['data'][0]['matchedPrice']=10700;b['data'][1]['tradingDate']='2026-12-22';r=p.public_board(cat,b,DAY,NOW)
        self.assertEqual(len(r['stocks']),300);self.assertFalse(r['complete']);self.assertEqual(r['quotes'][CODES[0]]['state'],'ceiling');self.assertNotIn(CODES[1],r['quotes'])
    def test_duplicate(self):
        cat,b=board();b['data'].append(b['data'][0]);self.assertRaises(ValueError,p.public_board,cat,b,DAY,NOW)
    def test_old(self):
        self.assertRaises(ValueError,p.public_board,*board(),DAY,NOW+dt.timedelta(days=1))
    def test_no_key_catalog(self):
        with tempfile.TemporaryDirectory() as t,patch.object(h,'read_index',lambda x:(x,'test')):
            p.save(t,'board',p.public_board(*board(),DAY,NOW));raw=pd.DataFrame([{h.CODE:'VNINDEX',h.DAY:pd.Timestamp(DAY),h.CLOSE:1600,h.VOL:1}]);r=hs.build(raw,DAY,t,{})
            self.assertEqual(len(r['codes']),300);self.assertFalse(r['catalog_complete']);self.assertEqual(r['quotes'][CODES[0]]['price'],10);self.assertIn('iBoard',hs.scope_caption(r))
    def test_index(self):
        q={'Success':True,'Data':{'Data':[dict(Ngay='23/12/2026',GiaDongCua=1600,GiaTriKhopLenh=6000000000000,GtThoaThuan=1000000000000,KhoiLuongKhopLenh=300000000)]}}
        self.assertEqual(p.index_rows(q,{DAY:1600})[DAY]['matched_value'],6000000000000);self.assertEqual(p.index_rows(q,{DAY:1601}),{})
        q['Data']['Data'][0]['GiaTriKhopLenh']=6000;self.assertEqual(p.index_rows(q,{DAY:1600}),{})
    def test_liquidity(self):
        d=pd.bdate_range(end=DAY,periods=21);s=pd.Series(1600.,index=d)
        with tempfile.TemporaryDirectory() as t:
            for i,x in enumerate(d):
                day=x.strftime('%Y-%m-%d');p.save(t,'index',dict(schema=1,date=day,market='HOSE',source=p.INDEX_SOURCE,close=1600,matched_value=(2 if i==20 else 1)*10**12,volume=100000000))
            r=f.official_market(s,d[-1],t,ssi=lambda *a:None,published=lambda *a:None);self.assertEqual(r['matched'],2000);self.assertEqual(r['matched_pct'],100);self.assertEqual(r['matched_source'],p.INDEX_SOURCE)
            p.path(t,'index',d[0].strftime('%Y-%m-%d')).unlink();self.assertIsNone(f.official_market(s,d[-1],t,ssi=lambda *a:None,published=lambda *a:None)['matched_pct'])
if __name__=='__main__':unittest.main()
