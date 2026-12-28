import unittest,tempfile,datetime as dt, json
from pathlib import Path
import listing_transfer_20261228 as T
import security_listing as L
import hose_public_v3310 as P
import hose_collect_v3309 as C
import hose_breadth_daily as B

class Transfer(unittest.TestCase):
 def test_official_roster(self):
  self.assertEqual(len(T.CODES),299);self.assertEqual([len(p.split()) for p in T.PAGES],[34,40,40,40,40,40,40,25])
  self.assertTrue({'IDC','NVB','PVS','CEO','SHS','HUT','VCS','MBS','BAB'}<=T.CODES)
  self.assertFalse({'HPG','PHR','FPT','VNINDEX','HNX','UPCOM'} & T.CODES)
 def test_time_and_membership(self):
  with tempfile.TemporaryDirectory() as d:
   for day in ('2026-12-23','2026-12-24','2026-12-25','2026-12-27','2027-01-12'):
    self.assertEqual(L.observations(d,day),[])
   a=L.observations(d,T.CUTOVER);self.assertEqual({s for s,r in a},T.CODES)
   self.assertTrue(all(r['exchange']=='HOSE' and r['listing_status']=='unknown' and r['source']==T.SOURCE for s,r in a))
   self.assertEqual(list(Path(d).iterdir()),[])
 def fixture(self,day):
  codes=set(T.CODES)
  for a in 'XYZQW':
   for i in range(100):
    if len(codes)<712:codes.add(f'{a}{i:02d}')
  cat=dict(code='SUCCESS',data=[dict(symbol=c,type='S',exchange='HOSE') for c in sorted(codes)]+[dict(symbol='ETF',type='ETF',exchange='HOSE'),dict(symbol='ACV',type='S',exchange='UPCOM')]); board=dict(code='SUCCESS',data=[dict(stockSymbol=c,tradingDate=day,nmTotalTradedQty=100,matchedPrice=10000,refPrice=10000,ceiling=10700,floor=9300) for c in codes]);return cat,board
 def test_catalog_and_board_712(self):
  day=T.CUTOVER;now=dt.datetime(2026,12,28,20,tzinfo=P.VN);cat,board=self.fixture(day)
  s=P.public_catalog(cat,now);b=P.public_board(cat,board,day,now)
  self.assertEqual(len(s['stocks']),712);self.assertEqual(len(b['quotes']),712);self.assertFalse(s['complete']);self.assertNotIn('ACV',s['stocks'])
  with tempfile.TemporaryDirectory() as d:
   P.save(d,'catalog',s);P.save(d,'board',b)
   self.assertEqual(len(P.load_catalog(d,day)['stocks']),712);self.assertEqual(len(P.load(d,'board',day)['quotes']),712)
   from stock_research_hose_v3318f3e2 import eligible
   self.assertTrue(all(eligible(c,d,dt.date.fromisoformat(day)) for c in T.CODES))
  with self.assertRaises(ValueError):P.public_catalog(cat,now-dt.timedelta(days=5))
 def test_fastconnect_and_breadth(self):
  day=T.CUTOVER;cat,_=self.fixture(day);rows=[dict(Symbol=x['symbol'],Exchange='HOSE',SecType='ST') for x in cat['data'] if x['type']=='S' and x['exchange']=='HOSE']
  self.assertEqual(len(C.parse_catalog(rows,{'28/12/2026'},day)['stocks']),712)
  with self.assertRaises(ValueError):C.parse_catalog(rows,{'23/12/2026'},'2026-12-23')
  x=dict(schema=1,date=day,market='HOSE',scope=B.SCOPE,source=B.SOURCE,source_url=B.url_for(day),index_close=1500,up=300,down=300,flat=112,ceiling=5,floor=5)
  self.assertEqual(B.validate(x,day,1500)['flat'],112)
  with self.assertRaises(ValueError):B.validate(dict(x,date='2026-12-23',source_url=B.url_for('2026-12-23')),'2026-12-23',1500)
  with self.assertRaises(ValueError):B.validate(dict(x,up=1201),day,1500)
if __name__=='__main__':unittest.main()
