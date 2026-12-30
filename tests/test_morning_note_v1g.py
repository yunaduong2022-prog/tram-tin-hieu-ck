import io,tempfile,unittest
from datetime import date
from pathlib import Path
from urllib.error import HTTPError
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
import morning_note_research_v1g as g
import morning_note_research_v1f as f
import morning_note_research_v1e as e
from test_morning_note_v1e import ROW, HTML, EMPTY
from test_morning_note_v1f import PDFROW,fixture
from test_morning_note_v1b import D,C

CODES={'PVD','PLX','OIL','BSR','DCM','DPM','FPT'}
def numeric(lines,**kw):return [x for x in g.extract(lines,'Fixture',codes=CODES,**kw) if x['kind']=='numeric']

class V1G(unittest.TestCase):
    def test_prose_multiple_metrics(self):
        x=numeric(['Vietcap dự báo doanh thu năm 2027 của PVD đạt 12.345 tỷ đồng, tăng 24% YoY.'])
        self.assertEqual([(a['value_text'],a['unit']) for a in x],[('12.345','tỷ đồng'),('24','%')]);self.assertTrue(all(a['symbol']=='PVD' and a['assertion']=='forecast' for a in x));self.assertEqual(x[1]['comparison_basis'],'YoY')
    def test_proposal_and_policy_no_ticker(self):
        x=numeric(['Đề xuất áp lại VAT 10% đối với xăng dầu từ năm 2027.'])
        self.assertEqual(x[0]['metric'],'VAT');self.assertEqual(x[0]['symbol'],'');self.assertEqual(x[0]['assertion'],'proposal');self.assertEqual(x[0]['value_text'],'10')
    def test_preliminary_reported_target(self):
        for text,expected in [('PVD: LNST sơ bộ năm 2026 giảm 24% YoY.','preliminary'),('PVD ghi nhận doanh thu năm 2026 đạt 100 tỷ đồng.','reported'),('Giá mục tiêu của PVD là 31.000 đồng/cp.','forecast'),('PVD đặt kế hoạch doanh thu năm 2027 đạt 100 tỷ đồng.','plan')]:
            self.assertEqual(numeric([text])[0]['assertion'],expected)
    def test_no_ambiguous_symbol_assignment(self):
        x=numeric(['PLX và OIL dự báo doanh thu đạt 12 tỷ đồng.'],report_title='PLX OIL');self.assertEqual(x[0]['symbol'],'');self.assertEqual(x[0]['mentioned_symbols'],['OIL','PLX'])
        x=numeric(['Doanh thu đạt 12 tỷ đồng.'],report_title='PLX');self.assertEqual(x[0]['symbol'],'');self.assertEqual(x[0]['report_symbols'],['PLX'])
    def test_line_wrap_and_no_page_merge(self):
        x=numeric(['PVD ghi nhận doanh thu năm 2026','đạt 12.345 tỷ đồng.'],page=2);self.assertEqual(x[0]['page'],2);self.assertEqual(len(x[0]['evidence_sha256']),64)
        self.assertFalse(numeric(['Doanh thu năm 2026','', '12.345 tỷ đồng'],page=1));self.assertFalse(numeric(['Doanh thu      2025      2026      2027','12 14 15'],page=1))
    def test_qualitative(self):
        x=g.extract(['Chi phí đầu vào tăng cao là rủi ro đối với PLX trong năm 2027.'],'Fixture',codes=CODES,page=3)
        self.assertTrue(any(a['metric']=='Rủi ro' and a['kind']=='qualitative' and a['page']==3 for a in x));self.assertTrue(all(a['review_state']=='unreviewed' for a in x))
    def test_html_body_and_publication_gate(self):
        h=HTML.replace('PVD: LNST trước lợi ích CĐTS sơ bộ năm 2026 giảm 24% YoY, phù hợp với kỳ vọng.','Vietcap dự báo doanh thu năm 2027 của PVD đạt 12.345 tỷ đồng.').replace('Quan điểm kỹ thuật: VN-Index có thể tăng.','Tỷ trọng cổ phiếu 60% và tỷ trọng tiền mặt 40%.')
        r=g.html_detail(h,ROW,CODES);self.assertEqual(r['content_state'],'read');self.assertTrue(r['research_candidates']);self.assertTrue(all(x['review_state']=='unreviewed' for x in r['research_candidates']));self.assertFalse(any(x.get('value_text')=='99' for x in r['research_candidates']));self.assertFalse(e.merge_verified(EMPTY,[r],C,CODES)['company']);self.assertTrue(e.eligible_refs([r],D)[0]['research_candidates'])
    def test_real_pdf_reader_hook_synthetic_pdf(self):
        # ASCII financial sentence with standard PDF font, not a live TCBS document.
        w=PdfWriter();p=w.add_blank_page(width=600,height=800);font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')});p[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):font})});stream=DecodedStreamObject();stream.set_data(b'BT /F1 12 Tf 40 750 Td (PLX revenue forecast 2027: 30 USD. Research fixture for testing.) Tj ET');p[NameObject('/Contents')]=w._add_object(stream);b=io.BytesIO();w.write(b)
        r=g.pdf_detail(b.getvalue(),PDFROW,CODES);self.assertEqual(r['text_pages'],1);self.assertTrue(r['research_candidates']);self.assertEqual(r['research_candidates'][0]['page'],1);self.assertNotIn('published_at',r)
    def test_store_new_revision_and_metadata_preference(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'store.sqlite3';old=f.pdf_detail(fixture(),PDFROW);new={**old,'extractor_version':'v1g','research_candidates':numeric(['PLX: Doanh thu đạt 100 tỷ đồng.'],page=1),'primary_sectors':['Dầu khí'],'sectors':['Dầu khí','Hàng không']};f.store(path,[old,new,{**PDFROW,'content_state':'metadata','observations':[]}]);r=g.query(path,symbol='PLX');self.assertEqual(len(r),1);self.assertEqual(r[0]['extractor_version'],'v1g');self.assertTrue(r[0]['research_candidates']);self.assertFalse(g.query(path,sector='Hàng không'));path.unlink()
    def test_collect_health_and_prior_dates(self):
        html=f'<a href="{ROW["url"]}">{ROW["title"]}</a><a href="/trung-tam-phan-tich/future">Bản tin chứng khoán 29/12/2026 - future</a>'
        h=HTML.replace('PVD: LNST trước lợi ích CĐTS sơ bộ năm 2026 giảm 24% YoY, phù hợp với kỳ vọng.','Vietcap dự báo doanh thu năm 2027 của PVD đạt 12 tỷ đồng.')
        calls=[]
        def get(s,u):
            calls.append(u)
            if s=='Vietcap':return h if u==ROW['url'] else html
            raise HTTPError(u,404,'not found',None,None)
        rows,health=g.collect(D,get,codes=CODES);v=next(x for x in health if x['source']=='Vietcap');self.assertEqual(len(rows),1);self.assertGreater(v['numeric_candidates'],0);self.assertGreater(v['segments_examined'],0);self.assertTrue(v['unreviewed_only']);self.assertFalse(any('future' in u for u in calls))
    def test_local_sample_is_opt_in_and_not_stored(self):
        listing=f'<a href="{ROW["url"]}">{ROW["title"]}</a>'
        def get(s,u):
            if s=='Vietcap':return HTML if u==ROW['url'] else listing
            raise HTTPError(u,404,'not found',None,None)
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'db.sqlite3'
            rows,_=g.collect(D,get,warehouse=path,codes=CODES,sample_evidence=True)
            self.assertIn('local_diagnostic_sample',rows[0]);self.assertLessEqual(len(rows[0]['local_diagnostic_sample']['fragment'].split()),16)
            self.assertNotIn('local_diagnostic_sample',g.query(path)[0]);self.assertNotIn('local_diagnostic_sample',e.eligible_refs(rows,D)[0]);path.unlink()
            rows,_=g.collect(D,get,codes=CODES);self.assertNotIn('local_diagnostic_sample',rows[0])
if __name__=='__main__':unittest.main()
