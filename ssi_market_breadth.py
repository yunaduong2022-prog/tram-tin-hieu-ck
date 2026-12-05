"""Exact-session SSI breadth. Official DailyIndex preferred; public board is a separate scope."""
import argparse
import csv
import datetime as dt
import json
import os
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from cafef_market_daily import latest_session, VN
from sync_price_limits import request_json, api_rows, ssi_date

PUBLIC='https://iboard-query.ssi.com.vn/stock/group/HOSE'
FAST='https://fc-data.ssi.com.vn/api/v2/Market/'

def integer(v):
    if isinstance(v,bool): raise ValueError('boolean')
    try: n=Decimal(str(v))
    except InvalidOperation: raise ValueError('invalid number')
    if not n.is_finite() or n<0 or n!=n.to_integral_value(): raise ValueError('invalid integer')
    return int(n)

def make(day,scope,up,down,flat,ceiling,floor,**extra):
    values=[integer(x) for x in (up,down,flat,ceiling,floor)]
    up,down,flat,ceiling,floor=values
    if not 1<=up+down+flat<=2000 or ceiling>up or floor>down:
        raise ValueError('invalid breadth')
    return dict(schema=1,date=day,market='HOSE',scope=scope,up=up,down=down,flat=flat,ceiling=ceiling,floor=floor,**extra)

def index_close(repo,day):
    found=[]
    for name in ('index_prices.csv','eod_prices.csv'):
        p=Path(repo)/'data'/name
        if not p.exists(): continue
        with p.open(encoding='utf-8-sig',newline='') as f:
            for row in csv.DictReader(f):
                if str(row.get('Mã','')).upper().strip() in ('VNINDEX','VN-INDEX','VNI','VN INDEX','^VNINDEX') and ssi_date(row.get('Ngày'))==day:
                    found.append(Decimal(row['Giá đóng cửa']))
    if not found or max(found)-min(found)>Decimal('.02'): raise ValueError('VNINDEX EOD close missing or inconsistent')
    return found[0]

def parse_daily(payload,day,close):
    rows=api_rows(payload)
    matched=[]
    for raw in rows:
        r={str(k).lower().replace(' ',''):v for k,v in raw.items()}
        if str(r.get('indexcode','')).upper().replace('-','')!='VNINDEX' or ssi_date(r.get('tradingdate'))!=day: continue
        if str(r.get('exchange','')).upper() not in ('HOSE','HSX'): continue
        if abs(Decimal(str(r['indexvalue']))-close)>Decimal('.02'): raise ValueError('SSI index close mismatch')
        session=str(r.get('tradingsession','')).upper()
        if session and session not in ('C','CLOSE','CLOSED','MARKET CLOSE','PT'): raise ValueError('SSI session not final')
        def field(*ks):
            for k in ks:
                if k in r: return r[k]
            raise ValueError('missing '+ks[0])
        extra={}
        if all(k in r for k in ('totalmatchval','totaldealval','totalval')):
            a,b,t=map(integer,(r['totalmatchval'],r['totaldealval'],r['totalval']))
            if a+b==t: extra.update(matched_value=a,deal_value=b,total_value=t)
        matched.append(make(day,'SSI_DAILY_INDEX',field('advances'),field('declines'),field('nochanges'),field('ceiling','ceilings'),field('floor','floors'),**extra))
    if len(matched)!=1: raise ValueError('SSI exact index row not unique')
    return matched[0]

