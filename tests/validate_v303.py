"""Regression on real repo data. Full D/W/M, exact values and screener parity."""
import ast,sys,os,hashlib,json,subprocess,tempfile,threading,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import pandas as pd
import engine as E
from min_memory_ui2811 import build_frames_low_memory
from min_data_center_v303 import build_frames,wyckoff_table

def config():
    ns={'pd':pd}; tree=ast.parse((ROOT/'app.py').read_text(encoding='utf-8'))
    for n in tree.body:
        if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id in ('KEEP_F64','DAILY_KEEP','W_KEEP') for x in n.targets):exec(compile(ast.Module(body=[n],type_ignores=[]),'config','exec'),ns)
        if isinstance(n,ast.FunctionDef) and n.name=='_slim_f32':exec(compile(ast.Module(body=[n],type_ignores=[]),'slim','exec'),ns)
    return ns

def fingerprint(frame):
    h=hashlib.sha256();h.update(str(frame.shape).encode())
    for c in frame:
        v=frame[c];h.update(str((c,v.dtype)).encode())
        if v.dtype=='object':v=v.map(repr)
        h.update(pd.util.hash_pandas_object(v,index=True).to_numpy().tobytes())
    return h.hexdigest()

def work(mode,out,sample):
    r=E.clean_raw(pd.read_csv(ROOT/'data/eod_prices.csv',dtype={'Mã':str}));ns=config()
    if sample:r=r[r['Mã'].isin(set(sorted(r['Mã'].unique())[:45])|{'VRE','SSI','FPT','VNINDEX','AMY','TTE'})].copy()
    fn=build_frames_low_memory if mode=='old' else build_frames
    f=fn(r,E,ns['_slim_f32'],ns['DAILY_KEEP'],ns['W_KEEP'])
    market=E.market_series(r);sc=E.build_screener(f,market[0]);wy=wyckoff_table(f['D']);
    result={'codes':int(r['Mã'].nunique()),'rows':len(r),'DWM':{k:fingerprint(v) for k,v in f.items()},'screener':fingerprint(sc),'screener_rows':len(sc),'market':fingerprint(market[0].to_frame()),'wy':hashlib.sha256(repr(wy).encode()).hexdigest()}
    Path(out).write_text(json.dumps(result));print(mode,result,flush=True)

def cache_test():
    import startup_accel as S
    from unittest.mock import patch
    with tempfile.TemporaryDirectory() as d,patch.object(S,'CACHE_FILE',Path(d)/'none.pkl'):
        S._LAST_KEY=S._LAST_BUNDLE=None; state={'key':'first','calls':0};results=[]
        def builder():state['calls']+=1;time.sleep(.03);return {'test':object()}
        with patch.object(S,'signature',lambda:state['key']):
            threads=[threading.Thread(target=lambda:results.append(S.prepare_once(builder))) for _ in range(4)]
            for t in threads:t.start()
            for t in threads:t.join()
            assert state['calls']==1 and len(results)==4 and all(x[0] is results[0][0] for x in results)
            state['key']='second'; x=S.prepare_once(builder);assert state['calls']==2 and x[1]=='second' and x[0] is not results[0][0]
        S._LAST_KEY=S._LAST_BUNDLE=None
    print('PASS single owner and invalidation')

def audit_test():
    from data_quality_v303 import audit
    raw=pd.DataFrame({'Mã':['AAA','BBB','CCC','CCC'],'Ngày':pd.to_datetime(['2026-12-08','2026-12-07','2026-12-08','2026-12-08'])})
    m={'latest_date':'2026-12-08','failed':['BBB: TARGET_MISSING','CCC: PRICE_BASELINE_MISMATCH','DDD: EMPTY_STOCKINFO']}
    a=audit(raw,m,'2026-12-08');assert a['fresh']==2 and a['stale']==1 and a['duplicates']==1 and a['retry']==['BBB','DDD'];assert not audit(raw,m,'2026-12-09')['retry']
    print('PASS EOD audit guards')

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1] in ('old','new'):work(sys.argv[1],sys.argv[2],'--sample' in sys.argv)
    else:
        cache_test();audit_test()
        with tempfile.TemporaryDirectory() as tmp:
            paths=[str(Path(tmp)/f'{mode}.json') for mode in ('old','new')]
            for mode,path in zip(('old','new'),paths):subprocess.run([sys.executable,__file__,mode,path]+(['--sample'] if '--sample' in sys.argv else []),cwd=ROOT,check=True)
            a,b=[json.loads(Path(p).read_text()) for p in paths];assert a==b,(a,b)
            print('PASS D/W/M, Wyckoff, market and screener fingerprints',a['codes'],'symbols')
