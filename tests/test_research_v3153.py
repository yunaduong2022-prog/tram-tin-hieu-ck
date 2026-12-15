import csv,json,tempfile,unittest
from pathlib import Path
from stock_stats_v3153 import PROFILES,scores,extra_metrics,liquid_codes,universe_audit
from stock_catalog_v3153 import enriched_rows,parse_catalog,SOURCE
from stock_metadata_v3151 import UNKNOWN

class Test3153(unittest.TestCase):
    def test_weights_complete_ties(self):
        for profile in PROFILES.values():
            self.assertEqual(sum(profile.values()),100)
            a=dict.fromkeys(profile,1);b=dict.fromkeys(profile,0)
            self.assertEqual(scores({'A':a,'B':b,'C':a,'D':{}},profile),{'A':75,'B':0,'C':75})
    def test_profiles_diverge(self):
        fast=dict(rs20=1.4,r5=40,r21=30,r63=-10,r126=-30,x20=3,value20=2)
        steady=dict(rs20=1.1,r5=5,r21=12,r63=50,r126=90,x20=1,value20=50)
        data={'FAST':fast,'STEADY':steady}
        self.assertGreater(scores(data,PROFILES['breakout'])['FAST'],scores(data,PROFILES['breakout'])['STEADY'])
        self.assertGreater(scores(data,PROFILES['leader'])['STEADY'],scores(data,PROFILES['leader'])['FAST'])
    def test_liquidity_and_alignment(self):
        bars=[(i,20,100000) for i in range(127)]
        self.assertEqual(extra_metrics(bars,list(range(127)),126),{'value20':2,'r126':0})
        self.assertEqual(extra_metrics(bars[:-2]+bars[-1:],list(range(127)),126),{})
        self.assertEqual(extra_metrics(bars,list(range(127)),127),{})
        m={'A':{'value20':2},'B':{'value20':0},'C':{}}
        self.assertEqual(liquid_codes(['A','B','C'],m,1),['A']);self.assertEqual(liquid_codes(['A','B','C'],m,0),['A','B','C'])
    def test_audit_partition(self):
        self.assertEqual(universe_audit(['AAA','BBB','CCC','DDD','VNINDEX'],{'AAA':2,'BBB':1,'CCC':2},['AAA'],2),{'research':['AAA'],'stale':['BBB'],'excluded':['CCC'],'unloaded':['DDD']})
    def test_catalog_conflicts_and_type(self):
        a={'symbol':'AAA','exchange':'HSX','type':'STOCK','icb_name':'Nhựa'}
        self.assertEqual(parse_catalog([a,dict(a,symbol='BBB',type='ETF')]),{'AAA':{'symbol':'AAA','exchange':'HOSE','industry':'Nhựa'}})
        self.assertEqual(parse_catalog([a,dict(a,exchange='HNX')]),{})
    def test_catalog_snapshot_and_no_future(self):
        with tempfile.TemporaryDirectory() as p:
            root=Path(p);folder=root/'stock_catalog_v3153';folder.mkdir()
            (folder/'2026-12-15.json').write_text(json.dumps({'schema':1,'source':SOURCE,'observed_date':'2026-12-15','rows':[{'symbol':'CMG','exchange':'HOSE','industry':'Công nghệ'},{'symbol':'MBB','exchange':'HOSE','industry':'Tài chính'}]}),encoding='utf-8')
            rows=enriched_rows(['CMG','MBB'],'2026-12-15',root)
            self.assertEqual(rows[0]['Ngành'],'ICB: Công nghệ');self.assertEqual(rows[1]['Ngành'],'Ngân hàng');self.assertEqual(rows[0]['Sàn'],'HOSE')
            self.assertEqual(enriched_rows(['CMG'],'2026-12-14',root)[0]['Sàn'],UNKNOWN)
    def test_historical_hint_date_and_conflict(self):
        with tempfile.TemporaryDirectory() as p:
            path=Path(p)/'price_limits_daily.csv'
            fields='trading_date,symbol,exchange,reference_price,ceiling_price,floor_price,source\n'
            row='2026-11-27,AAA,HOSE,20,21.4,18.6,SSI_IBOARD_PUBLIC\n'
            path.write_text(fields+row)
            r=enriched_rows(['AAA'],'2026-12-15',p)[0]
            self.assertEqual(r['Sàn'],'HOSE');self.assertEqual(r['Ngày nguồn sàn'],'2026-11-27');self.assertIn('HISTORICAL',r['Nguồn sàn'])
            self.assertEqual(enriched_rows(['AAA'],'2027-02-01',p)[0]['Sàn'],UNKNOWN)
            path.write_text(fields+row+'2026-12-15,AAA,HNX,20,22,18,SSI_IBOARD_PUBLIC\n2026-12-15,AAA,HOSE,20,21.4,18.6,SSI_IBOARD_PUBLIC\n')
            self.assertEqual(enriched_rows(['AAA'],'2026-12-15',p)[0]['Sàn'],UNKNOWN)

    def test_existing_sector_ranking(self):
        with tempfile.TemporaryDirectory() as p:
            (Path(p)/'xep_hang_nganh.csv').write_text('Mã,Ngành\nCMG,Công nghệ\nIDC,Khu công nghiệp\nZZZ,Họ Gelex\n',encoding='utf-8')
            rows=enriched_rows(['CMG','IDC','ZZZ'],'2026-12-15',p)
            self.assertEqual(rows[0]['Ngành'],'Công nghệ')
            self.assertIn('Khu công nghiệp',rows[1]['Nhóm ngành'])
            self.assertEqual(rows[2]['Ngành'],UNKNOWN)