def parse_board(payload,day,min_active=300):
    rows=api_rows(payload); seen=set(); counts=dict(up=0,down=0,flat=0,ceiling=0,floor=0); inactive=0; eligible=0
    for raw in rows:
        r={str(k).lower():v for k,v in raw.items()}
        s=str(r.get('stocksymbol',r.get('symbol',''))).upper().strip()
        if not re.fullmatch(r'[A-Z][A-Z0-9]{2}',s): continue
        market=str(r.get('exchange',r.get('market',r.get('board','HOSE')))).upper()
        if market not in ('HOSE','HSX'): continue
        kind=str(r.get('stocktype',r.get('securitytype',''))).upper()
        if kind in ('ETF','CW','WARRANT','BOND','FUND','FUND CERTIFICATE'): continue
        if s in seen: raise ValueError('duplicate board symbol')
        seen.add(s); eligible+=1
        if ssi_date(r.get('tradingdate'))!=day: raise ValueError('SSI board stale/mixed dates')
        vol=r.get('nmtotaltradedqty',r.get('totalvolume'))
        if vol is None: raise ValueError('SSI board volume missing')
        if integer(vol)==0: inactive+=1; continue
        p,ref,hi,lo=[integer(r.get(k)) for k in ('matchedprice','refprice','ceiling','floor')]
        if not 0<lo<=ref<=hi or not lo<=p<=hi or lo==hi: raise ValueError('invalid board prices')
        k='up' if p>ref else 'down' if p<ref else 'flat'; counts[k]+=1
        if k=='up' and p==hi: counts['ceiling']+=1
        if k=='down' and p==lo: counts['floor']+=1
    if counts['up']+counts['down']+counts['flat']<min_active: raise ValueError('SSI board coverage too low')
    return make(day,'SSI_BOARD_MATCHED',**counts,eligible=eligible,inactive=inactive)

def load_breadth(data_dir,day):
    try:
        day=dt.date.fromisoformat(str(day)).isoformat()
        x=json.loads((Path(data_dir)/'ssi_breadth_daily'/f'{day}.json').read_text(encoding='utf-8-sig'))
        if x['schema']!=1 or x['date']!=day or x['market']!='HOSE' or x['scope'] not in ('SSI_DAILY_INDEX','SSI_BOARD_MATCHED'): return None
        make(day,x['scope'],*[x[k] for k in ('up','down','flat','ceiling','floor')]); return x
    except (OSError,ValueError,KeyError,TypeError,AttributeError): return None

def save(repo,x):
    root=Path(repo)/'data'; day=x['date']; old=load_breadth(root,day)
    if old and old['scope']=='SSI_DAILY_INDEX' and x['scope']!='SSI_DAILY_INDEX': return old
    p=root/'ssi_breadth_daily'/f'{day}.json';p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(x,indent=2)+'\n',encoding='utf-8');tmp.replace(p);return x

def collect(repo,day):
    now=dt.datetime.now(VN); date=dt.date.fromisoformat(day)
    if date>now.date() or (date==now.date() and now.hour<17): raise ValueError('session not final')
    close=index_close(repo,day)
    key=os.getenv('SSI_API_KEY') or os.getenv('SSI_CONSUMER_ID'); secret=os.getenv('SSI_API_SECRET') or os.getenv('SSI_CONSUMER_SECRET')
    if key and secret:
        try:
            auth=request_json(FAST+'AccessToken',body={'consumerID':key,'consumerSecret':secret})
            token=auth['data']['accessToken']; d=date.strftime('%d/%m/%Y')
            p=request_json(FAST+'DailyIndex',{'indexId':'VNINDEX','fromDate':d,'toDate':d,'pageIndex':1,'pageSize':20},token=token)
            return save(repo,parse_daily(p,day,close))
        except Exception as exc: print('SSI DailyIndex FAILED:',type(exc).__name__)
    else: print('SSI DailyIndex: no configured credentials')
    return save(repo,parse_board(request_json(PUBLIC),day))

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--repo',default='.');ap.add_argument('--date');a=ap.parse_args()
    day=a.date or latest_session(a.repo)
    try:
        x=collect(a.repo,day); print('SSI BREADTH',x['scope'],day,*(x[k] for k in ('up','down','flat','ceiling','floor')))
    except Exception as exc:
        print('SSI BREADTH NOT VERIFIED:',type(exc).__name__,str(exc)[:160]);raise SystemExit(2)
if __name__=='__main__':main()
