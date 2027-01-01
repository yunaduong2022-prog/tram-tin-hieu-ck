import unittest
from datetime import date,datetime,time
from urllib.error import HTTPError
from morning_note_research_v1e import (VPBANKS, VPBANKS_BASE, vp_listing, vp_url, eligible_refs, merge_verified, vp_detail, VN)
import morning_note_research_v1f as f
import morning_note_research_v1g as g

D=date(2026,12,30)
C=datetime.combine(D,time(7,30),VN)
URL=VPBANKS_BASE+'/example-morning'
PDF='https://s3.vpbanks.com.vn/vpbanks/trung-tam-phan-tich/Morning%20Brief/example.pdf'
TITLE='Diễn biến thị trường thử nghiệm'
EMPTY={k:[] for k in ('world','macro','company')}

def card(day='30/12/2026',hour='07:00',url=URL,category='Morning Brief'):
    return f'<div><span>{hour} {day}</span><span>{category}</span><h3>{TITLE}</h3><a href="{url}">Xem báo cáo</a></div>'

def article(day='30/12/2026'):
    return f'<article><h1>{TITLE}</h1><span>Morning Brief</span><time>{day}</time><p>Tin chứng khoán thế giới: GDP tăng 2% trong năm 2026.</p><p>Tin vĩ mô trong nước: Lãi suất tăng lên 5%.</p><p>Xu hướng VN-Index ngắn hạn: thị trường phân hóa.</p><h2>Báo cáo liên quan</h2><p>GDP tăng 99%.</p></article>'

class VPBankS(unittest.TestCase):
    def test_listing_official_and_date(self):
        rows=vp_listing(card()+card(url='https://evil.example/report')+card(category='Phân tích ngành'))
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]['title'],TITLE)
        self.assertEqual(rows[0]['report_date'],str(D));self.assertTrue(rows[0]['listing_published_at'].endswith('+07:00'))
        self.assertFalse(vp_url('https://s3.vpbanks.com.vn/other/test.pdf'))
        self.assertFalse(vp_url('https://www.vpbanks.com.vn.evil.example/trung-tam-phan-tich/a'))
    def test_cutoff_and_no_stale_substitution(self):
        self.assertEqual(len(eligible_refs(vp_listing(card()),D)),1)
        self.assertFalse(eligible_refs(vp_listing(card(hour='07:31')),D))
        self.assertFalse(eligible_refs(vp_listing(card(hour='')),D))
        self.assertFalse(eligible_refs(vp_listing(card(day='31/12/2026')),D))
        self.assertEqual(len(eligible_refs(vp_listing(card(day='29/12/2026',hour='')),D)),1)
    def test_ambiguous_cards_rejected(self):
        html=card().replace('</div>','<span>29/12/2026</span></div>')
        self.assertFalse(vp_listing(html))
    def test_read_body_and_exclude_related(self):
        row=vp_listing(card())[0];seen=[]
        r=vp_detail(article(),row,C,body_hook=seen.extend)
        self.assertEqual(r['content_state'],'read');self.assertEqual(len(seen),3)
        self.assertFalse(any('99%' in x for x in seen));self.assertEqual(r['observations'],[])
        self.assertEqual(vp_detail(article('29/12/2026'),row,C)['content_state'],'empty')
    def test_collect_and_no_automatic_promotion(self):
        def get(source,url):
            if source==VPBANKS:return article() if url==URL else card()
            raise HTTPError(url,403,'blocked',None,None)
        rows,health=g.collect(D,fetcher=get,codes=set())
        h=next(x for x in health if x['source']==VPBANKS)
        self.assertEqual(h['state'],'ok');self.assertEqual(h['detail_read'],1);self.assertEqual(len(rows),1)
        self.assertTrue(h['unreviewed_only']);self.assertEqual(merge_verified(EMPTY,rows,C,set()),EMPTY)
        # even incorrectly supplied legacy observations cannot auto-promote VPBankS
        r={**rows[0],'published_at':C.isoformat(),'observations':[dict(symbol='FPT',title='test',summary='test')]}
        self.assertEqual(merge_verified(EMPTY,[r],C,{'FPT'}),EMPTY)
    def test_pdf_listing_and_time_survives_reader(self):
        from test_morning_note_v1f import fixture
        def get(source,url):
            return card(url=PDF) if source==VPBANKS else ''
        rows,health=f.collect(D,fetcher=get,pdf_fetcher=lambda s,u:fixture())
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]['document_type'],'pdf')
        self.assertEqual(len(eligible_refs(rows,D)),1)
    def test_blocked_isolated(self):
        def get(source,url):
            if source==VPBANKS:raise HTTPError(url,403,'blocked',None,None)
            return ''
        rows,health=f.collect(D,fetcher=get)
        self.assertFalse(rows);self.assertEqual(next(x for x in health if x['source']==VPBANKS)['state'],'blocked')
