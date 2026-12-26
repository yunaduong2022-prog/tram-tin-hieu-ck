import csv,tempfile,unittest
from pathlib import Path
import pandas as pd
import sector_universe_v33181 as U

class Universe(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.d='2026-12-25'
    def tearDown(self):self.tmp.cleanup()
    def write(self,name,cols,rows):
        with (self.root/name).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f);w.writerow(cols);w.writerows(rows)
    def directory(self,rows):self.write('company_directory.csv',['symbol','company_name','industry','sector_l2','as_of','market_cap'],rows)
    def ranks(self,rows):self.write('xep_hang_nganh.csv',['Mã CP','Ngành','Nhóm trong app','Cập nhật'],rows)
    def universe(self,obs=(),priced=(),listing=(),day=None):return U.build(self.root,day or self.d,obs,priced,listing)
    def bycode(self,u):return {r['symbol']:r for r in u['rows']}
    def listing(self,s,ex,d,kind='stock',state='unknown',src='SSI_STOCK_INFO_OBSERVED'):
        return dict(symbol=s,exchange=ex,evidence_date=d,security_type=kind,listing_status=state,source=src)
    def test_two_levels_parent_union(self):
        self.directory([['FPT','A','Công nghệ thông tin','','2026-12-25',''],['CMG','B','Công nghệ – Viễn thông','CNTT','2026-12-25','1'],['VGI','C','Viễn thông','','2026-12-25','']]);u=self.universe()
        self.assertEqual(U.groups(u),{'Công nghệ – Viễn thông':['CMG','FPT','VGI']}); self.assertEqual(U.groups(u,'Công nghệ – Viễn thông')['Công nghệ thông tin'],['CMG','FPT'])
    def test_auto_discovery_no_cap_or_price_requirement(self):
        self.directory([['FPT','A','CNTT','','2026-12-25','0']]);self.assertEqual(len(self.universe()['rows']),1)
        self.directory([['FPT','A','CNTT','','2026-12-25','0'],['AAA','B','CNTT','','2026-12-25','']]);u=self.universe();self.assertIn('AAA',U.groups(u)['Công nghệ – Viễn thông']);self.assertFalse(self.bycode(u)['AAA']['price_asof'])
    def test_missing_classification_remains(self):
        self.directory([['AAA','A','','','','']]);u=self.universe(['BBB'],['BBB']);self.assertEqual(set(self.bycode(u)),{'AAA','BBB'});self.assertEqual(U.summary(u)['classified'],0)
    def test_rank_source_no_ticker_guess(self):
        self.ranks([['FOC','Công nghệ viễn thông','Công nghệ','25/12/2026'],['VGI','Công nghệ viễn thông','Viễn thông','25/12/2026']]);u=self.universe();r=self.bycode(u);self.assertEqual(r['FOC']['child'],U.NO_CHILD);self.assertEqual(r['VGI']['child'],'Viễn thông & hạ tầng viễn thông')
    def test_cross_source_conflict(self):
        self.directory([['AAA','A','Ngân hàng','','2026-12-25','']]);self.ranks([['AAA','Thép','','25/12/2026']]);r=self.bycode(self.universe())['AAA'];self.assertEqual(r['classification'],'conflict');self.assertEqual(r['parent'],U.UNKNOWN)
    def test_duplicate_same_source_not_double_counted(self):
        self.ranks([['AAA','Thép','','25/12/2026']]*2);self.assertEqual(U.groups(self.universe()),{'Thép':['AAA']})
    def test_latest_same_source_no_future(self):
        self.ranks([['AAA','Thép','','24/12/2026'],['AAA','Ngân hàng','','25/12/2026'],['AAA','Bảo hiểm','','28/12/2026']]);self.assertEqual(U.groups(self.universe()),{'Ngân hàng':['AAA']});self.assertEqual(U.groups(self.universe(day='2026-12-24')),{'Thép':['AAA']})
    def test_exchange_effective_observation(self):
        a=[self.listing('AAA','HNX','2026-12-23'),self.listing('AAA','HOSE','2026-12-28')];r=self.bycode(self.universe(listing=a))['AAA'];self.assertEqual(r['exchange'],'HNX');self.assertEqual(self.bycode(self.universe(listing=a,day='2026-12-28'))['AAA']['exchange'],'HOSE')
    def test_listing_hint_not_verified(self):
        a=[self.listing('AAA','HOSE','2026-12-25',src='DATED_LISTING_EVENT_HINT')];self.assertEqual(self.bycode(self.universe(['AAA'],listing=a))['AAA']['exchange'],U.UNKNOWN)
    def test_suspended_retained_delisted_and_other_excluded(self):
        a=[self.listing('AAA','HOSE',self.d,state='suspended'),self.listing('BBB','HOSE',self.d,state='delisted'),self.listing('CCC','HOSE',self.d,kind='other')];u=self.universe(['AAA','BBB','CCC'],listing=a);self.assertEqual(set(self.bycode(u)),{'AAA'});self.assertEqual(len(u['excluded']),2)
    def test_same_day_board_conflict(self):
        a=[self.listing('AAA','HOSE',self.d),self.listing('AAA','HNX',self.d)];r=self.bycode(self.universe(listing=a))['AAA'];self.assertTrue(r['exchange_conflict']);self.assertEqual(r['exchange'],U.UNKNOWN)
    def test_themes_never_main(self):
        self.ranks([['AAA','Đầu tư công','','25/12/2026'],['BBB','Họ Gelex','','25/12/2026']]);self.assertEqual(U.groups(self.universe()),{})
    def test_unknown_taxonomy_not_guessed(self):
        self.ranks([['AAA','New category','','25/12/2026']]);self.assertEqual(self.bycode(self.universe())['AAA']['parent'],U.UNMAPPED)
    def test_price_exact_session_missing_not_zero(self):
        raw=pd.DataFrame({'Mã':['AAA','BBB','CCC','DDD','EEE','VNINDEX'],'Ngày':['24/12/2026','25/12/2026','25/12/2026','28/12/2026',None,'25/12/2026'],'Giá đóng cửa':[5,6,0,9,10,100]});obs,now=U.raw_symbols(raw,U.day(self.d));self.assertEqual(obs,{'AAA','BBB'});self.assertEqual(now,{'BBB'})
    def test_optional_provider_source_explicit_hierarchy(self):
        self.write('widata_sector_membership.csv',['symbol','observed_date','security_type','sector_l1','sector_l2'],[['AAA',self.d,'stock','Công nghệ','Mạng dữ liệu'],['BBB',self.d,'other','Công nghệ','']]);u=self.universe();self.assertEqual(U.groups(u,'Công nghệ – Viễn thông'),{'Mạng dữ liệu':['AAA']})
    def test_no_unknown_exchange_inferred_from_eod(self):
        r=self.bycode(self.universe(['AAA'],['AAA']))['AAA'];self.assertEqual(r['exchange'],U.UNKNOWN);self.assertTrue(r['price_asof'])
    def test_child_conflict_keeps_single_parent(self):
        self.directory([['AAA','A','CNTT','','2026-12-25','']]);self.ranks([['AAA','Viễn thông','','25/12/2026']]);r=self.bycode(self.universe())['AAA'];self.assertEqual(r['classification'],'child_conflict');self.assertEqual(r['child'],U.NO_CHILD)
    def test_bctc_does_not_gate_membership(self):
        self.directory([['AAA','A','CNTT','','2026-12-25',''],['BBB','B','CNTT','','2026-12-25','']]);self.write('bctc.csv',['Mã','Kỳ BCTC'],[['AAA','Q3/26']]);u=self.universe();self.assertEqual(U.summary(u)['classified'],2);self.assertEqual(U.summary(u)['bctc_record'],1)

    def test_listing_tuple_contract(self):
        rows=[('AAA',self.listing('AAA','HNX','2026-12-23')),('AAA',self.listing('AAA','HOSE','2026-12-28'))]
        self.assertEqual(self.bycode(self.universe(listing=rows))['AAA']['exchange'],'HNX')
        self.assertEqual(self.bycode(self.universe(listing=rows,day='2026-12-28'))['AAA']['exchange'],'HOSE')
    def test_mismatched_tuple_symbol_rejected(self):
        with self.assertRaisesRegex(ValueError,'symbol mismatch'):
            self.universe(listing=[('BBB',self.listing('AAA','HOSE',self.d))])
    def test_invalid_listing_shape_rejected(self):
        for bad in [('AAA',None),('AAA',),42]:
            with self.subTest(bad=bad),self.assertRaisesRegex(ValueError,'observation shape'):
                self.universe(listing=[bad])
    def test_real_security_listing_adapter(self):
        # Exercise the actual existing reader, not a mocked observations() function.
        import security_listing as S
        self.ranks([['FPT','Công nghệ viễn thông','CNTT','25/12/2026'],['CMG','Công nghệ viễn thông','CNTT','25/12/2026']])
        S.save_catalog(self.root,self.d,{'FPT':('HOSE','stock'),'CMG':('HOSE','stock'),'AAA':('HOSE','other')})
        self.write('security_listing_events.csv',['symbol','exchange','security_type','effective_from','effective_to','reviewed_through','source_url','confirmation_url'],[['VGI','HNX','stock','2026-12-23','','2026-12-25','https://example.test/source','https://example.test/confirm']])
        observed=S.observations(self.root,self.d)
        self.assertTrue(any(isinstance(x,tuple) and x[0]=='FPT' for x in observed))
        self.assertTrue(any(x[0]=='VGI' and x[1]['source']=='DATED_LISTING_EVENT_HINT' for x in observed))
        raw=pd.DataFrame({'Mã':['FPT','AAA'],'Ngày':[self.d,self.d],'Giá đóng cửa':[25,10]})
        u=U.from_raw(raw,self.d,self.root);r=self.bycode(u)
        self.assertEqual(u['issues'],[])
        self.assertEqual(r['FPT']['exchange'],'HOSE');self.assertTrue(r['FPT']['price_asof'])
        self.assertEqual(r['CMG']['exchange'],'HOSE');self.assertFalse(r['CMG']['price_asof'])
        self.assertEqual(r['VGI']['exchange'],U.UNKNOWN)
        self.assertNotIn('AAA',r);self.assertEqual(U.groups(u)['Công nghệ – Viễn thông'],['CMG','FPT'])


    def test_actual_ranking_headers(self):
        self.write('xep_hang_nganh.csv',['Ngành','STT','Mã','Xếp hạng','Kỳ','Cập nhật nguồn'],[['Công nghệ viễn thông',1,'FPT',2,'Q3/26','25/12/2026'],['Viễn thông',2,'VGI',3,'Q3/26','2026-12-25']])
        u=self.universe();self.assertEqual(U.groups(u),{'Công nghệ – Viễn thông':['FPT','VGI']});self.assertEqual(U.summary(u)['dated_or_mixed_classified'],2)
        self.assertEqual(U.summary(u)['source_diagnostics']['xep_hang_nganh.csv']['dated_rows'],2)
    def test_actual_ranking_alias_conflict(self):
        self.write('xep_hang_nganh.csv',['Ngành','Mã','Mã CP','Cập nhật nguồn','Cập nhật'],[['Thép','AAA','BBB',self.d,self.d],['Thép','CCC','CCC',self.d,'24/12/2026']]);u=self.universe()
        self.assertEqual(U.groups(u),{});self.assertEqual(U.summary(u)['source_diagnostics']['xep_hang_nganh.csv'],{'invalid_or_conflicting_symbol':1,'conflicting_dates':1})
    def test_actual_ranking_bad_and_future_dates(self):
        self.write('xep_hang_nganh.csv',['Ngành','Mã','Cập nhật nguồn'],[['Thép','AAA','Q3/26'],['Thép','BBB','28/12/2026'],['Thép','CCC','25/12']]);u=self.universe()
        self.assertEqual(U.groups(u),{});self.assertEqual(U.summary(u)['source_diagnostics']['xep_hang_nganh.csv']['invalid_date'],2);self.assertIn('25/12',U.summary(u)['invalid_date_samples']['xep_hang_nganh.csv'])
    def test_bctc_current_only_with_board_hint(self):
        self.write('bctc.csv',['Mã','Ngành','Sàn','Kỳ BCTC','DT thuần TTM (tỷ)'],[['CMG','Công nghệ','HOSE','Q3/26',10],['FOX','Viễn thông','UPCOM','Q3/26',20]])
        raw=pd.DataFrame({'Mã':['CMG'],'Ngày':[self.d],'Giá đóng cửa':[10]});u=U.from_raw(raw,self.d,self.root);r=self.bycode(u)
        self.assertEqual(U.groups(u),{'Công nghệ – Viễn thông':['CMG','FOX']});self.assertEqual(r['FOX']['exchange'],U.UNKNOWN);self.assertEqual(r['FOX']['exchange_snapshot_hint'],'UPCOM');self.assertEqual(r['FOX']['source_dates'],'undated');self.assertEqual(U.summary(u)['snapshot_undated_only'],2)
        self.assertEqual(U.groups(U.from_raw(raw,'2026-12-24',self.root)),{})
    def test_bctc_conflict_not_silently_overwritten(self):
        self.ranks([['AAA','Thép','',self.d]]);self.write('bctc.csv',['Mã','Ngành','Kỳ BCTC'],[['AAA','Ngân hàng','Q3/26']]);u=U.build(self.root,self.d,current_snapshot=True)
        self.assertEqual(self.bycode(u)['AAA']['classification'],'conflict')
    def test_missing_date_current_only(self):
        self.write('xep_hang_nganh.csv',['Ngành','Mã','Cập nhật nguồn'],[['Thép','AAA','']]);self.assertEqual(U.groups(self.universe()),{})
        u=U.build(self.root,self.d,current_snapshot=True);self.assertEqual(U.summary(u)['snapshot_undated_only'],1);self.assertEqual(self.bycode(u)['AAA']['source_dates'],'undated')
    def test_source_label_diagnostics(self):
        self.write('xep_hang_nganh.csv',['Ngành','Mã','Cập nhật nguồn'],[['Nhãn mới','AAA',self.d],['Công nghệ','BBB',self.d]]);s=U.summary(self.universe());self.assertEqual(s['source_labels']['xep_hang_nganh.csv'],{'Nhãn mới':1,'Công nghệ':1});self.assertEqual(s['source_diagnostics']['xep_hang_nganh.csv']['unmapped_label'],1)

if __name__=='__main__':unittest.main()
