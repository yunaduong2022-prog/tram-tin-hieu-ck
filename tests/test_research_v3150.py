import ast
from pathlib import Path
import unittest
from stock_menu_v315 import normalize_sub, display_sub, news_matches, period_length, flow_state, compare_flow

ROOT=Path(__file__).resolve().parents[1]
def source(name): return (ROOT/name).read_text(encoding='utf-8-sig')

class TestV315(unittest.TestCase):
    def test_menu_four(self):
        tree=ast.parse(source('nav.py'))
        menu=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='MENU' for t in n.targets))
        self.assertEqual([display_sub(s) for s in menu['Cổ phiếu']],['Phân tích cổ phiếu','Thống kê giao dịch','Dòng tiền','Tin tức & sự kiện'])
        self.assertIn('Dòng tiền khối ngoại',menu['Thị trường'])
        self.assertIn('Tài chính & Định giá',menu['Ngành'])
    def test_aliases(self):
        for name in ('Biến động giá','Phạm vi giá','Thanh khoản'):
            state={};self.assertEqual(normalize_sub(name,state),'Thống kê giao dịch');self.assertEqual(state['min315_stats_view'],name)
        for name in ('Tự doanh','Khối ngoại'):
            state={};self.assertEqual(normalize_sub(name,state),'Dòng tiền');self.assertEqual(state['min315_flow_view'],name)
        self.assertEqual(normalize_sub('Phân tích cổ phiếu',{}),'Biểu đồ')
        self.assertEqual(normalize_sub('Tin tức & sự kiện',{}),'Tin tức')
        self.assertEqual(normalize_sub('Biểu đồ',{}),'Biểu đồ')
    def test_period_and_missing(self):
        self.assertEqual(period_length(20,6),6);self.assertEqual(period_length(10,30),10);self.assertEqual(period_length(5,0),0)
        with self.assertRaises(ValueError): period_length(0,30)
        self.assertEqual(flow_state([1]*19),'Chưa đủ dữ liệu 20 phiên')
        self.assertEqual(flow_state([1]*19+[None]),'Chưa đủ dữ liệu 20 phiên')
        self.assertEqual(flow_state([float('nan')]+[1]*19),'Chưa đủ dữ liệu 20 phiên')
        self.assertIn('lực mua giảm',flow_state([2]*10+[1]*10))
        self.assertIn('áp lực bán giảm',flow_state([-2]*10+[-1]*10))
        self.assertIn('Phân hóa',flow_state([1]*19+[-1]))
        self.assertIn('bằng 0',flow_state([0]*20))
    def test_aligned_comparison(self):
        a=[(i,1) for i in range(5)];b=[(i,-1) for i in range(5)]
        self.assertIn('phân hóa',compare_flow(a,b,5))
        self.assertIn('cùng mua',compare_flow(a,a,5))
        self.assertIn('không trùng',compare_flow(a,[(i+1,-1) for i in range(5)],5))
        self.assertIn('Chưa đủ',compare_flow(a,None,5))
        self.assertIn('Thiếu giá trị',compare_flow(a,[(i,None) for i in range(5)],5))
    def test_news_multilabel(self):
        item={'title':'Doanh thu tăng, mở rộng công suất tại dự án mới'}
        self.assertTrue(news_matches(item,'Kết quả kinh doanh'))
        self.assertTrue(news_matches(item,'Động lực tăng trưởng'))
        self.assertFalse(news_matches(item,'Rủi ro'))
        self.assertFalse(news_matches(item,'Khác / chưa phân loại'))
        self.assertTrue(news_matches({'title':'Thông tin mới'},'Khác / chưa phân loại'))
        self.assertTrue(news_matches({},'Tất cả'))
    def test_existing_routes_and_renderers(self):
        app=source('app.py');self.assertIn('return page_stock()',app)
        self.assertIn('return render_stats(df, codes, fm, watched, NAV.goto, audit=audit, cap_records=_stock_master_caps(WY_KEY))',app)
        self.assertIn('from stock_flow_ui_v3160 import render_flow',app)
        self.assertIn('return render_flow(df, codes, fm, NAV.goto, watch_codes=watched,',app)
        self.assertIn('ST.render(sub, df, codes, fm, WL.GROUPS)',app)
        self.assertIn('flow=_flow',app)
        for name in ('foreign_stock_tab.py','stock_proprietary_tab.py'):
            s=source(name);self.assertIn('selected_code=None, requested_period=None',s);self.assertIn('if requested_period is None:',s);self.assertIn('period_length(requested_period',s);self.assertIn('_compare_chart(',s)
        s=source('stock_tabs.py');self.assertIn('render_events(code)',s);self.assertIn('category=category',s)
        self.assertIn('old.market_table(mode, df, selected, metadata=meta, universe=codes, rank_metric=metric, precomputed=(metrics,benchmark_ok))',source('stock_menu_v315.py'))
    def test_no_duplicate_price_legend_before_brand(self):
        app=source('app.py'); self.assertIn('_MIN315_PRICE_LEGEND = bool(',app)
        self.assertIn('if _MIN315_PRICE_LEGEND: st.caption(',app)
