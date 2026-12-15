import unittest
from pathlib import Path
from stock_master_v3154 import resolve_caps, canonical_shares, cap_values, filter_caps, sort_metrics, master_rows, cap_range_valid
from stock_strength_v3152 import rank_codes

class MasterTests(unittest.TestCase):
    def test_cap_units_boundary_no_round(self):
        r=resolve_caps({'AAA':20,'BBB':19.99999,'CCC':20},'2026-12-15',shares=[{'Mã':c,'Số CP lưu hành':250_000_000,'Cập nhật':'15/12/2026'} for c in ['AAA','BBB']])
        caps=cap_values(r);self.assertEqual(caps['AAA'],5000);self.assertLess(caps['BBB'],5000)
        self.assertEqual(filter_caps(['AAA','BBB','CCC'],caps,5000),['AAA']);self.assertEqual(filter_caps(['AAA','BBB','CCC'],caps),['AAA','BBB','CCC'])
        self.assertEqual(r['AAA']['price_day'],'2026-12-15');self.assertEqual(r['CCC']['kind'],'missing')
    def test_priority_provenance(self):
        r=resolve_caps({'AAA':20,'BBB':20,'CCC':20,'DDD':20},'2026-12-15',metadata=[{'Mã':c,'Vốn hóa TT':100} for c in ['AAA','BBB','CCC','DDD']],ranking=[{'Mã':c,'Số CP lưu hành':200_000_000,'Cập nhật nguồn':'10/12/2026'} for c in ['AAA','BBB']],manual=[{'Mã':'AAA','Vốn hóa TT':'5000,5'}],canonical={'BBB':(300_000_000,None,'FA')},shares=[{'Mã':'CCC','Số CP lưu hành':200_000_000,'Cập nhật':'16/12/2026'}])
        self.assertEqual(cap_values(r),{'AAA':5000.5,'BBB':6000,'CCC':100,'DDD':100})
        self.assertEqual(r['AAA']['kind'],'snapshot');self.assertIsNone(r['AAA']['price_day']);self.assertEqual(r['BBB']['source'],'FA');self.assertEqual(r['CCC']['source'],'stock_metadata.csv')
    def test_invalid_conflict(self):
        r=resolve_caps({'AAA':10,'BBB':10,'CCC':10,'DDD':float('nan')},'2026-12-15',shares=[{'Mã':'AAA','Số CP lưu hành':10},{'Mã':'AAA','Số CP lưu hành':20},{'Mã':'BBB','Số CP lưu hành':-1},{'Mã':'CCC','Số CP lưu hành':1.1}],metadata=[{'Mã':'DDD','Vốn hóa TT':float('inf')}])
        self.assertEqual(cap_values(r),{})
    def test_canonical_match(self):
        b={'day':'2026-12-15','results':{'AAA':{'score':0}},'valuations':{'AAA':{'price':20000,'basis':{'CP tham chiếu ZIP':250000000}}}}
        self.assertEqual(canonical_shares({'AAA':20},'2026-12-15',b)['AAA'][0],250000000)
        self.assertEqual(canonical_shares({'AAA':21},'2026-12-15',b),{});self.assertEqual(canonical_shares({'AAA':20},'2026-12-14',b),{})
    def test_filters_and_sort_independent(self):
        codes=['A','B','C','D'];caps={'A':5000,'B':20000,'C':1000,'D':0};m={'A':{'strength':30},'B':{'strength':10},'C':{'strength':90}}
        q=sort_metrics(m,caps,codes)
        self.assertEqual(filter_caps(codes,caps,5000,20000),['A','B']);self.assertEqual(filter_caps(codes,caps,5000,1000),[]);self.assertFalse(cap_range_valid(float('nan'),0))
        self.assertEqual(rank_codes(codes,q,'cap_high')[0],['B','A','C','D']);self.assertEqual(rank_codes(codes,q,'cap_low')[0],['C','A','B','D'])
        self.assertEqual(rank_codes(['A','B'],q,'strength')[0],['A','B']);self.assertEqual(q['A']['strength'],30);self.assertNotIn('cap_high',m['A'])
    def test_master_preserves_metadata(self):
        r=master_rows([{'Mã':'AAA','Ngành':'X','Nhóm ngành':('X','Y'),'Sàn':'HNX'}],{'AAA':{'cap':5000,'kind':'estimate','source':'test'}},{'AAA':{'Tên công ty':'Name'}})[0]
        self.assertEqual(r['Vốn hóa (tỷ)'],5000);self.assertEqual(r['Nhóm ngành'],('X','Y'));self.assertEqual(r['Tên doanh nghiệp'],'Name')
    def test_integration(self):
        root=Path(__file__).resolve().parents[1];app=(root/'app.py').read_text(encoding='utf-8-sig');menu=(root/'stock_menu_v315.py').read_text(encoding='utf-8-sig')
        self.assertIn('cap_map = cap_values(_stock_master_caps_cached(key))',app)
        self.assertIn("_stock_meta['Vốn hóa'] = _wb_meta(code)['Vốn hóa']",app)
        self.assertIn('cap_records=_stock_master_caps(WY_KEY)',app)
        self.assertIn('metrics = sort_metrics(metrics, caps, codes)',menu)
        self.assertIn('cap_ok = set(filter_caps(',menu)
