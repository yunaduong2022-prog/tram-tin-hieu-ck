import sys,unittest,tempfile,json
from pathlib import Path
from datetime import date
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import company_profile_v3318f3e2f as F
import company_profile_latest_v3318f3e2g as G
import profile_source_scan_v3318f3e2g as S
DAY=date(2026,12,28)
class Latest(unittest.TestCase):
 def test_hpg_primary_facts(self):
  f=F.fields(ROOT/'data','HPG',DAY);s=F.archive(ROOT/'data','HPG',DAY)
  self.assertEqual(f['shares_outstanding']['value'],8442964520);self.assertEqual(f['charter_capital_bn']['value'],84429.6452)
  self.assertEqual(f['shares_outstanding']['date'],'2026-09-30');self.assertEqual(f['shares_outstanding']['published'],'2026-10-29');self.assertEqual(f['shares_outstanding']['retrieved'],'2026-12-28')
  self.assertEqual(f['listed']['value'],'2007-11-15');self.assertEqual(len(s['shareholders']['rows']),4);self.assertEqual(sum(x['shares'] for x in s['shareholders']['rows']),3003427575);self.assertEqual(len(s['management']['rows']),2)
  self.assertNotIn('foreign_room_pct',f);self.assertNotIn('free_float_pct',f)
 def test_asof_and_history(self):
  f=F.fields(ROOT/'data','HPG',date(2026,10,28));self.assertEqual(f['shares_outstanding']['value'],7675465855)
  f=F.fields(ROOT/'data','HPG',date(2026,10,29));self.assertEqual(f['shares_outstanding']['value'],8442964520)
  s=F.archive(ROOT/'data','HPG',date(2026,11,4));self.assertEqual(len(s['shareholders']['rows']),2)
  h=G.history(F.records(ROOT/'data','HPG',DAY));self.assertEqual({x['value'] for x in h if x['field']=='shares_outstanding'},{7675465855,8442964520})
 def test_freshness(self):
  self.assertEqual(G.freshness('foreign_room_pct','2026-12-20',DAY),'REVIEW_DUE');self.assertEqual(G.freshness('free_float_pct',None,DAY),'MISSING');self.assertEqual(G.freshness('shares_outstanding','2026-09-30',DAY),'DATED_OBSERVATION')
 def test_reject_wrong_source(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/G.FOLDER/'HPG';p.mkdir(parents=True)
   x=json.loads((ROOT/'data'/G.FOLDER/'HPG'/'2026-09-30_bctc.json').read_text(encoding='utf8'));x['identity']['url']='https://example.com/fake';(p/'bad.json').write_text(json.dumps(x));self.assertEqual(G.public_records(d,'HPG',DAY),[])
 def test_scanner(self):
  html='<a href="/vi/ad/123">HPG: Điều chỉnh cổ phiếu</a><a href="/vi/ad/456">Công bố thông tin về tỷ lệ sở hữu nước ngoài ngày 28/12/2026</a><a href="/vi/ad/789">HPG123: Trái phiếu</a><a href="https://evil.com/vi/ad/123">HPG: giả</a><a href="/vi/ad/999">ABC: test</a>'
  x=S.scan(['HPG'],lambda u:html);self.assertEqual(len(x['candidates']),2);self.assertTrue(all(r['status']=='NEEDS_REVIEW' for r in x['candidates']))
  def fail(u):raise TimeoutError()
  x=S.scan(['HPG'],fail);self.assertEqual(x['candidates'],[]);self.assertTrue(all(r['status']=='UNAVAILABLE' for r in x['pages']))
if __name__=='__main__':unittest.main()
