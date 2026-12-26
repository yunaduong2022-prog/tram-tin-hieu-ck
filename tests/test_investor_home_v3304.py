import unittest, importlib.util, ast
from pathlib import Path
import pandas as pd
import investor_dashboard_v3303 as d
import investor_home_v3300 as h
ROOT=Path(__file__).resolve().parents[1]
class Refinement(unittest.TestCase):
    def test_index_change(self):
        self.assertEqual(d.index_change(90,-10),'-10,00 điểm (-10,00%)')
        self.assertEqual(d.index_change(110,10),'+10,00 điểm (+10,00%)')
        self.assertEqual(d.index_change(100,0),'0,00 điểm (0,00%)')
    def test_missing_index(self):
        self.assertIn('Chưa',d.index_change(100,None));self.assertIn('Chưa',d.index_change(None,0))
    def test_health(self):
        self.assertEqual(d.health({20:(2,10),50:(1,10),200:(0,10)}),('YẾU','weak'))
        self.assertEqual(d.health({20:(8,10),50:(7,10),200:(9,10)}),('MẠNH','strong'))
        self.assertEqual(d.health({20:(8,10),50:(2,10),200:(0,10)}),('PHÂN HÓA','neutral'))
        self.assertEqual(d.health({20:(8,10),50:(7,10),200:(0,0)})[1],'muted')
    def test_sector_preserve_order(self):
        t=pd.DataFrame({'Ngành':['B','A','C'],'% kỳ':[1,2,None],'RS kỳ':[.5,1,3],'Mã dẫn đầu':['BBB','AAA','CCC'],'Dẫn sóng':[True,False,True]})
        self.assertEqual(d.sector_rows(t),[('B',1.,.5,'BBB',True),('A',2.,1.,'AAA',False)])
    def test_sector_missing(self):
        self.assertEqual(d.sector_rows(None),[]);self.assertEqual(d.sector_rows(pd.DataFrame({'Ngành':['A']})),[])
    def test_scope(self):
        s=(ROOT/'app.py').read_text(encoding='utf-8-sig')
        self.assertIn('heatmap=lambda: _fp288_view(res_df, market=True)',s)
        self.assertIn('compact_heatmap=lambda: _fp288_view(res_df, market=True, compact=True)',s)
        self.assertIn('return MO.render(raw, DATA_KEY',s);self.assertIn('return render_foreign_market(st, FF.render, lambda: page_stock_group_v315("Dòng tiền"))',s);self.assertIn('return PMD.render_from_index()',s)
        self.assertIn('L.period_leaders(p, v, benchmark, groups, n)',s)
        self.assertIn('min3304_home_heatmap',s)
    def test_render_stub(self):
        class Fake:
            def __init__(self):self.text=[];self.session_state={}
            def __enter__(self):return self
            def __exit__(self,*args):return False
            def columns(self,n,**kwargs):return [self]*(n if isinstance(n,int) else len(n))
            def container(self,**kwargs):return self
            def expander(self,*args,**kwargs):return self
            def markdown(self,s,**kwargs):self.text.append(s)
            def caption(self,s):self.text.append(s)
            def radio(self,label,options,index=0,**kwargs):return options[index]
            def selectbox(self,*a,**k):return None
            def button(self,*a,**k):return False
            def plotly_chart(self,*a,**k):pass
        days=pd.bdate_range('2025-01-01',periods=260)
        raw=pd.DataFrame([{h.CODE:c,h.DAY:dt,h.CLOSE:100+i,h.VOL:1000} for i,dt in enumerate(days) for c in ['AAA','VNINDEX']])
        st=Fake();called=[]
        from unittest.mock import patch
        with patch.object(h,'read_index',return_value=(raw,'fixture')):
            d.render(st,raw,['AAA'],days[-1],False,True,lambda *a:None,lambda *a:None,True,index_loader=lambda:raw,sector_loader=lambda n:pd.DataFrame({'Ngành':['Cao su'],'% kỳ':[2.0],'RS kỳ':[1.0],'Mã dẫn đầu':['AAA'],'Dẫn sóng':[True]}),compact_heatmap=lambda:called.append(True))
        self.assertEqual(called,[True]);self.assertIn('Cao su',' '.join(st.text));self.assertNotIn('<small>HNX-Index</small>',' '.join(st.text))
    @unittest.skipUnless(importlib.util.find_spec('streamlit'),'requires Streamlit')
    def test_compact_ui(self):
        from streamlit.testing.v1 import AppTest
        a=AppTest.from_string('''import pandas as pd
import streamlit as st
import investor_home_v3300 as h
x=pd.bdate_range('2025-01-01',periods=260)
r=pd.DataFrame([{h.CODE:c,h.DAY:day,h.CLOSE:100+i,h.VOL:1000} for i,day in enumerate(x) for c in ['AAA','VNINDEX']])
h.read_index=lambda raw:(raw,'fixture')
def sectors(n):
 st.session_state['sector_n']=n
 return pd.DataFrame({'Ngành':['Cao su'],'% kỳ':[2.0],'RS kỳ':[1.0],'Mã dẫn đầu':['AAA'],'Dẫn sóng':[True]})
with st.container(key='min3300-home'):
 h.render(st,r,['AAA'],x[-1],False,True,lambda a,b:st.session_state.update(target=(a,b)),lambda c:None,True,index_loader=lambda:r,heatmap=lambda:st.write('FULL_HEATMAP'),sector_loader=sectors,compact_heatmap=lambda:st.write('COMPACT_HEATMAP'))
''').run(timeout=30)
        self.assertFalse(a.exception)
        txt=' '.join(m.value for m in a.markdown)
        self.assertIn('COMPACT_HEATMAP',txt);self.assertNotIn('FULL_HEATMAP',txt);self.assertIn('Cao su',txt);self.assertNotIn('<small>HNX-Index</small>',txt)
        a.radio(key='min3304_sector_period').set_value('Quý').run(timeout=30)
        self.assertFalse(a.exception);self.assertEqual(a.session_state['sector_n'],60)
        a.button(key='min3303_heatmap').click().run();self.assertEqual(a.session_state['target'],('Thị trường','Tổng quan'))
if __name__=='__main__':unittest.main()
