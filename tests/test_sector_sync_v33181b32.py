import unittest, tempfile, json, copy, datetime as dt
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import pandas as pd
import sector_sync_v33181b32 as S
import sector_preview_v33181b28 as P
import sector_master_v33181b2 as M
from test_sector_preview_v33181b28 import fixture


class Sync(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup)
        self.home=Path(self.t.name); self.root=self.home/'repo';self.root.mkdir()
        self.seed=self.home/'snapshot.json';self.old=fixture();self.old.update(observed_date='2020-01-01',observed_at='2020-01-01T19:00:00+07:00');self.seed.write_text(json.dumps(self.old),encoding='utf8')
        self.new=copy.deepcopy(self.old);self.new.update(observed_date='2020-01-02',observed_at='2020-01-02T19:00:00+07:00')
        for r in self.new['rows']:
            if r['symbol']=='CMG':r['exchange']='HOSE'
        self.calls=0
        p=patch.multiple(M,MIN_REFERENCE=3,MIN_ICB_COVERAGE=.65);p.start();self.addCleanup(p.stop)
    def run_probe(self,cmd,**kw):
        self.calls+=1; self.assertNotIn('--publish',cmd)
        Path(cmd[cmd.index('--private-snapshot')+1]).write_text(json.dumps(self.new),encoding='utf8')
        Path(cmd[cmd.index('--report')+1]).write_text('{}',encoding='utf8')
        return SimpleNamespace(returncode=0)
    def refresh(self,asof='2020-01-02',runner=None,address='127.0.0.1'):
        return S.refresh(self.seed,address,asof,self.root,loader=P.load_private,runner=runner or self.run_probe)
    def test_auto_refresh_once_and_reuse(self):
        x,n=self.refresh();self.assertEqual(x,self.new);self.assertEqual(self.calls,1)
        self.assertEqual(self.refresh()[0],self.new);self.assertEqual(self.calls,1)
        self.assertEqual(json.loads(self.seed.read_text()),self.old)
        self.assertFalse(list(self.root.iterdir()))
    def test_no_request_when_fresh(self):
        self.assertEqual(self.refresh('2020-01-01')[0],self.old);self.assertEqual(self.calls,0)
    def test_failure_keeps_old_and_backoff(self):
        def fail(*a,**k):self.calls+=1;return SimpleNamespace(returncode=1)
        self.assertEqual(self.refresh(runner=fail)[0],self.old)
        self.assertEqual(self.refresh(runner=fail)[0],self.old);self.assertEqual(self.calls,1)
    def test_wrong_address(self):
        self.assertRaises(ValueError,self.refresh,address='0.0.0.0');self.assertEqual(self.calls,0)
    def test_transfer_preserves_ticker_history(self):
        self.assertEqual(S.board_changes(self.old,self.new),{'CMG':('HNX','HOSE')})
        days=pd.bdate_range(end='2020-01-02',periods=121)
        raw=pd.DataFrame({'Mã':'CMG','Ngày':days,'Giá đóng cửa':range(1,122),'Khối lượng khớp lệnh':1000})
        a=S.coverage_summary(self.new,raw,days[-1]).set_index('Mã');self.assertEqual(a.loc['CMG','Số phiên có giá (121 gần nhất)'],121);self.assertTrue(a.loc['CMG','Có giá EOD']);self.assertFalse(a.loc['AAA','Có giá EOD'])
        res=P.calculate(self.new,raw,days[-1],pd.Series(range(1000,1121),index=days),5)
        self.assertAlmostEqual(res['stocks'].loc['CMG','% kỳ'],100*(121/116-1))
    def test_previous_observation(self):
        self.refresh()
        old=S.previous_observation(self.new,self.seed,'127.0.0.1',self.root,P.load_private)
        self.assertEqual(old,self.old)
    def test_observed_market_scope(self):
        import hose_market_v3309 as H
        days=pd.bdate_range(end='2020-01-02',periods=3)
        raw=pd.DataFrame([{'Mã':c,'Ngày':d,'Giá đóng cửa':10+i,'Khối lượng khớp lệnh':100} for c in ['VNINDEX','CMG','AAA'] for i,d in enumerate(days)])
        with patch('investor_home_v3300.read_index',return_value=(raw,'test')):
            scope=H.build(raw,days[-1],root=self.root,observed_codes=['CMG','AAA','ZZZ'])
        self.assertEqual(scope['codes'],['AAA','CMG','ZZZ']);self.assertFalse(scope['catalog_complete']);self.assertTrue(scope['preview_catalog'])
        self.assertIsNone(scope['quotes']['ZZZ']['pct']);self.assertEqual(scope['stats']['coverage'],2)
    def test_all_null_display_dash(self):
        import sector_preview_ui_v33181b28 as UI
        class Fake:
            def dataframe(self,style,**kwargs):self.style=style
        st=Fake();table=pd.DataFrame({'% kỳ':[None,None],'RS kỳ':[1.2,None]});UI._frame(st,table)
        self.assertEqual(st.style.data['% kỳ'].tolist(),['—','—']);self.assertEqual(st.style.data['RS kỳ'].iloc[1],'—');self.assertEqual(st.style.data['RS kỳ'].iloc[0],'+1.20');self.assertTrue(table['% kỳ'].isna().all())
    def test_filters_only_display(self):
        t=pd.DataFrame({'Mã':['A','B','C'],'Vốn hóa TC (tỷ)':[6000,None,3000],'GTGD TB (tỷ)':[6,10,None]})
        self.assertEqual(S.filter_members(t,5000,5)['Mã'].tolist(),['A']);self.assertEqual(len(S.filter_members(t)),3);self.assertEqual(len(t),3)
    def test_palette_and_names(self):
        self.assertNotEqual(S.heat_color(-1),S.heat_color(-9));self.assertEqual(S.heat_color(None),'#657080');self.assertEqual(S.short_name('Công ty Cổ phần Điện A'),'Điện A')

if __name__=='__main__':unittest.main()
