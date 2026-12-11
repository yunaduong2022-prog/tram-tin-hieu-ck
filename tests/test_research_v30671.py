"""Regression tests for button state, callbacks, stock presets and chart zoom."""
import ast
import importlib.util
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import stock_workspace_v302 as W


def extract_source():
    tree=ast.parse((ROOT/'app.py').read_text(encoding='utf-8-sig'))
    names={'MA_LAYER','LAYER_OPTS','LAYER_DEFAULT','STOCK_EOD_LAYER_DEFAULT'}
    funcs={'_restore_stock_layers','reset_stock_layers','pick_layers','desktop_chart_opts','mobile_chart_opts'}
    nodes=[n for n in tree.body if (isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id in names for t in n.targets)) or (isinstance(n,ast.FunctionDef) and n.name in funcs)]
    return '\n\n'.join(ast.unparse(n) for n in nodes)


class GuardedState(dict):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs); self.writes=[]
    def __setitem__(self,key,value):
        if key.endswith('_reset') or key.startswith('stock_layers_reset_'):
            raise AssertionError('illegal assignment to button state: '+key)
        self.writes.append(key); super().__setitem__(key,value)


class FakeStreamlit:
    def __init__(self):
        self.session_state=GuardedState();self.buttons={}
    def button(self,label,*,key,on_click,args,**kwargs):
        self.buttons[key]=(on_click,args)
    def click(self,key):
        callback,args=self.buttons[key];callback(*args)


class Hotfix(unittest.TestCase):
    def setUp(self):
        self.st=FakeStreamlit();self.ns={'st':self.st};exec(extract_source(),self.ns)
    def test_preserve_legacy_and_new_button_keys(self):
        s=GuardedState({'min302_layers_eod_reset':False,'min302_layers_hour_reset':True,'min302_layers_dnse_reset':False,'stock_layers_reset_min302_layers_eod':True,'min302_layers_eod':['RSI'],'rng_D_8':'6M'})
        W.preserve_state(s);W.preserve_state(s)
        self.assertEqual(s.writes,['min302_layers_eod','rng_D_8']*2)
    def test_five_eod_defaults(self):
        self.assertEqual(self.ns['STOCK_EOD_LAYER_DEFAULT'],['Dual Ichimoku','Giá MA (D/W/M)','Khối lượng','RS vs VNINDEX','RSI'])
        src=(ROOT/'app.py').read_text(encoding='utf-8-sig')
        self.assertIn('layers = render_layer_controls(st,_chart_opts,"min302_layers_eod",_chart_defaults)',src);self.assertIn('_chart_defaults=[x for x in STOCK_EOD_LAYER_DEFAULT if x != MA_LAYER]',src)
    def test_reset_each_mode_twice(self):
        for key,defaults in [('min302_layers_eod',self.ns['STOCK_EOD_LAYER_DEFAULT']),('min302_layers_hour',self.ns['LAYER_DEFAULT']),('min302_layers_dnse',self.ns['LAYER_DEFAULT']+['MA20'])]:
            self.ns['reset_stock_layers'](key,defaults)
            self.st.session_state[key]=['RSI'];W.preserve_state(self.st.session_state)
            for _ in range(2):
                self.st.click('stock_layers_reset_'+key)
                self.assertEqual(self.st.session_state[key],defaults)
                W.preserve_state(self.st.session_state)
                self.st.session_state[key]=[]
    def test_zoom_unchanged(self):
        self.assertTrue(self.ns['desktop_chart_opts']()['scrollZoom'])
        self.assertFalse(self.ns['mobile_chart_opts']('Cuộn trang')[1]['scrollZoom'])
        self.assertTrue(self.ns['mobile_chart_opts']('Kéo & zoom')[1]['scrollZoom'])

    @unittest.skipUnless(importlib.util.find_spec('streamlit'),'requires real Streamlit runtime')
    def test_real_streamlit_initial_rerun_and_reset(self):
        from streamlit.testing.v1 import AppTest
        for key,preset in [('min302_layers_eod','STOCK_EOD_LAYER_DEFAULT'),('min302_layers_hour','LAYER_DEFAULT'),('min302_layers_dnse','LAYER_DEFAULT + ["MA20"]')]:
            script='import streamlit as st\nfrom stock_workspace_v302 import preserve_state\n'+extract_source()+f'''\nkey={key!r}\npreset={preset}\npreserve_state(st.session_state)\npreserve_state(st.session_state)\nst.button("Legacy test button", key=key+"_reset")\nreset_stock_layers(key,preset)\nselected=pick_layers(default=preset,key=key)\nst.button("Change selection", key="change_selection", on_click=_restore_stock_layers, args=(key,["RSI"]))\nst.write(selected)\n'''
            a=AppTest.from_string(script,default_timeout=30).run(); self.assertFalse(a.exception, str(a.exception))
            a.run();self.assertFalse(a.exception,str(a.exception))
            a.button(key='change_selection').click().run();self.assertFalse(a.exception,str(a.exception));self.assertEqual(a.session_state[key],['RSI'])
            for _ in range(2):
                a.button(key='stock_layers_reset_'+key).click().run();self.assertFalse(a.exception,str(a.exception))
                expected=eval(preset,{},self.ns);self.assertEqual(a.session_state[key],expected)
                a.run();self.assertFalse(a.exception,str(a.exception))
                a.button(key='change_selection').click().run();self.assertFalse(a.exception,str(a.exception));self.assertEqual(a.session_state[key],['RSI'])

if __name__=='__main__': unittest.main()
