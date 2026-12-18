import re,unittest
from min_light_design_v3174 import LIGHT_CSS,LIGHT_RESEARCH_CSS,LIGHT_HEADER_CSS,LIGHT_SCORE_CSS,LIGHT_BRAND_GRADIENT
from emerald_research_v3179 import css
class LightBrand(unittest.TestCase):
    def test_light_only(self):
        for text in (LIGHT_CSS,LIGHT_RESEARCH_CSS,css(False)):
            self.assertIn(LIGHT_HEADER_CSS,text);self.assertIn(LIGHT_SCORE_CSS,text)
        self.assertNotIn(LIGHT_HEADER_CSS,css(True));self.assertNotIn(LIGHT_SCORE_CSS,css(True))
    def test_color_only(self):
        for block in (LIGHT_HEADER_CSS,LIGHT_SCORE_CSS):
            for rule in re.findall(r'\{([^{}]+)\}',block):
                for d in rule.split(';'):
                    if d.strip():
                        prop=d.split(':',1)[0].strip();self.assertTrue(prop.startswith('--') or prop in ('background','background-color','background-image','color','border-color','opacity'),prop)
    def test_brand_and_market_colors(self):
        self.assertIn(LIGHT_BRAND_GRADIENT,LIGHT_HEADER_CSS)
        for s in ('#FFFFFF','#FFE4A3','#B5FFDA','#FFD0D2','#F9C9FF','#B5F5FF'):
            self.assertIn(s,LIGHT_HEADER_CSS)
        for grade in 'ABCD':self.assertIn('Hạng '+grade,LIGHT_SCORE_CSS)
if __name__=='__main__':unittest.main()
