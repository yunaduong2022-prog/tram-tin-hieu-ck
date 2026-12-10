import copy, io, sys, unittest
from pathlib import Path
from datetime import date
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import research_ui_v30552 as U
import client_presentation_v30553 as P
import research_data_v301 as R
import research_publish_v3055 as A
from watchlist import GROUPS
DAY=date(2026,12,9)

class ConsolidatedSources(unittest.TestCase):
    def model(self,code):
        notes,_=A.saved_notes(code,R.ROOT,DAY)
        old=copy.deepcopy(notes)
        model=U.build(code,GROUPS,notes,R.ROOT,DAY,client=True)
        self.assertEqual(old,notes)
        return model,notes
    def test_all_client_rows_use_prose_only(self):
        for code in ('GVR','VRE','AAA','FPT','SSI','MBB','HPG','NLG','GMD','DCM'):
            with self.subTest(code=code):
                m,n=self.model(code);old=copy.deepcopy(m)
                export=P.research_export_model(m,n,code,DAY)
                for (_,rows),side in zip(export['sections'],('thesis','risks')):
                    expected=[(topic,P.client_body(item)) for topic,items in m['sections'][side].items() for item in items]
                    self.assertEqual(rows,expected)
                    self.assertTrue(all(len(row)==2 for row in rows))
                self.assertEqual(m,old)
                self.assertEqual(export['sources'],P.source_footer(m,n))
                self.assertNotIn('lnst_quy.csv',str(export))
                self.assertNotIn('chưa duyệt hồ sơ',str(export))
    def test_gvr_footer(self):
        m,n=self.model('GVR'); plain=P.source_footer(m,n); linked=P.source_footer(m,n,True)
        self.assertEqual(plain[0],'Vietcap (30/10/2026, 04/12/2026)')
        self.assertIn('TCBS (11/11/2026)',plain); self.assertIn('ACBS (17/06/2026)',plain); self.assertIn('Q2/26',plain[-1]); self.assertIn('01/12/2026',plain[-1])
        self.assertEqual(len(linked),4);self.assertEqual(linked[0].count('https://'),2)
        risk=P.research_export_model(m,n,'GVR',DAY)['sections'][1][1][0][1]
        self.assertTrue(risk.startswith('Dự phóng Vietcap:'))
        self.assertIn('11%',risk)
    def test_dates_and_periods_not_silently_lost(self):
        self.assertEqual(P.client_body(dict(text='Nợ vay 100 tỷ.',kind='FA',date='Q3/2026',source='internal.csv')),'Q3/2026: Nợ vay 100 tỷ.')
        self.assertEqual(P.client_body(dict(text='Q3/2026: Nợ vay 100 tỷ.',kind='FA',date='Q3/2026',source='internal.csv')),'Q3/2026: Nợ vay 100 tỷ.')
        self.assertEqual(P.client_body(dict(text='Vietcap dự báo tăng 11%.',kind='public_forecast',date='2026-12-04',source='Vietcap')),'Vietcap dự báo tăng 11%.')
        self.assertTrue(P.client_body(dict(text='Năm 2028 giảm 11%.',kind='public_forecast',date='2026-12-04',source='Vietcap')).startswith('Dự phóng Vietcap:'))
    def test_multiple_documents_same_day_are_linked(self):
        m,n=self.model('VRE'); links=P.source_footer(m,n,True)
        row=next(x for x in links if x.startswith('Vincom Retail'))
        self.assertEqual(row.count('https://'),2)
        self.assertIn('(1)',row);self.assertIn('(2)',row)
    def test_empty_no_fake_sources(self):
        m,n=self.model('AAA');self.assertEqual(P.source_footer(m,n),[])
    def test_render_has_no_item_caption(self):
        # Exercise actual render with a lightweight Streamlit recorder. No browser needed.
        try:import plotly.graph_objects
        except ImportError:self.skipTest('Plotly not installed')
        class Recorder:
            def __init__(self):self.captions=[];self.markdowns=[]
            def __enter__(self):return self
            def __exit__(self,*a):return False
            def columns(self,n):return [self]*n
            def container(self,**kw):return self
            def expander(self,*a,**kw):return self
            def caption(self,s):self.captions.append(s)
            def markdown(self,s):self.markdowns.append(s)
            def plotly_chart(self,*a,**kw):pass
        m,n=self.model('GVR');st=Recorder()
        with patch.dict(sys.modules,{'streamlit':st}),patch.object(U,'build',return_value=m),patch.object(P,'download'),patch.object(P,'admin_panel'):
            U.render('GVR',GROUPS,n,R.ROOT)
        self.assertEqual(sum(x.startswith('Nguồn tổng hợp:') for x in st.captions),1)
        self.assertFalse(any(x.startswith(('Theo Vietcap','Dữ liệu tài chính ·','Dự phóng Vietcap ·')) for x in st.captions))
        self.assertTrue(any('Dự phóng Vietcap:' in x for x in st.markdowns))
    def test_png_real_renderer(self):
        try:from PIL import Image
        except ImportError:self.skipTest('Pillow not installed')
        m,n=self.model('GVR');e=P.research_export_model(m,n,'GVR',DAY)
        img=Image.open(io.BytesIO(P.png(e)));self.assertEqual(img.width,1200);img.verify()

if __name__=='__main__':unittest.main()
