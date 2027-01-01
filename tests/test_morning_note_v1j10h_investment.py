import unittest
from datetime import datetime,timedelta
from copy import deepcopy
from morning_note_investment_v1j10h import evaluate,order,annotate,selection_audit,source_tier
from morning_note_watch_v1j8 import select,watch_rows
from morning_note_news_v1b import rank
from morning_note_editorial_v1j import merge_for_note,review_queue

C=datetime.fromisoformat('2026-12-31T09:53:43+07:00')
EMPTY={'world':[],'macro':[],'company':[]}
def story(code,title,body,n,age=12,source='CafeF',url=None):
    return dict(symbol=code,title=f'{code} {title}',summary=body,source=source,url=url or f'https://cafef.vn/news-{n:08d}.chn',published_at=(C-timedelta(hours=age)).isoformat())
def raw(r):return dict(title=r['title'],desc=r['summary'],source=r['source'],link=r['url'],date=r['published_at'])
GVR=story('GVR','kế hoạch lợi nhuận 2027','GVR dự kiến lợi nhuận trước thuế năm 2027 đạt 11.349 tỷ đồng, thấp hơn 14,7% so với năm 2026.',1)
PVS=story('PVS','kế hoạch đầu tư đến 2030','PVS đặt mục tiêu đầu tư 32.000 tỷ đồng đến năm 2030, tập trung năng lượng tái tạo.',2)
PNJ=story('PNJ','thay đổi phương thức gửi giấy mời','PNJ bổ sung email và tin nhắn để gửi thông báo họp cổ đông năm 2027.',3,1)
CIG=story('CIG','giải trình chuỗi giảm sàn','CIG giải trình biến động giá cổ phiếu giảm sàn trong các phiên gần đây.',4,2)
QNS=story('QNS','cổ tức tiền mặt 10%','QNS dự kiến trả cổ tức tiền mặt 10% vào tháng 1/2027 theo nghị quyết đã công bố.',5)
RISK=story('NVL','chậm trả nợ trái phiếu','NVL công bố chậm trả nợ trái phiếu 500 tỷ đồng theo lịch thanh toán năm 2026.',6)
class Investment(unittest.TestCase):
    def test_material_over_fresh_administration(self):
        for material in (GVR,PVS,QNS,RISK):
            q=evaluate(material,C);self.assertTrue(q['eligible'],q);self.assertLessEqual(q['score'],100)
            self.assertGreater(q['score'],evaluate(PNJ,C)['score']);self.assertGreater(q['score'],evaluate(CIG,C)['score'])
        self.assertFalse(evaluate(PNJ,C)['eligible']);self.assertFalse(evaluate(CIG,C)['eligible'])
    def test_risk_not_suppressed(self):
        self.assertEqual(evaluate(RISK,C)['event'],'risk')
        self.assertTrue(evaluate({**CIG,'summary':'CIG công bố chậm trả nợ trái phiếu 500 tỷ đồng trong kỳ.'},C)['eligible'])
    def test_cutoff_and_number(self):
        for hours in (-1,49):self.assertFalse(evaluate({**GVR,'published_at':(C-timedelta(hours=hours)).isoformat()},C)['eligible'])
        self.assertFalse(evaluate({**GVR,'published_at':'2026-12-30T10:00:00'},C)['eligible'])
        self.assertLess(evaluate({**GVR,'summary':'GVR dự kiến công bố kế hoạch lợi nhuận trong năm 2027.'},C)['score'],evaluate(GVR,C)['score'])
    def test_official_domain_not_name(self):
        official={**GVR,'source':'VPBankS Research','url':'https://www.vpbanks.com.vn/trung-tam-phan-tich/bao-cao'}
        self.assertEqual(source_tier(official),3);self.assertEqual(source_tier({**official,'url':'https://example.org/a'}),0)
    def test_notes_are_labelled_and_preserve_fact(self):
        a=annotate(GVR,C,add_note=True);self.assertTrue(a['summary'].startswith(GVR['summary']));self.assertIn('Góc nhìn nghiên cứu:',a['summary']);self.assertIn('dự kiến',a['summary']);self.assertEqual(annotate(a,C,add_note=True)['summary'],a['summary']);self.assertEqual(annotate(GVR,C)['summary'],GVR['summary'])
    def test_rank_pipeline(self):
        groups=rank([raw(r) for r in (PNJ,CIG,GVR,PVS,QNS)],C,{'PNJ','CIG','GVR','PVS','QNS'},limit=4)
        self.assertTrue({'GVR','PVS','QNS'}<={x['symbol'] for x in groups['company']},groups)
        self.assertFalse({'PNJ','CIG'}&{x['symbol'] for x in groups['company']})
        self.assertTrue(all('investment_research' in x for x in groups['company']))
    def test_final_merge_and_watch_reservation(self):
        groups={**EMPTY,'company':[PNJ,CIG,GVR,PVS,QNS,RISK]};original=deepcopy(groups)
        merged=merge_for_note(groups,[],C,{'GVR','PVS','PNJ','QNS','NVL','CIG'})
        self.assertEqual({r['symbol'] for r in merged['company']},{'GVR','PVS','QNS','NVL'})
        h=select(merged,['GVR','PVS','PNJ'],C,pool=groups['company'])
        self.assertEqual({r['symbol'] for r in watch_rows(h)},{'GVR','PVS'});self.assertIsNone(h['watch'][2]['story'])
        self.assertEqual({r['symbol'] for r in h['company']},{'QNS','NVL'});self.assertEqual(groups,original)
    def test_review_only_and_audit(self):
        report={'source':'VPBankS Research','url':'https://www.vpbanks.com.vn/trung-tam-phan-tich/a','report_date':'2026-12-30','published_at':GVR['published_at'],'research_candidates':[dict(GVR,group='company',assertion='plan')]}
        reviewed=review_queue([report],C);self.assertFalse(reviewed['events'][0]['publishable']);self.assertEqual(reviewed['publishable_count'],0)
        self.assertFalse(merge_for_note(EMPTY,[report],C,{'GVR'})['company']);a=selection_audit({**EMPTY,'company':[PNJ,GVR]},C);self.assertFalse(a['company'][0]['eligible']);self.assertTrue(a['company'][1]['eligible'])
    def test_selected_watch_long_window(self):
        old={**PVS,'published_at':(C-timedelta(days=12)).isoformat()};future={**GVR,'published_at':(C+timedelta(hours=1)).isoformat()}
        g=select(EMPTY,['GVR','PVS','PNJ'],C,pool=[old,future,PNJ]);self.assertEqual([x['symbol'] for x in watch_rows(g)],['PVS']);self.assertFalse(g['company'])
