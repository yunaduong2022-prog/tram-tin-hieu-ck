import unittest
import pandas as pd
import sector_unified_v33181b30 as U
import test_sector_unified_v33181b30 as fixtures


class ScreenerLists(unittest.TestCase):
    def setUp(self):
        fixture=fixtures.Unified(); fixture.setUp(); self.result=fixture.result()

    def test_list_columns_do_not_break_members(self):
        sc=pd.DataFrame({'Mã':['AAA','PHR'],'Score':[0,4], 'alerts':[['MUA'],[]], 'reasons':[['a'],['b']], 'meta':[{'x':1},{'x':2}]})
        original=sc.copy(deep=True)
        t=U.full_members(self.result,'Hóa chất',screener=sc).set_index('Mã')
        self.assertEqual(set(t.index),{'AAA','PHR'})
        self.assertEqual(t.loc['AAA','Điểm kỹ thuật'],0)
        self.assertEqual(t.loc['PHR','Điểm kỹ thuật'],4)
        self.assertTrue(pd.isna(t.loc['PHR','Điểm FA']))
        pd.testing.assert_frame_equal(sc,original)

    def test_equal_projected_rows_collapse(self):
        sc=pd.DataFrame({'Mã':['AAA','AAA'],'Score':[5,5],'Điểm FA':[0,0],'Trạng thái FA':['A','A'],'alerts':[['a'],['b']]})
        t=U.full_members(self.result,'Hóa chất',screener=sc).set_index('Mã')
        self.assertEqual(t.loc['AAA','Điểm kỹ thuật'],5)
        self.assertEqual(t.loc['AAA','Điểm FA'],0)
        self.assertTrue(pd.isna(t.loc['PHR','Điểm kỹ thuật']))

    def test_conflicting_scores_fail_closed(self):
        sc=pd.DataFrame({'Mã':['AAA','AAA','PHR'],'Score':[5,6,7],'Điểm FA':[0,0,60],'alerts':[[],['a'],[]]})
        t=U.full_members(self.result,'Hóa chất',screener=sc).set_index('Mã')
        self.assertTrue(pd.isna(t.loc['AAA','Điểm kỹ thuật']))
        self.assertTrue(pd.isna(t.loc['AAA','Điểm FA']))
        self.assertEqual(t.loc['PHR','Điểm kỹ thuật'],7)
        self.assertEqual(t.loc['PHR','Điểm FA'],60)

    def test_conflicting_fa_status_fail_closed(self):
        sc=pd.DataFrame({'Mã':['AAA','AAA'],'Score':[5,5],'Điểm FA':[20,20],'Trạng thái FA':['A','B'],'reasons':[[],[]]})
        t=U.full_members(self.result,'Hóa chất',screener=sc).set_index('Mã')
        self.assertTrue(pd.isna(t.loc['AAA','Điểm FA']))
        self.assertEqual(t.loc['AAA','Trạng thái FA'],'Chưa đánh giá')

    def test_cap_filter_keeps_catalog(self):
        sc=pd.DataFrame({'Mã':['AAA','PHR'],'Score':[1,2],'reasons':[[],[]]})
        t=U.full_members(self.result,'Hóa chất',cap_map={'AAA':100,'PHR':900},screener=sc,min_cap=500)
        self.assertEqual(t['Mã'].tolist(),['PHR'])
        self.assertEqual(set(self.result['catalog']['parents']['Hóa chất']),{'AAA','PHR'})
