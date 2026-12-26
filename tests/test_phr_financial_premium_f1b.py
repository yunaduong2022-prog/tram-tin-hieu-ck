import unittest
from contextlib import nullcontext
from decimal import Decimal as D
from unittest.mock import patch
from pathlib import Path
import financial_easy_read_v3318 as F
import financial_premium_v3318f1b as P

class Premium(unittest.TestCase):
    def setUp(self):self.d,self.meta=F.load_csv_series();self.q=(2026,3)
    def test_period_aggregation(self):
        d,qs=P.aggregate(self.d,'Năm');self.assertEqual(qs,[(2024,4),(2025,4)])
        for k,s in self.d.items():
            self.assertEqual(d[k][(2025,4)],s[(2025,4)] if k in P.STOCKS else sum(s[(2025,q)] for q in range(1,5)))
        d,qs=P.aggregate(self.d,'TTM');self.assertEqual(len(qs),8);self.assertEqual(qs[-1],self.q)
        self.assertEqual(d['assets'][self.q],self.d['assets'][self.q]);self.assertEqual(d['revenue'][self.q],sum(self.d['revenue'][q] for q in [(2025,4),(2026,1),(2026,2),(2026,3)]))
    def test_missing_no_interpolation(self):
        del self.d['revenue'][(2026,2)];d,qs=P.aggregate(self.d,'TTM');self.assertNotIn(self.q,d['revenue']);self.assertIsNone(P.ratio(D(10),None));self.assertIsNone(P.ratio(D(10),D(0)))
        d,qs=P.aggregate(self.d,'Quý');self.assertIn((2026,2),qs);self.assertNotIn((2026,2),d['revenue'])
    def test_yoy_no_negative_base(self):
        self.assertIsNone(P.delta({(2025,3):D(-1),self.q:D(2)},self.q));self.assertEqual(P.delta({(2025,3):D(10),self.q:D(0)},self.q),-100)
    def test_six_kpis_both_themes(self):
        for dark in (True,False):
            h=P.kpi_html(self.d,self.q,'Quý',dark);self.assertEqual(h.count('class="min-f1b-kpi"'),6);self.assertIn('7.396,0',h);self.assertIn('426,5',h);self.assertIn('cuối kỳ',h)
    def test_charts_all_modes_and_themes(self):
        for mode in P.MODES:
            d,qs=P.aggregate(self.d,mode)
            for dark in (True,False):
                for kind in ('earnings','profit','assets','funding','cost','cash'):
                    f=P.figure(d,qs[-8:],mode,dark,kind);self.assertTrue(f.data);self.assertEqual(f.layout.barmode,'stack' if kind in ('assets','funding') else 'group');self.assertEqual(f.layout.paper_bgcolor,P.COLORS[dark]['panel'])
                    self.assertTrue(all(len(t.x)==len(t.y) for t in f.data))
                f=P.figure(d,qs[-8:],mode,dark,'earnings');self.assertEqual(f.data[-1].yaxis,'y2');self.assertAlmostEqual(f.data[-1].y[-1],float(P.ratio(d['gross_profit'][qs[-1]],d['revenue'][qs[-1]])))
    def test_cost_and_cash_signs(self):
        f=P.figure(self.d,[self.q],'Quý',True,'cost');self.assertGreater(f.data[0].y[0],0);self.assertLess(self.d['cogs'][self.q],0)
        self.d['cogs'][self.q]=D(5);f=P.figure(self.d,[self.q],'Quý',True,'cost');self.assertEqual(f.data[0].y[0],-5)
        self.assertNotIn('Chi phí lãi vay',[t.name for t in f.data]);self.assertIn('Chi phí lãi vay',[r['Chỉ tiêu (tỷ đồng)'] for r in P.raw_rows(self.d,[self.q],'Quý',F.GROUPS[4][1])])
        f=P.figure(self.d,[self.q],'Quý',True,'cash');self.assertLess(f.data[2].y[0],0)
    def test_balance_composition(self):
        for keys in (('current_assets','noncurrent_assets'),('equity','liabilities')):
            f=P.donut(self.d,self.q,keys,'assets',True);self.assertIsNotNone(f);self.assertAlmostEqual(sum(f.data[0].values),float(self.d['assets'][self.q]),places=5)
        del self.d['equity'][self.q];self.assertIsNone(P.donut(self.d,self.q,('equity','liabilities'),'assets',True));f=P.figure(self.d,[self.q],'Quý',True,'funding');self.assertIsNone(f.data[0].y[0]);self.assertIsNone(f.data[1].y[0]);self.assertEqual(f.data[-1].type,'scatter')
    def test_raw_coverage(self):
        keys=[k for _,ks,_ in F.GROUPS for k in ks];self.assertEqual(set(keys),set(F.METRICS));self.assertEqual(len(keys),25)
        self.assertEqual(P.raw_rows(self.d,[self.q],'Quý',('cogs',))[0]['Q3/26'],F.fmt(self.d['cogs'][self.q]))
    def test_render_and_scope(self):
        class Fake:
            def __init__(self,mode):self.mode=mode;self.charts={};self.htmls=[];self.labels=[];self.tables=[]
            def html(self,s):self.htmls.append(s)
            def radio(self,*a,**k):self.labels.append(a[0]);return self.mode
            def caption(self,*a):pass
            def info(self,*a):pass
            def markdown(self,*a):pass
            def columns(self,n,**kw):return [nullcontext() for i in range(n)]
            def container(self,**kw):return nullcontext()
            def expander(self,*a,**kw):return nullcontext()
            def dataframe(self,d,**kw):self.tables.extend(d)
            def plotly_chart(self,f,**kw):self.charts[kw['key']]=f
        for mode in P.MODES:
            st=Fake(mode);self.assertTrue(P.render(st,'PHR'));self.assertEqual(len(st.charts),8);self.assertEqual(len(st.tables),25);self.assertEqual(len(st.labels),1)
            for anchor in ('minkq','minprofit','mincash'):self.assertEqual(''.join(st.htmls).count('id="phr-snapshot-'+anchor+'"'),1)
            self.assertFalse(P.render(st,'IDC'))
        with patch.object(F,'load_csv_series',side_effect=ValueError):self.assertFalse(P.render(Fake('Quý'),'PHR'))
    def test_quality_note_actual(self):
        note=P.quality_note(self.d,self.q);self.assertIn('lợi nhuận gộp giảm',note);self.assertIn('88,0%',note)

if __name__=='__main__':unittest.main()
