import sys,unittest,tempfile,json,io,importlib.util
from pathlib import Path
from datetime import date
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import research_collect_v3052 as C
import research_intelligence_v3052 as I
import research_data_v301 as R
import research_review_v3052 as Q
import research_ai_v3052 as A
from watchlist import GROUPS
D=date(2026,12,9);URL='https://www.dsc.com.vn/bao-cao-phan-tich/acb';CODES={'ACB','VCB','VRE','TLG','VHM','MBB'}
def html(s,code='ACB',domain='dsc.com.vn'):
    return C.html_candidate(s.encode(),URL,code,CODES,domain,D)
class Test3052(unittest.TestCase):
    def test_dsc_contamination(self):
        d=html('<h1>ACB (Q3/2026): Update</h1><div>04/12/2026</div><p>Giá mục tiêu: 26.300 VND/CP.</p><p>Nợ xấu tăng 0,2 điểm phần trăm.</p><h2>Báo cáo Phân tích doanh nghiệpMới nhất</h2><p>VCB Giá mục tiêu: 64.000 VND/CP.</p>')
        self.assertTrue(d['scoped']);self.assertEqual(d['target_vnd'],26300);self.assertEqual(d['report_date'],'2026-12-04');self.assertNotIn('64.000',str(d))
    def test_future_event_not_publish_date(self):
        d=html('<h1>TLG - thay đổi từ 01/01/2027</h1><h3>07/12/2026</h3><p>Thay đổi có hiệu lực 01/01/2027.</p><footer>29/07/2008</footer>', 'TLG');self.assertEqual(d['report_date'],'2026-12-07')
    def test_no_scope(self):
        for s in ('<p>ACB Giá mục tiêu 26300 VND</p>','<h1>VCB - update</h1><p>04/12/2026</p><footer/>','<h1>ACB - update</h1><p>04/12/2026</p>'):
            self.assertFalse(html(s)['scoped'])
    def test_ambiguous_target(self):
        d=html('<article><h1>ACB - update</h1><p>04/12/2026</p><p>Giá mục tiêu 23.000 VND; giá mục tiêu 26.300 VND</p></article>');self.assertIsNone(d['target_vnd'])
    def test_no_date_no_target(self):
        d=html('<article><h1>ACB - update</h1><p>Giá mục tiêu 26.300 VND</p></article>');self.assertIsNone(d['target_vnd'])
    def test_acbs_and_pdf_link(self):
        self.assertEqual(C.ticker('Cập nhật MBB – MUA',CODES),'MBB')
        d=html('<h1>Cập nhật MBB – MUA</h1><p>19/11/2026 - 10:51:06 Sáng</p><a href="https://acbs.com.vn/files/a.pdf">Tải xuống</a><a href="https://evil.test/a.pdf">PDF</a><p>Giá mục tiêu 1 năm là 24.700 đồng/cp.</p><h3>Báo cáo liên quan</h3><a href="https://acbs.com.vn/b.pdf">Tải xuống</a>', 'MBB','acbs.com.vn');self.assertEqual(d['pdf_links'],['https://acbs.com.vn/files/a.pdf']);self.assertEqual(d['report_date'],'2026-11-19');self.assertEqual(d['target_vnd'],24700)
    def test_sectors(self):
        self.assertEqual(I.group_for('VRE',GROUPS),'BĐS cho thuê bán lẻ');self.assertEqual(I.group_for('VHM',GROUPS),'Nhà ở – đô thị')
        g,s,f=I.make_sections('VRE',GROUPS,R.research_notes('VRE',asof=D),asof=D)
        self.assertTrue(any(x['kind']=='FA' for xs in s['risks'].values() for x in xs));self.assertTrue(any('113,1' in x['text'] for xs in s['watch'].values() for x in xs));self.assertTrue(any('88,8%' in x['text'] for xs in s['thesis'].values() for x in xs))
    def test_vhm_facts_not_invented(self):
        _,s,_=I.make_sections('VHM',GROUPS,R.research_notes('VHM',asof=D),asof=D);self.assertTrue(any('125.460,7' in x['text'] for xs in s['watch'].values() for x in xs));self.assertFalse(s['thesis'])
    def test_target_history(self):
        ts=[dict(broker='A',date='2026-10-01',target_vnd=20000),dict(broker='A',date='2026-11-01',target_vnd=22000),dict(broker='B',date='2026-11-01',target_vnd=33000)];r=I.target_history(ts,D);self.assertEqual(r[1]['Thay đổi (%)'],10);self.assertIsNone(r[2]['Thay đổi (%)'])
    def test_packet_never_approves(self):
        rows=[dict(symbol='ACB',broker='DSC',url=URL,sha256='a',scoped=True,reviewed=False,status='pending_review',evidence=[])];p=Q.packet(rows);self.assertEqual(p['symbols']['ACB'][0]['status'],'pending_review');self.assertFalse(rows[0]['reviewed'])
    def test_ai_draft(self):
        doc={'id':'ACB-1','report_date':'2026-12-04','broker':'DSC','evidence':[{'topics':['Ngân hàng'],'excerpt':'Nợ xấu tăng.'}]}
        def fake(body):
            self.assertFalse(body['store']);self.assertNotIn('tools',body)
            return {'status':'completed','output':[{'type':'message','content':[{'type':'output_text','text':json.dumps({'items':[{'category':'risk','text':'Nợ xấu tăng.','evidence_ids':['ACB-1:0']}]})}]}]}
        self.assertFalse(A.draft('ACB',[doc],'not-a-key','mock',fake)['reviewed'])
        with self.assertRaises(ValueError): A.validate({'items':[{'category':'risk','text':'X','evidence_ids':['VCB-1:0']}]},{'ACB-1:0'})
    def test_source_filter_and_audit(self):
        src=('DSC','https://www.dsc.com.vn/bao-cao-phan-tich','dsc.com.vn','/bao-cao-phan-tich/')
        index=b'<a href="/bao-cao-phan-tich/acb">ACB - Test</a><a href="/bao-cao-phan-tich/vcb">VCB - Test</a>'
        report='<article><h1>ACB - Test</h1><p>04/12/2026</p><p>Giá mục tiêu 26.300 VND</p></article>'.encode()
        with tempfile.TemporaryDirectory() as t,patch.object(C,'SOURCES',(src,)),patch.object(C,'reviewed_seeds',return_value=[]),patch.object(C,'fetch',side_effect=[(index,'text/html',src[1]),(report,'text/html',URL)]),patch.object(C.time,'sleep'):
            self.assertTrue(C.run(ROOT/'data',Path(t),['ACB']));d=json.loads((Path(t)/'candidates.json').read_text());self.assertEqual(len(d),1);self.assertFalse(d[0]['reviewed'])
    @unittest.skipUnless(importlib.util.find_spec('pypdf'),'PDF dependency installed in CI')
    def test_pdf(self):
        # Small valid PDF using the same text operators as a text-based broker PDF.
        from pypdf import PdfWriter
        from pypdf.generic import NameObject,DictionaryObject,DecodedStreamObject
        w=PdfWriter();p=w.add_blank_page(400,400);font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')});p[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):w._add_object(font)})});st=DecodedStreamObject();st.set_data(b'BT /F1 12 Tf 20 300 Td (ACB - Research) Tj 0 -20 Td (04/12/2026) Tj 0 -20 Td (Target price: 26300 VND) Tj ET');p[NameObject('/Contents')]=w._add_object(st);b=io.BytesIO();w.write(b);d=C.pdf_candidate(b.getvalue(),'ACB',D);self.assertTrue(d['scoped']);self.assertEqual(d['target_vnd'],26300);self.assertFalse(C.pdf_candidate(b.getvalue(),'VRE',D)['scoped'])
if __name__=='__main__':unittest.main()
