import unittest
from decimal import Decimal as D
from unittest.mock import patch
import financial_easy_read_v3318 as F

class ActualCSV(unittest.TestCase):
    def setUp(self):self.data,self.meta=F.load_csv_series()
    def test_complete(self):
        qs={(y,q) for y in (2024,2025,2026) for q in range(1,5) if (y,q)<=(2026,3)}
        self.assertEqual(len(self.data),25)
        for s in self.data.values():self.assertEqual(set(s),qs)
    def test_balance(self):
        d=self.data
        for q,v in d['assets'].items():
            self.assertLessEqual(abs(v-d['current_assets'][q]-d['noncurrent_assets'][q]),D('.00001'))
            self.assertLessEqual(abs(v-d['liabilities'][q]-d['equity'][q]),D('.00001'))
    def test_actual_values(self):
        q=(2026,3);d=self.data
        for k,v in {'assets':'7395.97','revenue':'657.82','parent_profit':'426.51','equity':'5070.28','cogs':'-557.14','cfo':'46.14','cfi':'54.53','cff':'-100.01'}.items():
            self.assertEqual(d[k][q].quantize(D('.01')),D(v))
    def test_render_csv_not_snapshot(self):
        class Fake:
            def caption(self,*a):pass
        with patch.object(F,'native_render') as r:
            self.assertTrue(F.render(Fake(),'PHR',None));self.assertEqual(r.call_args.args[1],self.data)
            self.assertIn('Vietcap',r.call_args.kwargs['source_info'])
        self.assertFalse(F.render(None,'HPG',None))
    def test_figures(self):
        for dark in (True,False):
            for title,keys,_ in F.GROUPS:
                qs=F.quarters_in(self.data,keys);fig=F.native_figure(self.data,keys,qs,dark)
                self.assertEqual(len(qs),8);self.assertEqual(len([t for t in fig.data if t.type=='bar']),len(keys))
                for t in fig.data:
                    if t.type=='bar':self.assertNotIn(None,t.y)
