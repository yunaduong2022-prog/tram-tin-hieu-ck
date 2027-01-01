import os
import tempfile
import unittest
from copy import deepcopy
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch, MagicMock
import morning_note_twostage_v1j2 as v
import morning_note_draft_v1j10a as r
from morning_note_sync_v1j4 import RevisionStore
from morning_note_editions_v1j7 import classify,DRAFT
from test_morning_note_v1j9 import DAY,M,p31

LATE=datetime.fromisoformat('2026-12-31T21:45:00+07:00')
NEXT=LATE+timedelta(days=1)

class SelectedDraft(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.stages=self.root/'stages';self.archive=self.root/'archive';self.data=self.root/'data'
        self.base=v.Store(local=self.stages);self.p=p31();self.original=v.stage_doc('morning',DAY,M,self.p,catchup=True)
        self.base.put(DAY,'morning',self.original)
        env=patch.dict(os.environ,{'MIN_MN_OWNER_EDIT':'true','MIN_MN_OPINION_R2':'false'});env.start();self.addCleanup(env.stop)
    def run_refresh(self,now=LATE):return r.refresh_existing(self.stages,self.archive,DAY,root=self.data,now_fn=lambda:now)
    def test_after_21_and_next_year_without_scheduler(self):
        for now in (LATE,NEXT):
            new=deepcopy(self.original['payload']);new['research_health']=[{'source':'News Intelligence V1J10','detail':'test'}]
            with patch('morning_note_news_v1j10.refresh_payload',return_value=new) as collect,patch('morning_note_catchup_v1j3.target',side_effect=AssertionError('scheduler not allowed')):
                result=self.run_refresh(now)
            self.assertTrue(result['ok'],result);self.assertEqual(collect.call_args.args[1],M)
            current=RevisionStore(self.base).get(DAY,'morning');self.assertEqual(current['observed_at'],self.original['observed_at'])
            for key in ('facts','quotes','session'):self.assertEqual(current['payload'][key],self.original['payload'][key])
            self.assertEqual(current['payload']['news_refresh']['refreshed_at'],now.isoformat());self.assertEqual(self.base.get(DAY,'morning'),self.original)
        self.assertFalse((self.archive/f'{DAY}.json').exists());self.assertIsNone(self.base.get(DAY,'final'))
        self.assertEqual(classify(DAY,NEXT.date(),private=True),DRAFT)
    def test_no_write_when_existing_archive(self):
        self.archive.mkdir();(self.archive/f'{DAY}.json').write_text('{}')
        with patch('morning_note_news_v1j10.refresh_payload') as collect:
            self.assertFalse(self.run_refresh()['ok']);collect.assert_not_called()
        self.assertIsNone(self.base.get(DAY,'morning-revision-1'))
    def test_reject_market_changes(self):
        new=deepcopy(self.original['payload']);new['session']='2026-12-31'
        with patch('morning_note_news_v1j10.refresh_payload',return_value=new):self.assertFalse(self.run_refresh()['ok'])
        self.assertIsNone(self.base.get(DAY,'morning-revision-1'))
    def test_reject_future_story(self):
        new=deepcopy(self.original['payload']);new['groups']['world'][0]['published_at']=LATE.isoformat()
        with patch('morning_note_news_v1j10.refresh_payload',return_value=new):self.assertFalse(self.run_refresh()['ok'])
        self.assertIsNone(self.base.get(DAY,'morning-revision-1'))
    def test_failed_fetch_preserves_draft(self):
        with patch('morning_note_news_v1j10.refresh_payload',side_effect=TimeoutError):self.assertFalse(self.run_refresh()['ok'])
        self.assertEqual(RevisionStore(self.base).get(DAY,'morning'),self.original)
    def test_old_watch_overlay_does_not_hide_refreshed_news(self):
        import morning_note_watch_v1j8 as w
        st=MagicMock();st.columns.return_value=[st]*3;st.checkbox.return_value=False;st.form_submit_button.return_value=False
        groups={'world':[],'macro':[],'company':[],'watch':[{'symbol':x,'story':None} for x in ('GVR','PVS','HDG')]}
        row={'version':1,'symbols':['GVR','PVS','HDG'],'sha256':'test','updated_at':M.isoformat(),'asof':M.isoformat(),'result':{'company':[{'title':'old'}],'watch':groups['watch']}}
        with patch.object(w,'latest',return_value=row),patch.object(w,'config',return_value=row):
            result,revision=w.owner_editor(st,self.archive,DAY,LATE,M,['GVR','PVS','HDG'],groups,[],None,news_refreshed_at=LATE.isoformat())
        self.assertEqual(result,groups);self.assertFalse(revision)
