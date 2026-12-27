import unittest,sqlite3,os,tempfile,json
from contextlib import closing
from datetime import date
from types import SimpleNamespace
from unittest.mock import patch
from decimal import Decimal as D
from pathlib import Path
import financial_dashboard_hose_v3318f3e2b as H
import financial_premium_v3318f1b as P
import financial_warehouse_v3318f3 as W
from test_financial_dashboard_general_f3e1 import fixture,Fake
DAY=date(2026,12,27)

def make_db(c,code='HPG',cash_bad=False,missing=False):
    c.executescript(W.SCHEMA)
    c.execute('INSERT OR IGNORE INTO imports VALUES(?,?,?)',(H.SOURCE_SHA,DAY.isoformat(),'{}'))
    rows=fixture()
    for n,p,d,v in rows:
        if n=='Balance Sheet.csv' and p=='2024-Q1':
            c.execute('INSERT INTO reports VALUES(?,?,?,?,?,?)',(n,code,'2023-Q4','2024-01-30',W.dump(v),H.SOURCE_SHA))
        if cash_bad and n=='Cash Flow.csv' and p=='2026-Q2':v['cfa37']='10'
        if missing and n=='Income Statement.csv' and p=='2026-Q3':v['isa22']=None
        c.execute('INSERT INTO reports VALUES(?,?,?,?,?,?)',(n,code,p,d,W.dump(v),H.SOURCE_SHA))
    c.commit()

def result(code='HPG',cash_bad=False):
    with closing(sqlite3.connect(':memory:')) as c:
        make_db(c,code,cash_bad);return H.audit_symbol(c,code,DAY)

class Test(unittest.TestCase):
    def setUp(self):
        H._CACHE=H._FAILURE=None
    def test_scope(self):
        self.assertTrue({'HPG','FPT','MWG','VHM','HDG','DGC','KBC'}<=H.scope());self.assertFalse({'PHR','IDC','PVS','MBB','SSI','BVH'}&H.scope())
    def test_complete_and_missing(self):
        d,m=result();self.assertEqual(m['points'],275);self.assertEqual(d['selling'][(2026,3)],D(0));self.assertEqual(d['revenue'][(2026,3)],D(100));self.assertEqual(m['symbol'],'HPG')
        with closing(sqlite3.connect(':memory:')) as c:
            make_db(c,missing=True);self.assertIsNone(H.audit_symbol(c,'HPG',DAY))
    def test_cash_and_ttm(self):
        d,m=result(cash_bad=True);self.assertEqual(m['excluded']['Cash Flow.csv'],['2026-Q2']);self.assertNotIn((2026,2),d['cfo']);self.assertNotIn((2026,3),P.aggregate(d,'TTM')[0]['cfo']);self.assertEqual(P.aggregate(d,'TTM')[0]['revenue'][(2026,3)],D(400));self.assertEqual(P.aggregate(d,'TTM')[0]['assets'][(2026,3)],D(100))
    def test_wrong_source_future_and_cash_opening(self):
        with closing(sqlite3.connect(':memory:')) as c:
            make_db(c);c.execute("UPDATE reports SET sha='bad' WHERE ticker='HPG' AND period='2026-Q3'")
            with self.assertRaises(ValueError):H.audit_symbol(c,'HPG',DAY)
        with closing(sqlite3.connect(':memory:')) as c:
            make_db(c);self.assertIsNone(H.audit_symbol(c,'HPG',date(2026,9,30)))
            c.execute("DELETE FROM reports WHERE period='2023-Q4'");d,m=H.audit_symbol(c,'HPG',DAY);self.assertNotIn((2024,1),d['cfo'])
    def test_render_modes_and_themes(self):
        for code in ('HPG','FPT'):
            for mode in P.MODES:
                for dark in (True,False):
                    st=Fake(mode);self.assertTrue(H.render(st,code,result(code),dark));self.assertEqual(len(st.charts),8);self.assertEqual(st.labels,['hose_f3e2b_fin_period_'+code]);self.assertTrue(all(k.startswith('hose_f3e2b_'+code+'_') for k in st.charts));self.assertIn(code,''.join(st.htmls))
        self.assertFalse(H.render(Fake(),'MBB',result()));self.assertRaises(ValueError,H.render,Fake(),'FPT',result())
    def test_config_and_cache(self):
        raw={'financial_dashboard':{'enabled':True,'display_rights_confirmed':True,'private_bucket_confirmed':True,'hose_corporate_enabled':True,'release':H.RELEASE,'use_market_config':True},'market_sync':{'account_id':'a'*32,'bucket':'private-bucket','access_key_id':'dummy','secret_access_key':'dummy','prefix':'min-stock-data'}}
        st=SimpleNamespace(secrets=raw)
        with patch('stock_research_hose_v3318f3e2.eligible',return_value=True),patch.object(H.R,'client',return_value=SimpleNamespace(close=lambda:None)) as cli,patch.object(H.R,'fetch') as fetch,patch.object(H,'audit_db',return_value={'HPG':result(),'FPT':result('FPT')}) as audit,patch.object(H.PHR,'today_vn',return_value=DAY):
            raw['financial_dashboard']['hose_corporate_enabled']=False;self.assertIsNone(H.load(st,'HPG',DAY));cli.assert_not_called()
            raw['financial_dashboard']['hose_corporate_enabled']=True;self.assertIsNone(H.load(st,'MBB',DAY));cli.assert_not_called()
            raw['financial_dashboard']['display_rights_confirmed']=False;self.assertIsNone(H.load(st,'HPG',DAY));cli.assert_not_called()
            raw['financial_dashboard']['display_rights_confirmed']=True
            d,m=H.load(st,'HPG',DAY);d['revenue'].clear();self.assertEqual(H.load(st,'HPG',DAY)[1]['symbol'],'HPG');self.assertEqual(H.load(st,'FPT',DAY)[1]['symbol'],'FPT');self.assertEqual(cli.call_count,1);self.assertEqual(fetch.call_count,1);self.assertEqual(audit.call_count,1)
            raw['financial_dashboard']['release']='a'*64;self.assertIsNone(H.load(st,'HPG',DAY))
    def test_actual_snapshot_if_supplied(self):
        db=os.environ.get('MIN_F3E2B_LOCAL_DB')
        if not db:self.skipTest('Vendor warehouse local only')
        out=H.audit_db(db,H.scope(),DAY);self.assertEqual(len(out),355);self.assertEqual(sum(m['points']==275 for _,m in out.values()),142);self.assertEqual(out['HPG'][1]['points'],269);self.assertEqual(out['HPG'][0]['revenue'][(2026,3)],D('62214.187236976'));self.assertEqual(out['FPT'][1]['points'],275)
    def test_business_source_guard(self):
        st=Fake();official={'source':'Hòa Phát','published':'2026-10-29','text':'thép đóng góp 97% doanh thu'}
        with patch('stock_research_dashboard_v3064.sector_rows',return_value=[]):
            self.assertTrue(H.render_business(st,'HPG',official,True,Path('.'),DAY,{}));self.assertIn('97%', ''.join(st.htmls));self.assertFalse(H.render_business(Fake(),'HPG',dict(official,published='2026-10-30'),True,Path('.'),DAY,{}));self.assertFalse(H.render_business(Fake(),'IDC',official,True,Path('.'),DAY,{}))
if __name__=='__main__':unittest.main()
