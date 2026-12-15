import ast
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
def src(name):return (ROOT/name).read_text(encoding='utf-8-sig')

class StockNavigation(unittest.TestCase):
    def test_stock_menu(self):
        tree=ast.parse(src('nav.py'))
        menu=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='MENU' for t in n.targets))
        self.assertEqual(menu['Cổ phiếu'],['Biểu đồ','Thống kê giao dịch','Dòng tiền','Tin tức'])
        self.assertIn('Dòng tiền khối ngoại',menu['Thị trường'])
        self.assertEqual(menu['Ngành'],['Tổng quan ngành','Dòng dẫn sóng','Luân chuyển dòng tiền','Sức mạnh cổ phiếu','Triển vọng ngành','Tài chính & Định giá'])
    def test_chart_research_routes_retained(self):
        a=src('app.py'); o=src('stock_onepage_v3060.py')
        for token in ('return page_stock()', 'from stock_onepage_v3060 import render as _render_company', '("valuation","Định giá")', '("finance","Tài chính")', '("technical","Kỹ thuật")', 'render_views('):
            self.assertIn(token,a)
        for token in ('Định giá & so sánh cùng ngành','Kết quả kinh doanh & sức khỏe tài chính','Dòng tiền giao dịch'):
            self.assertIn(token,o)
    def test_notes_implementation_retained(self):
        self.assertIn('def tab_notes(',src('stock_tabs.py'))
        self.assertIn('ghi_chu.csv',src('stock_tabs.py'))
    def test_removed_selection_fallback(self):
        n=src('nav.py')
        self.assertIn('if st.session_state.get("nav_sub") not in subs:',n)
        self.assertIn('st.session_state["nav_sub"] = subs[0]',n)
