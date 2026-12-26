import ast
import unittest
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from stock_inline_toolbar_v3315 import plot_key, inline_css, COMPACT, WIDE, FLOW
from chart_workspace_v3194 import overlay_safe
import plotly.graph_objects as go


def figure(company='CTCP Cao su Phước Hòa',gap=26):
    f=go.Figure(go.Candlestick(x=[1,2],open=[10,11],high=[12,13],low=[9,10],close=[11,12]))
    f.update_layout(margin=dict(t=125,l=65,b=40),height=690)
    text=('<b><span style="font-size:28px">PHR | <span style="color:#45cc99">25,80</span></span></b>'
          +'&nbsp;'*3+'<span style="color:#45cc99;font-size:14px">▲ 0,70 (+2,79%)</span>'
          +'&nbsp;'*gap+f'<span style="font-size:17px"><b>{company}</b></span>'
          +'<br>1D · Dữ liệu 25/12/2026 · MIN CHỨNG KHOÁN<br>MA20(D) 27,43')
    f.add_annotation(xref='paper',yref='paper',x=0,y=1,xanchor='left',yanchor='bottom',yshift=10,showarrow=False,align='left',text=text,font=dict(size=14))
    return f

class InlineToolbar(unittest.TestCase):
    def test_phr_wide_desktop_no_mutation(self):
        f=figure();before=f.to_json()
        self.assertTrue(overlay_safe(f))
        self.assertIn(plot_key(f),(COMPACT,WIDE));self.assertEqual(f.to_json(),before)
    def test_mobile_flow(self):
        self.assertEqual(plot_key(figure(),mobile=True),FLOW)
    def test_long_header_flow(self):
        self.assertEqual(plot_key(figure('CÔNG TY CỔ PHẦN '+ 'W'*85)),FLOW)
    def test_stacked_header_flow(self):
        f=figure();a=f.layout.annotations[0];a.text=a.text.replace('<span style="font-size:17px"><b>','<br><span style="font-size:17px"><b>')
        self.assertEqual(plot_key(f),FLOW)
    def test_other_annotation_or_short_margin_flow(self):
        f=figure();f.add_annotation(xref='paper',yref='paper',x=.8,y=1,yanchor='bottom',yshift=62,text='Other metric')
        self.assertEqual(plot_key(f),FLOW)
        f=figure();f.update_layout(margin=dict(t=60));self.assertEqual(plot_key(f),FLOW)
    def test_scoped_responsive_css(self):
        css=inline_css()
        for width,key in ((1280,COMPACT),(1440,WIDE)):
            self.assertIn(f'@container min3194chart (min-width: {width}px)',css)
            self.assertIn(f'.st-key-{key} [data-testid="stPlotlyChart"]',css)
        self.assertIn('.st-key-min3313_chart_first .st-key-min3194_chart_workspace',css)
        self.assertIn('position:absolute!important',css)
        self.assertNotIn('display:none',css)
        self.assertNotIn('min3194_flow_plot',css)
    def test_app_native_controls_and_routes(self):
        s=(ROOT/'app.py').read_text(encoding='utf-8-sig');page=next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name=='page_stock');s=ast.get_source_segment(s,page)
        self.assertIn('from stock_inline_toolbar_v3315 import inline_css, plot_key',s)
        self.assertIn('workspace_css()+compact_css()+inline_css()',s)
        self.assertLess(s.index('_min3194_context = st.container'),s.index('key="min3194_chart_workspace"'))
        self.assertEqual(s.count('_min3194_context = st.container'),1)
        self.assertEqual(s.count('key=plot_key('),4)
        self.assertEqual(s.count('key="min302_tf"'),1)
        self.assertEqual(s.count('c1.selectbox("Mã cổ phiếu"'),1)
        self.assertEqual(s.count('popover("ƒx Chỉ báo"'),1)
        self.assertIn('key="wl_star", on_click=_toggle_watch, args=(code,)',s)
        self.assertIn('_min3194_context.warning',s)
        self.assertIn('DT.inject(code, tf)',s)

if __name__=='__main__':unittest.main()
