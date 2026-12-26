import ast,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from stock_inline_toolbar_v33151 import hotfix_css,JS,SCOPE

class Hotfix(unittest.TestCase):
    def test_real_svg_bounds_not_heuristic(self):
        self.assertIn('textRect(first)',JS)
        self.assertIn("node.querySelectorAll('tspan')",JS)
        self.assertIn('chart._fullLayout._size',JS)
        self.assertIn('obstacles.some',JS)
        self.assertIn('modebars.some',JS)
    def test_scoped_flow_default(self):
        css=hotfix_css()
        self.assertIn(SCOPE,css)
        self.assertIn('position:static!important',css)
        self.assertIn('.min33151-inline',css)
        self.assertIn('position:absolute!important',css)
        self.assertIn('width:min(100%,450px)',css)
        self.assertNotIn('display:none',css)
    def test_fallback_and_no_dom_relocation(self):
        self.assertIn('plot.width<1100',JS)
        self.assertIn('left<line.right+safety',JS)
        self.assertIn('target.bottom>priceTop-4',JS)
        self.assertIn('reset(root)',JS)
        self.assertNotIn('appendChild',JS)
        self.assertNotIn('Plotly.relayout',JS)
        self.assertIn('clearInterval(timer)',JS)
    def test_app_wiring(self):
        s=(ROOT/'app.py').read_text(encoding='utf-8-sig');p=next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name=='page_stock');s=ast.get_source_segment(s,p)
        self.assertEqual(s.count('st.html(hotfix_css())'),1)
        self.assertEqual(s.count('_min33151_inject()'),1)
        self.assertLess(s.index('key="min3194_plot"'),s.index('_min33151_inject()'))
        self.assertEqual(s.count('key=plot_key('),4)
        self.assertEqual(s.count('c1.selectbox("Mã cổ phiếu"'),1)
        self.assertEqual(s.count('key="min302_tf"'),1)
        self.assertIn('DT.inject(code, tf)',s)
        self.assertIn('_min3194_context.warning',s)
if __name__=='__main__':unittest.main()
