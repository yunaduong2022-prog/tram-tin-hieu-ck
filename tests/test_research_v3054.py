import sys,unittest,json,tempfile,importlib.util,io
from pathlib import Path
from datetime import date
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import research_quality_v3054 as Q
import research_collect_v3054 as C
import research_pipeline_v3054 as P
import research_dashboard_v3054 as D
import research_approval_v3054 as A
ASOF=date(2026,12,9);CODES={'DPG','LCG','PLX','GAS','MBB','ACB','BID','VCB','DTT','HRC','HPG','FPT','FRT'}
URL='https://acbs.com.vn/trung-tam-phan-tich/chi-tiet/dpg'
# Exact short target phrase from uploaded 3053 artifact; previous sentence is abbreviated.
PLX='Dự phóng cũ với giả định giá dầu. Giá mục tiêu đến năm 2027 là 42.400 đồng/cp (tiềm năng tăng giá 26%). Khuyến nghị: Mua.'
def record(**kw):return dict({'symbol':'DPG','broker':'ACBS','url':URL,'sha256':'old','report_date':'2026-11-13','target_vnd':None,'scoped':True,'quality':'candidate','evidence':[],'pdf_read':[]},**kw)
class Context(unittest.TestCase):
    def test_plx_exact_pattern(self):self.assertEqual(Q.target([PLX])[0],42400)
    def test_table(self):self.assertEqual(Q.target(['Giá mục tiêu (VND) 42.400 Giá hiện tại (VND) 33.500'])[0],42400)
    def test_conflicts(self):self.assertIsNone(Q.target(['Giá mục tiêu 42.400 đồng. Giá mục tiêu 43.000 đồng.'])[0])
    def test_no_unit(self):self.assertIsNone(Q.target(['Giá mục tiêu 42.4','Giá mục tiêu 42400'])[0])
    def test_old_price(self):self.assertIsNone(Q.target(['Giá mục tiêu cũ 42.400 đồng'])[0])
    def test_dpg_html(self):
        raw=b'<article><h1>Cau chuyen</h1></article>'
        raw='<article><h1>Câu chuyện đầu tư_DPG</h1><p>13/11/2026</p><p>Doanh thu đạt 870 tỷ đồng</p><p>LCG đã góp vốn lập công ty.</p><a href="/dpg.pdf">PDF</a></article>'.encode()
        r=C.html_candidate(raw,URL,'DPG',CODES,'acbs.com.vn',ASOF);self.assertFalse(r['scoped']);self.assertFalse(r['evidence']);self.assertTrue(r['pdf_links'])
    def test_terms_context(self):
        self.assertEqual(Q.classify('Doanh thu thuần (DTT) tăng. Giá HRC giảm.','HPG',CODES),'issuer');self.assertEqual(Q.classify('DTT công bố kết quả','HPG',CODES),'foreign')
    def test_peers_separate(self):
        p=C.pdf_text_candidate(['MBB - Research\nReport date: 04/12/2026\n\nMBB ghi nhận tăng tín dụng.','Bảng so sánh định giá ACB BID VCB P/B ROE 1.2 2.1 3.1'], 'MBB',ASOF,CODES,'ACBS');self.assertTrue(p['scoped']);self.assertTrue(p['peer_evidence']);self.assertFalse(any('ACB BID' in e['excerpt'] for e in p['evidence']))
    def test_foreign_page(self):
        p=C.pdf_text_candidate(['DPG - Research\nReport date: 04/12/2026\n\nDPG ghi nhận doanh thu 1854 tỷ.','Doanh thu 870 tỷ. LCG đã góp vốn.','Dòng tiền âm 79 tỷ.'], 'DPG',ASOF,CODES);self.assertTrue(p['scoped']);self.assertEqual([x['page'] for x in p['excluded_pages']],[2,3]);self.assertFalse(any('870' in e['excerpt'] for e in p['evidence']))
    def test_cover_bad(self):self.assertFalse(C.pdf_text_candidate(['LCG - Research\n\nDPG ghi nhận doanh thu.'],'DPG',ASOF,CODES)['scoped'])
    def test_pdf_target(self):
        p=C.pdf_text_candidate(['Hose: PLX\nReport date: 16/11/2026\nKhuyến nghị Mua\nGiá mục tiêu (VND) 42.400\nGiá hiện tại (VND) 33.500\n\n'+PLX],'PLX',ASOF,CODES);self.assertTrue(p['scoped']);self.assertEqual(p['target_vnd'],42400);self.assertEqual(p['report_date'],'2026-11-16');self.assertEqual(p['report_price_vnd'],33500)
    def test_legacy_dpg(self):
        r=record(evidence=[{'excerpt':'Doanh thu 870 tỷ'},{'excerpt':'LCG đã góp vốn'}],pdf_read=[{'scoped':True,'evidence':[{'excerpt':'DPG ghi nhận doanh thu 1854 tỷ'}]}]);Q.gate(r,CODES);self.assertFalse(r['scoped']);self.assertTrue(r['pdf_read'][0]['scoped'])
    def test_restore_target_from_evidence(self):
        r=record(symbol='PLX',evidence=[{'excerpt':PLX}],pdf_read=[{'scoped':True,'evidence':[{'excerpt':'Giá mục tiêu (VND) 42.400'}]}]);Q.gate(r,CODES);self.assertEqual(r['target_vnd'],42400);self.assertEqual(r['pdf_read'][0]['target_vnd'],42400);self.assertIsNone(r['pdf_read'][0].get('report_date'))
    def test_identity(self):
        a=record();b=record(sha256='new',url=URL+'?utm_source=x');h=Q.archive([a],[b]);self.assertEqual(len(h),1);self.assertEqual(len(h[0]['revisions']),2);self.assertFalse(h[0]['reviewed']);self.assertEqual(h[0]['sha256'],'new')
    def test_metadata_does_not_replace(self):
        a=record();b=record(sha256='new',quality='metadata_only',scoped=False);h=Q.archive([a],[b]);self.assertTrue(h[0]['scoped']);self.assertEqual(len(h[0]['revisions']),2)
    def test_disagreement(self):
        a=record(target_vnd=20000,pdf_read=[{'scoped':True,'target_vnd':30000,'evidence':[]}]);Q.gate(a,CODES);self.assertFalse(Q.review_rows([a]))
    def test_dashboard_escape(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);D.export(p,[record(title='<script>',reason='<script>',target_vnd=40000)],{});h=(p/'research_dashboard.html').read_text();self.assertIn('&lt;script&gt;',h);self.assertNotIn('<script>',h);self.assertIn('pending_review',(p/'target_review.csv').read_text(encoding='utf-8-sig'))
    def test_pipeline(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);prev=p/'old.json';prev.write_text(json.dumps([record()]),encoding='utf-8')
            def fake(root,out,selected,limit,pages,known=()):
                Q.atomic_json(out/'candidates.json',[record(sha256='new')]);Q.atomic_json(out/'audit.json',{});return True
            with patch.object(C.old,'universe',return_value=CODES),patch.object(C,'run',side_effect=fake):
                self.assertTrue(P.run(p,p/'out',prev,[],10,35,False,None));a=json.loads((p/'out/archive.json').read_text());self.assertEqual(len(a),1);self.assertEqual(len(a[0]['revisions']),2);self.assertTrue((p/'out/research_dashboard.html').exists())
    @unittest.skipUnless(importlib.util.find_spec('pypdf'),'pypdf installed in CI')
    def test_real_pdf_reader_synthetic(self):
        from pypdf import PdfWriter
        from pypdf.generic import NameObject,DictionaryObject,DecodedStreamObject
        w=PdfWriter();p=w.add_blank_page(400,400);font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')});p[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):w._add_object(font)})});st=DecodedStreamObject();st.set_data(b'BT /F1 12 Tf 20 300 Td (ACB - Research) Tj 0 -20 Td (Report date: 04/12/2026) Tj 0 -20 Td (Target price: 26300 VND) Tj ET');p[NameObject('/Contents')]=w._add_object(st);b=io.BytesIO();w.write(b);d=C.pdf_candidate(b.getvalue(),'ACB',ASOF,CODES);self.assertTrue(d['scoped']);self.assertEqual(d['target_vnd'],26300)

class Approval(unittest.TestCase):
    def test_explicit_local_approval(self):
        r=Q.archive([], [record(target_vnd=40000,target_evidence=['Giá mục tiêu 40.000 đồng'])])[0]
        decision=dict(report_id=r['report_id'],sha256=r['sha256'],url=r['url'],target_vnd=40000,report_date=r['report_date'],reviewer='Human',verified_original=True)
        a=A.prepare([r],[decision],ASOF);self.assertTrue(a['symbols']['DPG'][0]['reviewed']);self.assertNotEqual(a['status'],'published')
        for change in ({'verified_original':False},{'target_vnd':41000},{'report_date':'2027-01-01'}):
            with self.assertRaises(ValueError):A.prepare([r],[dict(decision,**change)],ASOF)
        with self.assertRaises(ValueError):A.prepare([dict(r,quality='metadata_only')],[decision],ASOF)
