import sys, unittest, importlib.util
from pathlib import Path
from datetime import date
from tempfile import TemporaryDirectory
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import stock_research_quality_v3068 as Q
import stock_financial_history_v3063 as F
from stock_official_v3067 import profile
import stock_research_dashboard_v3064 as D
from test_research_v3065 import Recorder
ASOF=date(2026,12,11)
class Quality(unittest.TestCase):
    def test_idc_medians_and_locale(self):
        rows=F.source_rows('IDC',ROOT/'data','valuation.csv',ASOF,True)
        refs=Q.comparison_rows({'P/E':'8,34','P/B':'2,09'},rows,ASOF)
        pe=next(r for r in refs if r['Chỉ tiêu']=='P/E' and r['Khoảng']=='3 năm' and r['Nguồn']=='VIETCAP')
        self.assertEqual(pe['Hiện tại'],'8,34x');self.assertEqual(pe['Trung vị'],'8,78x');self.assertEqual(pe['Số kỳ'],'12/12');self.assertEqual(pe['Chênh lệch'],'-5,02%')
    def test_missing_sources_and_short_window(self):
        rows=[dict(period='2026-Q3',pe_vietcap=7,pb_vietcap=None,pe_ssi=None,pb_ssi=None)]
        detail=Q.valuation_detail(rows);self.assertEqual(detail,[{'Kỳ báo cáo':'2026-Q3','P/E Vietcap':'7,00x'}]);self.assertTrue(all(r['Chênh lệch']=='—' for r in Q.comparison_rows({'P/E':8},rows,ASOF)))
    def test_peer_medians(self):
        self.assertEqual(Q.peer_benchmarks([{'P/E (lần)':8,'P/B':2},{'P/E (lần)':10,'P/B':4},{'P/E (lần)':-2,'P/B':None}]),[('P/E',9,2),('P/B',3,2)])
        self.assertEqual(Q.peer_benchmarks([{'P/E':8}]),[])
    def test_cashflow_no_inference(self):
        self.assertEqual(Q.cashflow_rows([{'period':'2026-Q3','cfo_vnd':None,'source':'A','published':'2026-11-01'}])[0]['CFO (tỷ đồng)'],None)
        self.assertEqual(Q.cashflow_rows([{'period':'2026-Q3','cfo_vnd':-1e9,'source':'A','published':'2026-11-01'}])[0]['CFO (tỷ đồng)'],-1)
    def test_dated_profiles_and_sector(self):
        for c in ('FPT','HPG','MBB'):
            self.assertIsNotNone(profile(c,ROOT/'data',ASOF));self.assertIsNone(profile(c,ROOT/'data',date(2025,12,31)))
        self.assertTrue(any(r['value']==35515 for r in D.sector_rows('FPT',ROOT/'data',ASOF,'technology')))
        self.assertTrue(any(r['value']==16 for r in D.sector_rows('HPG',ROOT/'data',ASOF,'manufacturing')))
    def test_idc_plan_and_original(self):
        note='IDC đưa vào khai thác quỹ đất mới với tổng quy mô 1.400 ha từ quý I/2027.';st=Recorder()
        with patch.object(D,'archive_notes',return_value=[]):D.render_thesis(st,'IDC',dict(thesis=note),ROOT/'data',ASOF)
        self.assertTrue(any(n=='caption' and '2027–2030' in a[0] for n,a,k in st.calls));self.assertTrue(any(n=='markdown' and a[0].replace('**','')==note for n,a,k in st.calls))
    @unittest.skipUnless(importlib.util.find_spec('pandas'),'requires pandas')
    def test_foreign_stale_and_missing_middle(self):
        import pandas as pd
        from foreign_session_card import latest_available,build_summary,card_html
        days=list(pd.bdate_range('2026-10-01',periods=22));end=days[-1]
        calendar=pd.DataFrame({'Mã':'VNINDEX','Ngày':days})
        flows=pd.DataFrame([dict(symbol='IDC',trading_date=d.strftime('%Y-%m-%d'),data_source='SSI_IBOARD_PUBLIC_FOREIGN',net_val=1e9) for d in days[:-1]])
        with TemporaryDirectory() as t:
            p=Path(t)/'missing.csv';prior=latest_available(flows,'IDC',end,calendar,calendar_path=p)
            self.assertEqual(prior[0]['day'],days[-2]);self.assertEqual(prior[0]['totals']['net_val'],10e9);self.assertEqual(prior[1]['totals']['net_val'],20e9)
            self.assertIsNone(build_summary(flows,'IDC',end,days,period=10)['totals']['net_val']);self.assertIn('Phiên gần nhất có dữ liệu',card_html(prior[0],historical=True))
            holes=latest_available(flows.drop(index=15),'IDC',end,calendar,calendar_path=p);self.assertIsNone(holes[0]['totals']['net_val']);self.assertIsNone(holes[1]['totals']['net_val'])
            self.assertIsNone(latest_available(flows,'IDC',days[-2],calendar,calendar_path=p))
if __name__=='__main__':unittest.main()
