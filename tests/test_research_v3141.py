import ast,sys,unittest,importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from stock_reading_v314 import rank_labels,mix_html,research_html,rank_rows
from stock_profile_ui_v3062 import facts_html

class UIRefinement3141(unittest.TestCase):
    def test_rank_missing_ties(self):
        self.assertEqual(rank_labels([1,2,None]),['1','2','—'])
        self.assertEqual(rank_labels([1,2,10,None]),['01','02','10','—'])
        self.assertEqual(rank_rows([{'Mã':'A','Điểm FA':8},{'Mã':'B','Điểm FA':8}])[1]['HẠNG'],1)
    def test_color_and_mix(self):
        self.assertIn('63%',mix_html('Điện & nước',63));self.assertIn('37%',mix_html('Điện & nước',63));self.assertIn('&amp;',mix_html('Điện & nước',63));self.assertEqual(mix_html('x',101),'')
        h=facts_html([('Doanh thu','2.075,58 tỷ',-27.71),('LNST','100 tỷ',8),('Thiếu','—',None)])
        self.assertIn('-27,71% YoY',h);self.assertIn('+8,00% YoY',h);self.assertIn('#e07880',h);self.assertIn('#49b99b',h);self.assertEqual(h.count('% YoY'),2)
        h=research_html([],[("A","-41,46%","S","negative"),("B","56,77%","S","watch"),("C","FDI","S")]);self.assertIn('class="min314-risk risk-negative"',h);self.assertIn('class="min314-risk risk-watch"',h);self.assertIn('class="min314-risk risk-context"',h)
    def test_app_contract(self):
        s=(ROOT/'app.py').read_text();n=next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name=='page_stock');text=ast.get_source_segment(s,n)
        self.assertEqual(text.count('ma_html=_ma_row_html(code, localized=True)'),2)
        self.assertIn('SC.chart_header(',text);self.assertIn('st.html(detail_html(SC.mtf_summary(',text);self.assertIn('backtest_card(',text)
        self.assertNotIn('MA_LAYER in layers',text)
    @unittest.skipUnless(importlib.util.find_spec('plotly'),'requires plotly')
    def test_figure_ma_and_cfo(self):
        import plotly.graph_objects as go
        from stock_navigation_v311 import chart_identity
        from stock_foundation_v310 import render_annual_cfo
        ma=' &nbsp; '.join(f'<span style="color:#E0B565">{x}</span>&nbsp;<b>35,00</b>' for x in ('MA20(D)','MA20(W)','MA20(M)','MA50(D)','MA50(W)','MA50(M)','MA200(D)'))
        for mobile in (False,True):
            f=go.Figure(go.Candlestick(x=[1],open=[1],high=[2],low=[0],close=[1.5]));f.update_layout(height=500,margin=dict(t=35,b=65));old=f.to_dict()['data'];chart_identity(f,'IDC','IDICO','D','11/12/2026',mobile=mobile,ma_html=ma)
            self.assertEqual(f.to_dict()['data'],old);self.assertEqual(f.layout.height-f.layout.margin.t-f.layout.margin.b,400)
            h=f.layout.annotations[-1].text
            self.assertEqual(h.count('MA'),7);self.assertEqual(h.count('<br>'),5 if mobile else 2);self.assertIn('IDICO',h);self.assertIn('35,00',h)
        class S:
            def markdown(self,*a,**k):pass
            def caption(self,*a,**k):pass
            def plotly_chart(self,f,**k):self.fig=f
        st=S();render_annual_cfo(st,{'Đơn vị CFO':'tỷ đồng','Nguồn CFO 2023–2025':'test','CFO 2023':10,'CFO 2024':-2,'CFO 2025':30},{'cfo':8,'period':'Q3/2026'},'IDC')
        self.assertEqual(list(st.fig.data[0].y),[10,-2,30,8]);self.assertEqual(list(st.fig.data[0].marker.color),['#299e85','#e36376','#299e85','#d7b675']);self.assertEqual(list(st.fig.data[0].marker.pattern.shape),['','','','/'])
    @unittest.skipUnless(importlib.util.find_spec('pandas') and importlib.util.find_spec('jinja2'),'requires pandas and jinja2')
    def test_peer_display_values(self):
        from contextlib import nullcontext
        from stock_peer_ui_v3063 import render_tables
        from stock_peer_fa_v3061 import records
        import pandas as pd
        class Config:
            def TextColumn(self,*a,**k):return dict(k)
        class ST:
            column_config=Config()
            def __init__(self):self.tables=[]
            def radio(self,*a,**k):return 'Cùng phân ngành'
            def caption(self,*a,**k):pass
            def markdown(self,*a,**k):pass
            def columns(self,n):return [nullcontext() for _ in range(n)]
            def expander(self,*a,**k):return nullcontext()
            def dataframe(self,sty,**k):self.tables.append(sty)
        st=ST();results={'IDC':{'score':64.7,'coverage':100,'values':{'roe':23.487442},'points':{'roe':8}},'VGC':{'score':76.7,'coverage':100,'values':{'roe':20.949791},'points':{'roe':9}},'KBC':{'score':None,'coverage':100,'values':{'roe':6.83},'points':{'roe':2}}}
        render_tables(st,results,{'roe':10},{'roe':'ROE (%)'},'IDC','bds_fa',list(results),records)
        t=st.tables[0];self.assertEqual(list(t.data['Mã']),['VGC','IDC','KBC','Trung vị']);self.assertEqual(list(t.data['HẠNG']),['1','2','—','—']);self.assertTrue(pd.api.types.is_numeric_dtype(t.data['ROE (%)']));h=t.to_html();self.assertIn('23,49',h);self.assertNotIn('23.487442',h);self.assertNotIn('>None<',h)
if __name__=='__main__':unittest.main()
