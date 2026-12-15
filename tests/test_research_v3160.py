import unittest
from pathlib import Path
from stock_flow_v3160 import summary,joint,momentum,rank,research_rows,window_days,refresh_priority
from stock_flow_bookmark_v3160 import encode,restore,PARAM

D=[f'2026-11-{i:02d}' for i in range(1,21)]
def hist(vs):return {d:{'net_val':v*1e9 if v is not None else None} for d,v in zip(D,vs)}

class FlowTests(unittest.TestCase):
    def test_zero_and_missing(self):
        h=hist([0]*20);r=summary(h,D,D[-1],20)
        self.assertTrue(r['complete']);self.assertEqual(r['net'],0);self.assertEqual(r['buy_days'],0)
        del h[D[1]];r=summary(h,D,D[-1],20);self.assertFalse(r['complete']);self.assertEqual(r['coverage'],19);self.assertIsNone(r['net']);self.assertIsNone(r['buy_days'])
    def test_aligned_no_record_tail(self):
        h=hist([1]*20);del h[D[-1]]
        self.assertIsNone(summary(h,D,D[-1],5)['net']);self.assertEqual(summary(h,D,D[-2],5)['net'],5)
        self.assertEqual(window_days(D,'2026-11-21',5),[])
    def test_ratio_exact_dates(self):
        h=hist([2]*20);vol={d:10 for d in D};r=summary(h,D,D[-1],5,vol)
        self.assertEqual(r['ratio'],20);del vol[D[-1]];self.assertIsNone(summary(h,D,D[-1],5,vol)['ratio'])
        self.assertIsNone(summary(h,D,D[-1],5,{d:0 for d in D})['ratio'])
    def test_compare(self):
        a=summary(hist([1]*20),D,D[-1],20);b=summary(hist([-1]*20),D,D[-1],20);c=summary(hist([0]*20),D,D[-1],20);missing=summary({},D,D[-1],20)
        self.assertEqual(joint(a,a),'Hai nguồn mua ròng');self.assertEqual(joint(b,b),'Hai nguồn bán ròng');self.assertEqual(joint(a,b),'Phân hóa');self.assertEqual(joint(a,c),'Có nguồn ròng bằng 0');self.assertEqual(joint(a,missing),'Chưa đủ dữ liệu cùng kỳ')
    def test_momentum(self):
        self.assertEqual(momentum(hist([1]*15+[2]*5),D,D[-1]),'Mua ròng tăng tốc')
        self.assertEqual(momentum(hist([-2]*15+[-1]*5),D,D[-1]),'Giảm áp lực bán')
        self.assertEqual(momentum(hist([1]*19+[None]),D,D[-1]),'Chưa đủ 10 phiên')
    def test_rank(self):
        rows=research_rows(['AAA','BBB','CCC','DDD','EEE'],{'foreign':{'AAA':hist([2]*20),'BBB':hist([-3]*20),'CCC':hist([2]*20),'DDD':hist([0]*20)}},D,D[-1],{})
        q=rank(rows,'foreign',20,'buy');self.assertEqual([(r['code'],r['rank']) for r in q],[('AAA',1),('CCC',1),('BBB',None),('DDD',None),('EEE',None)])
        q=rank(rows,'foreign',20,'sell');self.assertEqual((q[0]['code'],q[0]['rank']),('BBB',1))
        q=rank(rows,'foreign',20,'days');self.assertEqual(q[0]['code'],'AAA');self.assertIsNone(q[-1]['rank'])
    def test_priority(self):
        h={'AAA':hist([1]*20),'BBB':hist([1]*19),'CCC':hist([1]*20)};del h['CCC'][D[1]]
        self.assertEqual(refresh_priority(['AAA','BBB','CCC','DDD'],h,D,D[-1]),['DDD','BBB','CCC'])
    def test_bookmark(self):
        token=encode({'min3160_source':'Cả hai','min3160_period':5,'min3154_cap_mode':5000,'min3153_liq':20,'min3160_anchor':'2026-11-01','secret':'NEVER'})
        self.assertNotIn('NEVER',token);self.assertNotIn('2026-11-01',token)
        s={};self.assertTrue(restore(s,{PARAM:token}));self.assertEqual(s['_nav_pending'],('Cổ phiếu','Dòng tiền'));self.assertEqual(s['min3154_cap_mode'],5000);self.assertEqual(s['min3160_period'],5);self.assertEqual(s['min3160_anchor'],'latest');self.assertFalse(restore(s,{PARAM:token}));self.assertFalse(restore({}, {PARAM:token,'min3155_code':'ACB'}))
        self.assertFalse(restore({}, {PARAM:'['}))
    def test_integration(self):
        p=Path(__file__).resolve().parents[1];a=(p/'app.py').read_text(encoding='utf-8-sig');ui=(p/'stock_flow_ui_v3160.py').read_text(encoding='utf-8-sig')
        self.assertIn('from stock_flow_ui_v3160 import render_flow',a);self.assertIn('r2_status=_R2_SYNC_STATUS',a);self.assertLess(a.index('_route_flow_bookmark(st.session_state'),a.index('main, sub = NAV.render_nav()'));self.assertIn('build_metrics(df,codes)',ui);self.assertIn('master_rows(old._sector_exchange',ui);self.assertIn('research_links=True',ui)
