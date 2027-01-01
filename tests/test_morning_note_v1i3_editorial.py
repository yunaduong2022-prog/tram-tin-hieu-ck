import unittest,io
from datetime import date,datetime,time
from pathlib import Path
from hashlib import sha256
import morning_note_editorial_v1i3 as ed
import morning_note_research_v1g as g
import morning_note_research_v1e as e

class EditorialV1I3(unittest.TestCase):
    def parse(self,*lines,codes=()):return ed.candidates([(1,1,list(lines))],codes)[0]
    def test_wrapped_macro_and_period(self):
        xs=self.parse('Lãi suất liên ngân hàng qua đêm','giảm còn 1,3%.')
        self.assertEqual(len(xs),1);self.assertEqual(xs[0]['group'],'macro');self.assertEqual(xs[0]['value_text'],'1,3');self.assertEqual(xs[0]['relationship'],'giảm còn');self.assertEqual(xs[0]['review_state'],'unreviewed')
    def test_world_market_and_company(self):
        xs=self.parse('Dow Jones giảm 57 điểm.','Khối ngoại mua ròng 556,6 tỷ đồng.','QNS: LNTT năm 2026 ước tăng 17,6%.',codes={'QNS'})
        self.assertEqual({x['group'] for x in xs},{'world','market','company'});c=next(x for x in xs if x['group']=='company');self.assertEqual(c['symbol'],'QNS');self.assertEqual(c['assertion'],'forecast');self.assertEqual(c['period'],'năm 2026')
    def test_no_cross_blocks(self):
        self.assertFalse(ed.candidates([(1,1,['Lãi suất qua đêm']),(1,2,['giảm còn 1,3%.'])])[0])
    def test_table_not_joined(self):
        self.assertFalse(self.parse('Lãi suất qua đêm','2026     1,3%     2027','giảm còn 9%.'))
    def test_wrong_units_and_ambiguous_ticker(self):
        self.assertFalse(self.parse('Lãi suất qua đêm giảm còn 5 tỷ đồng.','QNS và DCM: LNTT tăng 8%.',codes={'QNS','DCM'}))
    def test_no_nearby_value(self):
        self.assertEqual([x['metric'] for x in self.parse('Lãi suất qua đêm được bàn luận trong báo cáo; GDP tăng 5%.')],['GDP'])
    def test_conditions(self):
        c=self.parse('Nếu GDP tăng 5%, thị trường có thể phục hồi.')[0];self.assertEqual(c['assertion'],'forecast')
        c=self.parse('Mỹ đề xuất gia hạn thuế VAT.')[0];self.assertEqual(c['assertion'],'proposal')
    def test_no_sign_conflict(self):self.assertFalse(self.parse('Khối ngoại mua ròng -20 tỷ đồng.'))
    def test_qualitative_and_dedup(self):
        xs=self.parse('Fed giữ nguyên lãi suất.','Fed giữ nguyên lãi suất.');self.assertEqual(len(xs),1);self.assertEqual(xs[0]['kind'],'qualitative')
    def test_geometry_gaps(self):
        block={'lines':[{'dir':(1,0),'bbox':(0,0,190,10),'spans':[{'text':'Dow Jones giảm','bbox':(0,0,60,10),'size':10},{'text':'57 điểm','bbox':(140,0,190,10),'size':10}]}]}
        self.assertEqual(list(ed._lines(block)),[''])
    def test_pdf_integration_and_cutoff(self):
        from test_morning_note_v1i2 import pdf
        raw=pdf(extra='Dow Jones fell 57 points.')
        # This fixture uses Vietnamese units in other tests; English fixture verifies PDF hook and provenance.
        row=dict(source=e.VPBANKS,title='VPBankS Morning Brief 30/12/2026',url='https://s3.vpbanks.com.vn/vpbanks/trung-tam-phan-tich/Morning%20Brief/Morning%20brief_2026.12.30.pdf',report_date='2026-12-30',discovery='direct_pdf',issue_date_verified=True,publication_time_status='unknown',reference_only=True)
        r=g.pdf_detail(raw,row,set());self.assertEqual(r['editorial_revision'],'v1i3');self.assertGreater(r['editorial_diagnostics']['blocks'],0);self.assertNotIn('published_at',r);self.assertTrue(r['reference_only'])
        cutoff=datetime.combine(date(2026,12,30),time(7,30),e.VN);groups={'world':[],'macro':[],'company':[]};self.assertEqual(e.merge_verified(groups,[r],cutoff,set()),groups)
    def test_real_layout_generated_pdf(self):
        import fitz
        # Helvetica ASCII fixture with one explicit value, split across two lines in a block.
        with fitz.open() as doc:
            p=doc.new_page();p.insert_text((40,60),'GDP\ntang 5%.',fontsize=12)
            p.insert_text((320,60),'Dow Jones fell 2%.',fontsize=12)
            raw=doc.tobytes()
        xs,d=ed.candidates(ed.page_blocks(raw));self.assertEqual([x['metric'] for x in xs],['Dow Jones']);self.assertTrue(xs[0]['evidence_sha256']);self.assertEqual(xs[0]['page'],1)
