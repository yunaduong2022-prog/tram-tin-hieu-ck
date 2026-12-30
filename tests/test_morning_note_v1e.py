import unittest,tempfile,json
from pathlib import Path
from datetime import date,datetime,timedelta
from urllib.error import HTTPError
from unittest.mock import patch
from morning_note_research_v1e import *
from test_morning_note_v1b import D,S,C
from morning_note_archive_v1b import snapshot,save_once,load
import morning_note_v1 as m

# Synthetic HTML matching the publicly observed Vietcap heading/bullet shape; not a live fetch.
TITLE='Bản tin chứng khoán 28/12/2026 - Thị trường hôm nay: PVD'
URL='https://www.vietcap.com.vn/trung-tam-phan-tich/test-28'
ROW=dict(source='Vietcap',title=TITLE,url=URL,report_date=str(S))
HTML=f'<html><head><meta property="article:published_time" content="2026-12-28T18:00:00+07:00"></head><body><main><h1>{TITLE}</h1><h3>28/12/2026</h3><ul><li>PVD: LNST trước lợi ích CĐTS sơ bộ năm 2026 giảm 24% YoY, phù hợp với kỳ vọng.</li><li>ABC: Dự báo LNST năm 2027 tăng 30% YoY</li></ul><p>Quan điểm kỹ thuật: VN-Index có thể tăng.</p><p>Powered by Froala Editor</p><p>ZZZ: LNST năm 2026 tăng 99% YoY</p></main></body></html>'
EMPTY={k:[] for k in ('world','macro','company')}

class V1E(unittest.TestCase):
    def test_detail_body_not_headline_or_future(self):
        r=detail(HTML,ROW,C);self.assertEqual(r['content_state'],'read');self.assertEqual(len(r['observations']),1)
        self.assertIn('sơ bộ năm 2026 giảm 24%',r['observations'][0]['summary']);self.assertEqual(r['observations'][0]['symbol'],'PVD')
        self.assertEqual(merge_verified(EMPTY,[r],C,{'PVD'})['company'][0]['source'],'Vietcap')
        future={**r,'published_at':'2026-12-29T08:00:00+07:00'};self.assertFalse(merge_verified(EMPTY,[future],C,{'PVD'})['company'])
        revised={**r,'modified_at':'2026-12-29T08:00:00+07:00'};self.assertFalse(merge_verified(EMPTY,[revised],C,{'PVD'})['company'])
    def test_no_timestamp_and_bad_article(self):
        r=detail(HTML.replace('2026-12-28T18:00:00+07:00','2026-12-28T18:00:00'),ROW,C)
        self.assertNotIn('published_at',r);self.assertTrue(r['observations']);self.assertFalse(merge_verified(EMPTY,[r],C,{'PVD'})['company'])
        self.assertEqual(detail('<h1>Đăng nhập</h1>',ROW,C)['content_state'],'empty')
        self.assertEqual(detail(HTML,dict(ROW,report_date='2026-12-27'),C)['content_state'],'empty')
    def test_403_isolated_and_no_retry(self):
        calls=[]
        def fetch(source,url):
            calls.append((source,url))
            if source=='TCBS Research':raise HTTPError(url,403,'Forbidden',None,None)
            if url==SOURCES['Vietcap']:return f'<a href="{URL}">{TITLE}</a><a href="/trung-tam-phan-tich/test-29">Bản tin chứng khoán 29/12/2026 - Future</a>'
            if url==URL:return HTML
            return '<p>Không có báo cáo</p>'
        rows,health=collect(D,fetch);h={x['source']:x for x in health};self.assertEqual(h['TCBS Research']['detail'],'HTTP 403');self.assertEqual(h['TCBS Research']['state'],'blocked')
        self.assertEqual(h['Vietcap']['detail_read'],1);self.assertEqual(h['Vietcap']['facts_found'],1);self.assertEqual(len(rows),1)
        self.assertEqual(sum(s=='TCBS Research' for s,u in calls),1);self.assertFalse(any('test-29' in u for s,u in calls))
    def test_public_adapters_and_host_gate(self):
        html='<a href="/reports/a">Bản tin thị trường 28/12/2026: Test</a><a href="https://bad.example/a">Bản tin thị trường 28/12/2026: Test</a>'
        self.assertEqual(len(listing(html,'SSI Research')),1);self.assertEqual(len(listing(html,'MBS')),1)
        self.assertFalse(valid_url('Vietcap','https://www.vietcap.com.vn:1234/a'));self.assertFalse(valid_url('Vietcap','http://www.vietcap.com.vn/a'))
    def test_dedupe_and_codes(self):
        r=detail(HTML,ROW,C);x=merge_verified(EMPTY,[r],C,{'PVD'});self.assertEqual(len(merge_verified(x,[r],C,{'PVD'})['company']),1)
        self.assertFalse(merge_verified(EMPTY,[r],C,{'FPT'})['company'])
    def test_manual_approval_cutoff_utf8(self):
        x=dict(source='TCBS Research',url='https://www.tcbs.com.vn/test',published_at='2026-12-29T06:00:00+07:00',group='macro',title='Ghi chú thử nghiệm',summary='Nội dung do biên tập viên kiểm chứng.',approved=True,rights_confirmed=True)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'notes.json';p.write_text(json.dumps([x,{**x,'approved':False},{**x,'rights_confirmed':False},{**x,'published_at':'2026-12-29T08:00:00+07:00'},{**x,'url':'https://bad.example/a'}],ensure_ascii=False),encoding='utf-8')
            rows=manual_notes(p,C,set());self.assertEqual(len(rows),1);self.assertEqual(merge_verified(EMPTY,[],C,set(),rows)['macro'][0]['title'],x['title'])
    def test_snapshot_preserves_details_and_old_rows(self):
        q={c:dict(price=1000,change=0,points=0,day=str(S),source='TEST') for c,_ in m.LABELS};r=detail(HTML,ROW,C)
        with tempfile.TemporaryDirectory() as td:
            save_once(td,snapshot(D,C,q,S,[],EMPTY,'TEST',C,[r],[]));saved=load(td,D,C);self.assertEqual(saved['research'][0]['observations'],r['observations']);self.assertEqual(saved['research'][0]['published_at'],r['published_at'])
    def test_ui_uses_detail_results(self):
        src=(m.ROOT/'morning_note_v1.py').read_text(encoding='utf-8');self.assertIn('research,research_health=research_cached(day)',src);self.assertIn('merge_verified(groups,research,cutoff',src)

if __name__=='__main__':unittest.main()
