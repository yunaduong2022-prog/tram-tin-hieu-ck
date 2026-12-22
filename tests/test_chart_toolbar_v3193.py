import ast, unittest, sys, importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from chart_toolbar_v3193 import tf_label, compact_defaults, quote_html, add_indicator, TIMEFRAMES

class Fake:
    def __init__(self,state):self.session_state=state
    def selectbox(self,*a,**k):self.callback=k['on_change'];self.key=k['key']

class ToolbarTests(unittest.TestCase):
    def test_labels_default_and_quote(self):
        self.assertEqual([tf_label(x) for x in TIMEFRAMES],['1h','D','W','M'])
        self.assertEqual(compact_defaults(['RSI','Khối lượng','Dual Ichimoku']),['Dual Ichimoku','Khối lượng'])
        self.assertIn('27,35',quote_html('PHR','Cao su',27.35,color='#CA1122',change='-2,84%',source='EOD'))
        h=quote_html('<PHR>','<name>',float('nan'),change='wrong',color='bad')
        self.assertIn('&lt;PHR&gt;',h);self.assertIn('—',h);self.assertNotIn('wrong',h);self.assertNotIn('<name>',h)
    def test_add_search_preserves_selection(self):
        st=Fake({'layers':['Dual Ichimoku','Khối lượng']}); opts=['Dual Ichimoku','Khối lượng','RSI','MACD']
        add_indicator(st,'layers',opts,opts[:2]);st.session_state[st.key]='RSI';st.callback()
        self.assertEqual(st.session_state['layers'],opts[:3]);self.assertIsNone(st.session_state[st.key])
        st.session_state[st.key]='RSI';st.callback();self.assertEqual(st.session_state['layers'],opts[:3])
        st.session_state['layers']=[];st.session_state[st.key]='MACD';st.callback();self.assertEqual(st.session_state['layers'],['MACD'])
    def test_actual_routes_and_scope(self):
        src=(ROOT/'app.py').read_text(encoding='utf-8-sig'); tree=ast.parse(src)
        page=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='page_stock');s=ast.get_source_segment(src,page)
        self.assertEqual(s.count('key="min302_tf"'),1); self.assertIn('format_func=tf_label',s)
        self.assertLess(s.index('summary_slot = st.container()'),s.index('anchor(st,"technical")'))
        self.assertLess(s.index('anchor(st,"technical")'),s.index('key="min302_tf"'))
        self.assertEqual(s.count('with _indicator_menu:'),3); self.assertIn('popover("ƒx Chỉ báo"',s)
        self.assertNotIn('st.expander("Tùy chỉnh chỉ báo"',s)
        self.assertEqual(s.count(' = render_layer_controls(st,'),3)
        self.assertIn('_native_hourly_symbol_cached(',s); self.assertIn('_dnse_chart_cached(',s); self.assertIn('a = A[tf]',s)
        self.assertIn('if not hourly_path.is_file():',s); self.assertIn('if len(hourly_raw) < 2:',s)
        self.assertLess(s.index('st.plotly_chart(_fig,'),s.index('range_bar_ui(tf, len(a["g"]))'))
        self.assertIn('DT.inject(code, tf)',s);self.assertIn('chart_config(_cfg,code,tf)',s)
    @unittest.skipUnless(importlib.util.find_spec('streamlit'),'requires Streamlit runtime')
    def test_native_toolbar_widget_state(self):
        from streamlit.testing.v1 import AppTest
        script='''import streamlit as st
from chart_toolbar_v3193 import tf_label,add_indicator
from stock_navigation_v311 import render_layer_controls
opts=['Dual Ichimoku','Khối lượng','RSI','MACD']; defaults=opts[:2]
q,c2,i=st.columns([5,1,2]);q.write('PHR | 27,35')
tf=c2.selectbox('Khung thời gian',['1H','D','W','M'],index=1,format_func=tf_label,key='tf',label_visibility='collapsed')
with i.popover('ƒx Chỉ báo'):
    add_indicator(st,'layers',opts,defaults)
    render_layer_controls(st,opts,'layers',defaults)
st.write(tf)
'''
        app=AppTest.from_string(script).run();self.assertFalse(app.exception,str(app.exception));self.assertEqual(app.session_state['tf'],'D')
        app.selectbox(key='tf').select('W').run();self.assertFalse(app.exception,str(app.exception));self.assertEqual(app.session_state['tf'],'W')
        app.selectbox(key='min3193_find_layers').select('RSI').run();self.assertFalse(app.exception,str(app.exception));self.assertIn('RSI',app.session_state['layers'])
        app.selectbox(key='tf').select('M').run();self.assertFalse(app.exception,str(app.exception));self.assertIn('RSI',app.session_state['layers'])
        app.selectbox(key='tf').select('1H').run();self.assertFalse(app.exception,str(app.exception));self.assertEqual(app.session_state['tf'],'1H')
if __name__=='__main__':unittest.main()
