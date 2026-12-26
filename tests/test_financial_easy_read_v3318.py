from decimal import Decimal as D
from pathlib import Path
import ast, os, unittest, re
import financial_easy_read_v3318 as F

# Synthetic fixtures ONLY for unit tests, never used by production renderer.
Q=[('Q3/25',100,25),('Q4/25',200,0),('Q2/26',130,20),('Q3/26',120,-5)]
def t(rows,header=('Chỉ tiêu (tỷ đồng)','Q3/25','Q3/26'),caption=''):
    return '<table><caption>'+caption+'</caption><tr>'+''.join('<th>'+str(x)+'</th>' for x in header)+'</tr>'+''.join('<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</table>'
P={'earnings':t([('Doanh thu thuần','100','120'),('LNST cổ đông mẹ','25','-5'),('Giá vốn','80','90'),('LN thuần HĐKD','10','20'),('Lợi nhuận khác','5','8')]),'cash':t([('Tổng tài sản','1.000','1.200'),('Nợ phải trả','400','450'),('Vốn chủ sở hữu','600','750'),('CFO','50','-10')]),'quality':''}
class Logic(unittest.TestCase):
    def test_vi(self):
        self.assertEqual(F.decimal_vi('1.200,5'),D('1200.5'));self.assertEqual(F.decimal_vi('(2,5)'),D('-2.5'));self.assertEqual(F.decimal_vi('0'),0)
        for x in ['—','',None,'1.2','NaN','4%','1,000.50']:self.assertIsNone(F.decimal_vi(x))
    def test_quarter(self):
        self.assertEqual(F.quarter('2026-Q3'),(2026,3));self.assertEqual(F.quarter('Q3/26'),(2026,3));self.assertIsNone(F.quarter('9 tháng 2026'))
    def test_all_six(self):
        d,_,_=F.snapshot_series(P,Q);self.assertEqual(d['assets'][(2026,3)],1200);self.assertEqual(d['cfo'][(2026,3)],-10)
        h=F.render_html('PHR',P,Q);self.assertEqual(h.count('<article class="f18-panel">'),6);self.assertEqual(h.count('<svg role="img"'),6)
    def test_missing_gap_zero(self):
        d,_,_=F.snapshot_series(P,Q);self.assertEqual(d['parent_profit'][(2025,4)],0);self.assertNotIn((2026,1),d['parent_profit']);self.assertIn((2026,1),F.quarters_in(d,('revenue',)))
        self.assertIn('Q4/25 · LNST cổ đông mẹ: 0,0 tỷ đồng',F.render_html('PHR',P,Q))
    def test_exact_yoy(self):
        self.assertEqual(F.yoy({(2026,3):D(120),(2025,3):D(100)},(2026,3)),20)
        self.assertIsNone(F.yoy({(2026,3):D(1),(2025,3):D(0)},(2026,3)));self.assertIsNone(F.yoy({(2026,3):D(1),(2025,2):D(1)},(2026,3)))
    def test_no_unit(self):
        d,_,_=F.table_series({'cash':t([('Tổng tài sản','100','120')],('Chỉ tiêu','Q3/25','Q3/26'))});self.assertFalse(d['assets'])
    def test_ytd_and_forecast(self):
        for caption in ['Lũy kế 9 tháng','Dự báo']:
            d,_,_=F.table_series({'cash':t([('CFO','100','120')],caption=caption)});self.assertFalse(d['cfo'])
    def test_duplicate_conflict(self):
        d,_,c=F.snapshot_series({'earnings':t([('Doanh thu thuần','100','121')])},Q);self.assertIn(('revenue',(2026,3)),c);self.assertNotIn((2026,3),d['revenue'])
        with self.assertRaises(ValueError):F.snapshot_series({},Q+Q[:1])
    def test_exact_alias(self):
        d,_,_=F.table_series({'earnings':t([('LNST hợp nhất','100','120'),('Nợ vay dài hạn','20','40'),('Tiền gửi ngân hàng','20','40')])});self.assertFalse(d['parent_profit']);self.assertFalse(d['borrowings']);self.assertFalse(d['cash'])
    def test_column_orientation(self):
        d,_,_=F.table_series({'cash':t([('Q3/25','10'),('Q3/26','0')],('Quý','CFO (tỷ đồng)'))});self.assertEqual(d['cfo'][(2026,3)],0)
    def test_scope_missing(self):
        self.assertEqual(F.render_html('HPG',P,Q),'');h=F.render_html('PHR',{},Q);self.assertIn('Chưa có chuỗi quý cùng đơn vị',h);self.assertEqual(h.count('<svg role="img"'),1)
    def test_preserve_input(self):
        import copy
        before=copy.deepcopy(P);F.render_html('PHR',P,Q,False);self.assertEqual(P,before)

@unittest.skipUnless(Path('stock_research_unified_v3172.py').exists(),'Actual repo not mounted')
class ActualSnapshot(unittest.TestCase):
    def test_canonical_and_integration(self):
        from stock_research_unified_v3172 import load_parts
        from stock_research_premium_v3172 import financial_rows
        loaded=load_parts();parts=loaded[1];rows=financial_rows(parts['earnings'],'Quý')
        d,a,c=F.snapshot_series(parts,rows)
        self.assertGreaterEqual(len(d['revenue']),4);self.assertGreaterEqual(len(d['parent_profit']),4)
        self.assertEqual(len(rows),len({F.quarter(r[0]) for r in rows}));self.assertTrue(all(F.quarter(r[0]) for r in rows))
        h=F.render_html('PHR',parts,rows);self.assertEqual(h.count('<article class="f18-panel">'),6)
        self.assertIn('financial_easy_read_v3318',Path('stock_research_unified_v3172.py').read_text(encoding='utf-8-sig'))
        print('V3318_ACTUAL_COVERAGE', {k:len(v) for k,v in d.items()})
        print('V3318_ACTUAL_TABLE_SCHEMA',a)
        print('V3318_ACTUAL_CONFLICTS',len(c))
if __name__=='__main__':unittest.main()
