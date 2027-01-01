import unittest
from datetime import datetime,timedelta
from pathlib import Path
import json,os,tempfile
from morning_note_editorial_v1j import review_queue,merge_for_note,score,theme,same_company_event,VN
from morning_note_research_v1e import manual_notes,merge_verified

C=datetime(2026,12,30,7,30,tzinfo=VN)
EMPTY={'world':[],'macro':[],'company':[]}
def report(source='VPBankS Research',url='https://s3.vpbanks.com.vn/report.pdf',**kw):
    return dict(source=source,url=url,report_date='2026-12-30',title='Morning Brief',**kw)
def candidate(symbol='DPM',**kw):
    return dict(symbol=symbol,kind='editorial',group='company',title=f'{symbol} · Ước tính doanh thu',summary='Doanh thu năm 2026 ước khoảng 20.500 tỷ đồng.',assertion='forecast',facts={'year':'2026'},review_state='unreviewed',**kw)
def story(title='FPT công bố doanh thu 2026',summary='Doanh thu năm 2026 đạt 100 tỷ đồng theo công bố.',symbol='FPT',url='https://example.org/a',at=None):
    return dict(title=title,summary=summary,symbol=symbol,url=url,source='RSS',published_at=(at or C-timedelta(hours=1)).isoformat())

class V1J(unittest.TestCase):
    def test_bundles_keep_separate_claims(self):
        a=report(editorial_candidates=[candidate()]);b=report('Vietcap','https://www.vietcap.com.vn/b',research_candidates=[dict(symbol='DPM',kind='numeric',title='DPM: LNTT tăng 31%',summary='LNTT năm 2026 ước tăng 31% so với cùng kỳ.',period='2026',assertion='forecast')]);q=review_queue([a,b],C)
        self.assertEqual((q['candidate_count'],q['event_count'],q['publishable_count']),(2,1,0));self.assertEqual(len(q['events'][0]['claims']),2);self.assertEqual(len(q['events'][0]['sources']),2)
    def test_same_issuer_distinct_period(self):
        a=candidate();b={**a,'facts':{'year':'2027'}};q=review_queue([report(editorial_candidates=[a,b])],C);self.assertEqual(q['event_count'],2)
    def test_dividend_not_results(self):
        a=candidate();b={**a,'title':'DPM cổ tức tiền mặt','summary':'Dự kiến cổ tức tiền mặt 10% năm 2026.'};self.assertEqual(review_queue([report(editorial_candidates=[a,b])],C)['event_count'],2)
    def test_unknown_time_and_conflict(self):
        q=review_queue([report(reference_only=True,editorial_candidates=[candidate(conflict=True)])],C);f=q['events'][0]['claims'][0]['flags'];self.assertTrue({'reference_only','conflict','unknown_publication_time','unreviewed'}<=set(f));self.assertFalse(q['events'][0]['publishable'])
    def test_old_future_and_modified(self):
        rows=[report(published_at=(C-timedelta(hours=25)).isoformat(),editorial_candidates=[candidate()]),report(published_at=(C+timedelta(seconds=1)).isoformat(),editorial_candidates=[candidate()]),report(published_at=(C-timedelta(hours=1)).isoformat(),modified_at=(C+timedelta(seconds=1)).isoformat(),editorial_candidates=[candidate()])];q=review_queue(rows,C);self.assertEqual(q['flag_counts']['outside_24h'],1);self.assertEqual(q['flag_counts']['after_cutoff'],2)
    def test_no_research_auto_promotion(self):
        r=report(published_at=C.isoformat(),editorial_candidates=[candidate()],observations=[dict(symbol='DPM',title='DPM: doanh thu tăng',summary='Doanh thu năm 2026 tăng 30%.')]);self.assertEqual(merge_verified(EMPTY,[r],C,{'DPM'},editorial_v1j=True),EMPTY)
    def test_manual_owner_flags_and_window(self):
        x={**story(), 'source':'Vietcap','url':'https://www.vietcap.com.vn/a','group':'company','approved':True,'rights_confirmed':True}
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'notes.json';p.write_text(json.dumps([x,{**x,'url':'https://www.vietcap.com.vn/b','approved':False},{**x,'url':'https://www.vietcap.com.vn/c','rights_confirmed':False}]),encoding='utf8');out=manual_notes(p,C,{'FPT'});self.assertEqual(len(out),1);self.assertEqual(len(merge_for_note(EMPTY,[],C,{'FPT'},out)['company']),1)
            p.write_text(json.dumps([{**x,'published_at':(C-timedelta(hours=25)).isoformat()}]),encoding='utf8');self.assertEqual(merge_for_note(EMPTY,[],C,{'FPT'},manual_notes(p,C,{'FPT'})),EMPTY)
    def test_select_dedup_and_stale(self):
        a=story();b={**a,'url':'https://example.org/b'};c=story('FPT đăng ký mua cổ phiếu','FPT đăng ký mua thêm 5 triệu cổ phiếu.','FPT','https://example.org/c');d=story('BSR công bố doanh thu','BSR công bố doanh thu đạt 30 tỷ đồng.','BSR','https://example.org/d',C-timedelta(hours=25));out=merge_for_note({'company':[a,b,c,d]},[],C,{'FPT','BSR'});self.assertEqual(len(out['company']),2);self.assertNotIn(d,out['company'])
    def test_prior_issue(self):
        a=story();self.assertEqual(merge_for_note({'company':[a]},[],C,{'FPT'},previous=[a]),EMPTY)
    def test_score_and_different_quarter(self):
        a=story();self.assertGreater(score(a,'company',C,at=C)[0],score(a,'company',C,at=None)[0]);self.assertLessEqual(score(a,'company',C,source_known=True,at=C)[0],100)
        self.assertFalse(same_company_event(story('FPT doanh thu quý 3/2026'),story('FPT doanh thu quý 4/2026')))
    def test_real_audit_optional(self):
        path=os.environ.get('MIN_MN_V1J_AUDIT_FIXTURE')
        if not path:self.skipTest('optional local audit')
        doc=json.loads(Path(path).read_text(encoding='utf-8-sig'));q=review_queue(doc['reports'],C);self.assertEqual(q['candidate_count'],41);self.assertEqual(q['event_count'],22);self.assertEqual(q['publishable_count'],0);self.assertEqual(q['flag_counts']['conflict'],1);self.assertEqual(q['flag_counts']['outside_24h'],24);self.assertEqual(q['flag_counts']['unknown_assertion'],14);self.assertEqual(q['flag_counts']['unknown_publication_time'],41)
        self.assertEqual(len(next(x for x in q['events'] if x['event']=='company:DPM:results:2026')['sources']),2)
    def test_integration_contract(self):
        for f in ('morning_note_v1.py','morning_note_publish_v1b.py'):
            self.assertIn('editorial_v1j=True',Path(f).read_text(encoding='utf8'))
