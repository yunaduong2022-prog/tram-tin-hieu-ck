import copy,io,unittest
from datetime import timedelta
from html.parser import HTMLParser
from PIL import Image
from pypdf import PdfReader
from test_morning_note_v1b import D,S,C,row
import test_morning_note_v1b as fixtures
import morning_note_v1 as m
from morning_note_editor_v1d import market_narrative
from morning_note_editor_v1h import display_groups,public_cautions,cautions,source_line,public_backfill,lead_heading
from morning_note_news_v1b import rank
from morning_note_export_v1b import export,share_text

class V1H4(unittest.TestCase):
    def test_market_comparisons_inline(self):
        facts=[('GT giao dịch HOSE','13.802,0 tỷ','Test'),('GT khớp lệnh HOSE','10.405,0 tỷ','Test'),('GT thỏa thuận HOSE','3.397,0 tỷ','Test'),('Tỷ trọng thỏa thuận','24,6%','Test'),('Khớp lệnh so phiên trước','+14,0%','Test'),('Khớp lệnh so TB20','-5,0%','Test')]
        text=market_narrative(facts)
        self.assertIn('10.405,0 tỷ đồng (+14,0% so với phiên trước; -5,0% so TB20) và thỏa thuận',text)
        self.assertNotIn('Giá trị khớp lệnh:',text)
        self.assertEqual(text.count('+14,0%'),1)
        self.assertNotIn('TB20',market_narrative(facts[:-1]))
        self.assertIn('chưa xác minh cơ cấu',market_narrative([facts[0],facts[1]]))

    def test_cross_section_dedup_and_replacement(self):
        macro=dict(title='HOSE tiếp nhận 299 mã chuyển từ HNX',summary='Sau đợt chuyển sàn, HOSE có 712 mã cổ phiếu.',source='TTXVN',url='https://example.org/m')
        def company(title,code,source='Test'):
            return dict(title=title,summary='Thông tin công bố trong báo cáo kiểm thử.',symbol=code,source=source,url='https://example.org/'+code)
        groups={'macro':[macro],'company':[company('BSR công bố lợi nhuận','BSR'),company('Sunshine Group vào bảng Prime Board','KSF','Sunshine source'),company('DSE vào Bảng Chính','DSE'),company('FPT công bố dự án mới','FPT'),company('HAG đăng ký mua cổ phiếu','HAG'),company('PNJ tăng trần','PNJ')]}
        old=copy.deepcopy(groups); result=display_groups(groups)
        self.assertEqual([x['symbol'] for x in result['company']],['BSR','FPT','HAG','PNJ'])
        self.assertEqual(groups,old)
        self.assertNotIn('Sunshine source',source_line({},[],result))
        self.assertEqual(result,display_groups(result))
        # In absence of a macro representative, retain one company listing story.
        g=display_groups({'company':groups['company'][:3]})
        self.assertEqual(len(g['company']),2)

    def test_rank_refills_before_limit(self):
        inputs=[row('HOSE tiếp nhận 299 mã chuyển từ HNX',desc='HOSE có 712 mã cổ phiếu niêm yết.'),row('Sunshine Group vào bảng Prime Board của HOSE',desc='Cổ phiếu KSF chuyển sàn trong phiên giao dịch.'),row('DSE vào Prime Board của HOSE',desc='Cổ phiếu DSE chuyển sang bảng chính.'),row('FPT công bố lợi nhuận'),row('HAG đăng ký mua cổ phiếu'),row('PNJ công bố doanh thu'),row('BSR công bố kết quả kinh doanh')]
        g=rank(inputs,C,{'KSF','DSE','FPT','HAG','PNJ','BSR'})
        self.assertEqual(len(g['macro']),1)
        self.assertEqual({r['symbol'] for r in g['company']},{'FPT','HAG','PNJ','BSR'})

    def test_kpi_visible_once_and_original_link(self):
        groups,_=public_backfill({},D,C)
        h=m.render_html(D,{},S,[],groups)
        class Text(HTMLParser):
            def __init__(self):super().__init__();self.visible=[];self.style=False
            def handle_starttag(self,tag,attrs):
                if tag=='style':self.style=True
            def handle_endtag(self,tag):
                if tag=='style':self.style=False
            def handle_data(self,data):
                if not self.style:self.visible.append(data)
        p=Text();p.feed(h);t=' '.join(p.visible)
        self.assertEqual(t.count('LNTT +375%'),1)
        self.assertNotIn('BSR: LNTT ước năm 2026 tăng 375%',t)
        self.assertIn('28.500 tỷ đồng',t)
        self.assertIn(groups['company'][0]['url'],h)
        self.assertIn('Ước tính · 2026',t)
        png,pdf=export(D,{},S,[],groups,'Bản phục dựng')
        self.assertEqual(Image.open(io.BytesIO(png)).width,1440)
        self.assertEqual(len(PdfReader(io.BytesIO(pdf)).pages),1)

    def test_distinct_headline_preserved(self):
        self.assertEqual(lead_heading({"title":"BSR: LNTT ước năm 2026 tăng 375%","symbol":"BSR"}), "")
        title="BSR: LNTT ước năm 2026 tăng 375%, sản lượng lập kỷ lục"
        self.assertEqual(lead_heading({"title":title,"symbol":"BSR"}),title)
        self.assertIn("quý",lead_heading({"title":"LNTT quý 4 tăng 20%"}))

    def test_compact_footer_and_stale_session(self):
        q,g=fixtures.V1B().fixture();f=m.market(S,1556.94)
        h=m.render_html(D,q,S,f,g,status='Bản phục dựng')
        t=share_text(D,q,S,f,g,'Bản phục dựng')
        for out in (h,t):
            self.assertEqual(out.count('Nguồn:'),1)
            self.assertIn('Bản phục dựng lịch sử',out)
            self.assertNotIn('Bản tin chưa duyệt',out)
            self.assertIn('Thanh khoản còn chênh nguồn',out)
            self.assertNotIn('Tổng GTGD giữa các nguồn có chênh lệch',out)
        self.assertIn('chênh lệch',cautions(D,q,S,f))
        self.assertNotIn('Phiên VN có thể cũ',public_cautions(D,q,S,f))
        self.assertIn('Phiên VN có thể cũ',public_cautions(D+timedelta(days=1),q,S,f))
        self.assertIn('Thiếu chỉ số',public_cautions(D,{},S,[]))

if __name__=='__main__':unittest.main()
