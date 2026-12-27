import unittest, tempfile, copy
from pathlib import Path
import pandas as pd
import sector_unified_v33181b30 as U
import sector_preview_v33181b28 as P
import sector_investment_v33181b29 as I
from test_sector_investment_v33181b29 import doc

class Unified(unittest.TestCase):
    def setUp(self):
        self.d=doc(); self.days=pd.bdate_range(end='2026-12-25',periods=121);self.end=self.days[-1]
        self.b=pd.Series(range(1000,1121),index=self.days,dtype=float)
        self.raw=pd.DataFrame([{'Mã':c,'Ngày':day,'Giá đóng cửa':10+i*.1,'Khối lượng khớp lệnh':1000} for c in ['PHR','HPG','AAA','KSB','NNC','HT1','FPT'] for i,day in enumerate(self.days)])
    def result(self,n=5):return U.calculate(self.d,self.raw,self.end,self.b,n)
    def test_three_tabs(self):
        self.assertEqual(len(U.TABS),3)
        self.assertEqual(U.route('Tổng quan ngành'),U.TABS[0]);self.assertEqual(U.route('Sức mạnh cổ phiếu'),U.TABS[0]);self.assertEqual(U.route('Triển vọng ngành'),U.TABS[2]);self.assertEqual(U.route('Tài chính & Định giá'),U.TABS[2]);self.assertEqual(U.route('Luân chuyển dòng tiền'),U.TABS[1])
    def test_heatmap_exact_members_no_duplicate(self):
        c=P.catalog(self.d); g=U.heatmap_groups(self.d,c['rows']);self.assertEqual(g,c['parents']);self.assertEqual(len(sum(g.values(),[])),len(set(sum(g.values(),[]))));self.assertNotIn('PHR',g.get('Bất động sản',[]));self.assertNotIn('CMG',sum(g.values(),[]))
    def test_heatmap_keep_unknown_quote(self):
        ctx={'codes':['HPG','OTHER'],'quotes':{'HPG':{'pct':2}},'catalog_complete':True};x=U.heatmap_context(self.d,ctx);self.assertIn('PHR',x['codes']);self.assertIsNone(x['quotes']['PHR']['pct']);self.assertEqual(x['quotes']['HPG']['pct'],2);self.assertNotIn('OTHER',x['codes']);self.assertTrue(ctx['catalog_complete'])
    def test_scores_unchanged(self):
        r=self.result();p=P.calculate(self.d,self.raw,self.end,self.b,5);pd.testing.assert_frame_equal(r['scores'],p['scores']);self.assertEqual(set(r['scores']['Ngành']),set(r['catalog']['parents']))
    def test_period_sessions_exact(self):
        for n in P.PERIODS.values():self.assertEqual(U.sessions(self.b,self.end,n),list(self.days[-n:]))
        self.assertEqual(U.sessions(self.b.iloc[:-1],self.end,5),[])
    def test_members_with_missing_price(self):
        self.raw=self.raw[self.raw['Mã']!='PHR'];r=self.result();t=U.full_members(r,'Hóa chất');self.assertEqual(set(t['Mã']),{'AAA','PHR'});self.assertTrue(pd.isna(t.set_index('Mã').loc['PHR','Giá']))
    def test_cap_filter_does_not_change_members(self):
        r=self.result();before=copy.deepcopy(r['catalog']);t=U.full_members(r,'Hóa chất',cap_map={'AAA':200,'PHR':600},min_cap=500);self.assertEqual(t['Mã'].tolist(),['PHR']);self.assertEqual(before,r['catalog'])
    def test_stock_fa_no_fake_zero(self):
        t=U.full_members(self.result(),'Hóa chất',screener=pd.DataFrame({'Mã':['AAA'],'Score':[0],'Điểm FA':[0]}));x=t.set_index('Mã');self.assertEqual(x.loc['AAA','Điểm FA'],0);self.assertTrue(pd.isna(x.loc['PHR','Điểm FA']));self.assertEqual(x.loc['PHR','Trạng thái FA'],'Chưa đánh giá')
    def records(self):
        return pd.DataFrame([['A','2026-12-01','2027','https://a.example/report','Thép','Khả quan','Nội dung A','Rủi ro','3','yes'],['B','2026-12-03','2027','https://b.example/report','Hóa chất','Trung lập','Nội dung B','','4','yes'],['C','2026-12-03','2027','https://c.example/report','Thép','Kém khả quan','Nội dung C','','5','no']],columns=U.FIELDS)
    def test_consensus_missing_not_neutral(self):
        t,e,n=U.broker_summary(self.records(),['Thép','Hóa chất'],self.end,'2027');self.assertEqual(n,2);a=t.set_index('Ngành').loc['Thép'];self.assertEqual(a['Khả quan'],1);self.assertEqual(a['Trung lập'],0);self.assertEqual(a['Chưa có ý kiến đúng phạm vi'],1)
    def test_no_reports_no_zero_consensus(self):
        t,e,n=U.broker_summary(pd.DataFrame(columns=U.FIELDS),['Thép'],self.end,'2027');self.assertTrue(t.empty);self.assertEqual(n,0)
    def test_report_latest_and_future(self):
        x=self.records();r=x.iloc[0].copy();r['report_date']='2026-12-04';r['stance']='Trung lập';f=r.copy();f['report_date']='2027-01-01';f['stance']='Kém khả quan';x=pd.concat([x,pd.DataFrame([r,f])],ignore_index=True);t,e,n=U.broker_summary(x,['Thép','Hóa chất'],self.end,'2027');self.assertEqual(t.set_index('Ngành').loc['Thép','Trung lập'],1)
    def test_conflicting_report_fails(self):
        x=self.records();r=x.iloc[0].copy();r['stance']='Trung lập';x=pd.concat([x,pd.DataFrame([r])]);self.assertRaises(ValueError,U.broker_summary,x,['Thép','Hóa chất'],self.end,'2027')
    def test_invalid_url(self):
        x=self.records();x.loc[0,'report_url']='javascript:alert(1)';self.assertRaises(ValueError,U.broker_summary,x,['Thép','Hóa chất'],self.end,'2027')
    def test_local_reports_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'reports.csv';self.records().to_csv(p,index=False);self.assertRaises(ValueError,U.local_reports,p,'0.0.0.0');self.assertRaises(ValueError,U.local_reports,p,'127.0.0.1',tmp);self.assertEqual(len(U.local_reports(p,'127.0.0.1')),3)
    def test_valuation_guard(self):
        d=pd.DataFrame({'Mã':['AAA','AAA','PHR','HPG'],'Cập nhật':['01/12/2026','26/12/2026','01/12/2026','01/12/2026'],'P/E':[5,99,-2,10],'P/B':[1,9,0,2]});x=U.valuation_snapshot(['AAA','PHR'],d,self.end).set_index('Mã');self.assertEqual(x.loc['AAA','P/E'],5);self.assertTrue(pd.isna(x.loc['PHR','P/B']));self.assertNotIn('HPG',x.index)
    def test_preview_guard_in_routes(self):
        app=Path('app.py').read_text(encoding='utf-8');nav=Path('nav.py').read_text(encoding='utf-8');self.assertIn("st.session_state['_min_b30_preview'] = _b30_doc is not None",app);self.assertIn('if _b30_doc is not None:',app);self.assertIn("if main == 'Ngành' and _sector_preview():",nav)

if __name__=='__main__':unittest.main()
