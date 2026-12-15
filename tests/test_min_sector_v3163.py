import unittest
from pathlib import Path
import numpy as np
import pandas as pd
import min_sector_v3160 as C
import min_sector_leaders_v3163 as L
import watchlist as W

ROOT=Path(__file__).resolve().parents[1]/'data'

class LeadersTests(unittest.TestCase):
    def setUp(self):
        self.dates=pd.bdate_range('2026-01-01',periods=125)
        self.p=pd.DataFrame({c:10*(1+j/1000)**np.arange(125) for j,c in enumerate(['AAA','AAB','AAC','BBB','BBC','BBD'],1)},index=self.dates)
        self.v=pd.DataFrame(100000,index=self.dates,columns=self.p.columns)
        self.b=pd.Series(100,index=self.dates);self.g={'A':['AAA','AAB','AAC'],'B':['BBB','BBC','BBD']}
    def test_all_periods_and_leader(self):
        for n in (1,5,20,60):
            d,s,br=L.period_leaders(self.p,self.v,self.b,self.g,n)
            self.assertEqual(d.iloc[0]['Ngành'],'B');self.assertEqual(d.iloc[0]['Mã dẫn đầu'],'BBD');self.assertTrue(d.iloc[0]['Dẫn sóng'])
            self.assertAlmostEqual(s.loc['BBD','% kỳ'],100*(1.006**n-1));self.assertEqual(br,0)
            q=L.comparison(self.p,['BBD','AAA'],n,self.b);self.assertEqual(len(q),n+1);self.assertAlmostEqual(q.iloc[-1]['BBD']-100,s.loc['BBD','% kỳ'])
    def test_turnover_same_period(self):
        p=self.p*0+10;v=self.v.copy();v.iloc[-5:]*=3
        d,s,_=L.period_leaders(p,v,self.b,self.g,5);self.assertAlmostEqual(d.iloc[0]['GTGD TB (tỷ)'],9);self.assertAlmostEqual(d.iloc[0]['GTGD tăng (%)'],200)
        d1,_,_=L.period_leaders(p,v,self.b,self.g,1);self.assertAlmostEqual(d1.iloc[0]['GTGD tăng (%)'],0)
    def test_missing_benchmark_not_leader(self):
        d,_,_=L.period_leaders(self.p,self.v,self.b.iloc[:-1],self.g,5);self.assertTrue(d['RS kỳ'].isna().all());self.assertFalse(d['Dẫn sóng'].any())
    def test_missing_volume_not_zero(self):
        self.v.loc[self.dates[-1],['AAA','AAB']]=np.nan
        d,_,_=L.period_leaders(self.p,self.v,self.b,self.g,1);a=d.set_index('Ngành').loc['A'];self.assertTrue(pd.isna(a['GTGD TB (tỷ)']));self.assertEqual(a['Mã đủ GTGD'],1)
    def test_small_basket_distinct(self):
        d,_,_=L.period_leaders(self.p,self.v,self.b,{'A':['AAA']},1);self.assertEqual(d.iloc[0]['Chất lượng'],'Rổ ít mã');self.assertTrue(pd.isna(d.iloc[0]['% kỳ']))
    def test_score_does_not_depend_on_other_baskets(self):
        raw=self.p.stack().rename('Giá đóng cửa').rename_axis(['Ngày','Mã']).reset_index();raw['Khối lượng khớp lệnh']=1000
        a,_,_=C.analytics(raw,self.b,self.g);b,_,_=C.analytics(raw,self.b,{'A':self.g['A']})
        self.assertAlmostEqual(a.set_index('Ngành').loc['A','Điểm ngành'],b.iloc[0]['Điểm ngành'])
    def test_real_eod_leaders(self):
        raw=pd.read_csv(ROOT/'eod_prices.csv'); day=pd.to_datetime(raw['Ngày'],dayfirst=True).max(); benchmark,_=C.sector_benchmark(raw,None,ROOT/'index_prices.csv',day)
        groups=L.research_groups(C.groups_for(W.GROUPS),raw,pd.read_csv(ROOT/'company_directory.csv')); p,v=L.price_panels(raw,day)
        self.assertIn('Đá xây dựng',groups); self.assertIn('Công nghệ',groups)
        for n in (1,5,20,60):
            d,s,br=L.period_leaders(p,v,benchmark,groups,n);self.assertGreater(d['% kỳ'].count(),5);self.assertGreater(d['GTGD TB (tỷ)'].count(),5);self.assertTrue(np.isfinite(br));self.assertTrue(d['Mã đủ kỳ'].le(d['Rổ']).all())
            print('EOD',day.date(),n,'phiên:',int(d['Dẫn sóng'].sum()),'dẫn sóng;',d['% kỳ'].count(),'nhóm có hiệu suất;',d['GTGD tăng (%)'].count(),'nhóm có so sánh GTGD')

if __name__=='__main__':unittest.main()
