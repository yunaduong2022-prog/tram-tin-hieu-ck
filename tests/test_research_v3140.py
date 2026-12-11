import ast,sys,unittest,importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from stock_reading_v314 import rank_rows,research_html,detail_html,chart_bar_colors,highlight_detail,MA_HEADER_CSS
from stock_peer_ui_v3063 import median_row,compact_columns
class Presentation314(unittest.TestCase):
    def test_rank_ties_missing_and_no_mutation(self):
        rows=[{'Mã':'IDC','Điểm FA':64.7},{'Mã':'VGC','Điểm FA':76.7},{'Mã':'A','Điểm FA':64.7},{'Mã':'SZC','Điểm FA':58},{'Mã':'KBC','Điểm FA':None}]
        out=rank_rows(rows)
        self.assertEqual([(r['Mã'],r['HẠNG']) for r in out],[('VGC',1),('A',2),('IDC',2),('SZC',4),('KBC',None)])
        self.assertNotIn('HẠNG',rows[0]);self.assertNotIn('HẠNG',median_row(out,['Mã','HẠNG','Điểm FA']))
        self.assertNotIn('HẠNG',compact_columns(out,'test'))
        self.assertEqual(rank_rows([{'Mã':'IDC','Điểm FA':0}])[0]['HẠNG'],1)
    def test_html_and_chart(self):
        h=research_html([('<script>','A & B','nguồn')],[('Rủi ro','<img>','nguồn')])
        self.assertIn('&lt;script&gt;',h);self.assertNotIn('<script>',h);self.assertIn('&lt;img&gt;',h);self.assertIn('min314-risk',h)
        self.assertIn('min314-number',highlight_detail('5.593 tỷ; -41,46%'));self.assertIn('&lt;script&gt;',highlight_detail('<script>'))
        self.assertIn('flex-wrap:wrap',MA_HEADER_CSS);self.assertNotIn('grid-template-columns',MA_HEADER_CSS)
        self.assertEqual(research_html([],[]),'');self.assertIn('min314-details',detail_html('ABC','DEF'))
        self.assertEqual(chart_bar_colors([10,20,None],'base'),['base','#d7b675','base'])
        self.assertEqual(chart_bar_colors([10,-2],'base'),['base','#c36c70'])
    def test_page_contract(self):
        s=(ROOT/'app.py').read_text();tree=ast.parse(s);f=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='page_stock');p=ast.get_source_segment(s,f)
        self.assertIn('_ma_row_html(code, localized=True)',p);self.assertNotIn('_ma_row_html(code) if MA_LAYER in layers',p)
        self.assertIn('_chart_opts=[x for x in LAYER_OPTS if x != MA_LAYER]',p)
        self.assertIn('st.html(detail_html(SC.mtf_summary(',p);self.assertIn('SC.overview(',p);self.assertIn('Mô hình ATR · số liệu nghiên cứu',p);self.assertIn('backtest_card(',p)
        self.assertIn('V3.1.4',(ROOT/'stock_onepage_v3060.py').read_text())
    @unittest.skipUnless(importlib.util.find_spec('pandas'),'requires pandas')
    def test_ma_header_real_values(self):
        import pandas as pd
        from stock_compact_v3021 import chart_header
        from types import SimpleNamespace
        s=(ROOT/'app.py').read_text();f=next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name=='_ma_row_html')
        def frame(freq):
            return pd.DataFrame({'Mã':['IDC']*60,'Ngày':pd.date_range('2020-01-01',periods=60,freq=freq),'MA20':[30.2]*60,'MA50':[35.4]*60,'MA200':[36.1]*60})
        frames={'D':frame('D'),'W':frame('W'),'M':frame('MS')}
        ns={'pd':pd,'frames':frames,'TH':SimpleNamespace(palette=lambda:{'txt':'#fff'})};exec(ast.get_source_segment(s,f),ns)
        ma=ns['_ma_row_html']('IDC',localized=True)
        header=chart_header('IDC','IDICO',[{'label':'Giá','value':'36,40'}],'MIN','OHLC',ma)
        for label in ('MA20(D)','MA20(W)','MA20(M)','MA50(D)','MA50(W)','MA50(M)','MA200(D)'):self.assertEqual(header.count(label),1)
        self.assertIn('30,20',header);self.assertIn('35,40',header);self.assertIn('36,10',header)
        self.assertEqual(ns['_ma_row_html']('MISSING',localized=True).count('—'),7)
    @unittest.skipUnless(importlib.util.find_spec('streamlit'),'requires Streamlit')
    def test_peer_rank_render_rerun(self):
        from streamlit.testing.v1 import AppTest
        a=AppTest.from_string("""import streamlit as st
from stock_peer_ui_v3063 import render_tables
from stock_peer_fa_v3061 import records
results={'IDC':{'score':64.7,'coverage':100,'values':{'roe':23.49},'points':{'roe':8}},'VGC':{'score':76.7,'coverage':100,'values':{'roe':20.95},'points':{'roe':9}},'KBC':{'score':53.1,'coverage':100,'values':{'roe':6.83},'points':{'roe':2}}}
render_tables(st,results,{'roe':10},{'roe':'ROE (%)'},'IDC','bds_fa',list(results),records)
""").run()
        for _ in range(2):
            self.assertFalse(a.exception,str(a.exception));df=a.dataframe[0].value
            self.assertEqual(list(df.columns)[:2],['HẠNG','Mã']);self.assertEqual(list(df['Mã'])[:3],['VGC','IDC','KBC']);self.assertEqual(list(df['HẠNG'])[:3],[1,2,3]);self.assertTrue(__import__('pandas').isna(df['HẠNG'].iloc[-1]));a.run()
if __name__=='__main__':unittest.main()
