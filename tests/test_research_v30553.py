import copy,unittest,sys,os,io,json,tempfile
from pathlib import Path
from datetime import date
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import client_presentation_v30553 as P
import research_ui_v30552 as U
import research_data_v301 as R
import research_context_v30551 as C
import research_publish_v3055 as A
import stock_events_v3055 as S
import events_ui_v30552 as E
from watchlist import GROUPS
DAY=date(2026,12,9)

class ClientPresentation(unittest.TestCase):
 def model(self,code='GVR'):
  notes,_=A.saved_notes(code,R.ROOT,DAY)
  return U.build(code,GROUPS,notes,R.ROOT,DAY,client=True),notes
 def test_verified_context_not_pending(self):
  m,notes=self.model();self.assertEqual(len(m['public']),11);self.assertEqual(m['legacy'],'');self.assertFalse(m['pending']);self.assertFalse(m['drivers']);self.assertFalse(notes['thesis'])
  exp=P.research_export_model(m,notes,'GVR',DAY);s=str(exp);self.assertIn('9.500',s);self.assertIn('Vietcap',s);self.assertNotIn('chưa duyệt hồ sơ',s);self.assertNotIn('lnst_quy.csv',s);self.assertNotIn('GVR là cổ phiếu cơ bản',s)
 def test_changed_or_cross_ticker_context_fails_closed(self):
  items=C.public_context('GVR',R.ROOT,DAY);x=copy.deepcopy(items[0]);x['text']+=' 999 tỷ';self.assertFalse(P.public_allowed('GVR',x));self.assertFalse(P.public_allowed('VRE',items[0]))
  with patch.object(C,'public_context',return_value=[x]):m,_=self.model();self.assertFalse(m['public']);self.assertFalse(U.forecast_rows(m['public']))
 def test_pending_not_read_by_customer(self):
  with patch.object(C,'legacy_note',side_effect=AssertionError),patch.object(C,'reports',side_effect=AssertionError):self.model()
 def test_approved_thesis_unchanged(self):
  m,n=self.model('VRE')
  for side in ('thesis','risks'):
   self.assertEqual({i['text'] for rows in m['sections'][side].values() for i in rows if i['kind']=='report'},{i['text'] for i in n[side]})
 def test_admin_fail_closed(self):
  class User(dict):is_logged_in=True
  class St: user=User(email='owner@example.com',email_verified=True)
  with patch.dict(os.environ,{'MIN_RESEARCH_ADMIN_EMAILS':''}):self.assertFalse(P.admin_allowed(St))
  with patch.dict(os.environ,{'MIN_RESEARCH_ADMIN_EMAILS':'owner@example.com'}):
   self.assertTrue(P.admin_allowed(St));St.user['email_verified']=False;self.assertFalse(P.admin_allowed(St));St.user['email_verified']=True;St.user['email']='other@example.com';self.assertFalse(P.admin_allowed(St))
 def test_date_event_and_source(self):
  rows=S.upcoming('GVR',R.ROOT,DAY);e=P.event_export_model('GVR','GVR',E.merge_rows(rows,[]),DAY);self.assertEqual(len(e['events']),2);self.assertIn('10/12/2026',e['events'][0][0]);self.assertIn('Dự kiến',e['events'][1][3]);self.assertIn('VSDC',e['sources'])
 def test_png(self):
  try:from PIL import Image
  except ImportError:self.skipTest('Pillow not installed')
  m,n=self.model();e=P.research_export_model(m,n,'Tập đoàn Công nghiệp Cao su Việt Nam',DAY)
  for data in (e,P.event_export_model('GVR','Tập đoàn Công nghiệp Cao su Việt Nam',S.upcoming('GVR',R.ROOT,DAY),DAY),P.event_export_model('AAA','Nhựa An Phát Xanh',[],DAY)):
   b=P.png(data);im=Image.open(io.BytesIO(b));self.assertEqual(im.format,'PNG');self.assertEqual(im.width,1200);self.assertGreater(im.height,300);im.verify()
