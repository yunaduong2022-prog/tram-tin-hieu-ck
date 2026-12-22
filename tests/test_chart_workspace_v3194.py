import ast, importlib.util, sys, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from chart_workspace_v3194 import overlay_safe,plot_key,workspace_css

class WorkspaceTests(unittest.TestCase):
    def test_scoped_css(self):
        css=workspace_css();self.assertIn('@container min3194chart (min-width: 1140px)',css)
        self.assertIn('min3194_overlay_plot [data-testid="stPlotlyChart"]',css)
        self.assertIn('position: absolute; top: 40px;',css)
        self.assertIn('min3194_quote_fallback',css)
    @unittest.skipUnless(importlib.util.find_spec('plotly'),'requires Plotly')
    def test_gate_and_nonmutation(self):
        import plotly.graph_objects as go
        f=go.Figure(go.Candlestick(x=[1,2],open=[10,11],high=[12,13],low=[9,10],close=[11,12]))
        f.update_layout(margin=dict(t=125,b=40),height=690)
        f.add_annotation(xref='paper',yref='paper',x=0,y=1,yanchor='bottom',yshift=65,text='<b>PHR | 27,35</b><br>1D · MIN TRADING')
        before=f.to_json();self.assertTrue(overlay_safe(f));self.assertEqual(plot_key(f),'min3194_overlay_plot');self.assertFalse(overlay_safe(f,mobile=True));self.assertEqual(before,f.to_json())
        f.add_annotation(xref='paper',yref='paper',x=.8,y=1,yanchor='bottom',yshift=62,text='Other metric')
        self.assertFalse(overlay_safe(f))
        f.update_layout(margin=dict(t=50));self.assertFalse(overlay_safe(f))
    def test_all_plot_routes_inside_workspace(self):
        src=(ROOT/'app.py').read_text(encoding='utf-8-sig'); tree=ast.parse(src)
        page=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='page_stock');s=ast.get_source_segment(src,page)
        self.assertEqual(s.count('key="min302_tf"'),1)
        self.assertEqual(s.count('with _indicator_menu:'),3)
        self.assertEqual(s.count('key=plot_key('),4)
        self.assertIn('_main = _min3194_plot',s);self.assertIn('main_hour = _min3194_plot',s)
        self.assertEqual(s.count('with _min3194_plot:'),2)
        self.assertIn('DT.inject(code, tf)',s);self.assertIn('DT.inject(code, \'1H\')',s)
        self.assertLess(s.index('key="min3194_chart_workspace"'),s.index('key="min3194_plot"'))
        self.assertIn('if not hourly_path.is_file():',s)
        self.assertIn('if len(hourly_raw) < 2:',s)
if __name__=='__main__':unittest.main()
