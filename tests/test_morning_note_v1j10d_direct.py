import unittest,base64
from datetime import datetime
from morning_note_watch_v1j10d import issuer_profile,unwrap_search_url,fill_reviewed_watch,REVIEWED

class TestDirect(unittest.TestCase):
    def setUp(self):
        self.vals=['GVR','PVS','HDG'];self.cutoff=datetime.fromisoformat('2026-12-31T09:53:43+07:00')
        self.groups=dict(world=[],macro=[],company=[],watch=[dict(symbol=c,story=None) for c in self.vals])
        self.same=lambda a,b:a.get('url')==b.get('url')
    def test_profile(self):
        self.assertEqual(issuer_profile('PVS'),'https://cafef.vn/du-lieu/pvs/thong-tin-chung.chn')
        self.assertIsNone(issuer_profile('../bad'))
    def test_wrapper(self):
        u=REVIEWED['GVR']['url'];token=base64.urlsafe_b64encode(u.encode()).decode().rstrip('=')
        self.assertEqual(unwrap_search_url('https://www.bing.com/ck/a?u=a1'+token),u)
        self.assertEqual(unwrap_search_url('https://example.org/ck/a?u=a1'+token),'https://example.org/ck/a?u=a1'+token)
    def test_recovery_only_issue_and_selection(self):
        out,codes=fill_reviewed_watch(self.groups,self.vals,self.cutoff,'2026-12-31',same=self.same)
        self.assertEqual(codes,self.vals);self.assertEqual(len([s for s in out['watch'] if s['story']]),3)
        self.assertTrue(all(s['story'] is None for s in self.groups['watch']))
        _,codes=fill_reviewed_watch(self.groups,['PVS'],self.cutoff,'2026-12-31',same=self.same)
        self.assertEqual(codes,['PVS'])
        _,codes=fill_reviewed_watch(self.groups,self.vals,self.cutoff,'2027-01-01',same=self.same)
        self.assertEqual(codes,[])
    def test_preserve_and_cutoff(self):
        self.groups['watch'][0]['story']=dict(REVIEWED['GVR'])
        out,codes=fill_reviewed_watch(self.groups,self.vals,self.cutoff,'2026-12-31',same=self.same)
        self.assertEqual(codes,['PVS','HDG']);self.assertEqual(out['watch'][0]['story'],REVIEWED['GVR'])
        _,codes=fill_reviewed_watch(dict(watch=[dict(symbol='PVS',story=None)]),self.vals,datetime.fromisoformat('2026-12-28T00:00:00+07:00'),'2026-12-31',same=self.same)
        self.assertEqual(codes,[])
    def test_no_duplicate(self):
        self.groups['company']=[dict(REVIEWED['GVR'])]
        _,codes=fill_reviewed_watch(self.groups,self.vals,self.cutoff,'2026-12-31',same=self.same)
        self.assertEqual(codes,['PVS','HDG'])

    def test_actual_watch_validation(self):
        from morning_note_watch_v1j8 import same,preserve,watch_rows
        out,codes=fill_reviewed_watch(self.groups,self.vals,self.cutoff,'2026-12-31',same=same)
        self.assertEqual(codes,self.vals)
        self.assertEqual(len(watch_rows(preserve(out,dict(world=[],macro=[],company=[]),self.cutoff))),3)

    def test_direct_listing_without_search_hits(self):
        from morning_note_news_v1j10 import discover
        from test_morning_note_v1j10_news import html
        u='https://cafef.vn/gvr-ke-hoach-doanh-thu-188261229123456789.chn'
        def reader(url,search=False):
            if search:return '<rss/>'
            if url==issuer_profile('GVR'):return f'<a href="{u}">GVR kế hoạch doanh thu</a>'
            if url==u:return html(title='GVR công bố kế hoạch doanh thu',description='GVR dự kiến kế hoạch mới.',body='GVR dự kiến doanh thu năm 2027 đạt 25.000 tỷ đồng, tăng 10% so với cùng kỳ.')
            return '<html></html>'
        rows,_,audit=discover([],self.vals,self.cutoff,reader=reader,include_topics=False)
        self.assertEqual(audit['watch_verified'],['GVR']);self.assertEqual(len(rows),1)

    def test_reviewed_revision_without_search(self):
        from test_morning_note_v1j10a_draft import SelectedDraft,DAY,LATE,RevisionStore,v,r
        from unittest.mock import patch
        from copy import deepcopy
        case=SelectedDraft('test_no_write_when_existing_archive')
        case.setUp()
        try:
            old=deepcopy(case.original['payload']);old['groups']['watch']=self.groups['watch']
            # Replace the test fixture's initial document only; production storage stays immutable.
            path=case.stages/case.base.key(DAY,'morning');path.unlink()
            initial=v.stage_doc('morning',DAY,self.cutoff,old,catchup=True);case.base.put(DAY,'morning',initial)
            with patch('morning_note_news_v1j10.refresh_payload',side_effect=AssertionError('live search not allowed')):
                result=r.refresh_existing(case.stages,case.archive,DAY,root=case.data,reviewed_only=True,now_fn=lambda:LATE)
            self.assertTrue(result['ok'],result);self.assertEqual(result['after']['watch'],3)
            current=RevisionStore(case.base).get(DAY,'morning')
            self.assertEqual(current['observed_at'],initial['observed_at'])
            self.assertEqual(current['payload']['facts'],old['facts']);self.assertEqual(current['payload']['quotes'],old['quotes'])
            for k in ('world','macro','company'):self.assertEqual(current['payload']['groups'][k],old['groups'][k])
            self.assertEqual(case.base.get(DAY,'morning'),initial)
        finally:case.doCleanups()
