import ast,importlib.util,sys,unittest
from pathlib import Path
from datetime import date
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from stock_company_research_v312 import comparable_ytd,earnings_comment,macro_context,idc_profile,cumulative_net,review_flags,cashflow_comment
from stock_chart_layout_v312 import preset_label,rebalance
from stock_navigation_v311 import presets,STANDARD,COMPACT
DAY=date(2026,12,11)

def quarterly(y,q,v):
    stamp=date(y+1,2,1) if q==4 else date(y,3*q+1,1)
    return dict(period=f'{y}-Q{q}',published=str(stamp),revenue_vnd=v*2,parent_profit_vnd=v,profit_vnd=v*1.1)

class Research312(unittest.TestCase):
    def test_ytd_and_no_future(self):
        r=[quarterly(y,q,v) for y,vals in [(2025,[10,20,30,40]),(2026,[20,10,10,100])] for q,v in enumerate(vals,1)]
        a=comparable_ytd(r,DAY);p=a[1];self.assertEqual((p['quarter'],p['current'],p['prior']),(3,40,60));self.assertAlmostEqual(p['yoy'],-100/3)
        self.assertIn('Mức giảm của quý sâu hơn lũy kế',earnings_comment(a,{'parent_profit_vnd':-66.7}))
        self.assertFalse(comparable_ytd([x for x in r if x['period']!='2025-Q2'],DAY))
        self.assertFalse(comparable_ytd(r+[quarterly(2026,2,99)],DAY))
    def test_negative_base_and_mixed_recovery(self):
        r=[quarterly(y,q,v) for y,vals in [(2025,[-1,-2,-3]),(2026,[3,4,5])] for q,v in enumerate(vals,1)]
        self.assertIsNone(comparable_ytd(r,DAY)[1]['yoy'])
        p=dict(key='parent_profit_vnd',quarter=3,year=2026,yoy=-23.6)
        self.assertIn('lũy kế vẫn giảm',earnings_comment([p],{'parent_profit_vnd':196.6}))
    def test_actual_idc_and_kbc(self):
        from stock_financial_history_v3063 import source_rows
        import research_data_v301 as R
        for code,expected in [('IDC',-7.3813),('KBC',-23.5863)]:
            vals=comparable_ytd(source_rows(code,R.ROOT,'quarterly.csv',DAY),DAY)
            self.assertAlmostEqual(vals[1]['yoy'],expected,places=3)
    def test_source_profile_and_macro(self):
        import research_data_v301 as R
        from stock_official_v3067 import profile
        p=profile('IDC',R.ROOT,DAY);self.assertEqual(idc_profile(p)['services'],63);self.assertIsNone(idc_profile(dict(p,text='changed')))
        m=macro_context(R.ROOT,DAY,'kcn');self.assertTrue(all(x['day']<=DAY and x['source'] and x['url'] for x in m));self.assertIn('INTERBANK_ON',[x['id'] for x in m]);self.assertFalse(macro_context(R.ROOT,DAY,'unknown'))
    def test_missing_flow_and_review(self):
        self.assertEqual(cumulative_net([1,-2,3]),[1,-1,2]);self.assertEqual(cumulative_net([1,None,3]),[])
        self.assertEqual(len(review_flags('Rủi ro duy nhất; không bị ảnh hưởng; sẽ bùng nổ')),3)
        self.assertIn('56,77%',cashflow_comment({'cfo':1181.8,'profit':2081.61}));self.assertFalse(cashflow_comment({'cfo':1,'profit':0}))
    def test_preset_and_routes(self):
        p=presets(list(STANDARD));self.assertEqual(preset_label(p,COMPACT),'Gọn');self.assertEqual(preset_label(p,STANDARD),'Chuẩn');self.assertEqual(preset_label(p,[]),'Tùy chỉnh')
        t=ast.parse((ROOT/'app.py').read_text());f=next(n for n in t.body if isinstance(n,ast.FunctionDef) and n.name=='page_stock');s=ast.unparse(f)
        self.assertIn('show_context=False',s);self.assertIn('rebalance(',s);self.assertTrue(any(isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == 'render_context' and [ast.unparse(arg) for arg in call.args] == ['st', '_price_ctx'] and {kw.arg: ast.unparse(kw.value) for kw in call.keywords} == {'quote': '_min3191_quote'} for call in ast.walk(f)))
    @unittest.skipUnless(importlib.util.find_spec('plotly'),'requires plotly')
    def test_figure_layout_preserves_traces(self):
        from plotly.subplots import make_subplots
        import plotly.graph_objects as go
        for n in (1,2,4,7):
            f=make_subplots(rows=n,cols=1,shared_xaxes=True)
            f.add_scatter(x=[1,2],y=[1,2],row=1,col=1)
            if n>1:
                f.add_bar(x=[1,2],y=[100,200],name='Khối lượng',row=2,col=1);f.update_yaxes(range=[-7e6,-5e6],row=2,col=1)
                f.add_annotation(xref='paper',yref='paper',x=.9,y=f.layout.yaxis2.domain[1],text='VOL')
            for i in range(3,n+1):f.add_scatter(x=[1,2],y=[3,4],row=i,col=1)
            f.update_layout(height=500,margin=dict(t=35,b=65));old=f.to_dict()['data'];rebalance(f)
            self.assertEqual(old,f.to_dict()['data']);self.assertAlmostEqual((f.layout.yaxis.domain[1]-f.layout.yaxis.domain[0])*(f.layout.height-100),480)
            if n>1:
                self.assertEqual(f.layout.yaxis2.range[0],0);self.assertAlmostEqual(f.layout.yaxis2.range[1],224);self.assertTrue(f.layout.yaxis2.fixedrange);self.assertAlmostEqual(f.layout.annotations[0].y,f.layout.yaxis2.domain[1]);self.assertAlmostEqual((f.layout.yaxis2.domain[1]-f.layout.yaxis2.domain[0])*(f.layout.height-100),100)
    @unittest.skipUnless(importlib.util.find_spec('streamlit'),'requires Streamlit')
    def test_runtime(self):
        from streamlit.testing.v1 import AppTest
        a=AppTest.from_string('''import streamlit as st
from datetime import date
import research_data_v301 as R
from stock_company_research_v312 import render_profile,render_ytd,render_macro
from stock_official_v3067 import profile
from stock_financial_history_v3063 import source_rows
from stock_sector_context_v312 import render_sector_context
day=date(2026,12,11)
rows=source_rows('IDC',R.ROOT,'quarterly.csv',day)
render_profile(st,'IDC',profile('IDC',R.ROOT,day));render_ytd(st,rows,day,{'parent_profit_vnd':-41.46});render_macro(st,R.ROOT,day,'kcn');render_sector_context(st,'IDC','KCN',rows,day,include_sector=False)
''').run();self.assertFalse(a.exception);a.run();self.assertFalse(a.exception)
if __name__=='__main__':unittest.main()
