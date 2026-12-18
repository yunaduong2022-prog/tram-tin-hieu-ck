import unittest
from pathlib import Path
from decimal import Decimal
from stock_research_unified_v3172 import load_parts, render, render_summary
from stock_research_premium_v3172 import PALETTES, css, premium_summary, financial_rows, earnings_without_chart, compact_cash, FORECAST_ROWS
from research_data_engine_v3172 import from_snapshot, implied_valuation, Observation
from test_research_v317 import Fake, Scan

class Premium(unittest.TestCase):
    def setUp(self):
        self.style,self.parts,self.summary,self.source=load_parts()
    def test_color_layers(self):
        for dark,p in PALETTES.items():
            self.assertEqual(len({p[k] for k in ('page','panel','card')}),3)
            self.assertIn('body:has(#phr-snapshot-top)',css(dark))
            self.assertIn(p['page'],css(dark));self.assertIn(p['hero'],css(dark))
    def test_merged_summary(self):
        st=Fake();self.assertFalse(render_summary(st,'IDC'));self.assertEqual(st.parts,[])
        self.assertTrue(render_summary(st,'PHR',header='<section class="min322-head">Live price</section>',dark=False))
        self.assertEqual(len(st.parts),1);self.assertIn('<h3>PHR \u00b7 T\u1ed5ng quan doanh nghi\u1ec7p</h3>',st.parts[0]);self.assertIn('Live price',st.parts[0]);self.assertIn('WiData',st.parts[0])
        scan=Scan();scan.feed(st.parts[0]);self.assertEqual(scan.ids.count('phr-snapshot-top'),1)
    def test_provenance_and_aggregation(self):
        o=from_snapshot(self.parts['earnings']);self.assertEqual(len(o),16)
        self.assertTrue(all(x.symbol=='PHR' and x.observed_on=='2026-12-16' for x in o))
        self.assertEqual(financial_rows(self.parts['earnings'],'TTM')[-1],('Q3/26',Decimal('2031.1'),Decimal('1102.2')))
        self.assertEqual(financial_rows(self.parts['earnings'],'Năm'),[('2025',Decimal('1795.0'),Decimal('478.3'))])
        v=implied_valuation(self.parts['earnings']);self.assertEqual(round(v['pe'],2),Decimal('6.11'));self.assertEqual(round(v['cap_bn'],2),Decimal('6731.58'))
        self.assertIsNone(FORECAST_ROWS[-1][-1]);self.assertEqual(Observation('PHR','Q3/26','x',Decimal(0),'VND','source','2026-12-16','basis').value,0)
        with self.assertRaises(ValueError):Observation('PHR','Q3/26','x',Decimal('NaN'),'VND','source','2026-12-16','basis')
    def test_no_duplicate_static_charts(self):
        h=earnings_without_chart(self.parts['earnings']);self.assertNotIn('class="phr-bar-row"',h);self.assertIn('tiến độ kế hoạch',h);self.assertIn('657,8',h)
        h=compact_cash(self.parts['cash']);self.assertIn('-53,0%',h);self.assertNotIn('class="vchart"',h)
    def test_guard_and_route(self):
        app=(Path(__file__).resolve().parents[1]/'app.py').read_text(encoding='utf-8-sig')
        self.assertIn('from stock_research_unified_v3172 import',app);self.assertIn('PHR V3.1.7.2 import failed',app)
        self.assertIn('_render_phr_summary(st,code,header=_header_html)',app)
        self.assertFalse(render(Fake(),'IDC',{},None,None,None,''))
