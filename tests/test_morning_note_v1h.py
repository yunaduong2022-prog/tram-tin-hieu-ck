import io,unittest
from html.parser import HTMLParser
from PIL import Image
from test_morning_note_v1b import D,S,C
import morning_note_v1 as m
from morning_note_editor_v1h import clean_story,display_groups,source_line,cautions
from morning_note_export_v1b import export,share_text
import morning_note_research_v1g as g
import morning_note_research_v1e as e
from test_morning_note_v1e import ROW,HTML,EMPTY

class V1H(unittest.TestCase):
    def fixture(self):
        quotes={code:dict(price=1556.94,change=-1.03,points=-16.2,day=str(S),source='Yahoo Finance · giá ngày, tham khảo' if code.startswith('^') else 'Kho MIN') for code,_ in m.LABELS}
        facts=[('GT giao dịch HOSE','13.785,7 tỷ','CafeF · tổng GT theo nguồn'),('Khối ngoại HOSE','+176,9 tỷ','CafeF · chi tiết chưa khớp tổng')]
        groups={'world':[dict(title='Fed giữ lãi suất',summary='Góc nhìn từ nguồn tin: Fed có thể giảm lãi suất. (Xem bài gốc)',source='vnexpress.net',url='https://vnexpress.net/a',published_at=C.isoformat())],'macro':[],'company':[]}
        return quotes,facts,groups
    def test_old_snapshot_clean_no_mutation(self):
        q,f,groups=self.fixture();r=display_groups(groups)['world'][0];self.assertEqual(r['summary'],'Fed có thể giảm lãi suất.');self.assertIn('Góc nhìn từ nguồn tin',groups['world'][0]['summary']);self.assertEqual(r['source'],'vnexpress.net');self.assertEqual(r['url'],'https://vnexpress.net/a')
    def test_truncated_and_conditional(self):
        self.assertEqual(clean_story({'title':'Tin','summary':'Đã công bố kết quả. Phần còn lại bị cắt… (Xem bài gốc)'})['summary'],'Đã công bố kết quả.')
        self.assertEqual(clean_story({'title':'Tin','summary':'Chưa đủ dữ liệu...'})['summary'],'')
        self.assertTrue(clean_story({'title':'Tin','summary':'Chỉ cần 5% tiền gửi quay lại.'})['summary'].startswith('Kịch bản phân tích:'))
    def test_shared_source_once(self):
        q,f,groups=self.fixture();h=m.render_html(D,q,S,f,groups);t=share_text(D,q,S,f,groups,'RSS 5/5');self.assertEqual(h.count('Nguồn:'),1);self.assertEqual(t.count('Nguồn:'),1)
        for result in (h,t):
            self.assertNotIn('Góc nhìn từ nguồn tin',result);self.assertNotIn('Xem bài gốc',result);self.assertNotIn('RSS 5/5',result);self.assertNotIn('Bản tin chưa duyệt',result);self.assertIn('Nguồn: Tổng hợp.',result);self.assertNotIn('CafeF',result);self.assertNotIn('TCBS',result);self.assertEqual(result.count('13.785,7'),1)
        self.assertIn('CafeF',source_line(q,f,groups));self.assertIn('href="https://vnexpress.net/a"',h);self.assertIn('chưa đối soát',h);self.assertNotIn(C.isoformat(),h)
    def test_sources_missing_and_stale(self):
        q,f,groups=self.fixture();q['^DJI']['day']='2026-12-25';self.assertIn('2026-12-25',cautions(D,q,S,f));self.assertNotIn('TCBS',source_line(q,f,groups));self.assertNotIn('Yahoo Finance',source_line({'x':{'price':None,'source':'Yahoo Finance'}},[],{}))
    def test_export_png_pdf(self):
        q,f,groups=self.fixture();png,pdf=export(D,q,S,f,groups,'RSS 5/5');im=Image.open(io.BytesIO(png));self.assertEqual(im.width,1440);self.assertGreater(im.height,900);self.assertLess(im.height,7000);self.assertTrue(pdf.startswith(b'%PDF'))
    def test_company_priority(self):
        rows=[{'title':'PNJ giảm sàn'},{'title':'BSR công bố lợi nhuận'},{'title':'HAG đăng ký mua cổ phiếu của cổ đông lớn'}];out=display_groups({'company':[{**r,'summary':'Thông tin công bố trong báo cáo kiểm thử.'} for r in rows]})['company'];self.assertEqual(out[0]['title'],rows[1]['title'])
    def test_pdf_spacing_repair(self):
        for raw,wanted in [('NGÀNH X Ă NG D Ầ U · C Ậ P NH Ậ T CHÍNH SÁCH','NGÀNH XĂNG DẦU · CẬP NHẬT CHÍNH SÁCH'),('Kinh t ế t ă ng tr ư ở ng cao trong n ă m 2026','Kinh tế tăng trưởng cao trong năm 2026'),('VN-Index đ óng c ử a phiên 25/12 ở 1.573,14 đ i ể m','VN-Index đóng cửa phiên 25/12 ở 1.573,14 điểm')]:self.assertEqual(g.repair_pdf_line(raw),wanted)
        self.assertEqual(g.repair_pdf_line('Doanh thu    2025    2026'),'Doanh thu    2025    2026')
    def test_market_level_and_preliminary(self):
        x=g.extract(['VN-Index tăng nhẹ, đóng cửa ở 1.573,14 điểm.'],'Fixture');n=next(a for a in x if a['kind']=='numeric');self.assertEqual(n['direction'],'');self.assertEqual(n['relationship'],'mức đóng cửa')
        x=g.extract(['PVD: LNST trước lợi ích CĐTS sơ bộ năm 2026 giảm 24% YoY, phù hợp với kỳ vọng.'],'Fixture',codes={'PVD'});n=next(a for a in x if a['kind']=='numeric');self.assertEqual(n['assertion'],'preliminary');self.assertIn('cổ đông thiểu số',n['metric']);self.assertFalse(any(a['kind']=='qualitative' and a['metric']=='Triển vọng' for a in x))
    def test_location_and_metadata_gate(self):
        self.assertNotIn('HCM',g.symbols('Địa chỉ tại TP.HCM, Việt Nam.',{'HCM'}));self.assertIn('HCM',g.symbols('Cổ phiếu HCM',{'HCM'}))
        r=g.html_detail(HTML.replace('2026-12-28T18:00:00+07:00','2026-12-28T18:00:00'),ROW,{'PVD'});self.assertEqual(r['extractor_version'],'v1h');self.assertTrue(e.eligible_refs([r],D)[0]['research_candidates']);self.assertFalse(e.merge_verified(EMPTY,[r],C,{'PVD'})['company'])
if __name__=='__main__':unittest.main()
