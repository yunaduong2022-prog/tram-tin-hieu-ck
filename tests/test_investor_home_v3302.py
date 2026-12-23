import ast, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def read(name):return (ROOT/name).read_text(encoding='utf-8-sig')
class Contracts(unittest.TestCase):
    def test_menu_first(self):
        tree=ast.parse(read('nav.py'))
        menu=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='MENU' for t in n.targets))
        self.assertEqual(next(iter(menu)),'Trang chủ');self.assertEqual(menu['Trang chủ'],[])
        self.assertTrue({'Vĩ mô','Thị trường','Ngành','Cổ phiếu','Bộ lọc & Backtest','Livestream'}.issubset(menu))
        self.assertIn('Biểu đồ',menu['Cổ phiếu'])
    def test_route(self):
        s=read('app.py');self.assertNotIn('min3300_home_toggle',s);self.assertIn('if main == "Trang chủ":',s);self.assertIn('return _render_investor_home',s);self.assertIn('return page_stock()',s);self.assertIn('return MO.render(raw, DATA_KEY',s);self.assertIn('NAV.goto("Cổ phiếu", "Biểu đồ")',s)
    def test_brand(self): self.assertIn('Nền tảng nghiên cứu và phân tích chứng khoán Việt Nam',read('brand.py'))
    def test_native_nav_contract(self):
        tree=ast.parse(read('nav.py'))
        render=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='render_nav')
        calls=[n for n in ast.walk(render) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='segmented_control' and any(k.arg=='key' and isinstance(k.value,ast.Constant) and k.value.value=='nav_main' for k in n.keywords)]
        self.assertEqual(len(calls),1)
        self.assertEqual(ast.unparse(calls[0].args[1]),'list(MENU)')
        default=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='DEFAULT_MAIN' for x in n.targets))
        self.assertEqual(default,'Trang chủ')
    def test_default_and_programmatic_routes(self):
        from streamlit.testing.v1 import AppTest
        script='''import streamlit as st
import nav as NAV
main, sub = NAV.render_nav()
st.write('V3302_ROUTE:' + str(main))
if st.button('Test stock destination',key='v3302_test_stock'):
    NAV.goto('Cổ phiếu','Biểu đồ')
if st.button('Test return home',key='v3302_test_home'):
    NAV.goto('Trang chủ')
'''
        a=AppTest.from_string(script).run(timeout=30)
        self.assertFalse(a.exception)
        def route(expected):
            self.assertFalse(a.exception);self.assertTrue(any('V3302_ROUTE:'+expected==x.value for x in a.markdown),[x.value for x in a.markdown])
        route('Trang chủ')
        a.button(key='v3302_test_stock').click().run(timeout=30);route('Cổ phiếu')
        a.button(key='v3302_test_home').click().run(timeout=30);route('Trang chủ')
        # Actual native segmented-control clicks are required in the browser test.
if __name__=='__main__':unittest.main()
