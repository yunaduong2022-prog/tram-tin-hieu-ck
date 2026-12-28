import unittest,tempfile,json,sys
from pathlib import Path
from datetime import date
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import company_profile_v3318f3e2f as F
DAY=date(2026,12,28)
def section(**kwargs):return dict(verified=True,as_of='2026-09-30',published='2026-10-31',source='Fixture only',url='https://example.invalid/report',**kwargs)
class ProfileF(unittest.TestCase):
 def test_public_not_outstanding(self):
  cutoff=date(2026,9,29);s=F.archive(ROOT/'data','HPG',cutoff);f=F.fields(ROOT/'data','HPG',cutoff)
  self.assertEqual(s['registered_shares']['value'],8442964520)
  self.assertEqual(f['shares_outstanding']['value'],7675465855)
  self.assertEqual(f['shares_outstanding']['date'],'2025-12-31')
  self.assertNotIn('registered_shares',F.archive(ROOT/'data','HPG',date(2026,6,28)))
 def test_approved_and_partial(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/F.FOLDER/'ABC';p.mkdir(parents=True)
   def write(name,s,**kw):
    obj=dict(schema=1,symbol='ABC',display_rights_confirmed=True,reviewed_by='fixture',identity=s);obj.update(kw);(p/name).write_text(json.dumps(obj))
   write('old.json',section(fields={'founded':1990,'shares_outstanding':123}))
   write('new.json',section(fields={'shares_outstanding':456})|{'as_of':'2026-10-01','published':'2026-11-01'})
   f=F.fields(d,'ABC',DAY);self.assertEqual(f['shares_outstanding']['value'],456);self.assertEqual(f['founded']['value'],1990)
   write('conflict.json',section(fields={'shares_outstanding':789})|{'as_of':'2026-10-01','published':'2026-11-01'})
   self.assertNotIn('shares_outstanding',F.fields(d,'ABC',DAY))
   write('unapproved.json',section(fields={'free_float_pct':20}),display_rights_confirmed=False)
   write('wrong.json',section(fields={'foreign_room_pct':30}),symbol='XYZ')
   write('invalid.json',section(fields={'listed':'2027-01-01'}))
   f=F.fields(d,'ABC',DAY);self.assertNotIn('free_float_pct',f);self.assertNotIn('foreign_room_pct',f);self.assertNotIn('listed',f)
 def test_ref_not_promoted(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'shares_outstanding.csv';p.write_text('Mã,Số CP lưu hành,Cập nhật\nABC,100,21/10/2026\nXYZ,200,tay\nDEF,50,01/01/2027\n',encoding='utf8')
   cat={'stocks':{c:{} for c in ('ABC','XYZ','DEF')}};self.assertEqual(set(F.references(d,DAY,cat)),{'ABC'});self.assertNotIn('shares_outstanding',F.fields(d,'ABC',DAY))
   p.write_text(p.read_text()+'ABC,101,21/10/2026\n',encoding='utf8');self.assertEqual(F.references(d,DAY,cat),{})
 def test_schema_and_validation(self):
  self.assertFalse(F.valid_section('identity',section(fields={'free_float_pct':101}),DAY))
  self.assertFalse(F.valid_section('shareholders',section(rows=[dict(name='A',pct=60),dict(name='B',pct=60)],non_overlapping=True),DAY))
  self.assertTrue(F.valid_section('ownership_groups',section(values={'domestic_nonstate':80,'foreign':20,'state':0}),DAY))
  self.assertFalse(F.valid_section('registered_shares',section(value=123),DAY))
 def test_no_future_no_cross_symbol(self):
  self.assertEqual(F.load_records(ROOT/'data','../HPG',DAY),[])
  self.assertEqual(F.load_records(ROOT/'data','BID',date(2026,12,23)),[])
  self.assertEqual(F.load_records(ROOT/'data','MWG',DAY),[])
 def test_audit(self):
  a=F.audit(ROOT/'data',DAY);self.assertGreater(a['catalog_count'],0);self.assertEqual(len(a['rows']),a['catalog_count']);self.assertLessEqual(a['coverage']['registered_shares'],a['catalog_count'])
if __name__=='__main__':unittest.main()
