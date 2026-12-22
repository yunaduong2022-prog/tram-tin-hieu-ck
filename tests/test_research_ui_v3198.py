import unittest, re
from research_ui_v3198 import risk_refinement,FACTS,PRIORITIES,NEWS_CSS
from research_ui_v3197 import risk_status
class Refinement(unittest.TestCase):
    def test_snapshot(self):
        s='<section id="phr-snapshot-minrisk">'+''.join(f'<div class="fact"><span>{k}</span><b>{v} nguồn</b></div>' for k,v,_ in FACTS)
        s+='<h3>Kịch bản cơ bản thuận lợi</h3><p>Điều A; điều B.</p><h3>Kịch bản cơ bản bất lợi</h3><p>Điều C; điều D.</p>'
        s+='<div class="sub v3188-confirm"><h3>Điều kiện xác nhận luận điểm</h3><table><tr><th>Yếu tố</th><th>Cần kiểm chứng</th></tr>'+''.join(f'<tr><td>{k}</td><td>Nguồn</td></tr>' for k in PRIORITIES)+'</table></div><h3>Góc nhìn tổng hợp MIN TRADING</h3><p>Snapshot giữ nguyên</p></section>'
        t=risk_status(s)
        self.assertEqual(t.count('class="v3198-number"'),6)
        self.assertEqual(t.count('class="v3197-risk-status">Cần xác nhận'),6)
        self.assertIn('Ưu tiên theo dõi',t);self.assertIn('Snapshot giữ nguyên',t)
        self.assertEqual(t.count('<div'),t.count('</div>'))
        self.assertEqual(risk_refinement(t),t)
        self.assertNotIn('CHƯA TÍCH CỰC',t)
    def test_unknown(self):
        self.assertEqual(risk_refinement('unknown'),'unknown')
    def test_news_scope(self):
        self.assertIn('.st-key-min3185_news_PHR',NEWS_CSS)
        self.assertIn('var(--v3198-news-tone',NEWS_CSS)
if __name__=='__main__':unittest.main()
