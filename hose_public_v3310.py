"""No-key public EOD adapters. Separate archives; no inferred exchange totals."""
import argparse
import datetime as dt
import json
import math
import re
from pathlib import Path
from decimal import Decimal, InvalidOperation
from cafef_market_daily import VN
from hose_collect_v3309 import sessions
from listing_transfer_20261228 import max_hose_count

CAT='https://iboard-query.ssi.com.vn/stock/stock-info'
BOARD='https://iboard-query.ssi.com.vn/stock/group/HOSE'
HISTORY='https://s.cafef.vn/Ajax/PageNew/DataHistory/PriceHistory.ashx'
HISTORY_CURRENT='https://cafef.vn/du-lieu/Ajax/PageNew/DataHistory/PriceHistory.ashx'
BOARD_SOURCE='SSI iBoard công khai'
INDEX_SOURCE='CafeF PriceHistory / VNINDEX'

def number(v, integer=False):
    if isinstance(v,bool): raise ValueError('boolean')
    try: n=Decimal(str(v))
    except (InvalidOperation,ValueError,TypeError): raise ValueError('number')
    if not n.is_finite() or n<0 or (integer and n!=n.to_integral_value()): raise ValueError('invalid number')
    return int(n) if integer else float(n)

def date(v):
    for fmt in ('%Y-%m-%d','%d/%m/%Y','%Y%m%d'):
        try: return dt.datetime.strptime(str(v),fmt).date().isoformat()
        except ValueError: pass
    raise ValueError('unrecognized date')

def get(url,params=None):
    import requests
    r=requests.get(url,params=params,headers={'Accept':'application/json','User-Agent':'MIN-Market-Data/3.3.0.10'},timeout=25)
    r.raise_for_status()
    if len(r.content)>15_000_000: raise ValueError('oversize response')
    return r.json()

def rows(payload):
    if not isinstance(payload,dict) or str(payload.get('code','')).upper()!='SUCCESS' or not isinstance(payload.get('data'),list): raise ValueError('iBoard schema')
    return payload['data']

def public_catalog(payload, now):
    if now.tzinfo is None: raise ValueError('timezone required')
    stocks={}; seen=set()
    for x in rows(payload):
        if not isinstance(x,dict): raise ValueError('catalog row schema')
        if str(x.get('exchange','')).upper() not in ('HOSE','HSX'): continue
        if str(x.get('type','')).upper() != 'S': continue
        c=str(x.get('symbol','')).strip().upper()
        if not re.fullmatch(r'[A-Z][A-Z0-9]{2}',c) or c in seen: raise ValueError('invalid catalog code')
        seen.add(c); stocks[c]={'name':str(x.get('clientName') or x.get('fullName') or x.get('name') or ''),'listed':None}
    if not 200<=len(stocks)<=max_hose_count(now.astimezone(VN).date().isoformat()): raise ValueError('catalog coverage')
    now=now.astimezone(VN)
    return dict(schema=1,date=now.date().isoformat(),market='HOSE',source=BOARD_SOURCE,complete=False,stocks=stocks,retrieved=now.isoformat())

def load_catalog(root,day):
    try:
        x=json.loads(path(root,'catalog',day).read_text(encoding='utf8'))
        if x['schema']!=1 or x['date']!=day or x['market']!='HOSE' or x['source']!=BOARD_SOURCE or x['complete'] is not False:return None
        observed=dt.datetime.fromisoformat(x['retrieved'])
        if observed.tzinfo is None or observed.astimezone(VN).date().isoformat()!=day:return None
        stocks=x['stocks']
        if not isinstance(stocks,dict) or not 200<=len(stocks)<=max_hose_count(day):return None
        if any(not re.fullmatch(r'[A-Z][A-Z0-9]{2}',c) or not isinstance(v,dict) for c,v in stocks.items()):return None
        return x
    except (OSError,KeyError,ValueError,TypeError,AttributeError):return None

def history_result(params,closes,target):
    # Prefer the current site route; only accept rows that pass existing date/close/unit checks.
    best={}; best_score=(False,0)
    for url in (HISTORY_CURRENT,HISTORY):
        try:
            p=get(url,params)
            if isinstance(p,dict) and p.get('Success') is False:raise ValueError('provider Success=false')
            result=index_rows(p,closes)
            score=(target in result,len(result))
            print('INDEX CANDIDATE',url,'verified',len(result),'target',score[0])
            if score>best_score:best,best_score=result,score
            if len(result)==len(closes) and target in result:break
        except Exception as e:print('INDEX CANDIDATE REJECTED',url,type(e).__name__,str(e)[:120])
    return best

