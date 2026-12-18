import unittest
from stock_research_premium_v3172 import figure,FORECAST_ROWS,PALETTES

class ChartDesign(unittest.TestCase):
    def test_chart_preserves_values_and_missing(self):
        for dark in (True,False):
            f=figure(FORECAST_ROWS,('FPTS','TCBS','BSC'),dark,'LNST')
            self.assertEqual([list(t.y) for t in f.data],[[1598,1947,481],[1397,499,559],[1589,1852,None]])
            self.assertEqual(list(f.data[2].text),['1.589','1.852',''])
            self.assertEqual(f.layout.bargap,.48);self.assertEqual(f.layout.bargroupgap,.25)
            self.assertEqual(f.layout.plot_bgcolor,f.layout.paper_bgcolor)
            self.assertEqual(f.layout.paper_bgcolor,PALETTES[dark]['panel'])
            self.assertEqual(f.layout.barcornerradius,3)

if __name__=='__main__':unittest.main()
