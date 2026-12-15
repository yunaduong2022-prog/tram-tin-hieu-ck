import tempfile
import unittest
from pathlib import Path
import pandas as pd
import numpy as np
import min_sector_v3160 as C
import min_sector_full_v3161 as F
import watchlist as W
from test_min_sector_v3160 import fixture

ROOT=Path(__file__).resolve().parents[1]/'data'

class SectorDataRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=pd.read_csv(ROOT/'eod_prices.csv')
        cls.day=pd.to_datetime(cls.raw['Ngày'],dayfirst=True).max()
        cls.groups=C.groups_for(W.GROUPS)
        cls.benchmark,cls.source=C.sector_benchmark(cls.raw,None,ROOT/'index_prices.csv',cls.day)
        cls.summary,_,_=C.analytics(cls.raw,cls.benchmark,cls.groups,cls.day)

    def test_real_production_benchmark_has_scores_and_rotation(self):
        self.assertIn('index_prices.csv',self.source)
        self.assertGreaterEqual(self.summary['Điểm ngành'].count(),3)
        self.assertGreaterEqual(self.summary['RS luân chuyển'].count(),3)
        self.assertGreaterEqual(self.summary['Động lượng RS'].count(),3)
        self.assertTrue(self.summary['Điểm ngành'].dropna().between(0,100).all())
        print('Real EOD',self.day,'scored',self.summary['Điểm ngành'].count(),'rotation',self.summary['Động lượng RS'].count())

    def test_current_rs_not_blocked_by_prior_benchmark(self):
        r,m,g,days=fixture(); m=m.drop(days[-26]); d,_,_=C.analytics(r,m,g)
        self.assertTrue(d['RS 20'].notna().all());self.assertTrue(d['Điểm ngành'].notna().all())
        self.assertTrue(d['Động lượng RS'].isna().all());self.assertTrue(d['Trạng thái'].eq('Thiếu dữ liệu').all())

    def test_benchmark_exact_fallback_no_proxy(self):
        r=pd.DataFrame({'Mã':['VNINDEX','VNINDEX','AAA'],'Ngày':['01/12/2026','03/12/2026','04/12/2026'],'Giá đóng cửa':[100,103,200]})
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'i.csv';pd.DataFrame({'Mã':['VNINDEX','VNINDEX','VNINDEX'],'Ngày':['01/12/2026','02/12/2026','05/12/2026'],'Giá đóng cửa':[101,102,105]}).to_csv(p,index=False)
            m,src=C.sector_benchmark(r,None,p,'2026-12-04'); self.assertEqual(m.tolist(),[101,102,103]); self.assertNotIn(pd.Timestamp('2026-12-04'),m.index);self.assertIn('lệch nguồn',src)
            m,_=C.sector_benchmark(r[r['Mã']=='AAA'],None,Path(tmp)/'missing.csv','2026-12-04');self.assertTrue(m.empty)

    def test_financial_actual_coverage_and_valuation_runtime(self):
        g=self.groups['BĐS Khu công nghiệp']; p=ROOT/'financial_history_v3063/valuation.csv'
        q=F.financial_history(ROOT,g,self.day);self.assertTrue(q['DT TTM (tỷ)'].notna().any());self.assertTrue(q['LNST mẹ (tỷ)'].notna().any())
        self.assertFalse(F.history_valuation(p,g,self.day,5).empty)
        v=F.valuation_series(p,g,self.day,5);self.assertTrue(v['P/E'].notna().any());self.assertTrue(v['P/B'].notna().any())
        # Missing retail history must not be invented.
        missing=F.financial_history(ROOT,['ZZZZZZ'],self.day);self.assertTrue(missing.empty)

    def test_macro_actual(self):
        m=F.macro_context(ROOT/'macro_vn.csv','Bán lẻ',self.day);self.assertFalse(m.empty);self.assertTrue(m['Nguồn'].notna().all())

    def test_observed_flow_not_zero_for_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=F.flow_period(tmp,[self.day],{'A':['AAA']});self.assertTrue(f['Ròng quan sát (tỷ)'].isna().all());self.assertTrue(f['Phiên có dòng'].eq(0).all())

if __name__=='__main__':unittest.main()
