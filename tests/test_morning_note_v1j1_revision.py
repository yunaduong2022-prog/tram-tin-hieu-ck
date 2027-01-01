import copy, unittest
from datetime import datetime,date,timedelta
from unittest.mock import patch
from PIL import ImageDraw
from morning_note_revision_v1j1 import revise,applicable,ISSUE,SESSION,HOSE29,HNX
from morning_note_v1 import LABELS,render_html,signed_points
from morning_note_editor_v1d import market_narrative
from morning_note_editor_v1h import public_cautions,cautions,display_groups
from morning_note_export_v1b import export,share_text

C=datetime.fromisoformat('2026-12-30T07:30:00+07:00')
class Revision(unittest.TestCase):
    def fixture(self):
        q={c:dict(price=1571.66 if c=='VNINDEX' else 1000,change=.95,points=14.72,day=str(SESSION),source='Test') for c,_ in LABELS}
        f=[('Độ rộng HOSE','282 tăng · 212 giảm · 70 đứng giá','Test'),('Tự doanh HOSE','-31,8 tỷ','HOSE'),('GT giao dịch HOSE','14.232,0 tỷ','Người Quan Sát · thống kê VN-Index'),('GT khớp lệnh HOSE','10.231,4 tỷ','Người Quan Sát · thống kê VN-Index'),('Đối chiếu tổng GTGD','different','Test')]
        g={'world':[dict(title='Wall Street mất điểm',summary='Thị trường Mỹ giảm vào phiên đầu tuần.'),dict(title='Từ 50 bộ tài liệu ở sân bay Mỹ đến 4,5 tỷ USD',summary='Dominic Scriven đã gọi vốn cho Việt Nam.')],'macro':[dict(title='Dòng tiền quá yếu, cổ phiếu HNX chuyển sàn khó thay đổi cục diện điểm số',summary='Trong phiên được đề cập, đây là ngày đầu tiên chuyển sàn.',url=HNX)],'company':[]}
        return q,f,g
    def test_revise_immutable_scope(self):
        q,f,g=self.fixture();before=copy.deepcopy((q,f,g));a,b,c,ok=revise(ISSUE,SESSION,q,f,g,C)
        self.assertTrue(ok);self.assertEqual(before,(q,f,g));d={k:v for k,v,_ in b};self.assertEqual(d['GT giao dịch HOSE'],'14.313 tỷ');self.assertEqual(d['GT khớp lệnh HOSE'],'10.297 tỷ');self.assertEqual(d['GT thỏa thuận HOSE'],'4.016 tỷ');self.assertEqual(d['Khớp lệnh so phiên trước'],'-2,1%');self.assertNotIn('Đối chiếu tổng GTGD',d);self.assertIn('14.232,02',d['Phạm vi GTGD đối chiếu']);self.assertNotIn('Thanh khoản còn chênh nguồn',public_cautions(ISSUE,a,SESSION,b));self.assertEqual(a['^DJI']['price'],50455.94)
    def test_no_wrong_date_or_before_cutoff(self):
        q,f,g=self.fixture()
        for day,session,cut in [(ISSUE+timedelta(days=1),SESSION,C),(ISSUE,SESSION-timedelta(days=1),C),(ISSUE,SESSION,C-timedelta(seconds=1))]:
            self.assertFalse(revise(day,session,q,f,g,cut)[-1])
        q['VNINDEX']['price']=1500;self.assertFalse(applicable(ISSUE,SESSION,q,C))
    def test_text_and_footer_all_outputs(self):
        q,f,g=self.fixture();q,f,g,_=revise(ISSUE,SESSION,q,f,g,C)
        status='Bản nháp chưa duyệt';h=render_html(ISSUE,q,SESSION,f,g,status=status);t=share_text(ISSUE,q,SESSION,f,g,status);seen=[];orig=ImageDraw.ImageDraw.text
        def spy(draw,xy,text,*args,**kw):
            seen.append(str(text));return orig(draw,xy,text,*args,**kw)
        with patch.object(ImageDraw.ImageDraw,'text',spy):png,pdf=export(ISSUE,q,SESSION,f,g,status)
        self.assertTrue(pdf.startswith(b'%PDF'));self.assertTrue(png.startswith(b'\x89PNG'));image=' '.join(seen)
        for s in (h,t,image):
            self.assertIn('giảm phiên thứ hai liên tiếp',s);self.assertIn('3.540,74',s);self.assertNotIn('Dominic Scriven',s);self.assertNotIn('Trong phiên được đề cập',s);self.assertIn('Nguồn: Tổng hợp.',s);self.assertNotIn('Bản tin chưa duyệt',s);self.assertNotIn('Thanh khoản còn chênh nguồn',s);self.assertIn('554',s);self.assertIn('14.313',s)
        self.assertIn('+14,72 điểm',h);self.assertIn('+14,72 điểm',image)
        self.assertIn('282 mã tăng, 212 mã giảm',market_narrative(f))
    def test_unknown_liquidity_still_flagged(self):
        q,f,g=self.fixture();self.assertIn('Thanh khoản còn chênh nguồn',public_cautions(ISSUE,q,SESSION,f));self.assertIn('chênh lệch',cautions(ISSUE,q,SESSION,f))
    def test_signed_points(self):
        self.assertEqual(signed_points(14.72),'+14,72');self.assertEqual(signed_points(-16.2),'-16,20');self.assertEqual(signed_points(0),'0,00');self.assertEqual(signed_points(None),'—')
