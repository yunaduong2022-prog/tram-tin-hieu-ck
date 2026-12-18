import unittest
from datetime import date
from pathlib import Path
from research_design_v3180 import number_label,coverage_html,header_metrics,land_labels,CSS
from stock_research_premium_v3172 import figure,FORECAST_ROWS,PALETTES
from stock_research_unified_v3172 import load_parts
from compact_research_v3177 import business_html
from stock_research_professional_v3171 import project_tracker
from valuation_refinement_v3176 import render_html,load_snapshot
ROOT=Path(__file__).resolve().parents[1]
class Design(unittest.TestCase):
    def test_chart_preserves_values_and_missing(self):
        for dark in (True,False):
            f=figure(FORECAST_ROWS,('FPTS','TCBS','BSC'),dark,'LNST')
            self.assertEqual([list(t.y) for t in f.data],[[1598,1947,481],[1397,499,559],[1589,1852,None]])
            self.assertEqual(list(f.data[2].text),['1.589','1.852',''])
            self.assertEqual(f.layout.bargap,.48);self.assertEqual(f.layout.bargroupgap,.25)
            self.assertEqual(f.layout.plot_bgcolor,f.layout.paper_bgcolor)
            self.assertEqual(f.layout.paper_bgcolor,PALETTES[dark]['panel'])
            self.assertEqual(f.layout.barcornerradius,3)
    def test_labels(self):
        self.assertEqual(number_label(1598),'1.598');self.assertEqual(number_label(657.8),'657,8');self.assertEqual(number_label(15.31,'%'),'15,31%');self.assertEqual(number_label(None),'');self.assertEqual(number_label(0),'0')
    def test_land(self):
        _,p,_,_=load_parts();old=business_html(project_tracker(p['business']));new=land_labels(old)
        self.assertIn('33,3%',new);self.assertIn('66,7%',new);self.assertIn('Kế hoạch nhiều mục đích',new);self.assertEqual(land_labels('unknown'),'unknown')
    def test_coverage(self):
        for dark in (True,False):
            s=coverage_html(16,20,dark);self.assertIn('16/20 phiên · 80%',s);self.assertIn('width:80.0000%',s)
            self.assertIn('20/20 phiên · 100%',coverage_html(20,20,dark));self.assertIn('0/20 phiên · 0%',coverage_html(0,20,dark))
    def test_snapshot_header(self):
        d=load_snapshot(ROOT/'data',date(2026,12,17));h='<section><div class="min322-metrics"><b>1.0x</b></div><div class="min322-ma">MA</div></section>'
        v=header_metrics(h,d);self.assertIn('1.0x',v);self.assertIn('6,13x',v);self.assertIn('2026-12-17',v);self.assertIn('6.756 tỷ',v);self.assertEqual(header_metrics(h,{}),h)
    def test_valuation_layout(self):
        d=load_snapshot(ROOT/'data',date(2026,12,17))
        for dark in (True,False):
            for scope in ('peer','all'):
                h=render_html('PHR',3,d,[],d['sector'],d['asof'],d['peers'],dark,scope)
                self.assertEqual(h.count('class="v77-bar"'),14);self.assertIn('6,13x',h);self.assertNotIn('PHR · V3.1.7.7</h3>',h)
                self.assertEqual('class="min3180-annual"' in h,scope=='peer')
        self.assertIn('#min311-events',CSS);self.assertIn('#min311-thesis',CSS)
if __name__=='__main__':unittest.main()
