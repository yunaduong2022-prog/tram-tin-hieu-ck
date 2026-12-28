import copy
import unittest
from unittest.mock import patch
import pandas as pd
import sector_investment_v33181b29 as I
import sector_preview_v33181b28 as P
import sector_master_v33181b2 as M
from sector_subindustry_v33181b27 import ISSUER_RULES
from test_sector_preview_v33181b28 import fixture


def doc():
    d=fixture();d['rows']=[r for r in d['rows'] if r['symbol']!='AAA']
    for code,path in [('PHR',I.CHEM_PATH),('AAA',I.CHEM_PATH),('HPG',I.STEEL_PATH),('KSB',ISSUER_RULES['KSB'][1])]:
        p,c,s=M.mapping(path);d['rows'].append(dict(symbol=code,exchange='HOSE',parent=p,child=c,mapping=s,icb=[list(x) for x in path],security_type='stock',listing_status='unknown'))
    return d

class Investment(unittest.TestCase):
    def setUp(self):
        self.d=doc();self.dates=pd.bdate_range(end='2026-12-25',periods=121);self.end=self.dates[-1];self.b=pd.Series(range(1000,1121),index=self.dates,dtype=float)
        self.raw=pd.DataFrame([{'Mã':c,'Ngày':day,'Giá đóng cửa':10+i*.1,'Khối lượng khớp lệnh':1000} for c in ['PHR','HPG','AAA','KSB','NNC','HT1','FPT'] for i,day in enumerate(self.dates)])
    def test_exposure_cross_sector(self):
        m=I.themes(self.d);self.assertEqual(m['PHR']['groups'],('Cao su','BĐS khu công nghiệp'));self.assertEqual(I.theme_members(m,'BĐS khu công nghiệp'),['KSB','PHR']);self.assertIn('HRC',m['HPG']['groups']);self.assertIn('Nhựa & bao bì',m['AAA']['groups'])
    def test_no_mutation_or_double_count(self):
        original=copy.deepcopy(self.d);cat=P.catalog(self.d);I.themes(self.d);self.assertEqual(self.d,original);self.assertEqual(cat,P.catalog(self.d));self.assertEqual(P.select_members(cat,'Hóa chất'),['AAA','PHR']);self.assertNotIn('PHR',P.select_members(cat,'Bất động sản'));self.assertEqual(sum(map(len,cat['parents'].values())),len(set(sum(cat['parents'].values(),[]))))
    def test_changed_context_excluded(self):
        next(r for r in self.d['rows'] if r['symbol']=='PHR')['icb']=[];self.assertNotIn('PHR',I.themes(self.d))
    def test_conflict_excluded(self):
        next(r for r in self.d['rows'] if r['symbol']=='PHR')['mapping']='icb_conflict';self.assertNotIn('PHR',I.themes(self.d))
    def test_expired_review(self):
        self.d['observed_date']='2027-05-01';self.assertEqual(I.themes(self.d),{})
    def test_theme_table_no_aggregate(self):
        r=P.calculate(self.d,self.raw,self.end,self.b,5);t=I.theme_table(r,I.themes(self.d),'BĐS khu công nghiệp');self.assertEqual(set(t['Mã']),{'PHR','KSB'});self.assertNotIn('Điểm ngành',t);self.assertNotIn('Tỷ trọng rổ (%)',t)
    def test_metadata_missing_and_zero(self):
        t=I.enrich(pd.DataFrame({'Mã':['AAA','PHR','HPG']}),{'PHR':'Tên PHR'},{'PHR':100,'HPG':0});self.assertTrue(pd.isna(t.iloc[0]['Vốn hóa TC (tỷ)']));self.assertEqual(t.iloc[1]['Vốn hóa TC (tỷ)'],100);self.assertTrue(pd.isna(t.iloc[2]['Vốn hóa TC (tỷ)']))
    def test_note_relative_not_absolute(self):
        n=I.note({'% kỳ':-2,'RS kỳ':3,'GTGD tăng (%)':12});self.assertIn('giảm ít hơn',n);self.assertIn('không phải mua ròng',n);self.assertNotIn('mua mạnh',n)
    def test_ranking_and_coverage(self):
        r=P.calculate(self.d,self.raw,self.end,self.b,5);t=I.sector_table(r,'RS kỳ');self.assertIn('Độ phủ',t);self.assertEqual(set(t['Ngành']),set(r['catalog']['parents']));self.assertRaises(ValueError,I.sector_table,r,'bad')
    def test_gap_audit_matches_metrics_each_period(self):
        raw=self.raw[~((self.raw['Mã']=='PHR')&(self.raw['Ngày']==self.end)) & ~((self.raw['Mã']=='AAA')&(self.raw['Ngày']==self.dates[-6]))]
        a=I.price_gap_audit(self.d,raw,self.end,self.b);self.assertEqual(len(a),4*len(P.catalog(self.d)['rows']))
        for k,n in P.PERIODS.items():
            r=P.calculate(self.d,raw,self.end,self.b,n);valid=set(r['stocks'].dropna(subset=['% kỳ']).index);actual=set(a.loc[(a['Kỳ']==k)&(a['Trạng thái']=='ĐỦ GIÁ HAI MỐC'),'Mã']);self.assertEqual(valid,actual)
        self.assertEqual(a[(a['Mã']=='PHR')&(a['Kỳ']=='Tuần')].iloc[0]['Trạng thái'],'THIẾU GIÁ CUỐI KỲ');self.assertEqual(a[(a['Mã']=='AAA')&(a['Kỳ']=='Tuần')].iloc[0]['Trạng thái'],'THIẾU GIÁ ĐẦU KỲ')
    def test_bad_benchmark(self):
        a=I.price_gap_audit(self.d,self.raw,self.end,self.b.iloc[:-1]);self.assertEqual(set(a['Trạng thái']),{'THIẾU LỊCH VNINDEX / SNAPSHOT'})
    def test_display_missing_and_numeric_copy(self):
        import sector_preview_ui_v33181b28 as UI
        class St:
            def dataframe(self,styler,**kwargs):self.view=styler.data;self.styler=styler;styler._compute()
        t=pd.DataFrame({'Mã':['A','B'],'% kỳ':[1.2,float('nan')],'Vốn hóa TC (tỷ)':[None,20.]});st=St();UI._frame(st,t);self.assertEqual(st.view['% kỳ'].iloc[0],1.2);self.assertTrue(pd.isna(st.view['% kỳ'].iloc[1]));self.assertEqual(st.styler._display_funcs[(0,1)](1.2),'+1.20');self.assertEqual(st.styler._display_funcs[(1,1)](float('nan')),'—');self.assertEqual(st.styler._display_funcs[(1,2)](20.),'20.00');self.assertTrue(pd.isna(t.iloc[1]['% kỳ']))

if __name__=='__main__':unittest.main()
