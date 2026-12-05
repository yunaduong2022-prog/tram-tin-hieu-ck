"""Date-aware security observations and audit. Never infer delisting from missing quotes.
No edits to EOD history. Public SSI schema is a candidate, not a certified universe.
"""
import argparse
import csv
import datetime as dt
import json
import math
import re
from pathlib import Path
from collections import Counter
from price_colors import day_key, exchange, valid_row, number
from sync_price_limits import request_json, api_rows, ssi_date
from cafef_market_daily import latest_session, VN, INDEX_CODES

BASE = 'https://iboard-query.ssi.com.vn/stock/'
BOARDS = ('HOSE', 'HNX', 'UPCOM')
CODE = re.compile(r'[A-Z][A-Z0-9]{2}')
MAX_HINT_DAYS = 14


def code_of(raw):
    s = str(raw).strip().upper()
    return s if CODE.fullmatch(s) and s not in INDEX_CODES else ''


def kind_of(v):
    s = str(v or '').strip().lower()
    if s in ('s','stock','equity','common stock','share','st'): return 'stock'
    if s in ('etf','cw','warrant','bond','fund','fund certificate','covered warrant'): return 'other'
    return 'unknown'


def lower(r): return {str(k).lower():v for k,v in r.items()}


def parse_info(payload):
    result = {}; conflicts = set()
    for raw in api_rows(payload):
        r = lower(raw); s = code_of(r.get('symbol',r.get('stocksymbol','')))
        ex = exchange(r.get('exchange',r.get('exchangecode',r.get('board',r.get('market','')))))
        kind = kind_of(r.get('type',r.get('securitytype',r.get('stocktype'))))
        if not s or not ex: continue
        value = (ex,kind)
        if s in result and result[s] != value: conflicts.add(s)
        result[s] = value
    return {s:v for s,v in result.items() if s not in conflicts}


def parse_board_observations(payload, board, day, info=None):
    result={}; bad=set(); info=info or {}; stats=Counter()
    for raw in api_rows(payload):
        stats['raw']+=1; r=lower(raw)
        s=code_of(r.get('stocksymbol',r.get('symbol','')))
        if not s: continue
        if ssi_date(r.get('tradingdate')) != day:
            stats['wrong_date']+=1; continue
        ex=exchange(r.get('exchange',r.get('market',r.get('board',board))))
        if ex!=board: stats['wrong_board']+=1; continue
        kind=kind_of(r.get('securitytype',r.get('stocktype',r.get('type'))))
        if s in info:
            ie,ik=info[s]
            if ie!=ex or (kind!='unknown' and ik!='unknown' and ik!=kind):
                bad.add(s); stats['conflicts']+=1; continue
            if kind=='unknown': kind=ik
        item={'symbol':s,'exchange':ex,'security_type':kind,'evidence_date':day,
              'listing_status':'unknown','source':'SSI_BOARD_EXACT_SESSION'}
        # Only direct board prices, never mix adjusted EOD close with raw reference.
        close,ref,hi,lo=(number(r.get(k)) for k in ('matchedprice','refprice','ceiling','floor'))
        volume=number(r.get('nmtotaltradedqty',r.get('totalvolume')))
        if None not in (close,ref,hi,lo,volume) and 0<lo<=ref<=hi and lo<=close<=hi and lo<hi and volume>0:
            item.update(reference_price=ref,matched_price=close,ceiling_price=hi,floor_price=lo,matched_volume=volume)
        if s in result and result[s]!=item: bad.add(s)
        result[s]=item
    for s in bad: result.pop(s,None)
    stats['accepted']=len(result)
    return result,dict(stats)


def path_for(data_dir,day):
    return Path(data_dir)/'security_master_daily'/f'{dt.date.fromisoformat(day).isoformat()}.json'


def load_exact(data_dir,day):
    try:
        x=json.loads(path_for(data_dir,day).read_text(encoding='utf-8-sig'))
        if x['date']!=day or x['schema']!=1 or not isinstance(x['rows'],list): return {}
        out={}
        for r in x['rows']:
            s=code_of(r['symbol'])
            if not s or s in out or r['evidence_date']!=day or r['exchange'] not in BOARDS or r['security_type'] not in ('stock','other','unknown') or r['source']!='SSI_BOARD_EXACT_SESSION': return {}
            out[s]=r
        return out
    except (OSError,ValueError,TypeError,KeyError): return {}


