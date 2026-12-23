"""Read-only Home adapter. Unknown scope, unit or coverage stays missing."""
from pathlib import Path
import csv,json,math,re
import pandas as pd

ROOT=Path(__file__).resolve().parent
ARCHIVES={'cafef_market_daily':'CafeF','hose_proprietary_daily':'HOSE','hose_breadth_daily':'HOSE','ssi_breadth_daily':'SSI'}
INDEX_LABELS={'HNXINDEX':'HNX-Index','UPCOMINDEX':'UPCoM','UPCOM':'UPCoM','DJI':'Dow Jones','SPX':'S&P 500','IXIC':'Nasdaq','N225':'Nikkei 225','HSI':'Hang Seng','SSEC':'Shanghai','KS11':'KOSPI','DAX':'DAX','FTSE':'FTSE 100','SX5E':'Euro Stoxx 50'}
GLOBAL_CODES=('DJI','SPX','IXIC','N225','HSI','SSEC','KS11','DAX','FTSE','SX5E')
FLOW=('foreign','proprietary')
# Contract for explicit normalized supplement only; source-specific unknown schemas are not guessed.
METRICS={'foreign_net':'VND','proprietary_net':'VND','matching_value':'VND','advancers':'count','decliners':'count','unchanged':'count','index':'points'}
STATUS={'final','provisional'}

def num(x):
    try:
        if isinstance(x,bool):return None
        v=float(x)
        return v if math.isfinite(v) else None
    except (ValueError,TypeError):return None

