"""Versioned private financial warehouse transport. No market manifest or UI writes."""
import argparse, hashlib, json, os, re, sqlite3, tempfile, tomllib
from contextlib import closing
from datetime import date
from pathlib import Path
from financial_warehouse_v3318f3 import SCHEMA, compare_phr

PREFIX = 'min-financial-warehouse-v1'
MAX_BYTES = 500_000_000
MAX_MANIFEST = 32_768
SCHEMA_VERSION = 'F3A1'

def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')

def digest(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def hexid(s):
    if not isinstance(s, str) or not re.fullmatch('[0-9a-f]{64}', s):
        raise ValueError('Invalid SHA256')
    return s

def dbkey(sha): return f'{PREFIX}/objects/{hexid(sha)}.sqlite'
def releasekey(sha): return f'{PREFIX}/releases/{hexid(sha)}.json'

def readonly(path):
    return sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro', uri=True)

def schema(c):
    return c.execute("SELECT type,name,tbl_name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name").fetchall()

def audit(path, baseline, asof):
    with closing(readonly(path)) as c, closing(sqlite3.connect(':memory:')) as expected:
        expected.executescript(SCHEMA)
        if schema(c) != schema(expected): raise ValueError('Unexpected warehouse schema')
        if c.execute('PRAGMA integrity_check').fetchall() != [('ok',)]: raise ValueError('SQLite integrity failure')
        reports, symbols, latest = c.execute('SELECT count(*), count(DISTINCT ticker), max(published) FROM reports').fetchone()
        undated = c.execute('SELECT count(*) FROM undated').fetchone()[0]
        conflicts = c.execute('SELECT count(*) FROM conflicts').fetchone()[0]
        if not reports or not latest or latest > asof.isoformat() or conflicts: raise ValueError('Empty, future-dated or conflicting warehouse')
    result = compare_phr(path, baseline, asof)
    if result['status'] != 'PASS': raise ValueError('PHR baseline mismatch')
    return dict(reports=reports, symbols=symbols, undated=undated, conflicts=conflicts, latest_vendor_publication=latest, phr_matched=result['matched'])

def prepare(source, baseline, out, asof):
    source, out = Path(source), Path(out)
    if not source.is_file() or source.stat().st_size > MAX_BYTES: raise ValueError('Missing or oversized warehouse')
    # Check original schema before backup; audit again on coherent backup.
    with closing(readonly(source)) as src, closing(sqlite3.connect(':memory:')) as expected:
        expected.executescript(SCHEMA)
        if schema(src) != schema(expected): raise ValueError('Unexpected warehouse schema')
        out.mkdir(parents=True, exist_ok=False)
        path = out/'warehouse.sqlite'
        with closing(sqlite3.connect(path)) as dst: src.backup(dst)
    stats = audit(path, baseline, asof)
    size = path.stat().st_size
    if not 0 < size <= MAX_BYTES: raise ValueError('Snapshot size invalid')
    m = dict(version=1, schema=SCHEMA_VERSION, sha256=digest(path), size=size, asof=asof.isoformat(), stats=stats,
             source='Vietcap user CSV', unit='VND', scope='Private research; undated excluded from point-in-time queries; non-PHR scope and cashflow basis unverified')
    raw = canonical(m); (out/'manifest.json').write_bytes(raw)
    return dict(release=hashlib.sha256(raw).hexdigest(), **m)

def validate(raw, release):
    if not 0 < len(raw) <= MAX_MANIFEST or hashlib.sha256(raw).hexdigest() != hexid(release): raise ValueError('Manifest checksum mismatch')
    m = json.loads(raw)
    if not isinstance(m, dict) or m.get('version') != 1 or m.get('schema') != SCHEMA_VERSION: raise ValueError('Unsupported manifest')
    hexid(m.get('sha256'))
    if type(m.get('size')) is not int or not 0 < m['size'] <= MAX_BYTES: raise ValueError('Invalid size')
    date.fromisoformat(m['asof'])
    if m.get('unit') != 'VND' or not isinstance(m.get('stats'), dict): raise ValueError('Invalid metadata')
    return m

def local_release(folder, baseline):
    folder = Path(folder); raw = (folder/'manifest.json').read_bytes(); release = hashlib.sha256(raw).hexdigest(); m = validate(raw, release)
    path = folder/'warehouse.sqlite'
    if path.stat().st_size != m['size'] or digest(path) != m['sha256']: raise ValueError('Local snapshot checksum mismatch')
    if audit(path, baseline, date.fromisoformat(m['asof'])) != m['stats']: raise ValueError('Local snapshot metadata mismatch')
    return path, raw, release, m

def config(path, use_market=False):
    with Path(path).open('rb') as f: raw = tomllib.load(f)
    section = 'market_sync' if use_market else 'financial_sync'
    c = raw.get(section, {})
    if not isinstance(c, dict): raise ValueError('Invalid config section')
    keys = ('account_id','bucket','access_key_id','secret_access_key')
    if any(not isinstance(c.get(k), str) or not c[k].strip() for k in keys): raise ValueError('Missing R2 config: '+section)
    result = {k:c[k].strip() for k in keys}
    if not re.fullmatch('[a-fA-F0-9]{32}', result['account_id']) or not re.fullmatch('[a-z0-9][a-z0-9.-]{1,62}', result['bucket']): raise ValueError('Invalid R2 account or bucket')
    # Reject collision with the existing market prefix, including ancestor/descendant.
    market = raw.get('market_sync', {})
    if isinstance(market, dict) and market.get('bucket') == result['bucket']:
        p = str(market.get('prefix','min-stock-data')).strip('/')
        if not p or p == PREFIX or p.startswith(PREFIX+'/') or PREFIX.startswith(p+'/'): raise ValueError('Market namespace collision')
    return result

def client(c):
    import boto3
    from botocore.config import Config
    return boto3.client('s3', endpoint_url='https://'+c['account_id']+'.r2.cloudflarestorage.com',region_name='auto',aws_access_key_id=c['access_key_id'],aws_secret_access_key=c['secret_access_key'],config=Config(connect_timeout=10,read_timeout=90,retries={'max_attempts':2,'mode':'standard'},request_checksum_calculation='when_required',response_checksum_validation='when_required'))

def stream_verify(s3, bucket, key, sha, size, output=None):
    obj=s3.get_object(Bucket=bucket,Key=key)
    h=hashlib.sha256(); n=0
    with closing(obj['Body']) as body:
        if obj.get('ContentLength') != size: raise ValueError('Remote size mismatch')
        while True:
            b=body.read(1024*1024)
            if not b: break
            n+=len(b)
            if n>size: raise ValueError('Remote size overflow')
            h.update(b)
            if output is not None: output.write(b)
    if n!=size or h.hexdigest()!=sha: raise ValueError('Remote checksum mismatch')

def put_once(s3,bucket,key,body,size,sha,content_type):
    try:
        s3.put_object(Bucket=bucket,Key=key,Body=body,ContentLength=size,ContentType=content_type,CacheControl='private, no-store',IfNoneMatch='*')
    except Exception as e:
        # A successful retry or previously existing object is acceptable only after full byte verification.
        code=getattr(e,'response',{}).get('ResponseMetadata',{}).get('HTTPStatusCode')
        if code!=412: raise
    stream_verify(s3,bucket,key,sha,size)

def publish(s3,bucket,folder,baseline,*,rights=False,private=False):
    if rights is not True or private is not True: raise ValueError('Explicit data rights and private bucket confirmations required')
    path,raw,release,m=local_release(folder,baseline)
    with path.open('rb') as f: put_once(s3,bucket,dbkey(m['sha256']),f,m['size'],m['sha256'],'application/vnd.sqlite3')
    # Manifest is the commit marker; only created after complete remote DB verification.
    put_once(s3,bucket,releasekey(release),raw,len(raw),release,'application/json')
    return {'status':'PUBLISHED_AND_READBACK_VERIFIED','release':release,'stats':m['stats'],'size':m['size']}

def fetch(s3,bucket,release,destination,baseline):
    obj=s3.get_object(Bucket=bucket,Key=releasekey(release))
    with closing(obj['Body']) as f: raw=f.read(MAX_MANIFEST+1)
    m=validate(raw,release); dest=Path(destination)
    if dest.exists(): raise ValueError('Destination already exists')
    dest.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix='.financial-',suffix='.sqlite',dir=dest.parent)
    try:
        with os.fdopen(fd,'wb') as f: stream_verify(s3,bucket,dbkey(m['sha256']),m['sha256'],m['size'],f)
        if audit(tmp,baseline,date.fromisoformat(m['asof']))!=m['stats']: raise ValueError('Downloaded metadata mismatch')
        os.link(tmp,dest)  # Atomic create-only on NTFS/POSIX; fail closed if unsupported.
    finally: Path(tmp).unlink(missing_ok=True)
    return {'status':'FETCH_VERIFIED','release':release,'stats':m['stats'],'size':m['size']}

