import sys,unittest,tempfile,json,io,importlib.util
from pathlib import Path
from datetime import date
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import research_collect_v3053 as C
import research_quality_v3053 as Q
import research_alphastock_v3053 as A
import research_pipeline_v3053 as P
D=date(2026,12,9);CODES={'DPG','LCG','PLX','GAS','VRE','ACB','KDH'}
URL='https://acbs.com.vn/trung-tam-phan-tich/chi-tiet/dpg'
def html(s,code):return C.html_candidate(s.encode(),URL,code,CODES,'acbs.com.vn',D)
def doc(**kw):return dict(dict(symbol='DPG',broker='ACBS',url=URL,sha256='abc',scoped=True,reviewed=False,status='pending_review',report_date='2026-11-13',target_vnd=None,evidence=[],pdf_read=[]),**kw)
class Quality(unittest.TestCase):
    def test_dpg_lcg_whole_html_quarantine(self):
        x=html('<article><h1>Câu chuyện đầu tư_DPG</h1><p>13/11/2026</p><p>Doanh thu thuần Q3/2026 đạt 870 tỷ đồng (+54% svck).</p><p>LCG đã góp 51% vốn lập công ty mới.</p><a href="/dpg.pdf">PDF</a></article>','DPG')
        self.assertFalse(x['scoped']);self.assertEqual(x['evidence'],[]);self.assertEqual(len(x['pdf_links']),1)
    def test_legacy_and_independent_pdf(self):
        r=doc(evidence=[{'excerpt':'Doanh thu 870 tỷ đồng'},{'excerpt':'LCG tài trợ vốn lưu động'}],pdf_read=[dict(scoped=True,url=URL+'.pdf',sha256='def',evidence=[{'excerpt':'DPG doanh thu 1.854 tỷ đồng'}])]);Q.gate(r,CODES);self.assertFalse(r['scoped']);self.assertEqual(len(Q.review_rows([r])),1);self.assertEqual(Q.review_rows([r])[0]['sha256'],'def')
    def test_target_horizon(self):
        for c,n in [('PLX',42400),('GAS',99800)]:
            x=html(f'<article><h1>{c} - cập nhật</h1><p>13/11/2026</p><p>Giá mục tiêu đến năm 2027 là {n:,} đồng/cp.</p></article>',c);self.assertEqual(x['target_vnd'],n)
        self.assertIsNone(Q.target(['Giá mục tiêu 42.400 đồng; giá mục tiêu 45.000 đồng'])[0]);self.assertIsNone(Q.target(['Giá mục tiêu 42.4'])[0])
    def test_conflict_and_missing(self):
        r=doc(target_vnd=30000,pdf_read=[dict(scoped=True,target_vnd=31000,evidence=[])]);Q.gate(r,CODES);self.assertFalse(Q.review_rows([r]));self.assertIsNone(r['target_vnd'])
        r=doc(target_vnd=30000,pdf_read=[dict(scoped=True,target_vnd=None,evidence=[])]);Q.gate(r,CODES);self.assertTrue(r['scoped'])
    def test_paragraphs(self):
        self.assertIn('Doanh thu tăng nhờ sản lượng.',Q.paragraphs('Doanh thu tăng nhờ\nsản lượng.\n\nRủi ro lãi suất.'));self.assertEqual(Q.kind('Dự kiến tăng doanh thu'),'forecast_or_mixed')
    def test_broker_label_not_other_ticker(self):
        self.assertEqual(Q.other_symbols("DSC dự kiến tại TP.HCM", "VRE", {"DSC","HCM","VRE"}, "DSC"),[])
    def test_archive(self):
        a=doc();b=doc(sha256='def');self.assertEqual(len(Q.archive([a],[a,b])),2);self.assertEqual(len(Q.archive([a],[])),1)
    def test_alpha_table(self):
        raw='<table><tr><th>Mã</th><th>CTCK</th><th>Ngày báo cáo</th><th>Giá mục tiêu (đ)</th><th>Khuyến nghị</th><th>Báo cáo gốc</th></tr><tr><td>VRE</td><td>Vietcap</td><td>09/12/2026</td><td>33.300</td><td>Mua</td><td><a href="https://example.test/vre.pdf">PDF</a></td></tr></table>'.encode();r=A.normalize(A.table_rows(raw)[0],CODES,D);self.assertEqual(r['target_vnd'],33300);self.assertFalse(r['reviewed']);self.assertFalse(Q.review_rows([Q.gate(r,CODES)]));self.assertEqual(A.table_rows(b'<h1>Landing</h1>'),[])
    def test_alpha_strict(self):
        r=dict(symbol='VRE',broker='DSC',date='2026-12-09',target_vnd='33.300',url='https://example.test/a.pdf')
        for k,v in [('symbol','XXX'),('broker','Unknown'),('date','2027-01-01'),('target_vnd','33.3'),('url','javascript:bad')]:
            with self.assertRaises(ValueError):A.normalize(dict(r,**{k:v}),CODES,D)
        with patch.object(A.C,'fetch') as f:
            rows,a=A.collect(CODES,D);self.assertFalse(rows);f.assert_not_called()
    def test_pipeline(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);prev=p/'old.json';prev.write_text(json.dumps([doc(evidence=[{'excerpt':'LCG tài trợ vốn'}])]),encoding='utf-8')
            def fake(root,out,selected,limit,pages):
                Q.atomic_json(out/'candidates.json',[doc(sha256='new')]);Q.atomic_json(out/'audit.json',{});return True
            with patch.object(C.old,'universe',return_value=CODES),patch.object(C,'run',side_effect=fake):
                self.assertTrue(P.run(p,p/'out',prev,[],6,20,False,None));a=json.loads((p/'out/archive.json').read_text());self.assertEqual(len(a),2);self.assertFalse(a[0]['scoped']);self.assertTrue(a[1]['scoped'])
    @unittest.skipUnless(importlib.util.find_spec('pypdf'),'pypdf installed in CI')
    def test_pdf_cover(self):
        from pypdf import PdfWriter
        from pypdf.generic import NameObject,DictionaryObject,DecodedStreamObject
        w=PdfWriter();p=w.add_blank_page(400,400);font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')});p[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):w._add_object(font)})});st=DecodedStreamObject();st.set_data(b'BT /F1 12 Tf 20 300 Td (ACB - Research) Tj 0 -20 Td (Report date: 04/12/2026) Tj 0 -20 Td (Target price: 26300 VND) Tj ET');p[NameObject('/Contents')]=w._add_object(st);b=io.BytesIO();w.write(b);d=C.pdf_candidate(b.getvalue(),'ACB',D,CODES);self.assertTrue(d['scoped']);self.assertEqual(d['target_vnd'],26300)
if __name__=='__main__':unittest.main()
