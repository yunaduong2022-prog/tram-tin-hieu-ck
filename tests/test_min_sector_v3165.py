import unittest
import pandas as pd
import numpy as np
import min_sector_leaders_v3163 as L


class Sector3165(unittest.TestCase):
    def test_concentrated_gain_from_eod_example(self):
        code, share=L.gain_concentration(pd.Series({'THD':9.98,'VGC':.64,'SAM':.17}))
        self.assertEqual(code,'THD')
        self.assertAlmostEqual(share,9.98/10.79)

    def test_positive_share_is_not_net_contribution(self):
        code,share=L.gain_concentration(pd.Series({'A':5,'B':2,'C':-3,'D':np.nan}))
        self.assertEqual(code,'A')
        self.assertAlmostEqual(share,5/7)

    def test_no_concentration_for_nonpositive_or_single_member(self):
        for values in ([1], [1,-2], [0,0], [np.nan,np.inf]):
            self.assertIsNone(L.gain_concentration(pd.Series(values)))

    def test_balanced_gain(self):
        _,share=L.gain_concentration(pd.Series({'A':2,'B':2,'C':2}))
        self.assertAlmostEqual(share,1/3)


if __name__=='__main__': unittest.main()
