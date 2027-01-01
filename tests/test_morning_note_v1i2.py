import io,tempfile,unittest
from datetime import date,datetime,time
from pathlib import Path
from urllib.error import HTTPError
from unittest.mock import patch
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject,NameObject,DecodedStreamObject
import morning_note_research_v1i2 as r
import morning_note_research_v1e as e
import morning_note_research_v1f as f
import morning_note_research_v1g as g
D=date(2026,12,30); P=date(2026,12,29)

def pdf(kind='Morning Brief',day='30/12/2026',identity='VPBankS',extra=''):
    w=PdfWriter();p=w.add_blank_page(width=600,height=800)
    font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
    p[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):font})})
    stream=DecodedStreamObject();stream.set_data(f'BT /F1 12 Tf 16 TL 40 750 Td ({kind}) Tj T* ({identity}) Tj T* ({day}) Tj T* (GDP forecast 2026: 5%.) Tj T* ({extra}) Tj ET'.encode('ascii'))
    p[NameObject('/Contents')]=w._add_object(stream);b=io.BytesIO();w.write(b);return b.getvalue()

class V1I2(unittest.TestCase):
    def test_exact_targets(self):
        urls=list(r.targets(D,P));self.assertEqual(len(urls),3);self.assertTrue(urls[0][2].endswith('2026.12.30.pdf'));self.assertTrue(urls[2][2].endswith('29.12.2026.pdf'));self.assertTrue(all(e.vp_url(x[2]) for x in urls));self.assertEqual(len(list(r.targets(D,None))),2)
    def test_previous_session_no_stale(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'index.csv';p.write_text('Mã,Ngày\nVNINDEX,28/12/2026\nVNINDEX,30/12/2026\n',encoding='utf8');self.assertIsNone(r.previous_session(D,p));p.write_text('Mã,Ngày\nVNINDEX,29/12/2026\nVNINDEX,30/12/2026\n',encoding='utf8');self.assertEqual(r.previous_session(D,p),P)
    def test_cover_date(self):
        self.assertEqual(r.cover_date(pdf(),'Morning Brief'),D)
        self.assertEqual(r.cover_date(pdf(day='2026.12.30'),'Morning Brief'),D)
        with self.assertRaises(ValueError):r.cover_date(pdf(identity='Other publisher'),'Morning Brief')
        with self.assertRaises(ValueError):r.cover_date(pdf(extra='29/12/2026'),'Morning Brief')
        with self.assertRaises(ValueError):r.cover_date(b'<html>Not PDF</html>','Morning Brief')
    def test_direct_read_and_no_auto_promotion(self):
        def get(s,u):return pdf('Daily Market Recap','29/12/2026') if 'Daily%20recap' in u else pdf()
        rows,a=r.direct_reports(D,P,get,lambda raw,row:g.pdf_detail(raw,row,set()))
        self.assertEqual(len(rows),2);self.assertEqual(len(a),2);self.assertTrue(all(x['issue_date_verified'] and x['reference_only'] and 'published_at' not in x for x in rows))
        self.assertEqual(len(e.eligible_refs(rows,D)),1);self.assertTrue(e.eligible_refs(rows,D)[0]['reference_only'])
        self.assertFalse(e.merge_verified({'world':[],'macro':[],'company':[]},rows,datetime.combine(D,time(7,30),e.VN),set())['company'])
    def test_wrong_day_and_blocked(self):
        rows,a=r.direct_reports(D,None,lambda s,u:pdf(day='29/12/2026'),f.pdf_detail)
        self.assertFalse(rows);self.assertEqual(len(a),2);self.assertTrue(all('mismatch' in x['detail'] for x in a))
        def blocked(s,u):raise HTTPError(u,403,'blocked',None,None)
        rows,a=r.direct_reports(D,P,blocked,f.pdf_detail);self.assertFalse(rows);self.assertEqual(len(a),1);self.assertEqual(a[0]['state'],'blocked')
    def test_listing_fallback(self):
        with patch('morning_note_research_v1f.previous_session',return_value=P):
            rows,health=f.collect(D,fetcher=lambda s,u:'<html></html>',pdf_fetcher=lambda s,u:pdf('Daily Market Recap','29/12/2026') if 'Daily%20recap' in u else pdf(),direct_pdf=True)
        vp=next(x for x in health if x['source']==e.VPBANKS);self.assertEqual(vp['detail_read'],2);self.assertEqual(len(vp['direct_pdf_attempts']),2);self.assertEqual(len(rows),2)
    def test_no_fallback_on_blocked_listing(self):
        def get(s,u):raise HTTPError(u,403,'blocked',None,None)
        def fail(s,u):self.fail('should not attempt PDF when provider listing blocked')
        rows,health=f.collect(D,fetcher=get,pdf_fetcher=fail,direct_pdf=True);self.assertFalse(rows);self.assertEqual(next(x for x in health if x['source']==e.VPBANKS)['state'],'blocked')
    def test_card_mbs_ssi(self):
        m='<div><h3><a href="/bao-cao-chien-luoc-thi-truong-tuan-28-12-2026/">Báo cáo Chiến lược thị trường tuần 28/12/2026</a></h3><span>28/12/2026</span><a href="/bao-cao-chien-luoc-thi-truong-tuan-28-12-2026/">Xem thêm</a></div>'
        self.assertEqual(len(r.dated_card_links(m,'MBS',r.MBS)),1)
        self.assertFalse(r.dated_card_links('<a href="https://evil.example/a">Bản tin thị trường 29/12/2026</a>','MBS',r.MBS))
        s='<div><h3><a href="/report-a">Bản tin sáng 29/12/2026</a></h3></div>'
        self.assertEqual(len(r.dated_card_links(s,'SSI Research',r.SSI)),1)
        self.assertFalse(r.dated_card_links(s+s.replace('29/12','28/12'),'SSI Research',r.SSI))
    def test_extractor_units_and_tags(self):
        self.assertFalse([x for x in g.extract(['PLX có sản lượng lên 1.578 tỷ đồng.'],'Fixture',codes={'PLX'}) if x['kind']=='numeric'])
        self.assertTrue([x for x in g.extract(['PLX ghi nhận sản lượng đạt 2 triệu tấn.'],'Fixture',codes={'PLX'}) if x['kind']=='numeric'])
        self.assertIn('Bất động sản',f.tags('BĐS dân cư: chọn lọc dự án')['sectors'])
        self.assertTrue([x for x in g.extract(['Tăng trưởng tín dụng đạt 15%.'],'Fixture') if x['metric']=='Tín dụng'])
    def test_other_research_never_auto_promoted(self):
        t=datetime.combine(D,time(7,0),e.VN);c=datetime.combine(D,time(7,30),e.VN)
        row=dict(source='MBS',url=r.MBS+'fixture',published_at=t.isoformat(),content_state='read',observations=[dict(symbol='FPT',title='test',summary='test')]);groups={'world':[],'macro':[],'company':[]}
        self.assertEqual(e.merge_verified(groups,[row],c,{'FPT'}),groups)

    def test_same_day_direct_report_excluded_from_saved_note(self):
        from morning_note_archive_v1b import snapshot
        at=datetime.combine(D,time(7,30),e.VN)
        reports=[dict(discovery='direct_pdf',report_date=str(D),publication_time_status='unknown'),dict(discovery='direct_pdf',report_date=str(P),publication_time_status='unknown')]
        saved=snapshot(D,at,{},P,[],{},'draft',at,reports)
        self.assertEqual(saved['research'],reports[1:])
