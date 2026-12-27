import unittest,tempfile,json,sys,shutil
from pathlib import Path
from datetime import date
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import company_profile_sources_v3318f3e2e as E
import company_profile_v3318f3e2d as M
DAY=date(2026,12,27)
class Profile(unittest.TestCase):
 def test_catalog_and_groups(self):
  with tempfile.TemporaryDirectory() as d:
   cat={'date':'2026-12-26','stocks':{'HPG':{'name':'HPG fixture'}}}
   self.assertEqual(E.basic(d,'HPG',DAY,cat)['exchange'],'HOSE');self.assertEqual(E.basic(d,'HPG',DAY,cat)['sector'],'Thép')
   self.assertEqual(E.basic(d,'PHR',DAY,cat)['exchange'],'');self.assertEqual(E.basic(d,'VNM',DAY,cat)['sector'],'Nông nghiệp & thực phẩm')
 def test_seeds_and_no_future(self):
  for c,n in [('HPG',2),('FPT',10)]:
   s=E.archive(ROOT/'data',c,DAY);self.assertEqual(len(M.shareholder_rows(s['shareholders'],DAY)),n)
   self.assertTrue(M.ownership_chart(M.shareholder_rows(s['shareholders'],DAY),s['shareholders']['as_of']))
   self.assertEqual(E.archive(ROOT/'data',c,date(2026,1,1)),{})
  self.assertEqual(E.identity_fields(ROOT/'data','PHR',DAY,E.archive(ROOT/'data','PHR',DAY))['shares_outstanding']['value'],243897799)
  self.assertEqual(len(M.group_chart(E.archive(ROOT/'data','FPT',DAY)['ownership_groups'],DAY)),3)
 def test_manual_shares_not_promoted(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);(p/'thong_tin_chung.csv').write_text('Mã,SLCP lưu hành (cp),%freefloat,%room NN còn lại\nHPG,123,50,10\n',encoding='utf8');self.assertEqual(E.identity_fields(p,'HPG',DAY,{}),{})
 def test_newer_local_and_cross_symbol(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);shutil.copytree(ROOT/'data'/'company_profile_v3318f3e2e',p/'company_profile_v3318f3e2e');s=E.archive(p,'HPG',DAY);new=dict(s['identity'],as_of='2026-10-01',published='2026-10-02',fields={'shares_outstanding':99});q=p/'company_profile_v3318f3e2d';q.mkdir();(q/'HPG.json').write_text(json.dumps({'symbol':'HPG','identity':new}));self.assertEqual(E.archive(p,'HPG',DAY)['identity']['fields']['shares_outstanding'],99);self.assertEqual(E.archive(p,'MWG',DAY),{})
 def test_no_bad_pct(self):
  s={'identity':{'fields':{'shares_outstanding':1.5,'free_float_pct':101,'foreign_room_pct':0}}};f=E.identity_fields(ROOT/'data','MWG',DAY,s);self.assertNotIn('shares_outstanding',f);self.assertNotIn('free_float_pct',f);self.assertEqual(f['foreign_room_pct']['value'],0)
if __name__=='__main__':unittest.main()
