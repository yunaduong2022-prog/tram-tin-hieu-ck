import unittest
from research_ui_v3197 import merge_broker_tables,compact_cash_panel,risk_status,valuation_details
class ResearchUI3197(unittest.TestCase):
    def test_broker(self):
        table=lambda headers,rows:'<table><thead><tr>'+''.join('<th>'+x+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+x+'</td>' for x in r)+'</tr>' for r in rows)+'</tbody></table>'
        a=table(['CTCK','Khuyến nghị','Mục tiêu','Chênh'],[['FPTS','MUA','34.750','+28,5%'],['TCBS','Khác','—','—']]); b=table(['CTCK','2026F','2027F','2028F'],[['FPTS','1.598','1.947','481'],['TCBS','1.397','499','559']]); s='<div class="tbl">'+a+'</div><h3>LNST dự phóng · tỷ đồng</h3><div class="tbl">'+b+'</div><p>Nguồn</p>'
        out=merge_broker_tables(s);self.assertIn('v3197-broker',out);self.assertEqual(out.count('<table'),1)
        for v in ['34.750','+28,5%','1.598','1.947','481','1.397','499','559','—','Nguồn']:self.assertIn(v,out)
        self.assertEqual(merge_broker_tables(s.replace('<td>TCBS</td><td>1.397','<td>BSC</td><td>1.397')),s.replace('<td>TCBS</td><td>1.397','<td>BSC</td><td>1.397'))
    def test_cash(self):
        s='<section><div class="grid g2"><div class="sub">Tiền</div><div class="sub"><h3>LNST hợp nhất so với CFO · Q3</h3><div>46,1</div></div></div><div class="mini">Nguồn</div><div class="sub" style="margin-top:10px"><h3>CFO · 9 tháng cùng kỳ</h3><div class="v3188-cfo-bars">474,7 và 223,2</div></div></section>'
        t=compact_cash_panel(s);self.assertIn('v3197-cash-compare',t);self.assertEqual(t.count('474,7'),1);self.assertLess(t.index('474,7'),t.index('Nguồn'));self.assertEqual(t.count('<div'),t.count('</div>'));self.assertEqual(compact_cash_panel(t),t)
    def test_risk(self):
        s='<div class="sub v3188-confirm"><h3>Điều kiện xác nhận luận điểm</h3><table><tr><th>Yếu tố</th><th>Cần kiểm chứng</th></tr><tr><td>VSIP III</td><td>Tiền thực thu</td></tr></table></div>'
        t=risk_status(s);self.assertIn('Cần xác nhận',t);self.assertIn('Tiền thực thu',t);self.assertEqual(risk_status(t),t)
    def test_details(self):
        self.assertIn('<table>—</table>',valuation_details('<table>—</table>'))
if __name__=='__main__':unittest.main()
