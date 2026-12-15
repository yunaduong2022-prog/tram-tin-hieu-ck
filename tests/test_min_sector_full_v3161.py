import unittest, tempfile, io, json
from pathlib import Path
import pandas as pd
import numpy as np
import min_sector_full_v3161 as F
import min_sector_v3160 as C

class FullTests(unittest.TestCase):
    def test_flow_observed_zero_and_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'cafef_market_daily';p.mkdir();(p/'2026-12-15.json').write_text(json.dumps({'date':'2026-12-15','market':'HOSE','foreign':{'detail_valid':True,'detail_reconciled':False,'detail_rows':[{'symbol':'AAA','buy':0,'sell':0,'net':0},{'symbol':'BBB','buy':20,'sell':1,'net':10000}]}}))
            d=F.flow_snapshot(tmp,'2026-12-15',{'A':['AAA','BBB'],'B':['CCC']});self.assertEqual(d.iloc[0]['Ròng quan sát (tỷ)'],0);self.assertEqual(d.iloc[0]['Số mã có dòng'],1);self.assertTrue(pd.isna(d.iloc[1]['Ròng quan sát (tỷ)']));self.assertIn('chưa',d.iloc[0]['Chất lượng'])
    def test_widata_dates_and_ratios(self):
        d=F.read_widata_csv(io.StringIO('sector_id,name_vi,trading_date,close,pe,pb\n1,A,2026-12-15,100,0,2\n1,A,2026-12-16,110,10,3\n'),'2026-12-15');self.assertEqual(len(d),1);self.assertTrue(pd.isna(d.iloc[0].pe));self.assertEqual(d.iloc[0].pb,2)
        with self.assertRaises(ValueError):F.read_widata_csv(io.StringIO('sector_id,name_vi,trading_date,close,pe,pb\n1,A,2026-12-15,100,0,2\n1,A,2026-12-15,110,10,3\n'),'2026-12-15')
    def test_valuation_fixed_provider_and_cutoff(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'v.csv'; periods=pd.period_range('2023Q1','2026Q4',freq='Q');pd.DataFrame({'ticker':'AAA','year_report':periods.year,'quarter_report':periods.quarter,'pe_vietcap':range(1,17),'pb_vietcap':range(2,18),'pe_ssi':999}).to_csv(p,index=False)
            d=F.history_valuation(p,['AAA'],'2026-12-15',5);self.assertEqual(len(d),2);self.assertEqual(d.iloc[0]['Kỳ cuối'],'2026Q3');self.assertEqual(d.iloc[0]['Giá trị kỳ cuối'],15);self.assertEqual(d.iloc[0]['Phân vị (%)'],100)
    def test_fa_no_future(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'f.csv';pd.DataFrame({'Mã':['AAA','AAA'],'Ngày chụp':['2026-12-01','2026-12-16'],'Điểm FA':[80,90],'ROE':[1,2],'P/E':[10,11],'P/B':[1,2]}).to_csv(p,index=False)
            d=F.fundamental_snapshot(p,['AAA'],'2026-12-15');self.assertEqual(d.iloc[0]['Điểm FA'],80)
    def test_backtest_no_future_signal(self):
        dates=pd.bdate_range('2026-01-01',periods=110); groups={str(j):[f'{j}{i}' for i in range(3)] for j in range(4)}
        raw=pd.DataFrame([{'Mã':c,'Ngày':dt,'Giá đóng cửa':10*(1+.001*(j+1))**k,'Khối lượng khớp lệnh':1000} for j,g in enumerate(groups.values()) for c in g for k,dt in enumerate(dates)])
        m=pd.Series(100,index=dates); a=F.exploratory_backtest(raw,m,groups,dates[-1]); self.assertFalse(a.empty); signal=a['Ngày tín hiệu'].min(); b=raw.copy();b.loc[b['Ngày']>signal,'Giá đóng cửa']*=2; out=F.exploratory_backtest(b,m,groups,dates[-1]);pd.testing.assert_series_equal(a[a['Ngày tín hiệu']==signal]['Điểm ngành'],out[out['Ngày tín hiệu']==signal]['Điểm ngành']);self.assertTrue(a['Lợi suất 20p (%)'].notna().all())
    def test_warning_sell_pressure(self):
        d=pd.DataFrame([{'Ngành':'A','Điểm ngành':70,'% 5p':-2,'GTGD 5/TB20':2,'Trên MA20 (%)':20,'RS 20':1,'Động lượng RS':1,'Trạng thái':'Dẫn dắt'}]);self.assertEqual(F.warnings_table(d).iloc[0]['Cảnh báo'],'Áp lực bán tăng')
    def test_old_position_alias(self):self.assertEqual(C.normalize_sub('Vị thế cổ phiếu ngành'),C.TABS[2])

if __name__=='__main__': unittest.main()
