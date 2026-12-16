import unittest
from pathlib import Path
import numpy as np
import pandas as pd
import min_sector_v3160 as C
import min_sector_leaders_v3163 as L
import watchlist as W

ROOT=Path(__file__).resolve().parents[1]/'data'

class Sector3164(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=pd.read_csv(ROOT/'eod_prices.csv')
        cls.day=pd.to_datetime(cls.raw['Ngày'],dayfirst=True).max()
        cls.groups=L.research_groups(C.groups_for(W.GROUPS),cls.raw,pd.read_csv(ROOT/'company_directory.csv'))
        cls.b,_=C.sector_benchmark(cls.raw,None,ROOT/'index_prices.csv',cls.day)
        cls.p,cls.v=L.price_panels(cls.raw,cls.day)
        cls.overview,_,_=C.analytics(cls.raw,cls.b,cls.groups,cls.day)

    def test_same_performance_four_periods(self):
        for n in L.PERIOD_LABELS:
            d,_,_=L.period_leaders(self.p,self.v,self.b,self.groups,n)
            both=d.dropna(subset=['% kỳ']).set_index('Ngành').join(self.overview.set_index('Ngành')[[f'% {n}p']])
            self.assertGreater(len(both),20)
            np.testing.assert_allclose(both['% kỳ'],both[f'% {n}p'],rtol=0,atol=1e-10)
            print('Matched overview/leader:',n,len(both),'groups')

    def test_flow_confirmation_and_dedup_denominator(self):
        p=pd.DataFrame({'A':[10,10,12],'B':[10,10,11],'C':[10,10,10]},index=pd.date_range('2026-01-01',periods=3)); v=p*0+1e6
        v.iloc[-1]=[2e6,2e6,1e6]
        d,s,_=L.period_leaders(p,v,p['C']*10,{'G':['A','B'],'H':['B','C']},1)
        g=d.set_index('Ngành').loc['G'];self.assertAlmostEqual(g['Tỷ trọng rổ (%)'],100*46/56);self.assertEqual(g['Xác nhận GTGD'],'Có')
        d2,_,_=L.period_leaders(p,v*.01,p['C']*10,{'G':['A','B'],'H':['B','C']},1)
        self.assertAlmostEqual(d2.set_index('Ngành').loc['G','Tỷ trọng rổ (%)'],g['Tỷ trọng rổ (%)'])
        v.iloc[-1]=1; d,_,_=L.period_leaders(p,v,p['C']*10,{'G':['A','B']},1)
        self.assertTrue(d.iloc[0]['Dẫn sóng']);self.assertEqual(d.iloc[0]['Xác nhận GTGD'],'Chưa')

    def test_caps_and_rank_independent(self):
        d,s,_=L.period_leaders(self.p,self.v,self.b,self.groups,1)
        codes=self.groups['Bán lẻ'];caps={c:1000+i*2000 for i,c in enumerate(codes)}
        a,total=L.filtered_members(s,codes,caps,0);b,before=L.filtered_members(s,codes,caps,5000)
        self.assertEqual(total,before);self.assertEqual(len(a),total);self.assertTrue(b['Vốn hóa (tỷ)'].ge(5000).all());self.assertTrue(a['% kỳ'].is_monotonic_decreasing)
        r=d.set_index('Ngành').loc['Bán lẻ'];self.assertIn('mã quan sát tăng giá',L.sector_note(r,b));self.assertNotIn('mua ròng',L.sector_note(r,b))

    def test_cap_audit_does_not_override(self):
        m=pd.DataFrame({'Giá':[13.6,20], 'Vốn hóa (tỷ)':[6959.42,100]},index=['PNJ','NONE'])
        a=L.cap_audit(m,pd.read_csv(ROOT/'shares_outstanding.csv')).set_index('Mã')
        self.assertAlmostEqual(a.loc['PNJ','Vốn hóa theo CP tham chiếu'],4549.2)
        self.assertEqual(a.loc['PNJ','Vốn hóa Stock Master'],6959.42)
        self.assertIn('Lệch nguồn',a.loc['PNJ','Kiểm tra']);self.assertEqual(a.loc['NONE','Kiểm tra'],'Thiếu đối chiếu')

    def test_conflicting_price_rows_no_arbitrary_pick(self):
        r=pd.DataFrame({'Mã':['A','A','B','B'],'Ngày':['15/12/2026']*4,'Giá đóng cửa':[10,11,12,12],'Khối lượng khớp lệnh':[100]*4})
        p,v=L.price_panels(r,self.day)
        self.assertNotIn('A',p.columns);self.assertEqual(p.iloc[0]['B'],12)

if __name__=='__main__':unittest.main()
