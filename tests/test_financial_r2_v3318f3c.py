import hashlib,io,json,sqlite3,tempfile,unittest
from pathlib import Path
from datetime import date
from contextlib import closing
from financial_warehouse_v3318f3 import SCHEMA,MAP,cols,dump
import financial_r2_v3318f3c as r

class Precondition(Exception):
    response={'ResponseMetadata':{'HTTPStatusCode':412}}
class FakeS3:
    def __init__(self): self.objects={};self.puts=[];self.fail_reads=set()
    def put_object(self,**kw):
        assert kw['IfNoneMatch']=='*' and kw['CacheControl']=='private, no-store'
        key=(kw['Bucket'],kw['Key']);self.puts.append(key)
        if key in self.objects: raise Precondition()
        b=kw['Body'];self.objects[key]=b.read() if hasattr(b,'read') else b
        assert len(self.objects[key])==kw['ContentLength']
    def get_object(self,**kw):
        k=kw['Bucket'],kw['Key'];b=self.objects[k]
        if k in self.fail_reads: b=b'X'+b[1:]
        return {'Body':io.BytesIO(b),'ContentLength':len(b)}

class TransportTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.db=self.root/'source.sqlite';self.baseline=self.root/'baseline.json';self.asof=date(2026,12,27);self.folder=self.root/'snapshot';self.s3=FakeS3();self.bucket='private-bucket'
        base={'ticker':'PHR','unit':'VND','values':{},'public_dates':{}}
        periods=[f'{y}-Q{q}' for y in (2024,2025,2026) for q in (1,2,3,4) if (y,q)!=(2026,4)]
        with closing(sqlite3.connect(self.db)) as c,c:
            c.executescript(SCHEMA)
            for n,m in MAP.items():
                v={k:'100' for k in cols(n)}
                for p in periods:
                    d=p[:4]+'-12-25'
                    c.execute('INSERT INTO reports VALUES(?,?,?,?,?,?)',(n,'PHR',p,d,dump(v),'source'))
                    for k,codes in m.items():
                        base['values'].setdefault(k,{})[p]='200' if isinstance(codes,list) else '100'
                        base['public_dates'].setdefault(k,{})[p]=d
        self.baseline.write_text(json.dumps(base),encoding='utf-8')
    def prep(self):return r.prepare(self.db,self.baseline,self.folder,self.asof)
    def pub(self):return r.publish(self.s3,self.bucket,self.folder,self.baseline,rights=True,private=True)
    def test_prepare_no_mutation(self):
        h=r.digest(self.db);m=self.prep();self.assertEqual(r.digest(self.db),h);self.assertEqual(m['stats']['phr_matched'],275);self.assertEqual(m['stats']['reports'],33);self.assertEqual(r.local_release(self.folder,self.baseline)[2],m['release'])
    def test_rights_gate(self):
        self.prep()
        for rights,private in [(False,True),(True,False),(False,False)]:
            with self.assertRaises(ValueError):r.publish(self.s3,self.bucket,self.folder,self.baseline,rights=rights,private=private)
        self.assertFalse(self.s3.puts)
    def test_roundtrip_and_idempotent(self):
        m=self.prep();a=self.pub();b=self.pub();self.assertEqual(a,b);self.assertEqual(len(self.s3.objects),2);self.assertEqual(self.s3.puts[:2],[(self.bucket,r.dbkey(m['sha256'])),(self.bucket,r.releasekey(m['release']))]);out=self.root/'copy.sqlite';self.assertEqual(r.fetch(self.s3,self.bucket,m['release'],out,self.baseline)['status'],'FETCH_VERIFIED');self.assertEqual(r.digest(out),m['sha256'])
        with self.assertRaises(ValueError):r.fetch(self.s3,self.bucket,m['release'],out,self.baseline)
    def test_bad_existing_object_never_commit(self):
        m=self.prep();key=(self.bucket,r.dbkey(m['sha256']));self.s3.objects[key]=b'x'*m['size']
        with self.assertRaises(ValueError):self.pub()
        self.assertNotIn((self.bucket,r.releasekey(m['release'])),self.s3.objects)
    def test_corrupt_download(self):
        m=self.prep();self.pub();self.s3.fail_reads.add((self.bucket,r.dbkey(m['sha256'])));out=self.root/'bad.sqlite'
        with self.assertRaises(ValueError):r.fetch(self.s3,self.bucket,m['release'],out,self.baseline)
        self.assertFalse(out.exists());self.assertFalse(list(self.root.glob('.financial-*')))
    def test_manifest_tamper(self):
        m=self.prep();self.pub();self.s3.fail_reads.add((self.bucket,r.releasekey(m['release'])))
        with self.assertRaises(ValueError):r.fetch(self.s3,self.bucket,m['release'],self.root/'bad.sqlite',self.baseline)
    def test_local_tamper(self):
        self.prep();p=self.folder/'warehouse.sqlite';p.write_bytes(p.read_bytes()+b'x')
        with self.assertRaises(ValueError):self.pub()
        self.assertFalse(self.s3.puts)
    def test_unexpected_schema(self):
        with closing(sqlite3.connect(self.db)) as c,c:c.execute('CREATE TABLE private_other(x)')
        with self.assertRaises(ValueError):self.prep()
    def test_conflicts_stop(self):
        with closing(sqlite3.connect(self.db)) as c,c:c.execute("INSERT INTO conflicts VALUES('x','x','x','x','x','x')")
        with self.assertRaises(ValueError):self.prep()
    def test_baseline_mismatch(self):
        b=json.loads(self.baseline.read_text());b['values']['revenue']['2026-Q3']='999';self.baseline.write_text(json.dumps(b))
        with self.assertRaises(ValueError):self.prep()
    def test_keys_isolated(self):
        for f in (r.dbkey,r.releasekey):
            with self.assertRaises(ValueError):f('../market/current.json')
    def test_config_opt_in_and_collision(self):
        p=self.root/'secrets.toml';p.write_text('[market_sync]\naccount_id="'+'a'*32+'"\nbucket="private-bucket"\naccess_key_id="dummy"\nsecret_access_key="dummy"\nprefix="min-stock-data"\n')
        with self.assertRaises(ValueError):r.config(p)
        self.assertEqual(r.config(p,True)['bucket'],'private-bucket')
        p.write_text(p.read_text().replace('min-stock-data',r.PREFIX))
        with self.assertRaises(ValueError):r.config(p,True)
    def test_undated_excluded_from_series(self):
        from financial_warehouse_v3318f3 import series
        with closing(sqlite3.connect(self.db)) as c,c:c.execute("INSERT INTO undated VALUES('Income Statement.csv','OTHER','2026-Q3','{}','x')")
        m=self.prep();self.assertEqual(m['stats']['undated'],1);a,_=series(self.folder/'warehouse.sqlite','OTHER',self.asof);self.assertTrue(all(not v for v in a.values()))
if __name__=='__main__':unittest.main()
