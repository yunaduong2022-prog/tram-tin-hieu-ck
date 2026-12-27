import csv,io,json,sqlite3,tempfile,unittest,zipfile
from datetime import date
from contextlib import closing
from unittest.mock import patch
from pathlib import Path
import financial_warehouse_v3318f3 as W
ASOF=date(2026,12,27)
README='Values are reported in VND\n`isa3` | Doanh thu thuần\n`isa22` | Lợi nhuận của Cổ đông của Công ty mẹ\n`bsa53` | TỔNG CỘNG TÀI SẢN\n`cfa18` | Lưu chuyển tiền tệ ròng'
def fixture(path,rows=None,broken=False):
 with zipfile.ZipFile(path,'w') as z:
  z.writestr('README.md',README)
  for n in W.MAP:
   fields=list(W.META)+W.cols(n);f=io.StringIO();w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader()
   for item in rows or [{}]:
    r=dict(ticker='PHR',period_kind='QUARTER',year='2026',quarter='3',period_months='3',public_date='2026-11-02');r.update({k:'1' for k in W.cols(n)});r.update({k:v for k,v in item.items() if k in fields});w.writerow(r)
   z.writestr(n, 'bad\n' if broken and n=='Cash Flow.csv' else f.getvalue())
class TestWarehouse(unittest.TestCase):
 def setUp(self):self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name);self.db=self.root/'test.sqlite'
 def tearDown(self):self.t.cleanup()
 def run_import(self,rows=None,name='a.zip',broken=False):
  p=self.root/name;fixture(p,rows,broken);return W.import_zip(p,self.db,ASOF)
 def query(self):return W.series(self.db,'PHR',ASOF)[0]
 def test_mapping(self):self.assertEqual(len({k for m in W.MAP.values() for k in m}),25)
 def test_zero_blank(self):self.run_import([{'isa3':'0','isa22':''}]);d=self.query();self.assertEqual(d['revenue']['2026-Q3'],'0');self.assertNotIn('2026-Q3',d['parent_profit'])
 def test_borrowing(self):self.run_import([{'bsa56':'5','bsa71':'7'}]);self.assertEqual(self.query()['borrowings']['2026-Q3'],'12')
 def test_missing_borrowing(self):self.run_import([{'bsa56':'','bsa71':'7'}]);self.assertEqual(self.query()['borrowings'],{})
 def test_undated(self):r=self.run_import([{'public_date':'','period_months':''}]);self.assertEqual(r['warehouse']['undated'],3);self.assertEqual(self.query()['revenue'],{})
 def test_future(self):r=self.run_import([{'public_date':'2027-01-02'}]);self.assertEqual(r['warehouse']['reports'],0)
 def test_asof(self):self.run_import();self.assertEqual(W.series(self.db,'PHR',date(2026,10,31))[0]['revenue'],{})
 def test_annual(self):self.run_import([{'period_kind':'YEAR','year':'2025','quarter':'0','period_months':'5','public_date':'2026-03-01'}]);self.assertIn('2025-FY',self.query()['revenue'])
 def test_idempotent(self):self.run_import();self.assertEqual(W.import_zip(self.root/'a.zip',self.db,ASOF)['status'],'ALREADY_IMPORTED')
 def test_append(self):self.run_import();r=self.run_import([{'quarter':'2','period_months':'2','public_date':'2026-08-01'}],'b.zip');self.assertEqual(r['warehouse']['reports'],6)
 def test_conflict(self):self.run_import();r=self.run_import([{'isa3':'2'}],'b.zip');self.assertEqual(r['warehouse']['conflicts'],1);self.assertEqual(self.query()['revenue']['2026-Q3'],'1')
 def test_duplicate_conflict(self):r=self.run_import([{'isa3':'1'},{'isa3':'2'}]);self.assertEqual(r['tables']['Income Statement.csv']['quarantined_keys'],1);self.assertEqual(self.query()['revenue'],{})
 def test_rollback(self):
  with self.assertRaises(ValueError):self.run_import(broken=True)
  with closing(sqlite3.connect(self.db)) as c:self.assertEqual(c.execute('SELECT count(*) FROM reports').fetchone()[0],0)
 def test_no_other_symbol(self):self.run_import();self.assertEqual(W.series(self.db,'IDC',ASOF)[0]['revenue'],{})
 def assert_connections_closed(self,action):
  connect=sqlite3.connect; opened=[]
  def tracked(*args,**kwargs):
   c=connect(*args,**kwargs);opened.append(c);return c
  with patch.object(W.sqlite3,'connect',side_effect=tracked):action()
  self.assertTrue(opened)
  for c in opened:
   with self.assertRaises(sqlite3.ProgrammingError):c.execute('SELECT 1')
 def test_close_import(self):self.assert_connections_closed(self.run_import);self.assertEqual(self.query()['revenue']['2026-Q3'],'1')
 def test_close_idempotent(self):
  self.run_import();self.assert_connections_closed(lambda: W.import_zip(self.root/'a.zip',self.db,ASOF))
 def test_close_query(self):self.run_import();self.assert_connections_closed(self.query)
 def test_close_rollback(self):
  def bad():
   with self.assertRaises(ValueError):self.run_import(broken=True)
  self.assert_connections_closed(bad)
  with closing(sqlite3.connect(self.db)) as c:self.assertEqual(c.execute('SELECT count(*) FROM reports').fetchone()[0],0)
 def test_file_release(self):
  self.run_import();self.query();W.import_zip(self.root/'a.zip',self.db,ASOF)
  moved=self.db.with_suffix('.moved');self.db.rename(moved);moved.unlink()
if __name__=='__main__':unittest.main()
