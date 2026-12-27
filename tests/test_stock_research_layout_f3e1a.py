import ast, unittest
from pathlib import Path
from html.parser import HTMLParser
from unittest.mock import patch
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import stock_research_layout_v3318f3e1a as L
import stock_flat_navigation_v33162 as M
from stock_navigation_v311 import nav,chart_identity
from adaptive_chart_v3192 import adaptive_rebalance
import financial_dashboard_general_v3318f3e1 as G

ROOT=Path(__file__).resolve().parents[1]
class Fake:
    def __init__(self):self.parts=[]
    def html(self,s):self.parts.append(s)
class Layout(unittest.TestCase):
    @patch('stock_research_hose_v3318f3e2.eligible',return_value=False)
    def test_pilot_scope(self,_):
        self.assertTrue(L.enabled('IDC'));self.assertFalse(L.enabled('PHR'));self.assertFalse(L.enabled('HPG'));self.assertFalse(L.enabled('VNINDEX'))
    @patch('stock_research_hose_v3318f3e2.eligible',return_value=False)
    def test_nav_matches_phr(self,_):
        self.assertEqual(M.section_items('IDC'),list(L.NAV));self.assertEqual(len(set(k for k,v in L.NAV)),10)
        self.assertEqual(M.section_items('HPG'),list(M.STANDARD));self.assertEqual(M.section_items('VNINDEX',{'VNINDEX'}),list(M.INDEX))
    def test_nav_real_links_and_css(self):
        st=Fake();L.render_nav(st,nav);s=''.join(st.parts)
        for k,v in L.NAV:self.assertEqual(s.count('href="#min311-'+k+'"'),1)
        self.assertIn('padding:6px 9px',s);self.assertIn(':has(.min-f3e1a-nav-marker)',s)
    def test_heading_theme_and_anchors(self):
        for dark in (True,False):
            st=Fake();L.heading(st,'overview','Kinh doanh',dark);L.heading(st,'broker','CTCK',dark)
            s=''.join(st.parts);self.assertIn('linear-gradient',s);self.assertEqual(s.count('id="min311-overview"'),1);self.assertEqual(s.count('id="min311-broker"'),1)
    def test_stats_roundtrip(self):
        s={'selected_code':'IDC'};calls=[];go_to=lambda *a:calls.append(a)
        M.open_statistics(s,go_to);M.request_section(s,'broker',M.section_items('IDC'),go_to)
        self.assertEqual(s['selected_code'],'IDC');self.assertEqual(M.take_section(s,list(L.NAV)),'broker')
    def test_chart_identity_keeps_traces_and_price_tags(self):
        for mobile in (True,False):
            f=make_subplots(rows=2,cols=1,shared_xaxes=True)
            f.add_trace(go.Candlestick(x=[1,2],open=[33,34],high=[35,35],low=[32,33],close=[34,34]),row=1,col=1)
            f.add_trace(go.Bar(x=[1,2],y=[4,6],name='Khối lượng'),row=2,col=1)
            f.update_layout(height=800,margin=dict(t=96,b=30),meta={'vn_code':'IDC','vn_tf':'D'})
            f.add_annotation(xref='paper',yref='paper',x=0,y=1,text='BRAND',showarrow=False)
            f.add_annotation(xref='paper',yref='y',x=1,y=34,text='<b>34.00</b>',showarrow=False)
            f.add_annotation(xref='paper',yref='paper',x=.98,y=.2,text='VOL: 6',showarrow=False)
            data=[t.to_plotly_json() for t in f.data];meta=f.layout.meta
            f=L.single_identity(f,'BRAND',mobile=mobile)
            f=chart_identity(f,'IDC','Tổng Công ty IDICO - CTCP','D','23/12/2026',mobile=mobile)
            f=adaptive_rebalance(f,mobile=mobile,code='IDC',price=34,change='+0.00%',color='#E9BC70')
            self.assertEqual(data,[t.to_plotly_json() for t in f.data]);self.assertEqual(meta,f.layout.meta)
            text=[a.text for a in f.layout.annotations];self.assertNotIn('BRAND',text);self.assertIn('<b>34.00</b>',text);self.assertIn('VOL: 6',text)
            self.assertEqual(sum('MIN CHỨNG KHOÁN' in t for t in text),1)
    def test_route_uses_new_layout_and_preserves_phr(self):
        a=(ROOT/'app.py').read_text(encoding='utf-8-sig');p=next(n for n in ast.parse(a).body if isinstance(n,ast.FunctionDef) and n.name=='page_stock');s=ast.get_source_segment(a,p)
        self.assertIn('elif _layout_pilot:',s);self.assertIn('nav(st,technical_first(_phr_nav))',s);self.assertIn('_render_phr_unified(st, code',s)
        self.assertIn('None if mobile or _layout_pilot else metric',s);self.assertIn('không hiển thị khuyến nghị/backtest',s)
        self.assertEqual(s.count('_layout_single_identity('),3)
    def test_finance_no_old_empty_column_or_duplicate_anchor(self):
        s=(ROOT/'stock_onepage_v3060.py').read_text(encoding='utf-8-sig')
        self.assertIn('if navigation and not _layout_pilot else (st.container(),st.container())',s)
        self.assertIn('if not (_layout_pilot and _f3e1_data is not None):',s)
        self.assertIn("if _layout_pilot: anchor(st,'finance')",s)
        self.assertLess(s.index('_f3e1_data=_load_financial_f3e1'),s.index('left,right='))
        self.assertIn("_layout_heading(st,'broker','Góc nhìn công ty chứng khoán',_layout_theme.is_dark())",s);self.assertIn("_layout_heading(st,'thesis','Rủi ro cần theo dõi'",s)
        self.assertIn("label = 'Hoạt động kinh doanh & tổng quan doanh nghiệp'",s)
        tree=ast.parse(s);render=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='render')
        calls=sorted((n for n in ast.walk(render) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='heading'),key=lambda n:n.lineno)
        self.assertEqual([(ast.literal_eval(n.args[0]),ast.literal_eval(n.args[1])) for n in calls],[('overview','Tổng quan doanh nghiệp'),('finance','Kết quả kinh doanh & sức khỏe tài chính'),('thesis','Luận điểm đầu tư'),('valuation','Định giá & so sánh cùng ngành'),('flow','Dòng tiền')])
        self.assertIn('Chưa có báo cáo CTCK phù hợp',s);self.assertIn('Chưa có nội dung rủi ro riêng',s)
    def test_quality_caution_preserved(self):
        st=Fake();m={'excluded_cash':['2026-Q2'],'points':272,'release':'a'*64}
        with patch('financial_premium_v3318f1b.render_data',return_value=True) as r:
            self.assertTrue(G.render(st,'IDC',result=({},m)))
            c=r.call_args.args[4];self.assertIn('272',c);self.assertIn('2026-Q2',c);self.assertIn('ẩn 3 chỉ tiêu',c);self.assertIn('không cộng Năm/TTM',c);self.assertIn('không dùng cho FA, định giá, backtest',c)
if __name__=='__main__':unittest.main()
