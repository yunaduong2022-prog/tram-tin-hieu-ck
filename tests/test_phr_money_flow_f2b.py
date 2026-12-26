import unittest
import test_phr_money_flow_f2a as old_tests
import phr_money_flow_v3318f2 as F

class TestPolish(unittest.TestCase):
    def m(self):
        m=old_tests.TestOptimization().m();m.update(avg=10,audit={k:{'covered':1,'latest':m['asof']} for k in F.FILES});return m
    def test_mixed_sign_range(self):
        m=self.m();d=m['chart_dates'][0];m['hist']['foreign'][d].update(buy_val=5e9,sell_val=7e9,net_val=-2e9)
        for dark in (True,False):
            f=F.figure(m,'foreign',dark);lo,hi=f.layout.yaxis.range
            self.assertLess(lo,-7);self.assertGreater(hi,5);self.assertTrue(f.layout.yaxis.fixedrange);self.assertFalse(f.layout.yaxis.autorange)
            self.assertEqual(f.data[1].y[0],-7);self.assertEqual(f.data[2].y[0],-2)
    def test_small_and_empty_range(self):
        m=self.m();d=m['chart_dates'][0];m['hist']['proprietary']={d:dict(buy_val=0,sell_val=5590000,net_val=-5590000)}
        f=F.figure(m,'proprietary',True);self.assertEqual(f.layout.yaxis.title.text,'Triệu đồng');self.assertLess(f.layout.yaxis.range[0],-5.59);self.assertGreater(f.layout.yaxis.range[1],0)
        m['hist']['proprietary']={};f=F.figure(m,'proprietary',True);self.assertLess(f.layout.yaxis.range[0],0);self.assertGreater(f.layout.yaxis.range[1],0);self.assertTrue(all(v is None for t in f.data for v in t.y))
    def test_cumulative_exact_cards(self):
        m=self.m();ds=m['chart_dates'];m['hist']['foreign'].pop(ds[0]);m['hist']['proprietary']={ds[4]:{'net_val':5590000}}
        h=F.cumulative_cards(m,True);self.assertIn('+19,00 tỷ',h);self.assertIn('+5,59 triệu',h);self.assertIn('19/20',h);self.assertIn('1/20',h);self.assertIn('chưa tới EOD',h);self.assertIn('Chỉ 1 phiên',h)
        m['hist']['proprietary']={};h=F.cumulative_cards(m,False);self.assertIn('Chưa có dữ liệu',h);self.assertIn('—',h)
    def test_cumulative_zero(self):
        m=self.m();m['hist']['foreign']={m['asof']:{'net_val':0}};self.assertIn('+0,00 tỷ',F.cumulative_cards(m,True))
    def test_trend_groups_and_missing(self):
        m=self.m();m['ratio']=64.41;m['totals']['proprietary']=None;m['hist']['proprietary']={};rows=F.trend_rows(m)
        self.assertEqual(len(rows),3);self.assertIn('Dưới trung bình',rows[1][0]);self.assertEqual(rows[1][2],'gold');self.assertIn('Chưa thể kết luận đồng thuận',rows[2][1]);self.assertIn('Chưa đủ dữ liệu',rows[2][1]);self.assertIn('64,41%',F.trend_html(m,True))
    def test_disjoint_windows(self):
        m=self.m();ds=m['all_dates'][-10:]
        for d in ds[5:]:m['hist']['foreign'][d]['net_val']=-1e9
        rows=F.trend_rows(m);self.assertEqual(rows[0][2],'red');self.assertIn('-5,00 tỷ',rows[0][1]);self.assertIn('+5,00 tỷ',rows[0][1]);m['hist']['foreign'].pop(ds[-1]);self.assertNotIn('5 phiên gần nhất',F.trend_rows(m)[0][1])
    def test_ratio_tones_and_summary(self):
        m=self.m();m['ratio']=64.41;self.assertIn('color:'+F.palette(True)['gold']+'">64,41%',F.kpi_html(m,True));m['ratio']=120;self.assertIn('color:'+F.palette(True)['green']+'">120,00%',F.kpi_html(m,True));self.assertIn('padding:4px 8px',F.summary_html(m,True))

if __name__=='__main__':unittest.main()
