import unittest,tempfile
from pathlib import Path
from datetime import date
import pandas as pd
import investor_final_v3308 as f
D=pd.bdate_range('2026-11-01',periods=26)
class Final(unittest.TestCase):
    def test_official(self):
        x=dict(scope='SSI_DAILY_INDEX',up=10,down=20,flat=3,ceiling=0,floor=0,matched_value=10**9,deal_value=10**8,total_value=11*10**8)
        s=pd.Series(100,index=D)
        r=f.official_market(s,D[-1],ssi=lambda *args:x,published=lambda *args:None)
        self.assertEqual(r['matched'],1);self.assertEqual(r['matched_pct'],0);self.assertEqual(r['breadth_source'],'SSI DailyIndex')
        bad={**x,'total_value':1};self.assertIsNone(f.official_market(s,D[-1],ssi=lambda *args:bad,published=lambda *args:None)['matched'])
        s.iloc[-2]=float('nan');self.assertIsNone(f.official_market(s,D[-1],ssi=lambda *args:x,published=lambda *args:None)['matched_pct'])
    def test_board_not_exchange(self):
        s=pd.Series(100,index=D);r=f.official_market(s,D[-1],ssi=lambda *a:{'scope':'SSI_BOARD_MATCHED'},published=lambda *a:{'source':'published'})
        self.assertEqual(r['breadth_source'],'published');self.assertIsNone(r['matched'])
    def test_flow_no_splice(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'data';p.mkdir();(p/'foreign_vnindex_flow.csv').touch()
            r=f.existing_csv_flow(D,D[-1],'foreign',t,reader=lambda p,ds:dict(found=1,buy=2e9,sell=1e9,net=1e9));self.assertEqual((r['today'],r['total'],r['coverage']),(1,20,20))
            q=f.existing_csv_flow(D,D[-1],'foreign',t,reader=lambda p,ds:dict(found=1,buy=0,sell=0,net=0));self.assertIsNone(q)
            self.assertIs(f.choose_flow(dict(today=None,coverage=5),r),r)
            primary=dict(today=0,coverage=5);self.assertIs(f.choose_flow(primary,r),primary)
    def test_distribution(self):
        p=pd.Series([100-i for i in range(26)],index=D);v=pd.Series(range(1,27),index=D)
        self.assertEqual(f.distribution(p,v),25);v.iloc[2]=float('nan');self.assertIsNone(f.distribution(p,v))
        self.assertIsNone(f.distribution(p.iloc[1:],v))
    def test_rank_contract(self):
        l=pd.DataFrame({'Ngành':['Cao su']});d=pd.DataFrame({'Ngành':['Cao su']*4,'Mã':['AAA','BBB','CCC','DDD'],'Hạng':[1,2,3,4]});x=f.attach_ranked(l,d)
        self.assertEqual(f.ranked_codes(x,'Cao su','AAA',set(d['Mã'])),['AAA','BBB','CCC']);self.assertEqual(f.ranked_codes(x,'Khác','AAA',set(d['Mã'])),['AAA']);self.assertEqual(f.ranked_codes(x,'Cao su','BBB',set(d['Mã'])),['BBB'])
    def test_corporate(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'data/stock_events';p.mkdir(parents=True);(p/'AAA.json').touch()
            day=date(2026,12,23);r=dict(start=day,title='Event',source='VSDC',url='https://example.com',status='confirmed')
            self.assertEqual(len(f.corporate_calendar(t,asof=day,loader=lambda *a,**k:[r,{**r,'status':'tentative'}])),1)
    def test_volume(self):
        s=pd.Series(100,index=D);frame=pd.DataFrame({'Ngày':D,'Khối lượng khớp lệnh':range(1,27),'Mã':'VNINDEX'});self.assertEqual(f.canonical_volume(frame,s).iloc[-1],26)
    def test_svg(self):
        self.assertIn('polyline',f.spark_svg([(D[0],1),(D[1],2)],'#123456'))
if __name__=='__main__':unittest.main()
