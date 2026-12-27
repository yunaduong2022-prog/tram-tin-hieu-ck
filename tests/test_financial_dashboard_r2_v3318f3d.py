import unittest, tempfile, sqlite3, json, io, os, hashlib
from pathlib import Path
from datetime import date
from decimal import Decimal
from contextlib import closing
from unittest.mock import patch
from types import SimpleNamespace
import financial_dashboard_r2_v3318f3d as D
import financial_easy_read_v3318 as F
import financial_premium_v3318f1b as P
import financial_warehouse_v3318f3 as W
import financial_r2_v3318f3c as R

class SnapshotS3:
    def __init__(self,folder):
        self.folder=Path(folder);self.raw=(self.folder/'manifest.json').read_bytes();self.release=hashlib.sha256(self.raw).hexdigest();self.m=json.loads(self.raw);self.reads=[];self.bad=False
    def close(self):pass
    def get_object(self,*,Bucket,Key):
        self.reads.append(Key)
        if Key==R.releasekey(self.release):return {'Body':io.BytesIO(self.raw),'ContentLength':len(self.raw)}
        if Key==R.dbkey(self.m['sha256']):
            if self.bad:return {'Body':io.BytesIO(b'x'),'ContentLength':1}
            return {'Body':(self.folder/'warehouse.sqlite').open('rb'),'ContentLength':self.m['size']}
        raise KeyError('unapproved key')

class Pilot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name);cls.base=F.CSV_EXTRACT
        # Build deterministic fixture from already approved PHR extract, no additional vendor data in CI.
        db=cls.root/'source.sqlite';base=json.loads(cls.base.read_text(encoding='utf-8'))
        with closing(sqlite3.connect(db)) as c,c:
            c.executescript(W.SCHEMA)
            for statement,m in W.MAP.items():
                for period in base['values']['revenue']:
                    vals={k:None for k in W.cols(statement)}
                    dates=set()
                    for k,code in m.items():
                        codes=code if isinstance(code,list) else [code]
                        vals[codes[0]]=base['values'][k][period]
                        for extra in codes[1:]:vals[extra]='0'
                        dates.add(base['public_dates'][k][period])
                    assert len(dates)==1
                    c.execute('INSERT INTO reports VALUES(?,?,?,?,?,?)',(statement,'PHR',period,dates.pop(),W.dump(vals),'fixture'))
            # An unreviewed later quarter must never be shown; other symbols also excluded.
            n='Income Statement.csv';v={k:'100' for k in W.cols(n)}
            c.execute('INSERT INTO reports VALUES(?,?,?,?,?,?)',(n,'PHR','2026-Q4','2027-02-01',W.dump(v),'fixture'))
            c.execute('INSERT INTO reports VALUES(?,?,?,?,?,?)',(n,'IDC','2026-Q3','2026-11-02',W.dump(v),'fixture'))
        cls.folder=cls.root/'snapshot';R.prepare(db,cls.base,cls.folder,date(2027,2,2))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        D._CACHE=D._FAILURE=None;self.s3=SnapshotS3(self.folder)
        self.raw={'financial_dashboard':{'enabled':True,'display_rights_confirmed':True,'private_bucket_confirmed':True,'release':self.s3.release,'use_market_config':True},'market_sync':{'account_id':'a'*32,'bucket':'private-bucket','access_key_id':'dummy','secret_access_key':'dummy','prefix':'min-stock-data'}}
        self.st=SimpleNamespace(secrets=self.raw)
    def load(self):
        with patch.object(R,'client',return_value=self.s3),patch.object(D,'today_vn',return_value=date(2027,2,2)):
            return D.load(self.st)
    def test_verified_parity_all_modes(self):
        data,meta=self.load();expected,_=F.load_csv_series();self.assertEqual(data,expected);self.assertEqual(meta['verified_points'],275);self.assertEqual(meta['dashboard_source'],'R2')
        self.assertNotIn((2026,4),data['revenue'])
        for mode in P.MODES:self.assertEqual(P.aggregate(data,mode),P.aggregate(expected,mode))
    def test_cache_and_copy(self):
        d,m=self.load();d['revenue'].clear();m['release']='bad';d,m=self.load();self.assertEqual(len(d['revenue']),11);self.assertEqual(m['release'],self.s3.release);self.assertEqual(len(self.s3.reads),2)
    def test_disabled_no_io(self):
        self.raw['financial_dashboard']['enabled']=False;self.assertEqual(self.load()[1]['r2_status'],'DISABLED');self.assertFalse(self.s3.reads)
    def test_rights_required(self):
        for k in ('display_rights_confirmed','private_bucket_confirmed'):
            self.raw['financial_dashboard'][k]=False;self.assertEqual(self.load()[1]['r2_status'],'CONFIG_UNAVAILABLE');self.raw['financial_dashboard'][k]=True
        self.assertFalse(self.s3.reads)
    def test_bad_release(self):
        self.raw['financial_dashboard']['release']='../../market/current.json';self.assertEqual(self.load()[1]['dashboard_source'],'CSV');self.assertFalse(self.s3.reads)
    def test_collision(self):
        self.raw['market_sync']['prefix']=R.PREFIX;self.assertEqual(self.load()[1]['dashboard_source'],'CSV');self.assertFalse(self.s3.reads)
    def test_corrupt_fallback_cooldown(self):
        self.s3.bad=True;d,m=self.load();self.assertEqual(d,F.load_csv_series()[0]);self.assertEqual(m['r2_status'],'R2_UNAVAILABLE');self.load();self.assertEqual(len(self.s3.reads),2)
    def test_explicit_dedicated_config(self):
        self.raw['financial_dashboard']['use_market_config']=False;self.assertIsNone(D.settings({}));self.assertEqual(self.load()[1]['r2_status'],'CONFIG_UNAVAILABLE')
        self.raw['financial_sync']=dict(self.raw['market_sync'],bucket='financial-private');self.assertEqual(self.load()[1]['dashboard_source'],'R2')
    def test_no_cross_symbol(self):
        with patch.object(D,'load',side_effect=AssertionError('no R2 for IDC')):self.assertFalse(P.render(object(),'IDC'))
    def test_caption_truthful(self):
        self.assertIn('chưa tự động',D.source_caption(self.load()[1]));self.assertIn('CSV dự phòng',D.source_caption(D.load(object())[1]))
    def test_missing_secrets(self):
        class Broken:
            @property
            def secrets(self):raise RuntimeError('private error')
        self.assertEqual(D.load(Broken())[1]['r2_status'],'CONFIG_UNAVAILABLE')
    def test_actual_snapshot_if_supplied(self):
        folder=os.environ.get('MIN_F3D_TEST_SNAPSHOT')
        if not folder:self.skipTest('Local actual snapshot not included in CI')
        s=SnapshotS3(folder);d,m=D.read_verified(s,'private-bucket',s.release,self.base,date.today());self.assertEqual(d,F.load_csv_series()[0]);self.assertEqual(m['verified_points'],275);self.assertEqual(len(s.reads),2)
if __name__=='__main__':unittest.main()
