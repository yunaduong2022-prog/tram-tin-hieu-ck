"""V3174: shared presentation, no runtime or network required."""
import ast, hashlib, importlib.util, json, sys, types, unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]

def load_theme(dark):
    st=types.ModuleType('streamlit')
    st.session_state={}
    st.markdown=lambda s,**k:setattr(st,'last',s)
    spec=importlib.util.spec_from_file_location('_test_theme3174',ROOT/'theme.py')
    mod=importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules,{'streamlit':st}):spec.loader.exec_module(mod)
    mod.is_dark=lambda:dark
    mod.inject()
    return mod, st.last

class UnifiedLight(unittest.TestCase):
    def test_dark_css_exact(self):
        t,css=load_theme(True)
        self.assertEqual(hashlib.sha256(css.encode()).hexdigest(),'59e3e7e31fc193e86694d5320d662696b3fdb5d31a0b91cdd973a26036a99bdc')
        self.assertEqual(hashlib.sha256(json.dumps(t.DARK,sort_keys=True).encode()).hexdigest(),'a944b5b2ea4391b87116055295cbbf16955efa6e8b41379cc75e438188d2cdb4')
        self.assertNotIn('--min3174-light',css)
    def test_light_palette_and_rules(self):
        t,css=load_theme(False)
        for k,v in {'bg':'#F3F5F5','card':'#FFFFFF','card2':'#F0F5F3','accent':'#00875A','green':'#00804B','red':'#D71920','gold':'#AC7900','txt':'#101820','muted':'#65717D'}.items():
            self.assertEqual(t.palette()[k],v)
        for s in ('--min3174-light:1','Hạng A','Hạng D','aria-current="location"','stDataFrame','vnd-bar'):
            self.assertIn(s,css)
    def test_chart_layout_only(self):
        class Fig:
            def __init__(self):self.calls=[];self.data=[1,None,0]
            def update_layout(self,**kw):self.calls.append(('layout',kw))
            def update_xaxes(self,**kw):self.calls.append(('x',kw))
            def update_yaxes(self,**kw):self.calls.append(('y',kw))
        for dark in (True,False):
            t,_=load_theme(dark);f=Fig();self.assertIs(t.style_fig(f),f);self.assertEqual(f.data,[1,None,0])
            self.assertEqual(len(f.calls),1 if dark else 4)
            self.assertEqual(f.calls[0][1]['paper_bgcolor'],'rgba(0,0,0,0)')
            if not dark:self.assertEqual(f.calls[1][1]['paper_bgcolor'],'#FFFFFF')
    def test_phr_dark_and_missing(self):
        from stock_research_premium_v3172 import css,FORECAST_ROWS
        self.assertEqual(hashlib.sha256(css(True).encode()).hexdigest(),'1f19006c7fb144fe22560d1bbb2a293ac13680f5813c8fce0d7efd470c0f8ee5')
        self.assertIn('min3174-positive',css(False));self.assertNotIn('min3174-positive',css(True));self.assertIsNone(FORECAST_ROWS[-1][-1])
    def test_source_syntax(self):
        for n in ('app.py','theme.py','foreign_session_card.py','stock_research_premium_v3172.py','stock_research_unified_v3172.py','min_light_design_v3174.py'):
            ast.parse((ROOT/n).read_text(encoding='utf-8-sig'))

    def test_indicator_annotation_presentation_only(self):
        from types import SimpleNamespace as NS
        class Fig:
            def __init__(self):
                self.data=[1,None,0]
                self.layout=NS(annotations=[
                    NS(xref="paper",yref="paper",showarrow=False,font=NS(size=11),x=0.985,yanchor="top",xanchor="right",text='VOL: <b style="color:#CBD2DC">429.4K</b> MA20: <span style="color:#F59E0B">396.4K</span>',bgcolor="rgba(14,27,23,0.78)"),
                    NS(xref="paper",yref="paper",showarrow=False,font=NS(size=11),x=0.004,yanchor="top",xanchor="left",text='RSI(14): <b style="color:#8B5CF6">36.96</b>',bgcolor=None),
                    NS(xref="paper",yref="y",showarrow=False,font=NS(size=11),x=1,yanchor="middle",xanchor="left",text='27.60',bgcolor="#F23645")])
            def update_layout(self,**kw):pass
            def update_xaxes(self,**kw):pass
            def update_yaxes(self,**kw):pass
        for dark in (True,False):
            t,_=load_theme(dark);f=Fig();before=[(a.text,a.bgcolor) for a in f.layout.annotations]
            t.style_fig(f);after=[(a.text,a.bgcolor) for a in f.layout.annotations]
            self.assertEqual(f.data,[1,None,0]);self.assertEqual(after[2],before[2])
            if dark:self.assertEqual(after,before)
            else:
                self.assertEqual(after[0],(before[0][0].replace("#CBD2DC","#101820").replace("#F59E0B","#805700"),"#FFFFFF"))
                self.assertEqual(after[1],(before[1][0].replace("#8B5CF6","#6335B0"),None))
