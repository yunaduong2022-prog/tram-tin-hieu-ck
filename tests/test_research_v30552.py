import sys,unittest,copy,math
from pathlib import Path
from datetime import date
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import research_ui_v30552 as U
import events_ui_v30552 as E
import research_data_v301 as R
import research_publish_v3055 as P
import stock_events_v3055 as S
from watchlist import GROUPS
ASOF=date(2026,12,9)

class CompactResearch(unittest.TestCase):
 def test_gvr_context_and_forecast(self):
  notes,_=P.saved_notes('GVR',R.ROOT,ASOF);old=copy.deepcopy(notes);m=U.build('GVR',GROUPS,notes,R.ROOT,ASOF)
  self.assertEqual(notes,old);self.assertIn('chuyển đổi đất',m['lens'][0]);self.assertTrue(m['legacy']);self.assertTrue(m['pending'])
  self.assertTrue(any(x['kind']=='public_reported' for a in m['sections']['thesis'].values() for x in a));self.assertTrue(any(x['kind']=='public_risk' for a in m['sections']['risks'].values() for x in a))
  self.assertEqual(U.forecast_rows(m['public'])[0]['values'],[(2026,9500,'Dự phóng'),(2027,9500,'Dự phóng'),(2028,8455,'Tính từ % giảm dự phóng')]);self.assertEqual(len(U.sources(m,notes)),4)
  self.assertEqual(m['growth']['values']['Q4/25'],-54.8)
 def test_vre_preserves_approved(self):
  notes,_=P.saved_notes('VRE',R.ROOT,ASOF);m=U.build('VRE',GROUPS,notes,R.ROOT,ASOF)
  for side in ('thesis','risks'):
   texts={x['text'] for v in m['sections'][side].values() for x in v if x['kind']=='report'};self.assertEqual(texts,{x['text'] for x in notes[side]})
  self.assertIn('cho thuê',m['lens'][0]);self.assertTrue(m['sector'])
 def test_generic_codes(self):
  for code in ('AAA','MBB','FPT','SSI','HPG','NLG','GMD','DCM'):
   n,_=P.saved_notes(code,R.ROOT,ASOF);m=U.build(code,GROUPS,n,R.ROOT,ASOF);self.assertEqual(m['code'],code);self.assertFalse(any(x.get('symbol',code)!=code for x in m['pending']))
 def test_no_made_up_forecast(self):
  self.assertFalse(U.forecast_rows([{'type':'forecast','text':'Lợi nhuận 2027 tăng 15%'}]));self.assertEqual(U.fmt(None),'—');self.assertEqual(U.fmt(float('nan')),'—')
 def test_source_dedupe(self):
  r=dict(source='A',date='2026-12-01',url='https://example.com/a');self.assertEqual(len(U.sources({'public':[r]},{'thesis':[r],'risks':[r]})),1)

class Timeline(unittest.TestCase):
 def test_gvr(self):
  rows=S.upcoming('GVR',R.ROOT,ASOF);self.assertEqual(len(rows),2);h=E.row_html(rows[0]);self.assertIn('10/12',h);self.assertIn('VSDC',h);self.assertIn('Đã công bố',h);self.assertIn('Dự kiến theo nguồn',E.row_html(rows[1]))
 def test_estimates_sorted(self):
  rows=S.upcoming('GVR',R.ROOT,ASOF);x=dict(date=date(2026,12,20),quarter=4,year=2026,basis=[dict(date=date(2025,1,21),url='https://example.com/2025'),dict(date=date(2026,1,22),url='https://example.com/2026')]);a=E.merge_rows(rows,[x]);self.assertEqual(a[1]['status'],'estimated');self.assertIn('Ước tính từ lịch sử',E.row_html(a[1]));self.assertIn('example.com/2025',E.row_html(a[1]))
 def test_escape(self):
  r=dict(start=ASOF,end=ASOF,kind='Sự kiện khác',title='<script>alert(1)</script>',detail='<img src=x onerror=alert(1)>',source='A',url='javascript:alert(1)',status='confirmed');h=E.row_html(r);self.assertNotIn('<script>',h);self.assertNotIn('<img',h);self.assertNotIn('href=',h)
 def test_keep_ranges(self):
  r=dict(start=ASOF,end=date(2027,1,5),kind='Quyền mua / phát hành',title='Quyền mua',detail='10.000 đ',source='VSDC',url='https://vsdc.vn/vi/ad/123',status='confirmed');self.assertIn('05/01/2027',E.row_html(r))
