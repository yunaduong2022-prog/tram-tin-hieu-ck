import unittest
from stock_strength_v3152 import percentile, score_rows, metrics_for_bars, rank_codes, MODE_METRIC, WEIGHTS

class StrengthTests(unittest.TestCase):
    def bars(self, n=250, growth=.01, endvol=100):
        return [(i, 10+i*growth, 11+i*growth, 9+i*growth, endvol if i==n-1 else 100) for i in range(n)]
    def bench(self,n=250):
        return [(i,100+i*.05) for i in range(n)]
    def test_percentiles(self):
        self.assertEqual(percentile({'a':1,'b':2,'c':2,'d':3}),{'a':0,'b':50,'c':50,'d':100})
        self.assertEqual(percentile({'a':0}),{'a':50})
        self.assertEqual(percentile({}),{})
    def test_weights_and_complete_cases(self):
        a=dict.fromkeys(WEIGHTS,1);b=dict.fromkeys(WEIGHTS,0)
        self.assertAlmostEqual(sum(WEIGHTS.values()),1)
        self.assertEqual(score_rows({'a':a,'b':b,'missing':{'r5':100},'nan':dict(a,rs20=float('nan'))}),{'a':100,'b':0})
        self.assertEqual(score_rows({'a':dict(b,rs20=2),'b':dict(a,rs20=1)}),{'a':30,'b':70})
    def test_formula(self):
        b=self.bars(endvol=300); idx=self.bench(); r=metrics_for_bars(b,idx,249)
        self.assertAlmostEqual(r['r21'],(b[-1][1]/b[-22][1]-1)*100)
        self.assertAlmostEqual(r['rs20'],(b[-1][1]/b[-21][1])/(idx[-1][1]/idx[-21][1]))
        self.assertAlmostEqual(r['x20'],300/110)
        self.assertAlmostEqual(r['toHi'],(b[-1][2]/b[-1][1]-1)*100)
    def test_insufficient_or_stale(self):
        self.assertEqual(metrics_for_bars(self.bars(),self.bench(),250),{})
        r=metrics_for_bars(self.bars(63),self.bench(63),62)
        self.assertNotIn('rs20',r);self.assertNotIn('toHi',r);self.assertIn('x20',r)
        self.assertNotIn('rs20',metrics_for_bars(self.bars(),[],249))
        self.assertNotIn('rs20',metrics_for_bars(self.bars(),self.bench()[:-1],249))
        self.assertNotIn('rs20',metrics_for_bars(self.bars()[:-5]+self.bars()[-4:],self.bench(),249))
        self.assertEqual(metrics_for_bars(self.bars()+self.bars()[-1:],self.bench(),249),{})
    def test_zero_missing_volume(self):
        b=self.bars(endvol=0);self.assertEqual(metrics_for_bars(b,self.bench(),249)['x20'],0)
        self.assertNotIn('x20',metrics_for_bars([(*x[:4],None) for x in b],self.bench(),249))
        self.assertNotIn('x20',metrics_for_bars([(*x[:4],0) for x in b],self.bench(),249))
    def test_rank_order_and_ties(self):
        m={'A':{'strength':90,'toHi':5,'x20':1},'B':{'strength':90,'toHi':3,'x20':2},'C':{'strength':0,'toHi':0,'x20':0}}
        self.assertEqual(rank_codes(['D','C','B','A'],m,'strength'),(['A','B','C','D'],{'A':1,'B':1,'C':3,'D':None}))
        self.assertEqual(rank_codes(['D','C','B','A'],m,'toHi')[0],['C','B','A','D'])
        self.assertEqual(rank_codes(['D','C','B','A'],m,'x20')[0],['B','A','C','D'])
        self.assertEqual(rank_codes(['C','D'],m,'strength')[1],{'C':1,'D':None})
        self.assertEqual(m['C']['strength'],0)
        self.assertEqual(list(MODE_METRIC.values()),['strength','toHi','x20'])