def evidence(data_dir,day):
    """Use no future membership. Older SSI limits are only classification hints."""
    target=dt.date.fromisoformat(day); out={}; conflict=set()
    def add(s,r):
        old=out.get(s)
        if old and old['evidence_date']==r['evidence_date'] and (old['exchange']!=r['exchange'] or (old['security_type']!='unknown' and r['security_type']!='unknown' and old['security_type']!=r['security_type'])):
            conflict.add((s,r['evidence_date']))
        if not old or r['evidence_date']>=old['evidence_date']:
            if old and old['exchange']==r['exchange'] and r['security_type']=='unknown' and old['security_type']!='unknown':
                r=dict(r,security_type=old['security_type'])
            out[s]=r
    from security_listing import observations
    for s,r in observations(data_dir,day): add(s,r)
    try:
        with (Path(data_dir)/'price_limits_daily.csv').open(encoding='utf-8-sig',newline='') as f:
            for raw in csv.DictReader(f):
                v=valid_row(raw)
                if not v or raw.get('source') not in ('SSI_IBOARD_PUBLIC','SSI_FASTCONNECT_DIRECT'): continue
                d,s,ex,*_=v
                if code_of(s) and 0<=(target-dt.date.fromisoformat(d)).days<=MAX_HINT_DAYS:
                    add(s,{'symbol':s,'exchange':ex,'security_type':'unknown','evidence_date':d,'listing_status':'unknown','source':'SSI_PRICE_LIMITS_HINT'})
    except (OSError,ValueError,TypeError): pass
    root=Path(data_dir)/'security_master_daily'
    for p in sorted(root.glob('*.json')):
        try: age=(target-dt.date.fromisoformat(p.stem)).days
        except ValueError: continue
        if 0<=age<=MAX_HINT_DAYS:
            for s,r in load_exact(data_dir,p.stem).items(): add(s,r)
    return {s:r for s,r in out.items() if (s,r['evidence_date']) not in conflict}


def sample_breadth(data_dir,day,observations):
    """Conservative HOSE sample from adjusted EOD close/close, never official breadth."""
    known=evidence(data_dir,day); counts=Counter(); rows=[]
    for s,ret,vol in observations:
        r=known.get(s)
        if not r: counts['unknown']+=1; continue
        if r['exchange']!='HOSE': counts['other_exchange']+=1; continue
        if r['security_type']=='other': counts['other_type']+=1; continue
        if not math.isfinite(vol) or vol<=0: counts['no_volume']+=1; continue
        if not math.isfinite(ret): counts['missing']+=1; continue
        if r['evidence_date']!=day: counts['older']+=1
        if r['security_type']=='unknown': counts['type_unknown']+=1
        k='up' if ret>1e-8 else 'down' if ret< -1e-8 else 'flat'; counts[k]+=1
        rows.append(s)
    return dict(counts,up=counts['up'],down=counts['down'],flat=counts['flat'],total=len(rows),scope='HOSE_EOD_SAMPLE',missing=counts['missing'],all_observed=len(observations))


def board_sample(data_dir,day):
    counts=Counter(); eligible=0
    for r in load_exact(data_dir,day).values():
        if r['exchange']!='HOSE' or r['security_type']!='stock': continue
        eligible+=1
        p,ref,hi,lo,v=(number(r.get(k)) for k in ('matched_price','reference_price','ceiling_price','floor_price','matched_volume'))
        if None in (p,ref,hi,lo,v) or not (0<lo<=ref<=hi and lo<=p<=hi and lo<hi and v>0): continue
        k='up' if p>ref else 'down' if p<ref else 'flat'; counts[k]+=1
        if k=='up' and p==hi: counts['ceiling']+=1
        if k=='down' and p==lo: counts['floor']+=1
    return dict(up=counts['up'],down=counts['down'],flat=counts['flat'],ceiling=counts['ceiling'],floor=counts['floor'],total=counts['up']+counts['down']+counts['flat'],eligible=eligible,scope='HOSE_BOARD_SAMPLE')


def audit(repo,day):
    root=Path(repo)/'data'; known=evidence(root,day); latest={}; current={}
    with (root/'eod_prices.csv').open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            s=code_of(row.get('Mã')); d=day_key(row.get('Ngày'))
            if not s or not d or d>day: continue
            try:
                p=float(row['Giá đóng cửa']); vol=float(row['Khối lượng khớp lệnh'])
                if not math.isfinite(p) or p<=0: continue
            except (KeyError,ValueError,TypeError): continue
            if d>latest.get(s,''): latest[s]=d
            if d==day: current[s]=vol
    out=[]
    for s,last in sorted(latest.items()):
        r=known.get(s,{})
        vol=current.get(s,float('nan'))
        state='STALE_EOD' if last!=day else 'NO_MATCH_OR_VOLUME_UNKNOWN' if not math.isfinite(vol) or vol<=0 else 'FRESH_EOD'
        out.append({'as_of':day,'symbol':s,'exchange':r.get('exchange','UNKNOWN'),'security_type':r.get('security_type','unknown'),
                    'listing_status':'unknown','trading_status':'unknown','data_status':state,'listing_date':'','delisting_date':'',
                    'last_price_date':last,'evidence_date':r.get('evidence_date',''),'source':r.get('source','')})
    return out


def write_audit(rows,path):
    if not rows: raise ValueError('empty audit')
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


