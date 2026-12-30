import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import unittest
import tempfile
from datetime import date,datetime
import pandas as pd
import morning_note_v1 as m

class MorningNote(unittest.TestCase):
    def test_previous_session(self):
        x=pd.DataFrame([('VNINDEX','25/12/2026',100),('VNINDEX','28/12/2026',110),('VNINDEX','29/12/2026',120),('VN30','25/12/2026',100)],columns=['Mã','Ngày','Giá đóng cửa'])
        q,d=m.indices(x,date(2026,12,29));self.assertEqual(d,date(2026,12,28));self.assertEqual(q['VNINDEX']['price'],110);self.assertNotIn('VN30',q)
    def test_conflict(self):
        x=pd.DataFrame([('VNINDEX','25/12/2026',100),('VNINDEX','28/12/2026',110),('VNINDEX','28/12/2026',111)],columns=['Mã','Ngày','Giá đóng cửa'])
        q,d=m.indices(x,date(2026,12,29));self.assertEqual(d,date(2026,12,25));self.assertIsNone(q['VNINDEX']['change'])
    def test_chart_loader_schema_real_snapshot(self):
        from vnindex_freshness_guard import merge_index_candidates
        root=m.ROOT/'data'; path=root/'index_prices.csv'
        if not path.is_file():self.skipTest('No local index snapshot')
        raw=pd.read_csv(path)
        chart=merge_index_candidates([('index_prices.csv',raw)],{'VNINDEX'},['Giá mở cửa','Giá cao nhất','Giá thấp nhất','Giá đóng cửa'],'Khối lượng khớp lệnh')
        self.assertNotIn('Mã',chart.columns)
        q,d=m.indices(m.load_index_frame(chart,root=root),date(2026,12,29))
        self.assertEqual(d,date(2026,12,28))
        self.assertAlmostEqual(q['VNINDEX']['price'],1556.94)
        self.assertAlmostEqual(q['VNINDEX']['points'],-16.20)
        self.assertAlmostEqual(q['VN30']['price'],1646.54)
        self.assertAlmostEqual(q['VN30']['points'],-21.43)
        self.assertTrue(m.market(d,q['VNINDEX']['price'],root))
    def test_chart_priority_and_no_future_leak(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            pd.DataFrame([('VNINDEX','25/12/2026',90),('VNINDEX','28/12/2026',99),('VN30','25/12/2026',200),('VN30','28/12/2026',210)],columns=['Mã','Ngày','Giá đóng cửa']).to_csv(root/'index_prices.csv',index=False)
            chart=pd.DataFrame({'Ngày':pd.to_datetime(['2026-12-25','2026-12-28','2026-12-29']),'Giá đóng cửa':[100,110,999]})
            raw=pd.DataFrame([('VN30','29/12/2026',220)],columns=['Mã','Ngày','Giá đóng cửa'])
            frame=m.load_index_frame(chart,raw=raw,root=root)
            q,d=m.indices(frame,date(2026,12,29))
            self.assertEqual(d,date(2026,12,28));self.assertEqual(q['VNINDEX']['price'],110);self.assertEqual(q['VN30']['price'],210)
            q,d=m.indices(frame,date(2026,12,30))
            self.assertEqual(d,date(2026,12,29));self.assertEqual(q['VN30']['price'],220)
    def test_chart_without_named_vn30(self):
        with tempfile.TemporaryDirectory() as folder:
            chart=pd.DataFrame({'Ngày':['2026-12-25','2026-12-28'],'Giá đóng cửa':[100,110]})
            q,d=m.indices(m.load_index_frame(chart,root=Path(folder)),date(2026,12,29))
            self.assertEqual(d,date(2026,12,28));self.assertNotIn('VN30',q)
    def test_intl(self):
        q=m.international([dict(ok=True,symbol='^DJI',days=['2026-12-25','2026-12-28','2026-12-29'],points=[100,110,999])],date(2026,12,29));self.assertEqual(q['^DJI']['price'],110)
    def test_html_escape_and_missing(self):
        h=m.render_html(date(2026,12,29),{},None,[],{'world':[dict(title='<script>bad</script>',url='javascript:alert(1)',summary='test',source='x')]});self.assertNotIn('<script>',h);self.assertNotIn('javascript:',h);self.assertIn('Chưa có dữ liệu',h);self.assertIn('data:image/webp;base64',h)
    def test_real_snapshot(self):
        root=m.ROOT/'data';p=root/'index_prices.csv'
        if not p.exists():self.skipTest('No local index snapshot')
        q,d=m.indices(pd.read_csv(p),date(2026,12,29));self.assertEqual(d,date(2026,12,28));self.assertIn('VNINDEX',q)
        self.assertTrue(m.market(d,q['VNINDEX']['price'],root))
if __name__=='__main__':unittest.main()
