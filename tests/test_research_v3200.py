import unittest
from html import escape
import research_intelligence_v3199 as r

class CompactGrowth(unittest.TestCase):
    def test_all_details_preserved(self):
        s=r.growth_html('PHR')
        self.assertEqual(s.count('class="v3199-driver"'),4)
        self.assertEqual(s.count('<details class="v3200-driver-detail">'),4)
        self.assertNotIn('<details open',s)
        self.assertEqual(s.count('Xem phân tích chi tiết'),4)
        for name,kind,*details in r.DRIVERS:
            self.assertIn(escape(name),s)
            self.assertIn(escape(kind),s)
            for detail in details:self.assertIn(escape(detail),s)
        self.assertIn('Không phải số phải thu đã xác minh.',s)
        self.assertIn('Biên gộp toàn doanh nghiệp',s)
        self.assertIn('Chưa xác nhận quy mô đóng góp.',s)
        self.assertIn('MIN Chứng Khoán',s)
    def test_scope(self):
        for code in ('FPT','HPG','',None):self.assertEqual(r.growth_html(code),'')
        self.assertEqual(r.growth_html(' phr '),r.growth_html('PHR'))
    def test_brand(self):
        s='MIN TRADING | MIN Trading | Min Trading | CÓ THỂ TRADING | HẠN CHẾ TRADING | min_trading | 27,05'
        t=r.display_brand(s)
        self.assertEqual(t,'MIN CHỨNG KHOÁN | MIN Chứng Khoán | Min Chứng Khoán | CÓ THỂ TRADING | HẠN CHẾ TRADING | min_trading | 27,05')
        self.assertEqual(r.display_brand(t),t)
    def test_idempotent_business(self):
        s='<section id="phr-snapshot-minbusiness"><h2>Hoạt động kinh doanh &amp; quỹ đất</h2>VSIP III Bắc Tân Uyên 1 3.550 tỷ 32,85%</section>'
        t=r.business(s)
        self.assertEqual(t,r.business(t))
        self.assertIn('VSIP III Bắc Tân Uyên 1 3.550 tỷ 32,85%',t)
    def test_css(self):
        self.assertIn('grid-template-columns:1fr!important',r.CSS)
        self.assertIn('summary:focus-visible',r.CSS)
        self.assertIn('var(--phr-text)',r.CSS)
if __name__=='__main__':unittest.main()