def collect_fastconnect_catalog():
    """Documented SSI Securities endpoint, only if keys configured. No secrets logged.
    Unknown security type stays unknown; Securities is not a corporate-action feed.
    """
    import os
    key=os.environ.get('SSI_API_KEY') or os.environ.get('SSI_CONSUMER_ID')
    secret=os.environ.get('SSI_API_SECRET') or os.environ.get('SSI_CONSUMER_SECRET')
    if not key or not secret:return {}
    base='https://fc-data.ssi.com.vn/api/v2/Market/'
    auth=request_json(base+'AccessToken',body={'consumerID':key,'consumerSecret':secret})
    token=(auth.get('data') or {}).get('accessToken')
    if not token:raise ValueError('catalog auth failed')
    raw=[]
    for ex in BOARDS:
        for page in range(1,11):
            obj=request_json(base+'Securities',{'market':ex,'pageIndex':page,'pageSize':1000},token=token)
            rows=api_rows(obj)
            for r in rows:
                x=lower(r)
                if exchange(x.get('market',x.get('exchange')))!=ex:raise ValueError('wrong catalog board')
            raw.extend(rows)
            total=number(obj.get('totalRecord'))
            if total is not None and page*1000>=total:break
            if total is None and len(rows)<1000:break
        else:raise ValueError('catalog pagination incomplete')
    return parse_info({'status':'Success','data':raw})


def collect(repo,day):
    now=dt.datetime.now(VN); target=dt.date.fromisoformat(day)
    if target>now.date() or (target==now.date() and now.hour<17): raise ValueError('not final session')
    # Undated current stock-info is only a type cross-check for same-session board rows.
    info={}
    if 0<=(now.date()-target).days<=3:
        try:
            info=parse_info(request_json(BASE+'stock-info'));print('SSI STOCK INFO:',len(info))
            from security_listing import save_catalog
            try: print('SSI CATALOG SAVED:',save_catalog(Path(repo)/'data',now.date().isoformat(),info))
            except Exception as exc: print('SSI CATALOG NOT SAVED:',type(exc).__name__,str(exc)[:100])
        except Exception as exc: print('SSI STOCK INFO UNAVAILABLE:',type(exc).__name__)
    if 0<=(now.date()-target).days<=3:
        try:
            from security_listing import save_catalog
            extra=collect_fastconnect_catalog()
            if extra:print('SSI FASTCONNECT CATALOG SAVED:',save_catalog(Path(repo)/'data',now.date().isoformat(),extra,source='SSI_FASTCONNECT_SECURITIES_OBSERVED'))
        except Exception as exc:print('SSI FASTCONNECT CATALOG UNAVAILABLE:',type(exc).__name__)
    merged={}; conflicts=set(); diagnostics={}
    for board in BOARDS:
        try:
            rows,stats=parse_board_observations(request_json(BASE+'group/'+board),board,day,info)
            diagnostics[board]=stats;print('SSI MASTER',board,stats,flush=True)
            for s,r in rows.items():
                if s in merged and merged[s]!=r: conflicts.add(s)
                merged[s]=r
        except Exception as exc:
            diagnostics[board]={'error':type(exc).__name__};print('SSI MASTER',board,type(exc).__name__,flush=True)
    for s in conflicts: merged.pop(s,None)
    if not merged: raise ValueError('no exact-session observations; old files unchanged')
    old=load_exact(Path(repo)/'data',day)
    # Never replace a valid snapshot with a smaller/conflicting partial response.
    if any(s not in merged or merged[s]['exchange']!=r['exchange'] or (r['security_type']!='unknown' and r['security_type']!=merged[s]['security_type']) or ('matched_price' in r and 'matched_price' not in merged[s]) for s,r in old.items()):
        raise ValueError('new master less complete or conflicting; preserve old snapshot')
    p=path_for(Path(repo)/'data',day);p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps({'schema':1,'date':day,'observed_date':now.date().isoformat(),'diagnostics':diagnostics,'rows':[merged[s] for s in sorted(merged)]},indent=2)+'\n',encoding='utf-8');tmp.replace(p)
    return len(merged)


def main():
    p=argparse.ArgumentParser();p.add_argument('--repo',default='.');p.add_argument('--date');p.add_argument('--audit-out');p.add_argument('--collect',action='store_true');a=p.parse_args()
    day=a.date or latest_session(a.repo); failed=False
    if a.collect:
        try: print('SECURITY MASTER SAVED:',collect(a.repo,day))
        except Exception as exc: print('SECURITY MASTER NOT VERIFIED:',type(exc).__name__,str(exc)[:160]);failed=True
    if a.audit_out:
        rows=audit(a.repo,day);write_audit(rows,a.audit_out)
        print('AUDIT:',a.audit_out,'|',day,'|',len(rows),'| exchanges:',dict(Counter(r['exchange'] for r in rows)),'| quality:',dict(Counter(r['data_status'] for r in rows)))
    if failed: raise SystemExit(2)
if __name__=='__main__': main()
