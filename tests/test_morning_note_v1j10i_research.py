import unittest
from copy import deepcopy
from datetime import datetime,timedelta
from morning_note_research_v1j10i import REVIEWED,select_companies,publisher_tier,repair_selected,category_links
from morning_note_watch_v1j10d import REVIEWED as WATCH
C=datetime.fromisoformat('2026-12-31T09:53:43+07:00')
class ResearchDiscovery(unittest.TestCase):
    def test_four_real_reviewed_candidates(self):
        rows,audit=select_companies(REVIEWED,C,watch=['GVR','PVS','HDG'])
        self.assertEqual({r['symbol'] for r in rows},{'QNS','DPM','PVT','IDC'},audit)
        self.assertTrue(all(r['investment_research']['score']>=70 for r in rows))
        self.assertTrue(all(r['investment_research']['source_tier']==2 for r in rows))
    def test_no_duplicate_watch_or_issuer(self):
        rows,_=select_companies(REVIEWED+[REVIEWED[0]],C,watch=['QNS','PVS','HDG']);self.assertEqual({r['symbol'] for r in rows},{'DPM','PVT','IDC'})
    def test_pipeline_selects_four_or_fewer_without_filler(self):
        from morning_note_watch_v1j8 import select
        bad={**REVIEWED[0],'symbol':'PNJ','title':'PNJ thay đổi giấy mời họp','summary':'PNJ gửi giấy mời họp qua email vào năm 2027.','url':'https://cafef.vn/pnj-12345678.chn'}
        g=select(dict(world=[],macro=[],company=REVIEWED+[bad]),['GVR','PVS','HDG'],C)
        self.assertEqual({r['symbol'] for r in g['company']},{'QNS','DPM','PVT','IDC'})
        self.assertTrue(all(' Góc nhìn nghiên cứu: ' in r['summary'] for r in g['company']))
        g=select(dict(world=[],macro=[],company=[REVIEWED[0],bad]),['GVR','PVS','HDG'],C)
        self.assertEqual([r['symbol'] for r in g['company']],['QNS'])
    def test_reject_future_and_unknown(self):
        r=REVIEWED[0];rows,_=select_companies([{**r,'published_at':(C+timedelta(seconds=1)).isoformat()},{**r,'url':'https://example.org/a'}],C);self.assertFalse(rows)
    def test_tier(self):
        self.assertEqual(publisher_tier({'url':'https://vsdc.vn/vi/ad/204430'}),4)
        self.assertEqual(publisher_tier({'url':'https://www.vpbanks.com.vn/abc'}),3)
        self.assertEqual(publisher_tier({'url':'https://cafef.vn/abc','source':'VPBankS Research'}),2)
        self.assertEqual(publisher_tier({'url':'https://cafef.vn.evil.org/abc'}),0)
    def test_category(self):
        u=REVIEWED[1]['url'];html=f'<a href="{u}">DPM kế hoạch doanh thu</a><a href="https://cafef.vn/du-lieu/dpm/thong-tin-chung.chn">DPM lợi nhuận</a>'
        self.assertEqual(category_links(html,'https://cafef.vn/doanh-nghiep.chn'),[u])
    def test_dated_repair_preserves_other_groups(self):
        old=dict(world=[],macro=[],company=[],watch=[dict(symbol=k,story=dict(WATCH[k])) for k in ('GVR','PVS','HDG')]);original=deepcopy(old)
        new,audit=repair_selected(old,C,C.date());self.assertEqual(old,original)
        self.assertEqual(new['watch'],old['watch']);self.assertEqual(len(new['company']),4);self.assertFalse(audit['automatic_discovery_verified'])
        with self.assertRaises(ValueError):repair_selected(old,C,'2027-01-01')
    def test_real_draft_revision(self):
        from test_morning_note_v1j10a_draft import SelectedDraft,DAY,LATE,RevisionStore,v,r
        from unittest.mock import patch
        case=SelectedDraft('test_no_write_when_existing_archive');case.setUp()
        try:
            old=deepcopy(case.original['payload']);old['groups']['watch']=[dict(symbol=k,story=dict(WATCH[k])) for k in ('GVR','PVS','HDG')]
            path=case.stages/case.base.key(DAY,'morning');path.unlink();initial=v.stage_doc('morning',DAY,C,old,catchup=True);case.base.put(DAY,'morning',initial)
            with patch('morning_note_news_v1j10.refresh_payload',side_effect=AssertionError('no live refresh')):
                result=r.refresh_existing(case.stages,case.archive,DAY,root=case.data,research_only=True,now_fn=lambda:LATE)
            self.assertTrue(result['ok'],result);self.assertEqual(result['after']['company'],4)
            final=RevisionStore(case.base).get(DAY,'morning');self.assertEqual(final['observed_at'],initial['observed_at'])
            for k in ('facts','quotes','session'):self.assertEqual(final['payload'][k],old[k])
            for k in ('world','macro','watch'):self.assertEqual(final['payload']['groups'][k],old['groups'][k])
            self.assertEqual(case.base.get(DAY,'morning'),initial)
        finally:case.doCleanups()