def public_board(catalog,board,day,now):
    # Catalog has no effective-date field: only accept a current-day, after-hours snapshot.
    if now.astimezone(VN).date().isoformat()!=day or now.astimezone(VN).hour<17: raise ValueError('not same-day EOD catalog')
    stocks={}; seen=set()
    for x in rows(catalog):
        c=str(x.get('symbol','')).strip().upper()
        if str(x.get('exchange','')).upper() not in ('HOSE','HSX'): continue
        if str(x.get('type','')).upper() not in ('S','ST','STOCK'): continue
        if not re.fullmatch(r'[A-Z][A-Z0-9]{2}',c) or c in seen: raise ValueError('invalid catalog code')
        seen.add(c); stocks[c]={'name':str(x.get('clientName') or x.get('fullName') or x.get('name') or ''),'listed':None}
    if not 200<=len(stocks)<=max_hose_count(day): raise ValueError('catalog coverage')
    quotes={}; active=set(); unknown=set(); observed=set()
    for x in rows(board):
        c=str(x.get('stockSymbol',x.get('symbol',''))).upper().strip()
        if c not in stocks: continue
        if c in observed: raise ValueError('duplicate board symbol')
        observed.add(c)
        ex=str(x.get('exchange',x.get('market','HOSE'))).upper()
        if ex not in ('HOSE','HSX'): raise ValueError('wrong exchange')
        try:
            if date(x.get('tradingDate'))!=day: raise ValueError('stale quote')
            v=number(x.get('nmTotalTradedQty'),True)
            if not v: continue
            p,ref,hi,lo=[number(x.get(k),True) for k in ('matchedPrice','refPrice','ceiling','floor')]
            if not 0<lo<=ref<=hi or not lo<=p<=hi or not lo<hi: raise ValueError('invalid bounds')
            state='ceiling' if p==hi and p>ref else 'floor' if p==lo and p<ref else 'up' if p>ref else 'down' if p<ref else 'flat'
            quotes[c]={'pct':(p/ref-1)*100,'state':state,'price':p/1000,'source':BOARD_SOURCE};active.add(c)
        except (ValueError,TypeError): unknown.add(c)
    if len(active)<200 or len(observed)<.9*len(stocks): raise ValueError('board coverage too low')
    if sorted(q['price'] for q in quotes.values())[len(quotes)//2]<1: raise ValueError('board price units not VND')
    # Do not claim official complete catalog merely from public provider count.
    return dict(schema=1,date=day,market='HOSE',source=BOARD_SOURCE,complete=False,stocks=stocks,quotes=quotes,observed=len(observed),invalid=len(unknown),retrieved=now.isoformat())

def index_rows(payload,closes):
    d=payload.get('Data')
    if payload.get('Success') is not True or not isinstance(d,dict) or not isinstance(d.get('Data'),list): raise ValueError('CafeF schema')
    out={}; seen=set()
    for r in d['Data']:
        day=date(r.get('Ngay'))
        if day in seen: raise ValueError('duplicate history date')
        seen.add(day)
        if day not in closes: continue
        p=number(r.get('GiaDongCua'))
        if abs(p-float(closes[day]))>.02: continue
        try:
            m=number(r.get('GiaTriKhopLenh'),True); z=number(r.get('GtThoaThuan'),True); v=number(r.get('KhoiLuongKhopLenh'),True)
            # Fail closed if units are unknown or price/volume is implausible (raw VND).
            if m<10**9 or not v or not 1000<=m/v<=1_000_000: continue
        except ValueError: continue
        out[day]=dict(schema=1,date=day,market='HOSE',source=INDEX_SOURCE,close=p,matched_value=m,deal_value=z,volume=v)
    return out

def path(root,kind,day): return Path(root)/'data'/'hose_public_v3310'/kind/(day+'.json')
def save(root,kind,x):
    p=path(root,kind,x['date']);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True)+'\n',encoding='utf8');tmp.replace(p)
