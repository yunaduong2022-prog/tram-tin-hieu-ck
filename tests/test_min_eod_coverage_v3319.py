import datetime as dt, tempfile, unittest
from min_eod_coverage_v3319 import summarize
from listing_transfer_20261228 import CODES,CUTOVER
from cafef_market_daily import VN
from stock_research_hose_v3318f3e2 import eligible

class Coverage(unittest.TestCase):
 def fixture(self):
  known={s:dict(exchange='HOSE',security_type='stock') for s in CODES};prices={s:10 for s in CODES};limits={(CUTOVER,s):(CUTOVER,s,'HOSE',10,10.7,9.3,'test') for s in CODES};return known,prices,limits
 def test_scope_only(self):
  k,p,l=self.fixture();r=summarize(CUTOVER,[],k,p,l,True,dt.datetime(2026,12,28,18,tzinfo=VN));self.assertEqual(r['status'],'CHECKED_SCOPE_ONLY');self.assertEqual(r['transfer_eod_present'],299)
 def test_partial(self):
  k,p,l=self.fixture();p.pop('IDC');k.pop('NVB');l.pop((CUTOVER,'PVS'));r=summarize(CUTOVER,[],k,p,l,False,dt.datetime(2026,12,28,15,tzinfo=VN));self.assertEqual(r['status'],'INCOMPLETE');self.assertIn('IDC',r['transfer_eod_unresolved']);self.assertIn('NVB',r['exchange_unknown']);self.assertIn('PVS',r['limits_unresolved']);self.assertIn('SESSION_NOT_FINAL',r['reasons'])
 def test_research_no_catalog(self):
  with tempfile.TemporaryDirectory() as d:
   self.assertTrue(eligible('NVB',d,dt.date(2026,12,28)));self.assertFalse(eligible('NVB',d,dt.date(2026,12,23)));self.assertFalse(eligible('NVB',d,dt.date(2027,1,12)))
if __name__=='__main__':unittest.main()
