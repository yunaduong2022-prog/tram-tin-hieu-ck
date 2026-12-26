import ast
import importlib.util
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from stock_compact_header_v3314 import compact_css,technical_first

class CompactHeader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        s=(ROOT/'app.py').read_text(encoding='utf-8-sig'); tree=ast.parse(s)
        cls.page=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='page_stock')
        cls.src=ast.get_source_segment(s,cls.page)
    def test_nav_order_preserves_items(self):
        old=[('chart','Tổng quan'),('technical','Kỹ thuật'),('finance','Tài chính'),('events','Tin tức')]
        self.assertEqual(technical_first(old),[old[1],old[0],old[2],old[3]])
        self.assertEqual(old[0][0],'chart')
        self.assertEqual(technical_first([]),[])
    def test_single_native_toolbar(self):
        s=self.src
        self.assertNotIn('st.title(',s)
        self.assertEqual(s.count('c1.selectbox("Mã cổ phiếu"'),1)
        self.assertEqual(s.count('key="min302_tf"'),1)
        self.assertEqual(s.count('popover("ƒx Chỉ báo"'),1)
        self.assertIn('c1, c_star, c2, _min3193_icol, c_settings = st.columns(',s)
        self.assertIn('c_settings.popover("⚙"',s)
        self.assertIn('key="wl_star", on_click=_toggle_watch, args=(code,)',s)
        self.assertIn('label_visibility="collapsed"',s)
        self.assertNotIn('height:1.7rem',s)
        self.assertNotIn('c3.toggle(',s)
    def test_visual_allocation_order(self):
        s=self.src
        keys=['key="min3314_nav_slot"','key="min3313_chart_first"','key="min3313_quick_after_chart"']
        self.assertEqual([s.index(k) for k in keys],sorted(s.index(k) for k in keys))
        chart=next(n for n in self.page.body if isinstance(n,ast.With) and 'min3194_chart_workspace' in ast.unparse(n))
        self.assertEqual(ast.unparse(chart.items[0].context_expr),'_min3313_chart_root')
        body=ast.unparse(chart)
        self.assertLess(body.index('min3193_chart_toolbar'),body.index('min3194_plot'))
        self.assertLess(body.index('min3194_plot'),body.index('_min3193_alert'))
        self.assertIn('with _min3314_technical_anchor:',s)
        self.assertIn('with _min3313_quick_root:',s)
        self.assertIn('nav(st,technical_first(_phr_nav))',s)
    def test_warnings_and_source_preserved(self):
        s=self.src
        self.assertIn('with _min3314_warnings:',s)
        self.assertIn('if _MARKET_EOD_STALE: st.warning(',s)
        self.assertIn('code in _sess.index and int(_sess.loc[code]) < 60',s)
        self.assertIn('_min3194_context.warning(f"{code}: EOD gần nhất',s)
        self.assertIn('for _note in header(compact=True): st.caption(_note)',s)
        self.assertIn('if not _is_index: st.caption(_valuation_note)',s)
        self.assertIn('key="min302_short"',s)
        self.assertEqual(s.count('key="min302_short"'),1)
        self.assertEqual(s.count('with _settings_popover:'),2)
    def test_existing_engines_and_routes(self):
        s=self.src
        for token in ['preserve_state(st.session_state)','st.session_state["selected_code"] = code','_all_eod_symbols_cached','_native_hourly_symbol_cached(','_dnse_chart_cached(','E.backtest_stats(a["trades"], a["n"], include_short)','_company_profile_below_chart()','DT.inject(code, tf)','_stock_score_panel_below_chart(side=True)','render_context(st, _price_ctx, compact=True']:
            self.assertIn(token,s)
        self.assertEqual(s.count('key=plot_key('),4)
        self.assertEqual(s.count('with _indicator_menu:'),3)
    def test_css_scoped_and_non_overlapping(self):
        css=compact_css()
        self.assertIn('.stApp:has(.st-key-min3314_nav_slot)',css)
        self.assertIn('position:static!important',css)
        self.assertIn('width:min(100%,530px)',css)
        self.assertIn('flex-wrap:wrap!important',css)
        self.assertIn('@media(max-width:600px)',css)
        self.assertNotIn('position:absolute',css)
    @unittest.skipUnless(importlib.util.find_spec('streamlit'),'requires Streamlit runtime')
    def test_native_controls_rerun(self):
        from streamlit.testing.v1 import AppTest
        script='''import streamlit as st
from stock_compact_header_v3314 import compact_css
from chart_toolbar_v3193 import tf_label, add_indicator
st.html(compact_css())
nav=st.container(key="min3314_nav_slot",gap=None)
chart=st.container(key="min3313_chart_first",gap=None)
quick=st.container(key="min3313_quick_after_chart",gap="small")
with chart:
    with st.container(key="min3194_chart_workspace",gap=None):
        with st.container(key="min3193_chart_toolbar",gap=None):
            c1,star,c2,ind,settings=st.columns([2.7,.8,1.3,2.3,1.1],gap="small",vertical_alignment="center")
        plot=st.container(key="min3194_plot",gap=None)
    alert=st.container(gap=None)
code=c1.selectbox("Mã cổ phiếu",["PHR","HPG","VNINDEX"],key="code",label_visibility="collapsed")
star.button("☆",key="wl_star")
menu=settings.popover("⚙",use_container_width=True,help="Ghi chú dữ liệu và cài đặt mô phỏng")
with menu:
    st.caption("Ghi chú dữ liệu")
with nav:
    st.write("Kỹ thuật")
with quick:
    st.write("Tổng quan")
tf=c2.selectbox("Khung thời gian",["1H","D","W","M"],index=1,format_func=tf_label,key="min302_tf",label_visibility="collapsed")
with ind.popover("ƒx Chỉ báo",use_container_width=True):
    add_indicator(st,"layers",["Dual Ichimoku","Khối lượng","RSI"],["Dual Ichimoku","Khối lượng"])
with menu:
    st.toggle("Mô phỏng cả lệnh Bán (short)",key="min302_short")
plot.write(code+" "+tf)
alert.caption("Thông báo")
'''
        a=AppTest.from_string(script).run();self.assertFalse(a.exception,str(a.exception))
        a.selectbox(key='code').select('HPG').run();self.assertFalse(a.exception,str(a.exception))
        a.selectbox(key='min302_tf').select('W').run();self.assertFalse(a.exception,str(a.exception))
        a.toggle(key='min302_short').set_value(True).run();self.assertFalse(a.exception,str(a.exception))
        a.selectbox(key='min3193_find_layers').select('RSI').run();self.assertFalse(a.exception,str(a.exception))
        self.assertEqual(a.session_state['code'],'HPG');self.assertEqual(a.session_state['min302_tf'],'W')
        self.assertTrue(a.session_state['min302_short']);self.assertIn('RSI',a.session_state['layers'])
if __name__=='__main__': unittest.main()