def load(root,kind,day):
    try:
        x=json.loads(path(root,kind,day).read_text(encoding='utf8'))
        if x['schema']==1 and x['date']==day and x['market']=='HOSE' and x['source']==(BOARD_SOURCE if kind=='board' else INDEX_SOURCE):
            if kind=='board':
                if not isinstance(x.get('stocks'),dict) or not isinstance(x.get('quotes'),dict) or not 200<=len(x['stocks'])<=max_hose_count(day) or x.get('complete') is not False:return None
                if any(c not in x['stocks'] or not isinstance(q,dict) or q.get('state') not in ('ceiling','floor','up','down','flat') or not isinstance(q.get('pct'),(int,float)) or not math.isfinite(q['pct']) for c,q in x['quotes'].items()):return None
            return x
    except (OSError,ValueError,KeyError,TypeError):pass
    return None

def liquidity(root,dates,closes):
    vals=[]
    for day in dates:
        x=load(root,'index',day); v=None
        if x:
            try:
                if abs(number(x['close'])-float(closes[day]))<=.02:
                    m=number(x['matched_value'],True); q=number(x['volume'],True)
                    if m>=10**9 and q>0 and 1000<=m/q<=1_000_000:v=m/1e9
            except (ValueError,KeyError,TypeError):pass
        vals.append(v)
    pct=100*(vals[-1]/(sum(vals[:-1])/20)-1) if len(vals)==21 and all(v is not None for v in vals) else None
    return dict(matched=vals[-1] if vals else None,matched_pct=pct,matched_coverage=sum(v is not None for v in vals),matched_source=INDEX_SOURCE)

def run(root,limit=30):
    from ssi_market_breadth import index_close
    from cafef_market_daily import collect,load_summary
    now=dt.datetime.now(VN); days=sessions(root)
    if not days: raise ValueError('no EOD sessions')
    day=days[-1].isoformat(); print('TARGET',day)
    closes={}
    for d in days[-21:]:
        try:closes[d.isoformat()]=float(index_close(root,d.isoformat()))
        except Exception as e:print('INDEX CLOSE unavailable',d,type(e).__name__)
    board_ok=False; index_ok=False; catalog_payload=None
    try:
        catalog_payload=get(CAT)
        snapshot=public_catalog(catalog_payload,now)
        save(root,'catalog',snapshot)
        print('CATALOG VERIFIED (provider only)',snapshot['date'],len(snapshot['stocks']),'HOSE equities; not a historical roster')
    except Exception as e:print('CATALOG NOT REFRESHED',type(e).__name__,str(e)[:120])
    try:
        if catalog_payload is None:raise ValueError('catalog unavailable')
        board_payload=get(BOARD)
        print('BOARD ROWS',len(rows(board_payload)))
        x=public_board(catalog_payload,board_payload,day,now);save(root,'board',x);board_ok=True
        print('BOARD VERIFIED (provider scope, not official full roster)',len(x['stocks']), 'quotes',len(x['quotes']),'invalid',x['invalid'])
    except Exception as e:print('BOARD NOT REFRESHED',type(e).__name__,str(e)[:120])
    try:
        result=history_result({'Symbol':'VNINDEX','StartDate':days[-21:][0].strftime('%m/%d/%Y'),'EndDate':days[-1].strftime('%m/%d/%Y'),'PageIndex':1,'PageSize':100},closes,day)
        for x in result.values():save(root,'index',x)
        index_ok=day in result;print('INDEX MATCHED VERIFIED',len(result),'/',len(closes))
    except Exception as e:print('INDEX NOT REFRESHED',type(e).__name__,str(e)[:120])
    # Reuse existing CafeF exact-date collector; bounded backfill, no duplicate engine.
    import time
    attempted=0
    for d in reversed(days[-20:]):
        key=d.isoformat(); old=load_summary(Path(root)/'data',key)
        if 'foreign' in old and 'proprietary' in old: continue
        if attempted>=min(limit,5):break
        attempted+=1
        try:collect(root,key)
        except (Exception,SystemExit) as e:print('FLOW NOT REFRESHED',key,type(e).__name__)
        time.sleep(1)
    x=liquidity(root,[d.isoformat() for d in days[-21:]],closes)
    print('MATCHED COVERAGE',x['matched_coverage'],'/21')
    print('RESULT', 'CURRENT SOURCES VERIFIED' if board_ok and index_ok else 'PARTIAL OR UNAVAILABLE', 'board',board_ok,'index',index_ok)
    return 0 if board_ok and index_ok else 2

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',default='.');p.add_argument('--limit',type=int,default=30);a=p.parse_args();raise SystemExit(run(Path(a.repo),max(1,min(a.limit,252))))
