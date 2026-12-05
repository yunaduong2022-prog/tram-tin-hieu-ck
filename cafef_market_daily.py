"""CafeF end-of-day summaries. Store only aggregates and reconciled rankings.
No API credentials, no raw per-stock payload publication, no inferred index contributions.
"""
import argparse
import csv
import datetime as dt
import json
import math
from pathlib import Path
import re
from urllib.parse import urlencode
from urllib.request import Request, urlopen

VN = dt.timezone(dt.timedelta(hours=7))
FOREIGN = 'https://cafef.vn/du-lieu/Ajax/PageNew/DataGDNN/GDNuocNgoai.ashx'
PROP = 'https://cafef.vn/du-lieu/Ajax/PageNew/DataHistory/GDTuDoanh.ashx'
INDEX_CODES = {'VNINDEX','VN-INDEX','VNI','VN INDEX','^VNINDEX'}


def number(v):
    if isinstance(v, bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v < 0 or int(v)!=v:
        raise ValueError('invalid nonnegative integer')
    return int(v)


def requested_day(day):
    return dt.date.fromisoformat(str(day)).strftime('%d/%m/%Y')


def row_day(s):
    m=re.fullmatch(r'/Date\((\d+)(?:[+-]\d{4})?\)/',str(s))
    if not m: raise ValueError('invalid row date')
    return dt.datetime.fromtimestamp(int(m.group(1))/1000,VN).strftime('%d/%m/%Y')


def parse_foreign(payload, day):
    d=payload['Data']; expected=requested_day(day)
    if payload.get('Success') is not True or d['Date']!=expected or d['Symbol']!='VNINDEX':
        raise ValueError('foreign wrong date or market')
    buy,sell,trade,volume=(number(d[k]) for k in ('BuyValue','SellValue','TradeValue','TradeVolume'))
    if d['DiffValue']!=buy-sell or trade<=0 or volume<=0 or max(buy,sell)>trade:
        raise ValueError('foreign invalid aggregates')
    rows=d.get('ListDataNN'); valid=[]; seen=set(); detail_valid=isinstance(rows,list) and bool(rows)
    if detail_valid:
        for r in rows:
            try:
                code=r['Symbol']; a=number(r['BuyValue']); z=number(r['SellValue'])
                if not isinstance(code,str) or not re.fullmatch(r'[A-Z0-9]{2,12}',code) or code in seen or row_day(r['TradeDate'])!=expected or r['NetValue']!=a-z:
                    raise ValueError('invalid foreign detail')
                seen.add(code); valid.append({'symbol':code,'buy':a,'sell':z,'net':a-z})
            except (TypeError,KeyError,ValueError,OverflowError,OSError):
                detail_valid=False
                break
    sb=sum(x['buy'] for x in valid); ss=sum(x['sell'] for x in valid)
    # Reconcile both sides exactly; a near-equal net alone is not evidence of completeness.
    complete=detail_valid and sb==buy and ss==sell
    out={'source':'CafeF GDNuocNgoai','buy':buy,'sell':sell,'net':buy-sell,'trade_value':trade,'trade_volume':volume,
         'detail_count':len(valid),'detail_buy':sb,'detail_sell':ss,'detail_valid':detail_valid,'detail_reconciled':complete}
    if detail_valid and valid:
        out['detail_rows']=valid  # retain validated daily ledger for period aggregation
        out['top_buy']=[{'symbol':x['symbol'],'net':x['net']} for x in sorted(valid,key=lambda x:(-x['net'],x['symbol'])) if x['net']>0][:3]
        out['top_sell']=[{'symbol':x['symbol'],'net':x['net']} for x in sorted(valid,key=lambda x:(x['net'],x['symbol'])) if x['net']<0][:3]
    return out


def parse_proprietary(payload, day):
    d=payload['Data']; expected=requested_day(day)
    if payload.get('Success') is not True or d['DateIndex']!=expected or d['Index']!='VNINDEX':
        raise ValueError('proprietary wrong date or market')
    rows=d['Data']['ListDataTudoanh']
    if not isinstance(rows,list) or len(rows)!=1 or d['TotalCount']!=1: raise ValueError('unexpected index row count')
    row=rows[0]
    if row['Symbol']!='VNINDEX' or row['Date']!=expected: raise ValueError('wrong index row')
    buy,sell=(number(row[k]) for k in ('GtMua','GtBan'))
    return {'source':'CafeF GDTuDoanh / VNINDEX','buy':buy,'sell':sell,'net':buy-sell,'detail_reconciled':False}


def latest_session(repo):
    dates=[]
    for name in ('eod_prices.csv','index_prices.csv'):
        p=Path(repo)/'data'/name
        if not p.is_file(): continue
        with p.open(encoding='utf-8-sig',newline='') as f:
            for r in csv.DictReader(f):
                if r.get('Mã','').strip().upper() not in INDEX_CODES: continue
                for fmt in ('%d/%m/%Y','%Y-%m-%d'):
                    try:
                        d=dt.datetime.strptime(r['Ngày'],fmt).date()
                        if float(r['Giá đóng cửa'])>0: dates.append(d)
                        break
                    except (ValueError,TypeError,KeyError): continue
    if not dates: raise ValueError('VNINDEX EOD date not found')
    return max(dates).isoformat()


def fetch(url, params):
    req=Request(url+'?'+urlencode(params),headers={'User-Agent':'MIN-TRADING-EOD/1.3','Accept':'application/json'})
    with urlopen(req,timeout=25) as resp:
        data=resp.read(5_000_001)
        if len(data)>5_000_000: raise ValueError('response too large')
        return json.loads(data.decode('utf-8-sig'))


def load_summary(data_dir,day):
    try:
        day=dt.date.fromisoformat(str(day)).isoformat()
        d=json.loads((Path(data_dir)/'cafef_market_daily'/f'{day}.json').read_text(encoding='utf-8-sig'))
        if d.get('date')!=day or d.get('market')!='HOSE' or d.get('schema')!=1: return {}
        result={}
        for key in ('foreign','proprietary'):
            s=d.get(key)
            if not isinstance(s,dict): continue
            try:
                buy,sell=number(s['buy']),number(s['sell'])
                if s['net']!=buy-sell or not isinstance(s.get('source'),str): continue
                if key=='foreign':
                    if number(s['trade_value'])<=0 or number(s['trade_volume'])<=0: continue
                result[key]=s
            except (TypeError,ValueError,KeyError): continue
        return result
    except (OSError,ValueError,TypeError,AttributeError): return {}


def hose_liquidity_compare(data_dir, day):
    """Compare exact 20 prior VNINDEX sessions on a single CafeF source; no missing-date fill."""
    root=Path(data_dir); dates=set()
    if len(list((root/'cafef_market_daily').glob('*.json')))<21: return None
    try:
        for name in ('index_prices.csv','eod_prices.csv'):
            path=root/name
            if not path.is_file(): continue
            with path.open(encoding='utf-8-sig',newline='') as f:
                for r in csv.DictReader(f):
                    if r.get('Mã','').strip().upper() not in INDEX_CODES: continue
                    for fmt in ('%d/%m/%Y','%Y-%m-%d'):
                        try:
                            d=dt.datetime.strptime(r['Ngày'],fmt).date().isoformat()
                            if d<=day and float(r['Giá đóng cửa'])>0: dates.add(d)
                            break
                        except (ValueError,TypeError,KeyError): continue
        sessions=sorted(dates)[-21:]
        if len(sessions)!=21 or sessions[-1]!=day: return None
        vals=[]
        for date in sessions:
            x=load_summary(root,date).get('foreign')
            if not x or x.get('source')!='CafeF GDNuocNgoai': return None
            vals.append(x['trade_value'])
        return (vals[-1]/(sum(vals[:-1])/20)-1)*100
    except (OSError,ValueError,TypeError,KeyError): return None


def collect(repo,day):
    root=Path(repo)/'data'; day=dt.date.fromisoformat(day).isoformat()
    existing=load_summary(root,day); updated={}
    d=dt.date.fromisoformat(day)
    us=d.strftime('%m/%d/%Y')
    providers=(('foreign',FOREIGN,{'TradeCenter':'HOSE','Date':requested_day(day)},parse_foreign),
               ('proprietary',PROP,{'Symbol':'VNINDEX','StartDate':us,'EndDate':us,'PageIndex':1,'PageSize':20},parse_proprietary))
    for key,url,params,parse in providers:
        try:
            updated[key]=parse(fetch(url,params),day)
            print(key,'OK', 'net VND:',updated[key]['net'], 'detail reconciled:',updated[key]['detail_reconciled'])
        except Exception as exc:
            print(key,'FAILED',type(exc).__name__,str(exc)[:200])
    if not updated: raise SystemExit('No verified response; existing data preserved.')
    # Preserve an already valid same-date source if the other API temporarily fails.
    result={'schema':1,'date':day,'market':'HOSE',**existing,**updated}
    path=root/'cafef_market_daily'/f'{day}.json'; path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.tmp'); tmp.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); tmp.replace(path)
    print('Saved',path)


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--repo',default='.'); ap.add_argument('--date'); args=ap.parse_args()
    day=args.date or latest_session(args.repo); print('Target EOD:',day)
    if dt.date.fromisoformat(day)>dt.datetime.now(VN).date(): raise SystemExit('future EOD date refused')
    collect(args.repo,day)

if __name__=='__main__': main()
