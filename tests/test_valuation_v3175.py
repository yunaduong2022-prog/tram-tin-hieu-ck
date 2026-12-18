import unittest, tempfile, json, ast, hashlib
from datetime import date
from pathlib import Path
from valuation_intelligence_v3175 import *
ROOT=Path(__file__).resolve().parents[1]
class Valuation3175(unittest.TestCase):
    def setUp(self):self.d=load_snapshot(ROOT/'data',date(2026,12,17))
    def test_snapshot_and_periods(self):
        self.assertEqual(self.d['asof'],'2026-12-17')
        for y,n in [('1',248),('3',746),('5',1245)]:
            for k in ('pe','pb'):
                s=self.d['stats']['PHR'][y][k];self.assertEqual(s['n'],n)
                self.assertTrue(s['min']<=s['p10']<=s['p25']<=s['median']<=s['p75']<=s['p90']<=s['max'])
        self.assertEqual(self.d['stats']['PHR']['3']['pe']['mean'],13.905)
        self.assertEqual(self.d['stats']['PHR']['3']['pb']['mean'],1.90618)
    def test_same_day_peer_coverage(self):
        self.assertEqual(len(self.d['peers']),17)
        for k,n in [('pe',16),('pb',16),('roe',14),('roa',14)]:self.assertEqual(group_stats(self.d['peers'],k)['n'],n)
        r=next(r for r in self.d['peers'] if r['symbol']=='PHR')
        for k in ('pe','pb'):self.assertEqual(r[k],self.d['stats']['PHR']['3'][k]['current'])
    def test_missing_zero_and_negative(self):
        self.assertEqual(group_stats([{'pe':0},{'pe':-5},{'pe':None},{'pe':10}],'pe')['mean'],10)
        self.assertEqual(group_stats([{'roe':0},{'roe':-.1},{'roe':None}],'roe')['n'],2)
        self.assertIsNone(gap(0,10));self.assertIsNone(gap(10,0));self.assertEqual(fmt(None),'—');self.assertEqual(fmt(0,'roe'),'0,00%')
        self.assertAlmostEqual(distribution([1,2,3,4,0,-1,None],2)['mean'],2.5)
        self.assertEqual(load_snapshot(ROOT/'data',date(2026,12,16)),{})
    def test_period_and_theme_render(self):
        for dark in (True,False):
            for y in (1,3,5):
                h=render_html('PHR',y,self.d,[],self.d['sector'],self.d['asof'],self.d['peers'],dark)
                self.assertIn(f'Định giá lịch sử · {y} năm',h);self.assertIn('V3.1.7.5',h);self.assertIn('snapshot, không tự cập nhật',h)
                self.assertIn('16/17',h);self.assertIn('14/17',h);self.assertIn('vi3175-track',h);self.assertIn('#1A242F' if dark else '#FFFFFF',h)
    def test_no_data_and_archive(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(load_snapshot(t,date.today()),{})
            self.assertEqual(archive_history('XYZ',t,date.today(),3),[])
            h=render_html('XYZ',3,{},[],'Chưa phân nhóm',None,[],False)
            self.assertIn('Chưa đủ dữ liệu lịch sử',h);self.assertNotIn('6,13x',h)
            Path(t,'fundamentals_history.csv').write_text('Mã,Ngày chụp,P/E,P/B,ROE,ROA\nAAA,2026-12-16,10,2,20,5\nBBB,2026-12-16,20,3,10,2\nBBB,2026-12-17,99,9,99,9\n',encoding='utf8')
            _,d,rows=archive_peers('AAA',{'Test':['AAA','BBB']},t,date(2026,12,17))
            self.assertEqual(d,'2026-12-16');self.assertEqual(group_stats(rows,'pe')['mean'],15)
    def test_wiring_and_engine(self):
        for fn in ('stock_research_unified_v3172.py','stock_onepage_v3060.py'):
            src=(ROOT/fn).read_text(encoding='utf-8-sig');ast.parse(src);self.assertIn('from valuation_intelligence_v3175 import render as render_valuation3175',src)
        app=(ROOT/'app.py').read_text(encoding='utf-8-sig');node=next(n for n in ast.parse(app).body if isinstance(n,ast.FunctionDef) and n.name=='make_chart')
        self.assertEqual(hashlib.sha256(ast.get_source_segment(app,node).encode()).hexdigest(),'1c53ca5eceeebab38e8bcb246ed9196a863e8bc17938e549b1400383d05e87ab')
if __name__=='__main__':unittest.main()
