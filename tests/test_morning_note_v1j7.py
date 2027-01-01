import unittest,tempfile,os,json,copy
from pathlib import Path
from datetime import date,timedelta
from unittest.mock import patch,MagicMock
from test_morning_note_v1j2_twostage import DAY,SESSION,E,M,F,payload,story
import morning_note_editions_v1j7 as e
from morning_note_opinion_format_v1j7 import html,paragraphs
from morning_note_archive_v1b import snapshot,save_once
from morning_note_history_v1h1 import load_day,history
from morning_note_v1 import render_html,_render_downloads
from morning_note_export_v1b import make_image

class V1J7(unittest.TestCase):
    def test_states(self):
        self.assertEqual(e.classify(DAY,DAY),e.DRAFT)
        self.assertEqual(e.classify(DAY,DAY+timedelta(days=1)),e.REBUILT)
        self.assertEqual(e.classify(DAY,DAY+timedelta(days=1),{'status':'Bản lưu chưa duyệt'}),e.REVIEW)
        self.assertEqual(e.classify(DAY,DAY+timedelta(days=1),{'status':'Bản phục dựng'}),e.REBUILT)
        saved={'status':'V1J2 · chốt tự động 07:30'}
        self.assertEqual(e.classify(DAY,DAY+timedelta(days=1),saved),e.OFFICIAL)
        self.assertEqual(e.classify(DAY,DAY+timedelta(days=1),saved,revision=True),e.REVISED)
    def test_manual_history_preserves_original(self):
        p=payload();args=(DAY,F,p['quotes'],SESSION,p['facts'],p['groups']);now=F+timedelta(days=1)
        with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'MIN_MN_OWNER_EDIT':'true'}):
            a=Path(td);target=save_once(a,snapshot(*args,'Bản lưu chưa duyệt',F));before=target.read_bytes()
            self.assertFalse(e.manual_errors(*args,now))
            with self.assertRaises(PermissionError):e.approve(a,*args,now,'Ý kiến',[],[])
            one=e.approve(a,*args,now,'Ý kiến 1',[],[],confirmed=True)
            two=e.approve(a,*args,now+timedelta(seconds=1),'Ý kiến 2',[],[],confirmed=True)
            self.assertNotEqual(one,two);self.assertEqual(target.read_bytes(),before)
            later=now+timedelta(seconds=2)
            self.assertEqual(load_day((a,),DAY,later)['opinion'],'Ý kiến 2')
            self.assertEqual(load_day((a,),DAY,later,include_manual=False)['opinion'],'')
            self.assertEqual([x['opinion'] for x in e.load_editions(a,DAY,later)],['Ý kiến 2','Ý kiến 1'])
            self.assertEqual(history((a,),later)[DAY]['edition']['version'],2)
    def test_block_incomplete_and_before_cutoff(self):
        p=payload();args=(DAY,F,p['quotes'],SESSION,p['facts'],p['groups'])
        self.assertTrue(e.manual_errors(*args,M))
        self.assertTrue(e.manual_errors(*args,F)) # missing morning proof for today
        self.assertFalse(e.manual_errors(*args,F,morning_payload=p))
        self.assertTrue(e.manual_errors(DAY,F,p['quotes'],SESSION,p['facts'][:-1],p['groups'],F+timedelta(days=1)))
    def test_same_day_opinion_revision_reuses_only_approved_data(self):
        p=payload();args=(DAY,F,p['quotes'],SESSION,p['facts'],p['groups'])
        base=dict(status='V1J2 · chốt tự động 07:30',cutoff=F,quotes=p['quotes'],session=SESSION,facts=p['facts'],groups=p['groups'])
        self.assertFalse(e.manual_errors(*args,F,approved_base=base))
        changed=copy.deepcopy(p['quotes']);changed['^DJI']['price']+=1
        self.assertTrue(e.manual_errors(DAY,F,changed,SESSION,p['facts'],p['groups'],F,approved_base=base))
    def test_owner_disabled(self):
        p=payload();args=(DAY,F,p['quotes'],SESSION,p['facts'],p['groups'])
        with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'MIN_MN_OWNER_EDIT':'false'}):
            with self.assertRaises(PermissionError):e.approve(td,*args,F+timedelta(days=1),'',[],[],confirmed=True)
            self.assertFalse(list(Path(td).iterdir()))
    def test_format_safe(self):
        raw='Rủi ro thị trường: <script>bad</script>\nTín hiệu cần theo dõi: 1.503 điểm\n- **Bảo toàn vốn**'
        out=html(raw);self.assertIn('<strong>Rủi ro thị trường:</strong>',out);self.assertIn('<strong>1.503 điểm</strong>',out);self.assertIn('<strong>Bảo toàn vốn</strong>',out);self.assertNotIn('<script>',out)
        self.assertIn('&lt;script&gt;',out);self.assertEqual(''.join(s for s,_ in paragraphs(raw)[1][1]),'Tín hiệu cần theo dõi: 1.503 điểm')
    def test_revision_labels_and_export(self):
        p=payload();args=(DAY,p['quotes'],SESSION,p['facts'],p['groups']);status=e.marker(e.REVISED)
        h=render_html(*args,status=status,opinion='**Ý kiến**');self.assertNotIn(e.LABELS[e.REVISED],h);self.assertNotIn(' · BẢN NHÁP</div>',h);self.assertEqual(e.state_of(status),e.REVISED)
        st=MagicMock();cols=[MagicMock() for _ in range(3)];st.columns.return_value=cols
        with patch('morning_note_export_v1b.export',return_value=(b'png',b'pdf')):_render_downloads(st,*args,False,status,'**Ý kiến**',h,True)
        self.assertTrue(cols[0].download_button.call_args.kwargs['file_name'].endswith('_REVISION.png'))
        for dark in (False,True):self.assertGreater(make_image(*args,status,dark=dark,opinion='**Ý kiến**').height,0)
    def test_company_fill(self):
        p=payload();p['groups']['company'].append(story('FPT công bố doanh thu','company',n=2));p['groups']['company'][-1]['symbol']='FPT'
        h=render_html(DAY,p['quotes'],SESSION,p['facts'],p['groups']);self.assertIn('data-count="2"',h);self.assertIn('[data-count="2"]{grid-template-columns:1fr}',h)
