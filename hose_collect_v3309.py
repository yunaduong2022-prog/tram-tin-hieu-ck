"""Read-only SSI market data collection, separate archive; only exact-session verified pages."""
import argparse, datetime as dt, json, os, re, time, csv
from pathlib import Path
from decimal import Decimal, InvalidOperation
from cafef_market_daily import VN, INDEX_CODES
from listing_transfer_20261228 import max_hose_count
FAST='https://fc-data.ssi.com.vn/api/v2/Market/'

def field(r,k):return next((v for a,v in r.items() if a.lower()==k.lower()),None)
def integer(v):
    n=Decimal(str(v));
    if not n.is_finite() or n<0 or n!=n.to_integral_value():raise ValueError('integer')
    return int(n)
def number(v):
    try:
        n=Decimal(str(v));return float(n) if n.is_finite() and n>=0 else None
    except (InvalidOperation,ValueError,TypeError):return None

def pages(call,endpoint,params,*,catalog=False):
    rows=[];total=None;dates=set()
    for page in range(1,11):
        p=call(FAST+endpoint,{**params,'pageIndex':page,'pageSize':1000});data=field(p,'data')
        if not isinstance(data,list) or not data:raise ValueError('empty page')
        if catalog:
            batch=[];counts=[]
            for d in data:
                dates.add(str(field(d,'ReportDate'))); counts.append(integer(field(d,'TotalNoSym')))
                info=field(d,'RepeatedInfo') or field(d,'RepeatedInfoList')
                if not isinstance(info,list):raise ValueError('catalog schema')
                batch.extend(info)
            if len(set(counts))!=1:raise ValueError('catalog count')
            n=counts[0]
        else:batch=data;n=integer(field(p,'totalRecord'))
        if total is None:total=n
        if n!=total or not batch:raise ValueError('inconsistent page')
        rows.extend(batch)
        if len(rows)==total:return rows,dates
        if len(rows)>total:raise ValueError('page overflow')
        time.sleep(.25)
    raise ValueError('incomplete pagination')

def parse_catalog(rows,dates,day):
    if dates!={dt.date.fromisoformat(day).strftime('%d/%m/%Y')}:raise ValueError('catalog report date mismatch')
    stocks={};seen=set()
    for r in rows:
        c=str(field(r,'Symbol')).upper();ex=str(field(r,'Exchange')).upper();kind=str(field(r,'SecType')).upper()
        if ex!='HOSE' or c in seen or not c or c=='NONE':raise ValueError('catalog exchange or duplicate')
        seen.add(c)
        if kind not in ('ST','S'):continue
        if not re.fullmatch(r'[A-Z][A-Z0-9]{2}',c):raise ValueError('unexpected equity code')
        stocks[c]={'name':str(field(r,'SymbolName') or ''),'listed':number(field(r,'ListedShare'))}
    if not 200<=len(stocks)<=max_hose_count(day):raise ValueError('implausible catalog coverage')
    return dict(schema=1,date=day,market='HOSE',source='SSI FastConnect Securities',complete=True,stocks=stocks)

def parse_prices(rows,day):
    result={};expected=dt.date.fromisoformat(day).strftime('%d/%m/%Y')
    for r in rows:
        c=str(field(r,'Symbol')).upper();date=str(field(r,'TradingDate'));ex=field(r,'Exchange') or field(r,'Market')
        if date!=expected or c in result or (ex and str(ex).upper()!='HOSE') or not c or c=='NONE':raise ValueError('daily date/market/duplicate')
        result[c]={k:number(field(r,v)) for k,v in {'close':'ClosePrice','adjusted':'ClosePriceAdjusted','ref':'RefPrice','ceiling':'CeilingPrice','floor':'FloorPrice','volume':'TotalMatchVol','matched':'TotalMatchVal'}.items()}
    if len(result)<200 or sum(v['close'] is not None and v['ref'] is not None for v in result.values())<200:raise ValueError('implausible daily coverage')
    return dict(schema=1,date=day,market='HOSE',source='SSI FastConnect DailyStockPrice',complete=True,rows=result)

def persist(root,kind,x):
    p=root/'data'/'hose_scope_v3309'/kind/(x['date']+'.json');p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8');tmp.replace(p)

def sessions(root):
    dates=set();now=dt.datetime.now(VN)
    for name in ('index_prices.csv','eod_prices.csv'):
        p=root/'data'/name
        if not p.exists():continue
        with p.open(encoding='utf-8-sig',newline='') as f:
            for r in csv.DictReader(f):
                if r.get('Mã','').strip().upper() not in INDEX_CODES:continue
                for fmt in ('%Y-%m-%d','%d/%m/%Y'):
                    try:d=dt.datetime.strptime(r['Ngày'],fmt).date();break
                    except (ValueError,KeyError):continue
                else:continue
                if d<now.date() or (d==now.date() and now.hour>=17):dates.add(d)
    return sorted(dates)[-252:]

def run(root,limit):
    from ssi_market_breadth import request_json, parse_daily, index_close, save, load_breadth
    key=os.getenv('SSI_API_KEY') or os.getenv('SSI_CONSUMER_ID');secret=os.getenv('SSI_API_SECRET') or os.getenv('SSI_CONSUMER_SECRET')
    if not key or not secret:print('SSI credentials unavailable; existing archive preserved.');return
    days=sessions(root)
    if not days:raise ValueError('No EOD sessions')
    token=request_json(FAST+'AccessToken',body={'consumerID':key,'consumerSecret':secret})['data']['accessToken']
    def call(url,params):return request_json(url,params,token=token)
    end=days[-1].isoformat()
    try:
        r,d=pages(call,'Securities',{'market':'HOSE'},catalog=True);persist(root,'catalog',parse_catalog(r,d,end));print('CATALOG VERIFIED',end)
    except Exception as e:print('CATALOG unavailable',type(e).__name__)
    # Prioritize current + 20 baseline sessions; never use public live board for history.
    for d in reversed(days[-21:]):
        day=d.isoformat();old=load_breadth(root/'data',day)
        if old and old.get('scope')=='SSI_DAILY_INDEX' and old.get('matched_value',0)>0:continue
        try:
            s=d.strftime('%d/%m/%Y');p=call(FAST+'DailyIndex',{'indexId':'VNINDEX','fromDate':s,'toDate':s,'pageIndex':1,'pageSize':20});save(root,parse_daily(p,day,index_close(root,day)));print('INDEX VERIFIED',day)
        except Exception as e:print('INDEX unavailable',day,type(e).__name__)
        time.sleep(.25)
    n=0
    for d in reversed(days):
        if n>=limit:break
        day=d.isoformat();p=root/'data'/'hose_scope_v3309'/'daily'/(day+'.json')
        if p.exists() and day!=end:continue
        n+=1
        try:
            s=d.strftime('%d/%m/%Y');r,_=pages(call,'DailyStockPrice',{'market':'HOSE','fromDate':s,'toDate':s});persist(root,'daily',parse_prices(r,day));print('PRICES VERIFIED',day)
        except Exception as e:print('PRICES unavailable',day,type(e).__name__)
        time.sleep(.25)
    print('Archived price sessions:',sum((root/'data'/'hose_scope_v3309'/'daily'/(d.isoformat()+'.json')).exists() for d in days),'/',len(days))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',default='.');p.add_argument('--limit',type=int,default=30);a=p.parse_args();run(Path(a.repo),max(1,min(252,a.limit)))
