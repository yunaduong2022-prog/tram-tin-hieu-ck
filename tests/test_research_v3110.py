import ast,importlib.util,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from stock_navigation_v311 import *

class Navigation311(unittest.TestCase):
    def setUp(self):
        self.frames={k:dict(enough=True,dir=d) for k,d in zip('DWM',(1,0,0))}
        self.plan=dict(state='WATCH',entry=27.6,stop=24.8,close=26.8,t1=33.2,t2=36)
    def test_kbc_watch_and_horizons(self):
        v=horizon_views(self.frames,{'Dài hạn':'GIẢM'},self.plan,fa={'fa':53.1},valuation={'P/E':'14,41','P/B':'0,97'})
        self.assertEqual([x[0] for x in v.values()],['CÓ THỂ TRADING','CHỜ XÁC NHẬN','CHƯA TÍCH CỰC'])
        self.assertIn('53,1/100',v['Dài hạn'][2]);self.assertIn('14,41',v['Dài hạn'][2])
        self.assertEqual(trading_rows(self.plan,self.frames)[1],[('Giá kích hoạt tham chiếu','27,60')])
    def test_active_and_rejected_setup(self):
        p=dict(self.plan,state='BASE_HL',close=28,t1=33.2,t2=36)
        self.assertEqual(plan_status(p),'active');self.assertEqual(len(trading_rows(p,self.frames)[1]),4)
        for patch in ({'broken':True},{'state':'WEAK'},{'stop':29},{'below_entry':True},{'close':30},{'state':'BREAKOUT','tenkan':28.5,'kijun':29}):
            bad=dict(p,**patch);rows=trading_rows(bad,self.frames)[1];self.assertFalse(any('Mốc' in k for k,v in rows),patch)
        self.assertEqual(trading_rows(p,self.frames,fresh=False)[1],[])
    def test_missing_and_stale(self):
        self.assertTrue(all(x[0]=='CHƯA ĐỦ DỮ LIỆU' for x in horizon_views({},{}).values()))
        self.assertTrue(all(x[0]=='CHƯA ĐỦ DỮ LIỆU' for x in horizon_views(self.frames,{},self.plan,fresh=False).values()))
        self.assertEqual(trading_rows(self.plan,{'D':dict(enough=True,dir=-1)})[1],[])
    def test_presets_and_groups(self):
        opts=[x for _,g in LAYER_GROUPS for x in g];p=presets(opts)
        self.assertEqual(p['Chuẩn'],list(STANDARD));self.assertEqual(p['Đầy đủ'],opts)
        self.assertEqual(set(x for _,g in layer_groups(opts) for x in g),set(opts));self.assertEqual(len(opts),len(set(opts)))
        self.assertIn('scrollZoom',chart_config({'scrollZoom':True},'KBC','D'));self.assertEqual(chart_config({},'KBC','D')['toImageButtonOptions']['filename'],'MIN_Trading_KBC_D')
    def test_chart_and_navigation_hooks(self):
        src=(ROOT/'app.py').read_text();f=next(n for n in ast.parse(src).body if isinstance(n,ast.FunctionDef) and n.name=='page_stock');body=ast.get_source_segment(src,f)
        self.assertIn('navigation=True',body);self.assertIn('render_views(st,A',body);self.assertEqual(body.count('chart_identity('),4)
        self.assertLess(body.index('_events_done=True'),body.index('with st.expander("Phân tích kỹ thuật chi tiết & Backtest"'))
        self.assertNotIn('col_main, col_side = st.columns([2.2, 1])',body)
    @unittest.skipUnless(importlib.util.find_spec('plotly'),'requires plotly')
    def test_title_is_part_of_export_and_preserves_data(self):
        import plotly.graph_objects as go
        fig=go.Figure(go.Scatter(x=[1,2],y=[3,4]));fig.update_layout(height=420,margin=dict(t=35,b=30));old=fig.to_dict()['data'];chart_identity(fig,'KBC','Tên công ty <x>','D','11/12/2026')
        self.assertEqual(old,fig.to_dict()['data']);self.assertIn('KBC',fig.layout.annotations[-1].text);self.assertIn('&lt;x&gt;',fig.layout.annotations[-1].text);self.assertIn('MIN CHỨNG KHOÁN',fig.layout.annotations[-1].text);self.assertGreater(fig.layout.margin.t,35)
    @unittest.skipUnless(importlib.util.find_spec('streamlit'),'requires Streamlit')
    def test_runtime_presets_and_view(self):
        from streamlit.testing.v1 import AppTest
        a=AppTest.from_string('''import streamlit as st
from stock_navigation_v311 import *
from stock_workspace_v302 import preserve_state
preserve_state(st.session_state)
opts=[x for _,g in LAYER_GROUPS for x in g]
def reset():st.session_state['min302_layers_eod']=list(COMPACT)
st.button('Gọn',on_click=reset,key='stock311_preset_test')
render_layer_controls(st,opts,'min302_layers_eod',STANDARD)
render_views(st,{'D':dict(enough=True,dir=1),'W':dict(enough=True,dir=0),'M':dict(enough=True,dir=0)},{'Dài hạn':'GIẢM'},dict(state='WATCH',entry=27.6,stop=24.8,close=26.8))''').run()
        self.assertFalse(a.exception);self.assertEqual(a.session_state['min302_layers_eod'],list(STANDARD))
        a.button(key='stock311_preset_test').click().run();self.assertFalse(a.exception);self.assertEqual(a.session_state['min302_layers_eod'],list(COMPACT));a.run();self.assertFalse(a.exception)
if __name__=='__main__':unittest.main()
