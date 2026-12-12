import ast
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
def src(name):return (ROOT/name).read_text(encoding='utf-8-sig')

class NavigationCleanup(unittest.TestCase):
    def test_stock_menu_only_expected_routes(self):
        tree=ast.parse(src('nav.py'))
        menu=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='MENU' for t in n.targets))
        self.assertEqual(menu['Cổ phiếu'],['Biểu đồ','Định giá','Cơ bản','Biến động giá','Phạm vi giá','Thanh khoản','Tự doanh','Khối ngoại','Đa khung D-W-M','Ghi chú','Tin tức'])
        self.assertIn('Dòng tiền khối ngoại',menu['Thị trường'])
    def test_stale_selection_redirects(self):
        self.assertIn('if st.session_state.get("nav_sub") not in subs:',src('nav.py'))
        self.assertIn('st.session_state["nav_sub"] = subs[0]',src('nav.py'))
    def test_existing_foreign_flow_preserved(self):
        a=src('app.py'); o=src('stock_onepage_v3060.py'); f=src('foreign_session_card.py')
        self.assertIn('from foreign_session_card import render as _foreign',a)
        self.assertIn('_foreign(code, frames["D"], latest_date, key="stock"',a)
        self.assertIn('flow=_flow',a)
        self.assertIn('if flow:flow()',o)
        self.assertIn('Dòng tiền giao dịch',o)
        self.assertIn('def render(',f)
    def test_legacy_general_data_not_deleted(self):
        self.assertTrue((ROOT/'stock_profile_dashboard.py').is_file())
        self.assertIn('def tab_info_table(',src('stock_tabs.py'))