def main():
    p=argparse.ArgumentParser(); p.add_argument('mode',choices=['prepare','probe','publish','fetch']); p.add_argument('--db'); p.add_argument('--baseline');p.add_argument('--folder');p.add_argument('--release');p.add_argument('--destination');p.add_argument('--asof',default=date.today().isoformat());p.add_argument('--secrets',default=str(Path.home()/'.streamlit/secrets.toml'));p.add_argument('--use-market-config',action='store_true');p.add_argument('--rights-confirmed',action='store_true');p.add_argument('--private-bucket-confirmed',action='store_true');p.add_argument('--report',required=True); a=p.parse_args()
    try:
        if a.mode=='prepare': result=prepare(a.db,a.baseline,a.folder,date.fromisoformat(a.asof));result['status']='PREPARED_LOCAL_ONLY'
        else:
            if a.mode=='publish' and not (a.rights_confirmed and a.private_bucket_confirmed): raise ValueError('Confirm rights and private bucket before publishing')
            c=config(a.secrets,a.use_market_config);s=client(c);b=c['bucket']
            if a.mode=='probe':
                s.list_objects_v2(Bucket=b,Prefix=PREFIX+'/releases/',MaxKeys=1)
                result={'status':'R2_READ_ACCESS_OK','namespace':PREFIX,'write_access_verified':False,'bucket_privacy_verified':False}
            elif a.mode=='publish':result=publish(s,b,a.folder,a.baseline,rights=a.rights_confirmed,private=a.private_bucket_confirmed)
            else: result=fetch(s,b,a.release,a.destination,a.baseline)
        rc=0
    except Exception as e:
        # Never print SDK exception strings, response bodies, credential-bearing URLs or configs.
        result={'status':'STOP','error_type':type(e).__name__}
        if isinstance(e,ValueError) and str(e) in ('Unexpected warehouse schema','PHR baseline mismatch','Local snapshot checksum mismatch','Remote checksum mismatch','Remote size mismatch','Destination already exists','Empty, future-dated or conflicting warehouse','Local snapshot metadata mismatch','Downloaded metadata mismatch','Market namespace collision','Confirm rights and private bucket before publishing'):result['reason']=str(e)
        if getattr(e,'response',None):result['http_status']=e.response.get('ResponseMetadata',{}).get('HTTPStatusCode')
        rc=2
    Path(a.report).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(result,ensure_ascii=False,indent=2));return rc
if __name__=='__main__':raise SystemExit(main())
