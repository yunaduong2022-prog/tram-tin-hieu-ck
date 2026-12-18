import unittest, re
from research_final_v3188 import quality_html,cash_html,risk_html,broker_detail,chart_labels,missing_markers,news_tone,CSS
class FakeFig:
    def __init__(self):self.data=[];self.markers=[];self.layout={}
    def update_layout(self,**kwargs):self.layout.update(kwargs)
    def add_scatter(self,**kwargs):self.markers.append(kwargs)
class Refinement(unittest.TestCase):
    def test_missing_and_zero(self):
        f=FakeFig();self.assertEqual(missing_markers(f,['a','b','c','d'],[0,None,1,float('nan')],True),['b','d']);self.assertEqual(f.markers[0]['x'],['b','d']);self.assertIn('không phải 0',f.markers[0]['hovertemplate'])
        f=FakeFig();self.assertEqual(missing_markers(f,['a'],[0],False),[]);self.assertEqual(f.markers,[])
    def test_labels(self):
        f=FakeFig();self.assertIs(chart_labels(f),f);self.assertEqual(f.layout['uniformtext_mode'],'show')
    def test_broker(self):
        s='<td>FPTS · 14/12/26</td><td>Khác</td><td>—</td>';h=broker_detail(s,'<div>range</div>');self.assertIn('v3188-broker-fpts',h);self.assertIn('Khác – theo phân loại nguồn',h);self.assertIn('<td>—</td>',h);self.assertTrue(h.endswith('<div>range</div>'))
    def test_news(self):
        self.assertEqual(len({news_tone(x) for x in ('Phân tích doanh nghiệp','Ngành & triển vọng','Thị trường & quy định','Tin rủi ro','Tin gián tiếp')}),5);self.assertEqual(news_tone('Chưa phân loại'),news_tone('Tin gián tiếp'))
    def test_snapshot_render(self):
        from stock_research_unified_v3172 import load_parts
        from stock_research_premium_v3172 import compact_cash
        parts=load_parts()[1]
        q=quality_html(parts['quality']);self.assertIn('v3188-profit-share',q);self.assertIn('88,0%',q);self.assertIn('469,9 tỷ',q)
        c=cash_html(compact_cash(parts['cash']));self.assertIn('v3188-cfo-bars',c);self.assertIn('474,7 tỷ',c);self.assertIn('223,2 tỷ',c);self.assertIn('-53,0%',c);self.assertIn('không suy ra tiền bồi thường thực thu',c)
        r=risk_html(parts['risk']);self.assertIn('Góc nhìn tổng hợp MIN TRADING',r);self.assertIn('Điều kiện xác nhận luận điểm',r);self.assertIn('Kịch bản cơ bản thuận lợi',r);self.assertIn('Kịch bản cơ bản bất lợi',r)
        self.assertEqual(cash_html('unknown'),'unknown');self.assertEqual(risk_html('unknown'),'unknown')
    def test_scope_css(self):
        self.assertIn('.phr-research .v3187-business-grid',CSS);self.assertIn('.vi3175.min3179-valuation .v3188-annual-grid',CSS)
if __name__=='__main__':unittest.main()
