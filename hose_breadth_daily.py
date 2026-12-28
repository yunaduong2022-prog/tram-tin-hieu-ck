"""Date-keyed published HOSE breadth. No inference from app universe or hardcoded counts.
Tin24h archive is a published secondary source, not an official exchange API.
"""
import argparse
import datetime as dt
import json
import re
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen
from cafef_market_daily import latest_session, VN
from ssi_market_breadth import index_close, integer
from listing_transfer_20261228 import max_hose_count

SOURCE = 'Tin24h (bản lưu VTC News)'
SCOPE = 'HOSE_PUBLISHED_ARCHIVE'
BASE = 'https://tin24h.vn/chung-khoan/thi-truong-hom-nay/'

def url_for(day):
    return BASE + dt.date.fromisoformat(day).strftime('%d-%m-%Y') + '/'

class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.parts=[]; self.hidden=[]
    def handle_starttag(self, tag, attrs):
        if tag in ('script','style','template','noscript','svg'): self.hidden.append(tag)
    def handle_endtag(self, tag):
        if self.hidden and self.hidden[-1] == tag: self.hidden.pop()
    def handle_data(self, data):
        if not self.hidden: self.parts.append(data)
    def text(self): return ' '.join(' '.join(self.parts).split())

def close_decimal(v):
    try: n=Decimal(str(v))
    except (InvalidOperation,ValueError): raise ValueError('invalid index close')
    if not n.is_finite() or n<=0: raise ValueError('invalid index close')
    return n

def validate(x,day,close):
    if x['schema']!=1 or x['date']!=day or x['market']!='HOSE' or x['scope']!=SCOPE or x['source']!=SOURCE or x['source_url']!=url_for(day):
        raise ValueError('wrong source, date or market')
    p=close_decimal(x['index_close'])
    if abs(p-close_decimal(close))>Decimal('.02'): raise ValueError('index close mismatch')
    up,down,flat,ceiling,floor=[integer(x[k]) for k in ('up','down','flat','ceiling','floor')]
    if not 200<=up+down+flat<=max_hose_count(day) or ceiling>up or floor>down: raise ValueError('invalid breadth')
    return dict(x,up=up,down=down,flat=flat,ceiling=ceiling,floor=floor)

def unique(pattern,text):
    values=set(re.findall(pattern,text,re.I))
    if len(values)!=1: raise ValueError('missing or conflicting '+pattern[:45])
    return values.pop()

def parse_archive(html,day,close):
    parser=VisibleText(); parser.feed(html); text=parser.text()
    d=dt.date.fromisoformat(day); display=d.strftime('%d/%m/%Y'); short=d.strftime('%d/%m')
    # Exact archive date and final snapshot required. Do not use a live/home page.
    if not re.search(r'Chứng khoán ngày\s+'+re.escape(display)+r'\b',text,re.I): raise ValueError('wrong archive heading')
    if not re.search(r'Bản lưu\s*·\s*Phiên\s+[^·]{0,35}'+re.escape(display)+r'\s+Số chốt lúc\s+\d{1,2}:\d{2}\s*;\s*không còn thay đổi',text,re.I): raise ValueError('not final archive')
    price=unique(r'VN[-– ]?INDEX\s*·\s*HOSE\s+Phiên\s+[^·]{0,30}?'+re.escape(short)+r'\s+([\d.]+,\d{2})',text)
    # Cross-check the headline counts against the separate breadth section.
    headline=unique(r'Độ rộng HOSE\s+(\d+)\s+tăng\s*·\s*(\d+)\s+giảm\s+(\d+)\s+đứng giá',text)
    section=unique(r'Độ rộng thị trường HOSE\s+(\d+)\s+mã tăng\s+(\d+)\s+(?:mã\s+)?đứng giá\s+(\d+)\s+mã giảm\s+Trong đó\s+(\d+)\s+mã tăng trần\s+và\s+(\d+)\s+mã giảm sàn',text)
    up,flat,down,ceiling,floor=map(int,section)
    if tuple(map(int,headline))!=(up,down,flat): raise ValueError('headline and detail disagree')
    return validate(dict(schema=1,date=day,market='HOSE',scope=SCOPE,source=SOURCE,source_url=url_for(day),index_close=price.replace('.','').replace(',','.'),up=up,down=down,flat=flat,ceiling=ceiling,floor=floor),day,close)

def path_for(data_dir,day): return Path(data_dir)/'hose_breadth_daily'/f'{dt.date.fromisoformat(day).isoformat()}.json'

def load(data_dir,day,close):
    try: return validate(json.loads(path_for(data_dir,day).read_text(encoding='utf-8-sig')),day,close)
    except (OSError,ValueError,TypeError,KeyError,AttributeError,InvalidOperation): return None

def save(data_dir,x,close):
    x=validate(x,x['date'],close); p=path_for(data_dir,x['date']); old=load(data_dir,x['date'],close)
    if old:
        if any(old[k]!=x[k] for k in ('up','down','flat','ceiling','floor')): raise ValueError('published archive changed; preserve existing snapshot for review')
        return old
    p.parent.mkdir(parents=True,exist_ok=True); tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); tmp.replace(p); return x

def collect(repo,day):
    date=dt.date.fromisoformat(day); now=dt.datetime.now(VN)
    if date>now.date() or (date==now.date() and now.hour<17): raise ValueError('session not final')
    close=index_close(repo,day)
    req=Request(url_for(day),headers={'User-Agent':'MIN-TRADING-EOD/1.7','Accept':'text/html'})
    with urlopen(req,timeout=25) as response:
        if response.geturl().rstrip('/')!=url_for(day).rstrip('/'): raise ValueError('archive redirected')
        raw=response.read(4_000_001)
        if len(raw)>4_000_000: raise ValueError('archive too large')
        charset=response.headers.get_content_charset() or 'utf-8'
    x=parse_archive(raw.decode(charset),day,close)
    return save(Path(repo)/'data',x,close)

def main():
    p=argparse.ArgumentParser();p.add_argument('--repo',default='.');p.add_argument('--date');p.add_argument('--seed');a=p.parse_args()
    day=a.date or latest_session(a.repo)
    try:
        if a.seed:
            x=json.loads(Path(a.seed).read_text(encoding='utf-8-sig'))
            x=save(Path(a.repo)/'data',x,index_close(a.repo,x['date']))
        else: x=collect(a.repo,day)
        print('HOSE BREADTH ARCHIVE:',x['date'],x['up'],x['down'],x['flat'],flush=True)
    except Exception as exc:
        print('HOSE BREADTH ARCHIVE NOT VERIFIED:',type(exc).__name__,str(exc)[:160],flush=True);raise SystemExit(2)
if __name__=='__main__': main()