def day(x):
    try:
        if not isinstance(x,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',x):return None
        return pd.Timestamp(x).normalize()
    except (ValueError,TypeError):return None

def normalized(records,asof):
    result={}; conflicted=set(); cut=pd.Timestamp(asof).normalize()
    for r in records:
        if not isinstance(r,dict):continue
        dt=day(r.get('date')); m=r.get('metric'); unit=r.get('unit'); val=num(r.get('value'))
        scope=r.get('scope'); source=r.get('source'); method=r.get('method'); status=r.get('status')
        if dt is None or dt>cut or m not in METRICS or METRICS[m]!=unit or val is None or status not in STATUS:continue
        if not all(isinstance(x,str) and x.strip() for x in (scope,source,method)):continue
        if m=='index' and (scope not in INDEX_LABELS or method!='index_level' or val<=0):continue
        if m!='index' and (scope!='HOSE_STOCKS' or method not in {'matching','total','reference_breadth'}):continue
        if m in {'foreign_net','proprietary_net','matching_value'} and method!='matching':continue
        if m in {'advancers','decliners','unchanged'} and (method!='reference_breadth' or val<0 or not val.is_integer()):continue
        if m=='matching_value' and val<0:continue
        key=(m,scope,dt,method,source)
        row={'date':dt,'metric':m,'scope':scope,'method':method,'source':source,'status':status,'value':val}
        if key in result and result[key]!=row:conflicted.add(key)
        result[key]=row
    return [v for k,v in result.items() if k not in conflicted]

def read_records(root=ROOT):
    p=Path(root)/'data/min_home_supplement_v3305.csv'
    try:
        with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
    except (OSError,UnicodeError,csv.Error):return []

def archive_records(root,asof):
    """Only accept fully self-describing normalized records from existing archives.
    No aggregate of per-symbol rankings, no inferred scales, no guessed JSON fields.
    """
    data=Path(root)/'data'; result=[]; cut=pd.Timestamp(asof).normalize()
    for folder,provider in ARCHIVES.items():
        p=data/folder
        if not p.is_dir():continue
        for f in sorted(p.glob('*.json'),reverse=True)[:80]:
            try:
                if f.stat().st_size>4_000_000:continue
                obj=json.loads(f.read_text(encoding='utf-8-sig'))
                if isinstance(obj,dict) and isinstance(obj.get('records'),list):records=obj['records']
                elif isinstance(obj,list):records=obj
                else:records=[obj]
                for r in records:
                    if isinstance(r,dict) and r.get('source')==provider:result.append(r)
            except (OSError,ValueError,UnicodeError):continue
    return result

def load(asof,root=ROOT):return normalized(archive_records(root,asof)+read_records(root),asof)

def index_quote(rows,code,asof,exact=True):
    cut=pd.Timestamp(asof).normalize(); q=[r for r in rows if r['metric']=='index' and r['scope']==code]
    if not q:return None
    latest=max(r['date'] for r in q)
    if exact and latest!=cut:return None
    candidates=[r for r in q if r['date']==latest]
    finals=[r for r in candidates if r['status']=='final']; candidates=finals or candidates
    if len({r['value'] for r in candidates})!=1:return None
    r=sorted(candidates,key=lambda r:r['source'])[0]
    prevs=[x for x in q if x['source']==r['source'] and x['date']<latest and x['status']=='final']
    prev=max(prevs,key=lambda x:x['date']) if prevs else None
    return {**r,'pct':100*(r['value']/prev['value']-1) if prev else None,'previous_date':prev['date'] if prev else None}

def flow_summary(rows,metric,calendar,asof):
    end=pd.Timestamp(asof).normalize(); dates=sorted(set(pd.Timestamp(x).normalize() for x in calendar if pd.Timestamp(x).normalize()<=end))[-20:]
    q=[r for r in rows if r['metric']==metric and r['scope']=='HOSE_STOCKS' and r['method']=='matching' and r['status']=='final']
    sources=sorted({r['source'] for r in q},key=lambda s:(s not in {'CafeF','HOSE','SSI'},s))
    if not sources:return None
    candidates=[]
    for source in sources:
        values={r['date']:r['value'] for r in q if r['source']==source}
        if end not in values:continue
        cover=sum(d in values for d in dates)
        candidates.append((cover,source,values))
    if not candidates:return None
    # Never silently select contradictory same-session totals.
    if len({v[end] for _,_,v in candidates})>1:return None
    cover,source,values=max(candidates,key=lambda x:(x[0],x[1] in {'CafeF','HOSE','SSI'}))
    total=sum(values[d] for d in dates) if len(dates)==20 and dates[-1]==end and cover==20 else None
    return {'today':values[end]/1e9,'total':total/1e9 if total is not None else None,'source':source,'coverage':cover}

def audit(root=ROOT):
    root=Path(root); out={}
    for name in list(ARCHIVES)+['stock_events_auto','index_prices.csv','macro_vn.csv','security_master_audit.csv','min_home_supplement_v3305.csv']:
        p=root/'data'/name
        files=sorted(p.glob('*'),reverse=True) if p.is_dir() else [p] if p.is_file() else []
        files=[x for x in files if x.is_file() and x.suffix.lower() in {'.csv','.json'}]
        entries=[]
        for f in files[:3]:
            try:
                if f.suffix=='.csv':
                    with f.open(encoding='utf-8-sig',newline='') as fd: keys=next(csv.reader(fd),[])
                elif f.stat().st_size<=4_000_000:
                    o=json.loads(f.read_text(encoding='utf-8-sig')); keys=list(o.keys()) if isinstance(o,dict) else list(o[0].keys()) if isinstance(o,list) and o and isinstance(o[0],dict) else []
                    if isinstance(o,dict):keys += [f'{k}.{sub}' for k,v in o.items() if isinstance(v,dict) for sub in list(v)[:40]]
                else:keys=[]
                entries.append({'name':f.name,'keys':keys[:150]})
            except (OSError,ValueError,UnicodeError,csv.Error):entries.append({'name':f.name,'error':'unreadable'})
        out[name]={'file_count':len(files),'examples':entries}
    return out

if __name__=='__main__':
    import sys
    print(json.dumps(audit(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT),ensure_ascii=False,indent=2))
