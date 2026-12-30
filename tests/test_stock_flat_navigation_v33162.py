import ast, unittest
from pathlib import Path
from unittest.mock import patch
import stock_flat_navigation_v33162 as M
ROOT=Path(__file__).resolve().parents[1]
PHR=(('chart','Tổng quan'),('technical','Kỹ thuật'),('overview','Kinh doanh'),('finance','Tài chính'),('valuation','Định giá'),('sector-strength','Sức mạnh ngành'),('flow','Dòng tiền'),('broker','CTCK'),('events','Tin & sự kiện'),('thesis','Rủi ro'))

class FlatStock(unittest.TestCase):
    def test_phr(self):
        items=M.section_items('PHR',phr_items=PHR)
        self.assertEqual(items[0],PHR[1]);self.assertEqual(len(items),10);self.assertEqual(set(items),set(PHR))
    @patch('stock_research_hose_v3318f3e2.eligible',return_value=False)
    def test_standard_no_fake_sections(self,_):
        items=M.section_items('HPG');self.assertEqual(items,list(M.STANDARD));self.assertNotIn('broker',dict(items));self.assertNotIn('thesis',dict(items))
    def test_index(self):
        self.assertEqual(M.section_items('VNINDEX',{'VNINDEX'}),list(M.INDEX))
    def test_open_and_return_preserves_symbol(self):
        state={'selected_code':'PHR'};calls=[];go=lambda *a:calls.append(a)
        M.open_statistics(state,go);self.assertEqual(calls[-1],(M.STOCK,M.STATISTICS));self.assertEqual(state[M.RETURN_CODE],'PHR');self.assertEqual(state[M.STATS_WIDGET],M.STATS_ID)
        # Old statistics renderer may temporarily select another symbol.
        state['selected_code']='HPG';state['_scroll_top']=True
        M.request_section(state,'finance',PHR,go)
        self.assertEqual(calls[-1],(M.STOCK,M.CHART));self.assertEqual(state['selected_code'],'PHR');self.assertNotIn('_scroll_top',state);self.assertEqual(M.take_section(state,PHR),'finance');self.assertIsNone(M.take_section(state,PHR))
    def test_invalid_request_never_redirects(self):
        state={'selected_code':'HPG'};M.request_section(state,'broker',M.STANDARD,lambda *a:self.fail('unexpected route'));self.assertEqual(state,{'selected_code':'HPG'})
    def test_missing_destination_falls_back(self):
        s={M.PENDING:'thesis'};self.assertEqual(M.take_section(s,M.STANDARD),'technical');self.assertNotIn(M.PENDING,s)
    def test_direct_stock_link_not_overwritten(self):
        s={'selected_code':'IDC',M.RETURN_CODE:'PHR'};self.assertIsNone(M.take_section(s,M.STANDARD));self.assertEqual(s['selected_code'],'IDC');self.assertNotIn(M.RETURN_CODE,s)
    def test_script_safety(self):
        s=M.browser_script('finance');self.assertIn('const section="finance"',s);self.assertIn('links.length===1&&targets.length===1',s);self.assertIn('ResizeObserver',s);self.assertIn('data-stale',s);self.assertNotIn('bad<script>',M.browser_script('bad<script>'))
    def test_routes(self):
        n=(ROOT/'nav.py').read_text(encoding='utf-8-sig');a=(ROOT/'app.py').read_text(encoding='utf-8-sig');tree=ast.parse(n)
        menu=next(ast.literal_eval(x.value) for x in tree.body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='MENU' for t in x.targets))
        self.assertEqual(len(menu),9);self.assertEqual(list(menu)[:2],['Trang chủ','Bản tin sáng']);self.assertEqual(menu['Bản tin sáng'],[]);self.assertNotIn('Bản tin sáng',menu['Thị trường']);self.assertEqual(menu[M.STOCK],[M.CHART,M.STATISTICS]);self.assertIn('Tin tức',menu)
        f=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='render_nav')
        branch=next(x for x in ast.walk(f) if isinstance(x,ast.If) and ast.unparse(x.test)=="main == 'Cổ phiếu'")
        self.assertFalse(any(isinstance(x,ast.Call) and isinstance(x.func,ast.Attribute) and x.func.attr=='segmented_control' for node in branch.body for x in ast.walk(node)))
        self.assertIn('return page_stock()',a);self.assertIn('return page_stock_group_v315(sub)',a);self.assertIn('render_statistics_menu(st, set(INDEX_LIST) | set(E.INDEX_CODES), NAV.goto)',a)
        self.assertIn('migrate_news_route(st.session_state)',n);self.assertIn('migrate_route(st.session_state)',n)
    def test_app_keeps_engine_and_anchor_menu(self):
        a=(ROOT/'app.py').read_text(encoding='utf-8-sig');f=next(n for n in ast.parse(a).body if isinstance(n,ast.FunctionDef) and n.name=='page_stock');s=ast.get_source_segment(a,f)
        self.assertEqual(s.count('c1.selectbox("Mã cổ phiếu"'),1);self.assertEqual(s.count('anchor(st,"technical")'),1);self.assertIn('nav(st,technical_first(_phr_nav))',s);self.assertIn('flow=_flow',s);self.assertIn('navigation=True',s);self.assertIn('render_views(st,A',s);self.assertIn('_min33151_inject()',s)
        self.assertLess(s.index('key="min3314_nav_slot"'),s.index('key="min3313_chart_first"'))
        self.assertLess(s.index('anchor(st,"chart")'),s.index('_phr_top=st.empty()'))
    def test_css_scoped(self):
        css=M.flat_css();self.assertIn('.st-key-min3314_nav_slot nav.min311-nav',css);self.assertIn('.st-key-min33162_stats_menu',css);self.assertIn('@media(max-width:700px)',css);self.assertNotIn('display:none',css)

if __name__=='__main__':unittest.main()
