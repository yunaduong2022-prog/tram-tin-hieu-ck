import ast
import unittest
from pathlib import Path
import numpy as np
import pandas as pd
import min_sector_v3160 as C

ROOT=Path(__file__).resolve().parents[1]

def fixture():
    days=pd.bdate_range('2026-09-01',periods=70)
    rows=[]
    for j,c in enumerate(['AAA','AAB','AAC','BBB','BBC','BBD','OLD']):
        for k,day in enumerate(days):
            if c=='OLD' and k==69: continue
            price=10*(1+(0.002 if j<3 else -0.001))**k
            rows.append({'Mã':c,'Ngày':day,'Giá đóng cửa':price,'Khối lượng khớp lệnh':1000 if k<65 else 1500})
    return pd.DataFrame(rows),pd.Series(100,index=days),{'A':['AAA','AAB','AAC','OLD'],'B':['BBB','BBC','BBD']},days

class SectorTests(unittest.TestCase):
    def test_menu_migration(self):
        tree=ast.parse((ROOT/'nav.py').read_text())
        menu=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='MENU' for t in n.targets))
        self.assertEqual(menu['Ngành'],list(C.TABS)); self.assertEqual(len(C.ALIASES),6)
        for old,new in C.ALIASES.items(): self.assertEqual(C.normalize_sub(old),new); self.assertIn(new,C.TABS)
    def test_current_and_coverage(self):
        r,m,g,days=fixture(); d,s,day=C.analytics(r,m,g)
        self.assertEqual(day,days[-1]); self.assertNotIn('OLD',s.index)
        a=d.set_index('Ngành').loc['A']; self.assertEqual(a['Có giá'],3);self.assertEqual(a['Độ phủ điểm (%)'],75)
        self.assertTrue(np.isfinite(a['Điểm ngành']))
    def test_no_index_carry_forward(self):
        r,m,g,days=fixture(); d,s,_=C.analytics(r,m.iloc[:-1],g)
        self.assertTrue(d['Điểm ngành'].isna().all()); self.assertTrue((d['Trạng thái']=='Thiếu dữ liệu').all())
    def test_missing_volume(self):
        r,m,g,days=fixture();r.loc[r['Mã']=='AAA','Khối lượng khớp lệnh']=np.nan
        d,_,_=C.analytics(r,m,g); a=d.set_index('Ngành').loc['A'];self.assertEqual(a['Độ phủ điểm (%)'],50);self.assertTrue(pd.isna(a['Điểm ngành']))
    def test_zero_volume_is_not_missing(self):
        r,m,g,days=fixture();r.loc[r['Ngày'].isin(days[-5:]),'Khối lượng khớp lệnh']=0
        d,_,_=C.analytics(r,m,g);self.assertTrue((d['GTGD 5/TB20']==0).all());self.assertTrue(d['Điểm ngành'].notna().all())
    def test_aligned_period_and_asof(self):
        r,m,g,days=fixture();d,s,day=C.analytics(r,m,g,days[-3]);self.assertEqual(day,days[-3]);self.assertIn('OLD',s.index)
        self.assertAlmostEqual(s.loc['AAA','RS 20'],100*(1.002**20-1))
    def test_cap_filter_and_rs_invariance(self):
        r,m,g,_=fixture();d,s,_=C.analytics(r,m,g);sc=pd.DataFrame({'Mã':['AAA','AAB','AAC'],'Score':[2,9,5],'Trạng thái FA':['Tốt','Tốt','Thiếu']})
        cap={'AAA':8000,'AAB':6000};t=C.stock_table(s,g['A'],cap,sc);f=C.stock_table(s,g['A'],cap,sc,5000)
        self.assertEqual(t['Mã'].tolist(),['AAB','AAC','AAA']);self.assertEqual(f['Mã'].tolist(),['AAB','AAA']);self.assertEqual(f.columns[-1],'Trạng thái FA');self.assertTrue(pd.isna(t.set_index('Mã').loc['AAC','Vốn hóa (tỷ)']))
        pd.testing.assert_series_equal(f.set_index('Mã')['RS ngành'],t.set_index('Mã').loc[f['Mã'],'RS ngành'])
    def test_groups(self):
        import watchlist as W
        out=C.groups_for(W.GROUPS);children=[set(v) for k,v in out.items() if k.startswith('BĐS ')]
        self.assertEqual(set.union(*children),set(W.GROUPS['Bất động sản']));self.assertEqual(sum(map(len,children)),len(set.union(*children)))
        self.assertNotIn('Họ Vingroup',out);self.assertNotIn('Bất động sản',out)
    def test_rotation_quadrants(self):
        self.assertEqual([C._rotation(x,y) for x,y in [(1,1),(-1,1),(1,-1),(-1,-1),(0,1),(np.nan,1)]],['Dẫn dắt','Cải thiện','Suy yếu','Tụt hậu','Trung tính','Thiếu dữ liệu'])
    def test_empty(self):
        d,s,day=C.analytics(pd.DataFrame(),pd.Series(dtype=float),{});self.assertTrue(d.empty);self.assertIsNone(day)
    def test_real_eod(self):
        import watchlist as W
        r=pd.read_csv(ROOT/'data/eod_prices.csv');idx=pd.read_csv(ROOT/'data/index_prices.csv');idx=idx[idx['Mã']=='VNINDEX'].copy();idx['Ngày']=pd.to_datetime(idx['Ngày'],dayfirst=True);m=idx.set_index('Ngày')['Giá đóng cửa']
        d,s,day=C.analytics(r,m,C.groups_for(W.GROUPS));self.assertFalse(d.empty);self.assertTrue(d['Điểm ngành'].notna().any());self.assertTrue(d['Điểm ngành'].dropna().between(0,100).all());self.assertTrue(d['Độ phủ điểm (%)'].between(0,100).all())
        expected=r.loc[pd.to_datetime(r['Ngày'],dayfirst=True)==day,'Mã'].nunique(); self.assertLessEqual(len(s),expected)
        print(f'EOD {day:%Y-%m-%d}: {len(s)} current symbols, {len(d)} groups, {d["Điểm ngành"].count()} scored groups')

if __name__=='__main__':unittest.main()
