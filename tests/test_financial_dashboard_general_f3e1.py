import unittest,os,sqlite3,json,hashlib,io
from contextlib import closing,nullcontext
from datetime import date
from decimal import Decimal as D
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import financial_dashboard_general_v3318f3e1 as G
import financial_premium_v3318f1b as P
import financial_easy_read_v3318 as F
import financial_r2_v3318f3c as R
import financial_warehouse_v3318f3 as W
from test_financial_dashboard_r2_v3318f3d import SnapshotS3

TODAY=date(2026,12,27)
def fixture():
    rows=[]
    for p in G.PERIODS:
        for n,m in W.MAP.items():
            v={k:'0' for k in W.cols(n)}
            if n=='Income Statement.csv':v.update(isa3='100000000000',isa4='-60000000000',isa5='40000000000',isa11='20000000000',isa14='1000000000',isa16='21000000000',isa22='17000000000')
            if n=='Balance Sheet.csv':v.update(bsa1='50000000000',bsa23='50000000000',bsa53='100000000000',bsa54='40000000000',bsa55='20000000000',bsa67='20000000000',bsa78='60000000000',bsa2='10000000000')
            if n=='Cash Flow.csv':v.update(cfa18='1000000000',cfa26='-500000000',cfa34='-500000000',cfa35='0',cfa36='10000000000',cfa37='0',cfa38='10000000000')
            y,q=F.quarter(p); day=date(y+1,1,31) if q==4 else date(y,q*3+1,28)
            rows.append((n,p,day.isoformat(),v))
    return sorted(rows,key=lambda r:(r[0],r[1]))

def aud(rows):return G.audit_rows(rows,TODAY,G.rows_digest(rows))
class Fake:
    def __init__(self,mode='Quý'):self.mode=mode;self.charts={};self.htmls=[];self.labels=[];self.tables=[];self.captions=[];self.warnings=[]
    def html(self,s):self.htmls.append(s)
    def radio(self,*a,**k):self.labels.append(k['key']);return self.mode
    def caption(self,*a):self.captions.extend(a)
    def info(self,*a):pass
    def warning(self,*a):self.warnings.extend(a)
    def markdown(self,*a):pass
    def columns(self,n,**kw):return [nullcontext() for i in range(n)]
    def container(self,**kw):return nullcontext()
    def expander(self,*a,**kw):return nullcontext()
    def dataframe(self,d,**kw):self.tables.extend(d)
    def plotly_chart(self,f,**kw):self.charts[kw['key']]=f

