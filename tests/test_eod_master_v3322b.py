import datetime as dt
import unittest
from eod_master_v3322b import parse_cafef, check_cafef, quantity, positive

DAY = dt.date(2026,12,29)
PRIOR = [dt.date(2026,12,d) for d in (22,23,24,25,28)]
B = (10,11,9,10,100)

def row(d):
    return dict(Ngay=d.strftime('%d/%m/%Y'), GiaMoCua=10, GiaCaoNhat=11, GiaThapNhat=9, GiaDongCua=10, GiaDieuChinh=10, KhoiLuongKhopLenh=100, KLThoaThuan=20)

def payload(rs): return {'Data': {'Data': rs}}

class CafeTests(unittest.TestCase):
    def setUp(self):
        self.rows = [row(d) for d in [*PRIOR, DAY]]
        self.old = {d:B for d in PRIOR}
    def parse(self): return parse_cafef(payload(self.rows), min(PRIOR), DAY)
    def test_exact(self): self.assertEqual(self.parse()[DAY], (B,10,20))
    def test_iso(self): self.rows[-1]['Ngay']=DAY.isoformat(); self.assertIn(DAY,self.parse())
    def test_duplicate(self): self.rows.append(row(DAY)); self.assertRaises(ValueError,self.parse)
    def test_missing_target(self): self.rows.pop(); self.assertEqual(check_cafef(self.old,self.parse(),DAY,PRIOR),'TARGET_MISSING')
    def test_out_of_range(self): self.rows.append(row(dt.date(2026,12,30))); self.assertRaises(ValueError,self.parse)
    def test_invalid_ohlc(self): self.rows[-1]['GiaCaoNhat']=8; self.assertRaises(ValueError,self.parse)
    def test_quantity(self):
        for v in (True,-1,1.5,float('nan')): self.assertRaises(ValueError,quantity,v)
    def test_price(self):
        for v in (True,0,-1,float('inf')): self.assertRaises(ValueError,positive,v)
    def test_missing_deal(self): del self.rows[-1]['KLThoaThuan']; self.assertRaises(KeyError,self.parse)
    def test_adjusted(self): self.rows[-1]['GiaDieuChinh']=9; self.assertEqual(check_cafef(self.old,self.parse(),DAY,PRIOR),'PRICE_BASIS_REVIEW_REQUIRED')
    def test_append(self): self.assertEqual(check_cafef(self.old,self.parse(),DAY,PRIOR),'APPEND_CANDIDATE_REVIEW_REQUIRED')
    def test_volume_basis(self): self.old[PRIOR[0]]=(*B[:4],120); self.assertEqual(check_cafef(self.old,self.parse(),DAY,PRIOR),'VOLUME_MISMATCH')
    def test_overlap(self): self.rows.pop(0); self.assertEqual(check_cafef(self.old,self.parse(),DAY,PRIOR),'INSUFFICIENT_RECENT_OVERLAP')
    def test_status(self): self.assertRaises(ValueError,parse_cafef,{'Success':False},min(PRIOR),DAY)
    def test_schema(self): self.assertRaises(ValueError,parse_cafef,{'Data':{}},min(PRIOR),DAY)
