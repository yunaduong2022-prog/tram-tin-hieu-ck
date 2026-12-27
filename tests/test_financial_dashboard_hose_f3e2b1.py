"""Exercise actual loader and real verification on a synthetic, read-only S3 fixture."""
from datetime import date
from pathlib import Path
from contextlib import closing
from unittest.mock import patch
from types import SimpleNamespace
import tempfile,sqlite3,json,unittest
import financial_dashboard_hose_v3318f3e2b as H
from test_financial_dashboard_hose_f3e2b import make_db,result,DAY
from test_financial_dashboard_r2_v3318f3d import SnapshotS3

class Diagnostic(unittest.TestCase):
    def setUp(self):
        H._CACHE=H._FAILURE=None
        self.raw={'financial_dashboard':{'enabled':True,'display_rights_confirmed':True,'private_bucket_confirmed':True,'hose_corporate_enabled':True,'release':H.RELEASE,'use_market_config':True},'market_sync':{'account_id':'a'*32,'bucket':'private-bucket','access_key_id':'SECRET_SENTINEL','secret_access_key':'SECRET_SENTINEL','prefix':'min-stock-data'}}
        self.lines=[];self.st=SimpleNamespace(secrets=self.raw,session_state={},caption=self.lines.append)
        for target,value in [('stock_research_hose_v3318f3e2.eligible',True),('financial_dashboard_r2_v3318f3d.today_vn',DAY)]:
            p=patch(target,return_value=value);p.start();self.addCleanup(p.stop)
        self.addCleanup(self.reset)
    def reset(self):H._CACHE=H._FAILURE=None
    def expect(self,reason,code='HPG',retry=False):
        self.assertEqual(H.status_for(self.st,code),(reason,retry));H.show_status(self.st,code,True,False)
        self.assertIn(reason,self.lines[-1]);self.assertNotIn('SECRET_SENTINEL',str(self.st.session_state)+str(self.lines))
    def test_gates_no_reads(self):
        dash=self.raw['financial_dashboard']
        with patch.object(H.R,'client') as client:
            for k,reason in [('hose_corporate_enabled','HOSE_DISABLED'),('enabled','DASHBOARD_DISABLED'),('display_rights_confirmed','APPROVAL_REQUIRED'),('private_bucket_confirmed','APPROVAL_REQUIRED')]:
                dash[k]=False;self.assertIsNone(H.load(self.st,'HPG',DAY));self.expect(reason);dash[k]=True
            dash['hose_corporate_enabled']='true';self.assertIsNone(H.load(self.st,'HPG',DAY));self.expect('HOSE_DISABLED');dash['hose_corporate_enabled']=True
            dash['release']='a'*64;self.assertIsNone(H.load(self.st,'HPG',DAY));self.expect('RELEASE_MISMATCH');dash['release']=H.RELEASE
            self.raw['market_sync']['secret_access_key']='';self.assertIsNone(H.load(self.st,'HPG',DAY));self.expect('CONFIG_INVALID')
            self.assertIsNone(H.load(self.st,'MBB',DAY));self.assertEqual(H.status_for(self.st,'MBB')[0],'OUTSIDE_SCOPE');client.assert_not_called()
    def test_catalog_and_route(self):
        with patch('stock_research_hose_v3318f3e2.eligible',return_value=False),patch.object(H.R,'client') as cli:
            self.assertIsNone(H.load(self.st,'HPG',DAY));self.expect('HOSE_NOT_ELIGIBLE');cli.assert_not_called()
        H.show_status(self.st,'HPG',False,False);self.assertIn('ROUTE_NOT_RUN',self.lines[-1])
        n=len(self.lines);H.show_status(self.st,'PHR',True,False);H.show_status(self.st,'IDC',True,False);self.assertEqual(len(self.lines),n)
    def test_secret_and_client_error_redacted(self):
        class Broken:
            session_state={}
            @property
            def secrets(self):raise RuntimeError('SECRET_SENTINEL')
        b=Broken();self.assertIsNone(H.load(b,'HPG',DAY));self.assertEqual(H.status_for(b,'HPG')[0],'SECRETS_UNAVAILABLE');self.assertNotIn('SECRET_SENTINEL',str(b.session_state))
        with patch.object(H.R,'client',side_effect=RuntimeError('SECRET_SENTINEL')) as cli:
            self.assertIsNone(H.load(self.st,'HPG',DAY));self.expect('R2_CLIENT_FAILED');self.assertIsNone(H.load(self.st,'FPT',DAY));self.expect('R2_CLIENT_FAILED','FPT',True);self.assertEqual(cli.call_count,1)
    def test_audit_and_cache_isolation(self):
        with patch.object(H.R,'client',return_value=SimpleNamespace(close=lambda:None)),patch.object(H.R,'fetch'),patch.object(H,'audit_db',side_effect=ValueError('CSV provenance mismatch')):
            self.assertIsNone(H.load(self.st,'HPG',DAY));self.expect('PROVENANCE_FAILED')
        self.reset()
        with patch.object(H.R,'client',return_value=SimpleNamespace(close=lambda:None)),patch.object(H.R,'fetch'),patch.object(H,'audit_db',return_value={'HPG':result()}):
            self.assertIsNotNone(H.load(self.st,'HPG',DAY));self.assertEqual(H.status_for(self.st,'HPG')[0],'READY');H.show_status(self.st,'HPG',True,False);self.assertIn('RENDER_NOT_ACTIVE',self.lines[-1]);self.assertIsNone(H.load(self.st,'FPT',DAY));self.expect('SYMBOL_NOT_QUALIFIED','FPT');self.assertEqual(H.status_for(self.st,'HPG')[0],'STATUS_UNAVAILABLE')
    def test_actual_verified_transport_and_audit(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);db=root/'source.sqlite';baseline=json.loads(H.F.CSV_EXTRACT.read_text(encoding='utf8'))
            with closing(sqlite3.connect(db)) as c,c:
                make_db(c)
                for n,metrics in H.W.MAP.items():
                    for period in baseline['values']['revenue']:
                        vals={k:None for k in H.W.cols(n)};dates=set()
                        for k,keys in metrics.items():
                            ks=keys if isinstance(keys,list) else [keys];vals[ks[0]]=baseline['values'][k][period]
                            for extra in ks[1:]:vals[extra]='0'
                            dates.add(baseline['public_dates'][k][period])
                        self.assertEqual(len(dates),1);c.execute('INSERT INTO reports VALUES(?,?,?,?,?,?)',(n,'PHR',period,dates.pop(),H.W.dump(vals),'fixture'))
            H.R.prepare(db,H.F.CSV_EXTRACT,root/'snapshot',DAY)
            s3=SnapshotS3(root/'snapshot');self.raw['financial_dashboard']['release']=s3.release
            with patch.object(H,'RELEASE',s3.release),patch.object(H.R,'client',return_value=s3):
                d,m=H.load(self.st,'HPG',DAY);self.assertEqual(m['points'],275);self.assertEqual(H.status_for(self.st,'HPG')[0],'READY');self.assertEqual(len(s3.reads),2)
                self.assertIsNone(H.load(self.st,'FPT',DAY));self.expect('SYMBOL_NOT_QUALIFIED','FPT');self.assertEqual(len(s3.reads),2)
                self.reset();s3.bad=True;self.assertIsNone(H.load(self.st,'HPG',DAY));self.expect('R2_CHECKSUM_FAILED');self.assertEqual(len(s3.reads),4)
if __name__=='__main__':unittest.main()
