import unittest
from research_intelligence_v3199 import *
class Research(unittest.TestCase):
    def test_score(self):
        self.assertIn('32,5/100',score_note({'system':32.5,'fa':78,'ta':7}))
        self.assertIn('FA và TA',score_note({'system':32.5,'fa':78,'ta':7}))
        self.assertIn('—',score_note({'system':None}))
        self.assertIn('0/100',score_note({'system':0}))
    def test_summary(self):
        s='<div id="phr-snapshot-top">426,5 tỷ 88,0% 46,1 tỷ</div>';self.assertIn('Luận điểm nhanh',summary(s));self.assertEqual(summary(summary(s)),summary(s));self.assertEqual(summary('FPT'),'FPT')
    def test_growth(self):
        self.assertEqual(growth_html('FPT'),'')
        s='<section id="phr-snapshot-minbusiness"><h2>Hoạt động kinh doanh &amp; quỹ đất</h2>VSIP III Bắc Tân Uyên 1 3.550 tỷ 32,85%</section>'
        t=business(s);self.assertEqual(t.count('class="v3199-driver"'),4);self.assertIn('không phải số phải thu',t);self.assertEqual(business(t),t);self.assertIn('VSIP III',t)
        self.assertEqual(business('unknown'),'unknown')
    def test_earnings(self):
        s='<section id="phr-snapshot-minkq"><div class="grid g3"><div class="sub"><div class="mini">LNST cổ đông mẹ</div></div></div><table><tr><td>LN thuần HĐKD</td><td>197,2</td><td>188,9</td><td>64,3</td><td class="red">-67,4%</td><td>-65,9%</td></tr></table></section>'
        t=earnings(s);self.assertIn('v3199-earnings-grid',t);self.assertEqual(t.count('64,3'),2);self.assertEqual(earnings(t),t);self.assertIn(s[s.index('<table>'):],t)
    def test_cash(self):
        s='<section id="phr-snapshot-mincash">0,81% 4,49x 10,7% -53,0%<div>Khoản đầu tư giữ đến đáo hạn chưa được xác minh toàn bộ là tiền gửi có thể sử dụng ngay.</div></section>'
        self.assertIn('v3199-cash-insight',cash(s));self.assertEqual(cash(cash(s)),cash(s))
    def test_quality(self):
        s='<section id="phr-snapshot-minprofit">88,0% 15,31% 23,61%</section>';self.assertIn('Chất lượng tăng trưởng',quality(s));self.assertEqual(quality(quality(s)),quality(s))
    def test_broker(self):
        s='FPTS TCBS BSC 1.947 499 481';self.assertIn('75,3%',broker(s));self.assertEqual(broker(broker(s)),broker(s));self.assertEqual(broker('FPTS'),'FPTS')
    def test_flow(self):
        s=flow_note({'values':[-1.48e9,.24e9,None]});self.assertIn('bán ròng 1,48 tỷ',s);self.assertIn('mua ròng 0,24 tỷ',s);self.assertIn('20 phiên: chưa đủ dữ liệu',s);self.assertIn('cân bằng 0,00',flow_note({'values':[0,0,0]}));self.assertEqual(flow_note({}),'')
    def test_news(self):
        self.assertEqual(news_impact({'title':'unrelated'}),'');self.assertIn('Ý nghĩa đối với PHR',news_impact({'title':'Chọn cổ phiếu cho năm 2027'}));self.assertIn('chưa có lịch chính thức',event_watch())
    def test_risk(self):
        s='<section id="phr-snapshot-minrisk">Cần xác nhận</section>';self.assertIn('v3199-risk-insight',risk(s));self.assertEqual(risk(risk(s)),risk(s));self.assertIn('Cần xác nhận',risk(s))
if __name__=='__main__':unittest.main()
