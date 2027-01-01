import copy, tempfile, unittest, os
from pathlib import Path
from unittest.mock import patch, Mock
from datetime import timedelta
import morning_note_sync_v1j4 as s
import morning_note_twostage_v1j2 as v
from morning_note_catchup_v1j3 import preview
from test_morning_note_v1j2_twostage import DAY,E,M,F,payload,story
from morning_note_editorial_v1j4 import curate

class SmartSync(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); self.store=v.Store(local=self.root/'stages');self.archive=self.root/'archive'
        self.flags=patch.dict(os.environ,{'MIN_MN_AUTO_PUBLISH_ENABLED':'false','MIN_MN_SYNC_MAIN':'false'});self.flags.start();self.addCleanup(self.flags.stop)
    def run_at(self,now,collector=None,**kwargs):return s.smart_run(self.store,self.archive,root=self.root,now_fn=lambda:now,collector=collector,**kwargs)
    def test_stale_then_exact_no_news_fetch(self):
        p=payload();p['session']='2026-12-28';doc=v.stage_doc('evening',DAY,E,p);self.store.put(DAY,'evening',doc)
        with patch.object(s,'domestic',return_value=s.market_part(payload())):
            col=Mock();r=self.run_at(E+timedelta(minutes=10),col);col.assert_not_called()
        self.assertIn('DRAFT REFRESHED',r['status']);self.assertEqual(preview(self.root/'stages',DAY,E+timedelta(minutes=11))[0]['session'],'2026-12-29');self.assertEqual(self.store.get(DAY,'evening'),doc)
        with patch.object(s,'domestic',return_value=s.market_part(payload())):
            self.assertNotIn('DRAFT REFRESHED',self.run_at(E+timedelta(minutes=12),col)['status'])
        self.assertIsNone(self.store.get(DAY,'evening-revision-2'))
    def test_no_stale_fallback(self):
        p=payload();p['session']='2026-12-28';self.store.put(DAY,'evening',v.stage_doc('evening',DAY,E,p))
        r=self.run_at(E+timedelta(minutes=1));new=preview(self.root/'stages',DAY,E+timedelta(minutes=1))[0]
        self.assertIsNone(new['session']);self.assertNotIn('VNINDEX',new['quotes']);self.assertEqual(new['facts'],[]);self.assertTrue(r['market_errors'])
    def test_remote_sync_throttle(self):
        p=payload();p['session']='2026-12-28';self.store.put(DAY,'evening',v.stage_doc('evening',DAY,E,p))
        with patch.object(s,'main_snapshot',side_effect=OSError('offline')) as fetch:
            self.run_at(E+timedelta(minutes=1),fetch_main=True);self.run_at(E+timedelta(minutes=2),fetch_main=True);self.assertEqual(fetch.call_count,1)
    def test_morning_revision_keeps_parent(self):
        e=v.stage_doc('evening',DAY,E,payload());self.store.put(DAY,'evening',e)
        p=payload();p['facts']=[];self.store.put(DAY,'morning',v.stage_doc('morning',DAY,M,p,e['sha256']))
        with patch.object(s,'domestic',return_value=s.market_part(payload())):
            c=Mock();self.run_at(F,c);c.assert_not_called()
        rev=s.RevisionStore(self.store).get(DAY,'morning');self.assertEqual(rev['parent'],e['sha256']);self.assertFalse(v.market_errors(rev['payload'],DAY))
    def test_preserve_complete(self):
        p=s.market_part(payload());q=copy.deepcopy(p);q['facts']=[];self.assertEqual(s.choose(p,q,DAY),p)
    def test_wrong_session_and_prior_gap(self):
        f=self.root/'index_prices.csv';f.write_text('Mã,Ngày,Giá đóng cửa\nVNINDEX,2026-12-25,1400\nVN30,2026-12-25,1500\nVNINDEX,2026-12-29,1500\nVN30,2026-12-29,1600\n',encoding='utf-8')
        self.assertEqual(s.index_snapshot(self.root,DAY),({},None))
        with f.open('a',encoding='utf-8') as out:out.write('VNINDEX,2026-12-28,1490\nVN30,2026-12-28,1590\n')
        self.assertEqual(str(s.index_snapshot(self.root,DAY)[1]),'2026-12-29')
    def test_fdi_and_meeting(self):
        f=story('TP HCM thu hút 22 tỷ USD vốn FDI','world');a=story('PNJ gửi giấy mời họp qua email','company',n=2);a.update(symbol='PNJ',summary='Đề xuất gửi giấy mời Đại hội đồng cổ đông qua email và tin nhắn.')
        b=story('PNJ triệu tập Đại hội đồng cổ đông bất thường','company',n=3);b.update(symbol='PNJ',summary='Triệu tập Đại hội đồng cổ đông bất thường lần 1 năm 2027.')
        out=curate({'world':[f],'macro':[],'company':[a,b]});self.assertEqual(out['world'],[]);self.assertEqual(len(out['macro']),1);self.assertEqual(len(out['company']),1);self.assertIn('triệu tập',out['company'][0]['title'])
    def test_final_immutable(self):
        self.archive.mkdir();file=self.archive/f'{DAY}.json';file.write_text('unchanged')
        with patch.object(s,'domestic') as d:self.assertIn('immutable',self.run_at(F)['status']);d.assert_not_called()
        self.assertEqual(file.read_text(),'unchanged')
    def test_draft_notice(self):
        from morning_note_editor_v1h import draft_notice
        self.assertIn('không phát hành',draft_notice('Bản nháp V1J4'))
    def test_git_data_only(self):
        import subprocess
        remote=self.root/'upstream';local=self.root/'work';remote.mkdir();local.mkdir()
        def git(p,*a):return subprocess.check_output(['git','-C',str(p),*a],stderr=subprocess.STDOUT)
        git(remote,'init','-b','main');(remote/'data').mkdir()
        (remote/'data/index_prices.csv').write_text('Mã,Ngày,Giá đóng cửa\nVNINDEX,2026-12-28,1490\nVN30,2026-12-28,1590\nVNINDEX,2026-12-29,1500\nVN30,2026-12-29,1600\n',encoding='utf8')
        (remote/'app.py').write_text('upstream');git(remote,'add','.');git(remote,'-c','user.name=test','-c','user.email=test@local','commit','-m','data')
        git(local,'init','-b','work');git(local,'remote','add','origin',str(remote));(local/'data').mkdir();(local/'app.py').write_text('local changes')
        (local/'data/index_prices.csv').write_text('old local data')
        result=s.main_snapshot(local/'data',DAY);self.assertEqual(result['session'],'2026-12-29');self.assertEqual((local/'app.py').read_text(),'local changes');self.assertEqual((local/'data/index_prices.csv').read_text(),'old local data');self.assertEqual(git(local,'branch','--show-current').decode().strip(),'work')
    def test_reject_mislabeled_quotes(self):
        old=s.market_part(payload());old['quotes']['VNINDEX']['day']='2026-12-28'
        self.assertIsNone(s.choose(old,dict(session=None,quotes={},facts=[]),DAY)['session'])
