import unittest, os
from pathlib import Path
import morning_note_editorial_v1i4 as m

class EditorialV1I4(unittest.TestCase):
    def test_bullets_and_stop(self):
        rows=[(5,'ĐIỂM TIN CHÍNH'),(15,'➢'+'A '*22),(25,'continued text'),(35,'➢'+'B '*25),(45,'VPBankS Research'),(55,'➢'+'C '*30)]
        ok,parts=m.bullets(rows,'ĐIỂM TIN CHÍNH',['VPBANKS RESEARCH'])
        self.assertTrue(ok);self.assertEqual(len(parts),2);self.assertIn('continued text',parts[0][2])
    def test_missing_section(self):
        self.assertEqual(m.bullets([(1,'➢'+ 'A '*50)],'ĐIỂM TIN CHÍNH',[]),(False,[]))
    def test_macro_value_from_source(self):
        x=m.classify('Theo Bộ Tài chính, số giải ngân đến hết ngày 24/12/2026 là 123.456,7 tỷ đồng, đạt 88,8% kế hoạch.','news',set())
        self.assertEqual(x['facts']['amount_billion'],'123.456,7');self.assertEqual(x['facts']['plan_pct'],'88,8')
    def test_dividend_ticker_and_dates(self):
        text='ABC: thông báo ngày 11/01/2027 sẽ chốt danh sách tạm ứng cổ tức với tỷ lệ 12%, cổ đông nhận 1.200 đồng. Thời gian thanh toán dự kiến vào ngày 19/01/2027.'
        self.assertIsNone(m.classify(text,'news',{'QNS'}));x=m.classify(text,'news',{'ABC'});self.assertEqual(x['assertion'],'plan');self.assertEqual(x['facts']['vnd_per_share'],'1.200')
    def test_plan_not_actual(self):
        x=m.classify('ABC: chiến lược phát triển đến năm 2030 với mục tiêu doanh thu hợp nhất năm 2030 tối thiểu 90.000 tỷ đồng.','news',{'ABC'})
        self.assertEqual(x['assertion'],'plan');self.assertEqual(x['facts']['minimum_revenue_billion'],'90.000')
    def test_not_recommendation(self):
        self.assertIsNone(m.classify('NKG: giá mục tiêu 11.900 và vùng giải ngân 10.100–10.400.','news',{'NKG'}))
    def test_market_not_fact(self):
        x=m.classify('VN-Index kỳ vọng hình thành vùng cân bằng ngắn hạn quanh khu vực 1.540 – 1.580 điểm.','market',set());self.assertEqual(x['assertion'],'forecast')
    def test_wrong_unit(self):
        self.assertIsNone(m.classify('Theo Bộ Tài chính, giải ngân đến hết ngày 24/12/2026 là 123 triệu tấn, đạt 88% kế hoạch.','news',set()))
    def test_real_pdf_optional(self):
        path=os.environ.get('MIN_MN_VPBANKS_FIXTURE')
        if not path:self.skipTest('optional local original PDF')
        raw=Path(path).read_bytes(); xs,d=m.parse_pdf(raw,{'QNS','GVR','DPM','PVS','NKG'})
        self.assertEqual(d['sections'],3);self.assertEqual(len(xs),8)
        self.assertEqual({x['symbol'] for x in xs if x['symbol']},{'QNS','GVR','DPM','PVS','NKG'})
        self.assertTrue(all(x['reference_only'] and x['review_state']=='unreviewed' and x['page']<=3 for x in xs))
        nk=next(x for x in xs if x['symbol']=='NKG');self.assertTrue(nk['conflict']);self.assertEqual(nk['facts']['table_net_profit_billion'],'128')
        g=next(x for x in xs if x['symbol']=='GVR');self.assertEqual(g['facts']['pbt_billion'],'13.300');self.assertEqual(g['facts']['next_plan']['pbt_billion'],'11.349')
        r=m.enrich_pdf(raw,{'source':'VPBankS Research','reference_only':True},set());self.assertNotIn('published_at',r);self.assertTrue(r['reference_only'])
