import unittest, re
from min_light_design_v3174 import LIGHT_CSS, LIGHT_RESEARCH_CSS, LIGHT_BRAND_GRADIENT
from emerald_research_v3179 import css
class LightColors(unittest.TestCase):
    def test_gradient_only_light(self):
        self.assertIn(LIGHT_BRAND_GRADIENT,LIGHT_CSS)
        self.assertIn(LIGHT_BRAND_GRADIENT,css(False))
        self.assertNotIn(LIGHT_BRAND_GRADIENT,css(True))
        self.assertIn('#20594E',css(True))
    def test_surfaces(self):
        self.assertIn('#EAF3EF',LIGHT_CSS)
        self.assertIn('#EAF3EF',LIGHT_RESEARCH_CSS)
        self.assertIn('background-color:#FFFFFF',LIGHT_RESEARCH_CSS)
        self.assertIn('color:#FFFFFF!important',LIGHT_RESEARCH_CSS)
    def test_research_uses_existing_page_token(self):
        self.assertIn('--phr-page:#EAF3EF!important', LIGHT_RESEARCH_CSS)
        self.assertIn('stMain', LIGHT_CSS)
        self.assertNotIn('stMain', css(False))
        self.assertNotIn('stMain', css(True))
        self.assertNotIn('--phr-page:#EAF3EF!important', css(True))
    def test_only_color_properties(self):
        for block in (LIGHT_RESEARCH_CSS,LIGHT_CSS.split('/* MIN V3.1.8.2 shared light surfaces */')[1]):
            for rule in re.findall(r'\{([^{}]+)\}',block):
                for d in rule.split(';'):
                    if not d.strip():continue
                    prop=d.split(':',1)[0].strip()
                    self.assertTrue(prop.startswith('--') or prop in ('background','background-color','background-image','color','border-color','border-left-color','opacity'),prop)
if __name__=='__main__':unittest.main()
