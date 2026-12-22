"""Regression for the compact quote/company row, without changing price data."""
import unittest, importlib.util, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from test_chart_header_v3195 import example
from chart_toolbar_v3193 import quote_html

class CompactHeaderTests(unittest.TestCase):
    def test_fallback(self):
        text=quote_html('PHR','CTCP Cao su Phước Hòa',27.05,change='-1.10%',color='#ed3444')
        self.assertIn('flex-wrap:wrap',text)
        self.assertIn('font-size:28px',text)
        self.assertIn('font-size:17px',text)
        self.assertIn('27,05',text)
        self.assertIn('CTCP Cao su Phước Hòa',text)
    @unittest.skipUnless(importlib.util.find_spec('plotly'),'requires Plotly')
    def test_desktop_one_row(self):
        for theme in ('plotly_white','plotly_dark'):
            for panes in (2,4):
                f,old=example(False,panes,theme)
                first=f.layout.annotations[0].text.split('<br>',1)[0]
                self.assertIn('font-size:28px',first)
                self.assertIn('▼ -0.80 (-2.84%)',first)
                self.assertIn('CTCP Cao su Phước Hòa',first)
                self.assertIn('font-size:17px',first)
                self.assertTrue(f.layout.annotations[0].text.endswith(old.split('</b><br>',1)[1]))
                self.assertEqual(f.layout.height,690)
    @unittest.skipUnless(importlib.util.find_spec('plotly'),'requires Plotly')
    def test_mobile_and_missing(self):
        f,old=example(True);txt=f.layout.annotations[0].text
        self.assertIn('font-size:24px',txt)
        self.assertNotIn('CTCP Cao su Phước Hòa',txt.split('<br>',1)[0])
        self.assertEqual(f.layout.height,550)
        f,old=example(price=None);self.assertEqual(f.layout.annotations[0].text,old)

if __name__=='__main__':unittest.main()
