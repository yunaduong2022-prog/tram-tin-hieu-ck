import hashlib
import unittest
from stock_research_premium_v3172 import PALETTES, css, LIGHT_ONLY_CSS
from stock_research_unified_v3172 import enabled

class LightDesign(unittest.TestCase):
    def test_approved_palette(self):
        expected={'page':'#F3F5F5','panel':'#FFFFFF','card':'#F0F5F3','accent':'#00875A','green':'#00804B','red':'#D71920','gold':'#AC7900','text':'#101820','muted':'#65717D'}
        for key,value in expected.items():
            self.assertEqual(PALETTES[False][key],value)
            self.assertIn('--phr-'+key+':'+value,css(False))
    def test_dark_byte_identical(self):
        self.assertEqual(hashlib.sha256(css(True).encode()).hexdigest(),'1f19006c7fb144fe22560d1bbb2a293ac13680f5813c8fce0d7efd470c0f8ee5')
        self.assertNotIn(LIGHT_ONLY_CSS,css(True))
    def test_light_scope(self):
        self.assertIn(LIGHT_ONLY_CSS,css(False))
        self.assertTrue(enabled('PHR'))
        self.assertFalse(enabled('IDC'))
        self.assertFalse(enabled('SSI'))
