import datetime as dt
import tempfile
import unittest
from unittest.mock import patch
import hose_public_v3310 as p

DAY='2026-12-24'
NOW=dt.datetime(2026,12,24,15,tzinfo=p.VN)
CODES=[f'{a}{i:02d}' for a in 'XYZ' for i in range(100)]

def catalog():
    return {'code':'SUCCESS','data':[dict(symbol=c,exchange='HOSE',type='s') for c in CODES]+[dict(symbol='ETF',exchange='HOSE',type='e'),dict(symbol='WAR',exchange='HOSE',type='w'),dict(symbol='HNX',exchange='HNX',type='s')]}

def history(day='24/12/2026'):
    return {'Success':True,'Data':{'Data':[dict(Ngay=day,GiaDongCua=1600,GiaTriKhopLenh=6000000000000,GtThoaThuan=1000000000000,KhoiLuongKhopLenh=300000000)]}}

class Catalog(unittest.TestCase):
    def test_catalog_independent_before_17(self):
        x=p.public_catalog(catalog(),NOW)
        self.assertEqual(len(x['stocks']),300);self.assertFalse(x['complete']);self.assertEqual(x['date'],DAY)
        with tempfile.TemporaryDirectory() as t:
            p.save(t,'catalog',x);self.assertEqual(p.load_catalog(t,DAY),x);self.assertIsNone(p.load_catalog(t,'2026-12-23'))
    def test_catalog_duplicate(self):
        c=catalog();c['data'].append(c['data'][0]);self.assertRaises(ValueError,p.public_catalog,c,NOW)
    def test_board_empty(self):
        self.assertRaises(ValueError,p.public_board,catalog(),{'code':'SUCCESS','data':[]},DAY,NOW.replace(hour=20))
    def test_old_board_refused(self):
        self.assertRaises(ValueError,p.public_board,catalog(),{'code':'SUCCESS','data':[]},'2026-12-23',NOW)
    def test_history_new_route(self):
        with patch.object(p,'get',return_value=history()) as get:
            self.assertIn(DAY,p.history_result({}, {DAY:1600},DAY));self.assertEqual(get.call_args.args[0],p.HISTORY_CURRENT)
    def test_history_fallback(self):
        with patch.object(p,'get',side_effect=[{'Success':False},history()]):
            self.assertIn(DAY,p.history_result({}, {DAY:1600},DAY))
    def test_history_wrong_day_or_price(self):
        with patch.object(p,'get',return_value=history('23/12/2026')):
            self.assertEqual(p.history_result({}, {DAY:1600},DAY),{})
        with patch.object(p,'get',return_value=history()):
            self.assertEqual(p.history_result({}, {DAY:1601},DAY),{})
    def test_archive_tampered_date(self):
        with tempfile.TemporaryDirectory() as t:
            x=p.public_catalog(catalog(),NOW);x['date']='2026-12-23';p.save(t,'catalog',x);self.assertIsNone(p.load_catalog(t,'2026-12-23'))
    def test_market_catalog_without_quotes(self):
        import pandas as pd
        import investor_home_v3300 as h
        import hose_market_v3309 as hs
        with tempfile.TemporaryDirectory() as t,patch.object(h,'read_index',lambda x:(x,'test')):
            p.save(t,'catalog',p.public_catalog(catalog(),NOW))
            raw=pd.DataFrame([{h.CODE:'VNINDEX',h.DAY:pd.Timestamp(DAY),h.CLOSE:1600,h.VOL:1}])
            x=hs.build(raw,DAY,t,{})
            self.assertEqual(len(x['codes']),300);self.assertFalse(x['catalog_complete']);self.assertTrue(x['public_catalog']);self.assertTrue(all(q['pct'] is None for q in x['quotes'].values()))
if __name__=='__main__':unittest.main()
