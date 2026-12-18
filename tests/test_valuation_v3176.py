import unittest, ast, hashlib, tempfile
from pathlib import Path
from datetime import date
from valuation_refinement_v3176 import *
ROOT=Path(__file__).resolve().parents[1]
class Refine(unittest.TestCase):
    def setUp(self):
        self.d=load_snapshot(ROOT/'data',date(2026,12,17));self.rows=self.d['peers']
        self.cur=next(r for r in self.rows if r['symbol']=='PHR')
    def html(self,scope='peer',years=3,dark=True):return render_html('PHR',years,self.d,[],self.d['sector'],self.d['asof'],self.rows,dark,scope)
    def test_same_date_kpis(self):
        self.assertEqual(self.cur['shares'],243897799);self.assertAlmostEqual(self.cur['market_cap']/self.cur['shares'],27700)
        self.assertAlmostEqual(27700/self.cur['eps'],self.cur['pe'],places=4);self.assertAlmostEqual(27700/self.cur['bvps'],self.cur['pb'],places=4)
        h=self.html();self.assertIn('4.519 đ',h);self.assertIn('19.958 đ',h);self.assertIn('6.756 tỷ',h);self.assertNotIn('6.732 tỷ',h);self.assertIn('243,9 triệu',h)
    def test_scope(self):
        self.assertEqual(len(select_peers('PHR',self.rows,'peer',True)),6);self.assertEqual(len(select_peers('PHR',self.rows,'all',True)),17)
        a,b=self.html(),self.html('all');self.assertIn('6/6',a);self.assertNotIn('16/17',a);self.assertIn('16/17',b);self.assertIn('14/17',b)
        # Top benchmark remains industry-wide regardless of chosen subset.
        self.assertEqual(a.split('<div class="vi3175-assess">')[0],b.split('<div class="vi3175-assess">')[0]);self.assertIn('TB ngành',a);self.assertIn('10,23x',a)
    def test_history_and_themes(self):
        for y in (1,3,5):
            for dark in (True,False):
                h=self.html(years=y,dark=dark);self.assertIn('V3.1.7.6',h);self.assertIn(f'TB {y} năm',h);self.assertIn('Chất lượng định giá',h);self.assertIn('snapshot, không tự cập nhật',h);self.assertIn('#1A242F' if dark else '#FFFFFF',h)
    def test_annual_signed_and_missing(self):
        h=annual_chart([{'year':2024,'roe':-.1,'roa':None},{'year':2025,'roe':0,'roa':.2}],True)
        self.assertIn('-10.0%',h);self.assertIn('0.0%',h);self.assertIn('20.0%',h);self.assertEqual(h.count('<rect '),3)
        a=financial_means(self.d['annual']['PHR']);self.assertAlmostEqual(a['roe'],.1431433333333333);self.assertAlmostEqual(a['roa'],.08935533333333333)
        self.assertEqual(compare_text('roe',0,-.1),'+10,00 đpt');self.assertEqual(compare_text('roe',None,.2),'—')
    def test_no_data_and_wrong_day(self):
        self.assertEqual(load_snapshot(ROOT/'data',date(2026,12,16)),{})
        h=render_html('XYZ',3,{},[],'No data',None,[],True,'all');self.assertIn('Chưa đủ dữ liệu lịch sử',h);self.assertNotIn('6,13x',h);self.assertNotIn('4.519 đ',h)
    def test_actual_entrypoint(self):
        import valuation_intelligence_v3175 as v
        class Fake:
            def __init__(self):self.h='';self.opts=[]
            def radio(self,label,options,**kw):self.opts.append(label);return options[kw['index']]
            def html(self,h):self.h=h
            def caption(self,h):pass
        s=Fake();v.render(s,'PHR',{},ROOT/'data','2026-12-17',True,True)
        self.assertIn('V3.1.7.6',s.h);self.assertIn('6/6',s.h);self.assertEqual(len(s.opts),2)
        s=Fake();v.render(s,'PHR',{},ROOT/'data','2026-12-17',False,False);self.assertIn('V3.1.7.6',s.h);self.assertEqual(s.opts,[])
    def test_engine_and_legacy(self):
        a=(ROOT/'app.py').read_text(encoding='utf-8-sig');n=next(n for n in ast.parse(a).body if isinstance(n,ast.FunctionDef) and n.name=='make_chart');self.assertEqual(hashlib.sha256(ast.get_source_segment(a,n).encode()).hexdigest(),'1c53ca5eceeebab38e8bcb246ed9196a863e8bc17938e549b1400383d05e87ab')
        s=(ROOT/'stock_research_unified_v3172.py').read_text(encoding='utf-8-sig');self.assertNotIn("anchor(st,'valuation');show('value')",s);self.assertIn("with st.expander('Đối chiếu nguồn định giá & vốn hóa',expanded=False):\n        show('value')",s)
if __name__=='__main__':unittest.main()
