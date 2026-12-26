import unittest
from datetime import date,timedelta
import phr_money_flow_v3318f2 as F

class TestOptimization(unittest.TestCase):
    def m(self):
        ds=[(date(2025,12,12)+timedelta(days=i)).isoformat() for i in range(25)]
        hs={k:{d:{'net_val':(1e9 if k=='foreign' else -2e9),'buy_val':1e9,'sell_val':0,'source':'fixture'} for d in ds} for k in F.FILES}
        return dict(all_dates=ds,chart_dates=ds[-20:],dates=[ds[-1]],asof=ds[-1],hist=hs,prices={d:100+i for i,d in enumerate(ds)},turnover={d:10 for d in ds},totals={'foreign':1e9,'proprietary':-2e9},ratio=100,known=True)
    def test_run_leading_gaps(self):self.assertEqual(F.latest_run([None,None,1,2,0]),([None,None,1,3,3],2,4))
    def test_run_internal_trailing_gaps(self):self.assertEqual(F.latest_run([1,2,None,5,2,None]),([None,None,None,5,7,None],3,4))
    def test_run_empty(self):self.assertEqual(F.latest_run([None,None]),([None,None],None,None))
    def test_independent_series(self):
        m=self.m();ds=m['chart_dates'];m['hist']['foreign'].pop(ds[0]);m['hist']['proprietary']={ds[4]:{'net_val':5590000}}
        fig=F.figure(m,'cumulative',True)
        self.assertEqual(list(fig.data[0].y),[None]+list(range(1,20)));self.assertAlmostEqual(fig.data[1].y[4],.00559);self.assertTrue(all(v is None for i,v in enumerate(fig.data[1].y) if i!=4));self.assertFalse(fig.data[0].connectgaps)
        self.assertIn('1/20',F.run_caption(m,'proprietary'));self.assertIn('chưa tới phiên EOD',F.run_caption(m,'proprietary'))
    def test_small_units(self):
        m=self.m();d=m['chart_dates'][3];m['hist']['proprietary']={d:{'net_val':5590000,'buy_val':5590000,'sell_val':0}}
        fig=F.figure(m,'proprietary',True);self.assertEqual(fig.layout.yaxis.title.text,'Triệu đồng');self.assertAlmostEqual(fig.data[2].y[3],5.59);self.assertEqual(F.flow_fmt(5590000,True),'+5,59 triệu')
    def test_window_totals_and_return(self):
        m=self.m();w=F.window_summary(m,20);self.assertEqual(w['foreign']['net'],20e9);self.assertEqual(w['proprietary']['sell'],20);self.assertAlmostEqual(w['return'],(124/104-1)*100);self.assertEqual(w['avg'],10)
    def test_window_missing_independent(self):
        m=self.m();m['hist']['proprietary'].pop(m['asof']);w=F.window_summary(m,5);self.assertIsNone(w['proprietary']['net']);self.assertEqual(w['proprietary']['coverage'],4);self.assertEqual(w['foreign']['net'],5e9)
    def test_window_zero_and_missing_price(self):
        m=self.m();m['hist']['foreign'][m['asof']]['net_val']=0;m['prices'].pop(m['all_dates'][-6]);w=F.window_summary(m,5);self.assertEqual(w['foreign']['net'],4e9);self.assertEqual(w['foreign']['coverage'],5);self.assertIsNone(w['return'])
    def test_short_calendar(self):
        m=self.m();m['all_dates']=m['all_dates'][-4:];w=F.window_summary(m,5);self.assertIsNone(w['foreign']['net']);self.assertIsNone(w['avg'])
    def test_summary_and_trend(self):
        m=self.m();m['totals']['proprietary']=None;html=F.summary_html(m,True);self.assertIn('min-f2a-summary',html);self.assertIn('20 phiên',html);self.assertIn('chưa kết luận đồng thuận',F.trend_text(m));self.assertIn('Khối ngoại mua ròng',F.trend_text(m))
    def test_year_boundary(self):
        m=self.m();f=F.figure(m,'foreign',False);self.assertEqual(list(f.data[0].x),m['chart_dates']);self.assertTrue(all(len(x)==8 for x in f.layout.xaxis.ticktext))
if __name__=='__main__':unittest.main()