class Test(unittest.TestCase):
    def setUp(self):
        G._CACHE=G._FAILURE=None
        self.rows=fixture();self.data,self.meta=aud(self.rows);self.meta['release']=G.APPROVED_RELEASE
        self.raw={'financial_dashboard':{'enabled':True,'display_rights_confirmed':True,'private_bucket_confirmed':True,'release':G.APPROVED_RELEASE,'use_market_config':True,'idc_pilot_enabled':True},'market_sync':{'account_id':'a'*32,'bucket':'private-bucket','access_key_id':'dummy','secret_access_key':'dummy','prefix':'min-stock-data'}}
        self.st=SimpleNamespace(secrets=self.raw)
    def test_complete_quarter_coverage(self):self.assertEqual(self.meta['points'],275);self.assertEqual(self.meta['excluded_cash'],[]);self.assertEqual(len(self.data['assets']),11)
    def test_digest_tampering(self):
        digest=G.rows_digest(self.rows);self.rows[0][3]['bsa53']='10'
        with self.assertRaises(ValueError):G.audit_rows(self.rows,TODAY,digest)
    def test_balance_and_income_identity(self):
        self.rows[0][3]['bsa53']='10'
        with self.assertRaises(ValueError):aud(self.rows)
    def test_missing_and_future_rows(self):
        with self.assertRaises(ValueError):aud(self.rows[1:])
        n,p,d,v=self.rows[0];self.rows[0]=(n,p,'2027-01-01',v)
        with self.assertRaises(ValueError):aud(self.rows)
    def test_cash_quarantine_and_ttm(self):
        f=next(v for n,p,d,v in self.rows if n=='Cash Flow.csv' and p=='2026-Q2');f['cfa37']='10';d,m=aud(self.rows)
        self.assertEqual(m['excluded_cash'],['2026-Q2']);self.assertEqual(m['points'],272)
        for k in ('cfo','cfi','cff'):
            self.assertNotIn((2026,2),d[k]);self.assertNotIn((2026,3),P.aggregate(d,'TTM')[0][k]);self.assertIn((2026,3),d[k])
        self.assertIn((2026,3),P.aggregate(d,'TTM')[0]['revenue'])
    def test_zero_is_not_missing(self):self.assertEqual(self.data['selling'][(2026,3)],D(0))
    def test_render_all_modes_and_themes(self):
        for mode in P.MODES:
            for dark in (True,False):
                st=Fake(mode);self.assertTrue(G.render(st,'IDC',dark=dark,result=(self.data,self.meta)));self.assertEqual(len(st.charts),8);self.assertEqual(len(st.tables),25);self.assertEqual(st.labels,['idc_f3e1_fin_period']);self.assertIn('IDC',''.join(st.htmls));self.assertNotIn('phr-snapshot-',''.join(st.htmls));self.assertTrue(all(k.startswith('idc_f3e1_') for k in st.charts));self.assertEqual(st.charts['idc_f3e1_earnings'].layout.paper_bgcolor,P.COLORS[dark]['panel'])
                if mode=='Quý':self.assertTrue(any('QoQ' in x for x in st.captions))
    def test_disabled_and_other_symbols(self):
        self.raw['financial_dashboard']['idc_pilot_enabled']=False
        with patch.object(R,'client') as cli:
            self.assertIsNone(G.load(self.st,'IDC'));self.assertIsNone(G.load(self.st,'PHR'));self.assertIsNone(G.load(self.st,'HPG'));cli.assert_not_called()
    def test_rights_and_release_gate(self):
        for k in ('enabled','display_rights_confirmed','private_bucket_confirmed'):
            self.raw['financial_dashboard'][k]=False
            with patch.object(R,'client') as cli:self.assertIsNone(G.load(self.st,'IDC'));cli.assert_not_called()
            self.raw['financial_dashboard'][k]=True
        self.raw['financial_dashboard']['release']='a'*64
        with patch.object(R,'client') as cli:self.assertIsNone(G.load(self.st,'IDC'));cli.assert_not_called()
    def test_cache_copy_and_failure(self):
        with patch.object(R,'client',return_value=SimpleNamespace(close=lambda:None)) as cli,patch.object(G,'read_verified',return_value=(self.data,self.meta)) as reader:
            d,m=G.load(self.st,'IDC');d['assets'].clear();m['points']=0;d,m=G.load(self.st,'IDC');self.assertEqual(len(d['assets']),11);self.assertEqual(m['points'],275);self.assertEqual(cli.call_count,1);self.assertEqual(reader.call_count,1)
        G._CACHE=None
        with patch.object(R,'client',side_effect=ValueError('private')) as cli:
            self.assertIsNone(G.load(self.st,'IDC'));self.assertIsNone(G.load(self.st,'IDC'));self.assertEqual(cli.call_count,1)
    def test_actual_snapshot_if_supplied(self):
        folder=os.environ.get('MIN_F3D_TEST_SNAPSHOT')
        if not folder:self.skipTest('Actual vendor snapshot local only')
        s=SnapshotS3(folder);d,m=G.read_verified(s,'private-bucket',s.release,TODAY);self.assertEqual(m['points'],272);self.assertEqual(m['excluded_cash'],['2026-Q2']);self.assertEqual(len(s.reads),2)
        self.assertTrue(P.valid_composition(d,(2026,3),('equity','liabilities'),'assets'))
        self.assertNotIn((2026,3),P.aggregate(d,'TTM')[0]['cfo'])
    def test_route_scoped(self):
        s=Path('stock_onepage_v3060.py').read_text(encoding='utf-8-sig');self.assertIn("if code=='IDC':\n        from financial_dashboard_general_v3318f3e1 import load",s);self.assertIn('if not _f3e1_active or st.checkbox',s);self.assertIn('render_cashflow_history(st,quarters,code)',s);self.assertIn("show_glossary(st,'financial')",s)
if __name__=='__main__':unittest.main()
