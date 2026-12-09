"""Offline VSDC corporate actions collector. Only explicit dated facts from primary notices.
Secondary calendars are discovery only. Never fetch from Streamlit, never overwrite manual research.
"""
from __future__ import annotations
import argparse, hashlib, json, re, time
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlencode, urljoin, urlsplit
import research_collect_v3051 as old
from research_quality_v3053 import atomic_json

DOMAIN='vsdc.vn'
INDEX='https://vsdc.vn/vi/alo/-f-_bsBS4BBXga52z2eexg'
CAL='https://vsdc.vn/vi/lich-giao-dich'
SECONDARY=(('BSC','https://www.bsc.com.vn/lich-thi-truong/','bsc.com.vn'),('CafeF','https://cafef.vn/du-lieu/lichsukien.aspx','cafef.vn'))
DT=r'(?<!\d)(\d{1,2})[/.\-](\d{1,2})[/.\-](20\d{2})(?!\d)'
AMEND=re.compile(r'điều chỉnh|thay đổi|đính chính|hủy|huỷ|hoãn|gia hạn|bổ sung',re.I)
RIGHT=re.compile(r'cổ tức|đại hội|quyền mua|phát hành cổ phiếu|cổ phiếu thưởng|lấy ý kiến|thực hiện quyền|ngày đăng ký cuối cùng',re.I)
TITLE=re.compile(r'^([A-Z0-9]{2,6})\s*:\s*(.+)')

def today():return datetime.now(timezone(timedelta(hours=7))).date()
def norm(s):return ' '.join(str(s).split())
def dd(s):
    m=re.search(DT,str(s))
    if m:
        try:return date(int(m[3]),int(m[2]),int(m[1]))
        except ValueError:pass
    return None

def iso(d):return d.isoformat() if d else None
def article_url(url):
    return old.allowed(url,DOMAIN) and bool(re.fullmatch(r'/vi/ad1?/\d+/?',urlsplit(url).path))
def calendar_url(day):return CAL+'?'+urlencode({'date':day.strftime('%d/%m/%Y'),'tab':'LICH_THQ'})

class Page(HTMLParser):
    """Small parser; labels/links/rows without script/style, no JS or external resources."""
    def __init__(self):super().__init__(convert_charrefs=True);self.skip=0;self.blocks=[];self.buf=[];self.links=[];self.anchor=None;self.row=None;self.cell=None;self.rows=[];self.head=None;self.headings=[]
    def flush(self):
        s=norm(' '.join(self.buf));self.buf=[]
        if s:self.blocks.append(s)
    def handle_starttag(self,t,attrs):
        a=dict(attrs)
        if t in ('script','style','noscript'):self.skip+=1;return
        if self.skip:return
        if t in ('p','div','section','article','br','li','td','th','tr','h1','h2','h3','h4'):self.flush()
        if t=='tr':self.row=[]
        if t in ('td','th') and self.row is not None:self.cell=[]
        if t=='a':self.anchor=[a.get('href',''),[]]
        if t in ('h1','h2','h3','h4'):self.head=[t,[]]
    def handle_data(self,s):
        if self.skip:return
        self.buf.append(s)
        if self.anchor:self.anchor[1].append(s)
        if self.cell is not None:self.cell.append(s)
        if self.head:self.head[1].append(s)
    def handle_endtag(self,t):
        if t in ('script','style','noscript') and self.skip:self.skip-=1;return
        if self.skip:return
        if t=='a' and self.anchor:self.links.append((self.anchor[0],norm(' '.join(self.anchor[1]))));self.anchor=None
        if t in ('td','th') and self.cell is not None and self.row is not None:self.row.append(norm(' '.join(self.cell)));self.cell=None
        if t=='tr' and self.row is not None:self.rows.append(self.row);self.row=None
        if self.head and t==self.head[0]:self.headings.append(norm(' '.join(self.head[1])));self.head=None
        if t in ('p','div','section','article','li','td','th','tr','h1','h2','h3','h4'):self.flush()

def page(raw):p=Page();p.feed(raw.decode('utf-8-sig','replace') if isinstance(raw,bytes) else raw);p.flush();return p

def discovery(raw,base,codes,day=None):
    p=page(raw);out={}
    # Calendar rows are explicit date, ticker, ISIN, title, type. Reject a page for a different day.
    if day is not None:
        valid={}
        for row in p.rows:
            if len(row)>=6 and dd(row[1])==day and row[2] in codes and row[5].casefold()=='cổ phiếu':valid[row[4]]=row[2]
        for h,t in p.links:
            u=urljoin(base,h).split('#')[0]
            if t in valid and article_url(u):out[u]=(valid[t],t,day)
    else:
        for h,t in p.links:
            m=TITLE.match(t);u=urljoin(base,h).split('#')[0]
            if m and m[1] in codes and RIGHT.search(m[2]) and article_url(u):out[u]=(m[1],t,None)
    # Expose pagination truncation rather than guessing undocumented page arguments.
    total=None
    for b in p.blocks:
        m=re.search(r'Hiển thị\s*:\s*\d+\s*[-–]\s*(\d+)\s*/\s*([\d.,]+)\s*bản ghi',b,re.I)
        if m:total=int(re.sub(r'\D','',m[2]));break
    return out,total

def field(text,label):
    m=re.search(r'(?m)^\s*[-–+]?\s*(?:'+label+r')\s*[:：]?\s*(?:\n\s*)?([^\n]{1,300})',text,re.I)
    return norm(m[1]) if m else ''

def lines_after(text,label):
    # Only date(s) from label to next bullet/line, not dates from surrounding narrative.
    m=re.search(r'(?m)^\s*[-–+]?\s*(?:'+label+r')\s*[:：]\s*(?:\n\s*)?([^\n]{1,260})',text,re.I)
    if not m:return []
    return [d for x in re.finditer(DT,m[1]) if (d:=dd(x[0]))]

def parse_notice(raw,url,code,asof,expected_record=None):
    if not article_url(url):raise ValueError('not VSDC article')
    p=page(raw);heading=next((h for h in p.headings if h.startswith(code+':')),None)
    # If a site uses another heading tag, require exact block prefix and update marker immediately afterwards.
    if not heading:raise ValueError('no matching primary heading')
    try:i=p.blocks.index(heading)
    except ValueError:raise ValueError('heading not in body')
    blocks=[]
    for b in p.blocks[i:i+100]:
        if re.match(r'^(Tin cùng tổ chức|Tin khác|Thống kê|Quy trình, thủ tục phối hợp)',b,re.I):break
        blocks.append(b)
    t='\n'.join(blocks)
    pub=dd(field(t,r'Cập nhật ngày'))
    if not pub or pub>asof:raise ValueError('publication date not valid')
    actual=field(t,r'Mã chứng khoán').split()
    if not actual or actual[0]!=code:raise ValueError('symbol mismatch')
    typ=field(t,r'Loại chứng khoán')
    if typ.casefold()!='cổ phiếu':raise ValueError('not an ordinary stock notice')
    rec=dd(field(t,r'Ngày đăng ký cuối cùng'))
    if expected_record and rec!=expected_record:raise ValueError('record date mismatch')
    title=heading.split(':',1)[1].strip()[:200]
    if AMEND.search(title):
        return [],dict(symbol=code,record_date=iso(rec),published=pub.isoformat(),url=url,title=title,reason='amendment_or_cancellation_review_required')
    if not rec or not RIGHT.search(title):raise ValueError('no explicit record date or event type')
    ident=hashlib.sha256((code+'|'+urlsplit(url).path.rstrip('/').split('/')[-1]).encode()).hexdigest()[:18]
    ratio=field(t,r'Tỷ lệ thực hiện');detail='Ngày ĐKCC '+rec.strftime('%d/%m/%Y')+(' · '+ratio[:180] if ratio else '')
    events=[]
    def add(kind,role,start,end=None,extra='',status='confirmed'):
        if not start or (end and end<start) or start<pub or start>asof+timedelta(days=366):return
        # Stable event id by primary notice identity + role. Later equivalent source observations dedup in reader.
        events.append(dict(symbol=code,id='VSDC-'+ident+'-'+role,kind=kind,start=start.isoformat(),end=(end or start).isoformat(),record_date=rec.isoformat(),title=title if role in ('record','payment','meeting') else extra,detail=detail,status=status,published=pub.isoformat(),source='VSDC',url=url,reviewed=False,verified_fields=True,validation='official_schema'))
    add('record_date','record',rec)
    if re.search(r'cổ tức|cổ phiếu thưởng',title,re.I):
        vals=lines_after(t,r'Ngày thanh toán|Thời gian thanh toán|Ngày chi trả')
        if len(set(vals))==1:add('dividend','payment',vals[0])
    if re.search(r'đại hội|lấy ý kiến',title,re.I):
        vals=lines_after(t,r'Thời gian thực hiện|Ngày tổ chức|Thời gian tổ chức')
        if len(set(vals))==1:add('meeting','meeting',vals[0],status='tentative' if 'dự kiến' in field(t,r'Thời gian thực hiện|Thời gian tổ chức').casefold() else 'confirmed')
    if re.search(r'quyền mua|phát hành',title,re.I):
        for role,lab,caption in [('transfer',r'Thời gian chuyển nhượng quyền mua','Chuyển nhượng quyền mua'),('subscribe',r'Thời gian đăng ký đặt mua và nộp tiền mua cổ phiếu|Thời gian đăng ký và nộp tiền mua cổ phiếu|Thời gian đăng ký mua và nộp tiền','Đăng ký và nộp tiền mua cổ phiếu')]:
            vals=lines_after(t,lab)
            if len(vals)==2:add('rights',role,vals[0],vals[1],caption)
    return events,None

def secondary_discovery(raw,base,source,codes,asof):
    p=page(raw);out=[]
    for row in p.rows:
        if len(row)<5:continue
        a,b,c=map(dd,row[:3]);code=row[3].upper()
        if code not in codes or not any(d and asof-timedelta(days=60)<=d<=asof+timedelta(days=90) for d in (a,b,c)):continue
        title=norm(row[-1])[:200]
        if not title:continue
        out.append(dict(source=source,symbol=code,ex_date=iso(a),record_date=iso(b),execution_date=iso(c),title=title,url=base,status='pending_review'))
    return out

def read_state(path,code):
    if not path.exists():return dict(symbol=code,events=[],holds=[])
    if path.stat().st_size>256000:raise ValueError('oversize existing events')
    r=json.loads(path.read_text(encoding='utf-8-sig'))
    if r.get('symbol')!=code or not isinstance(r.get('events'),list) or not isinstance(r.get('holds'),list):raise ValueError('invalid existing event state')
    return r

def merge_state(state,new,holds,asof):
    # Keep previously verified facts during partial network errors. Unresolved correction blocks affected dates.
    by={r['id']:r for r in state['events'] if r.get('id') and dd_iso(r.get('end'))>=asof-timedelta(days=365)}
    for r in new:
        prior=by.get(r['id'])
        if not prior or r['published']>prior['published']:by[r['id']]=r
        elif r['published']==prior['published'] and {k:v for k,v in r.items() if k!='url'}!={k:v for k,v in prior.items() if k!='url'}:
            # Same publication and conflicting contents require review, not silent replacement.
            holds.append(dict(symbol=state['symbol'],record_date=r.get('record_date'),published=r['published'],url=r['url'],title=r['title'],reason='same_notice_conflict'))
    holdmap={(h['url'],h.get('record_date')):h for h in state['holds']+holds}
    return dict(symbol=state['symbol'],events=sorted(by.values(),key=lambda r:(r['start'],r['id'])),holds=sorted(holdmap.values(),key=lambda h:(h.get('published',''),h['url'])))

def dd_iso(s):
    try:return date.fromisoformat(s)
    except (TypeError,ValueError):return date.min

def collect(root,out,lookback=60,forward=30,max_notices=150,asof=None):
    import research_collect_v3054 as C
    asof=asof or today();root=Path(root);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    codes=old.universe(root);robots={};audit={'asof':asof.isoformat(),'universe':len(codes),'calendar_pages':0,'calendar_truncated':[],'errors':[],'notices_discovered':0,'notices_verified':0,'event_rows':0,'holds':0,'secondary':[]};links={};start=time.monotonic()
    def get(url,domain):
        time.sleep(.8);raw,kind,final=C.fetch(url,domain,robots)
        if kind!='text/html':raise ValueError('expected HTML')
        return raw,final
    def err(u,e):audit['errors'].append({'url':u,'error':type(e).__name__+': '+str(e)[:180]})
    try:
        raw,u=get(INDEX,DOMAIN);l,_=discovery(raw,u,codes);links.update(l)
    except Exception as e:err(INDEX,e)
    # Recent/next record dates first, then backfill. Calendar returns record dates, not payment dates.
    days=[asof+timedelta(days=x) for x in range(0,forward+1)]+[asof-timedelta(days=x) for x in range(1,lookback+1)]
    for d in days:
        if time.monotonic()-start>420:break
        if d.weekday()>=5:continue
        u=calendar_url(d)
        try:
            raw,final=get(u,DOMAIN);l,total=discovery(raw,final,codes,d);audit['calendar_pages']+=1
            # If count exceeds rendered table rows, disclose coverage limitation.
            if total is not None and total>len(page(raw).rows)-1:audit['calendar_truncated'].append(d.isoformat())
            links.update(l)
        except Exception as e:
            err(u,e)
            if 'robots policy' in str(e):break
    audit['notices_discovered']=len(links);new=defaultdict(list);holds=defaultdict(list)
    existing={}
    for p in (root/'stock_events_auto').glob('*.json'):
        if p.stem in codes:existing[p.stem]=read_state(p,p.stem)
    # Re-read previously known notices periodically, so corrections on the original URL can be found.
    for code,state in existing.items():
        for r in state['events']:
            if dd_iso(r.get('end'))>=asof and article_url(r['url']):links.setdefault(r['url'],(code,code+': '+r['title'],dd_iso(r.get('record_date')) if r.get('record_date') else None))
    for p in (root/'stock_events').glob('*.json'):
        if p.stem not in codes or p.stat().st_size>128000:continue
        for r in json.loads(p.read_text(encoding='utf-8-sig')).get('events',[]):
            if dd_iso(r.get('end') or r.get('start'))>=asof and article_url(r.get('url','')):links.setdefault(r['url'],(p.stem,p.stem+': '+r['title'],dd_iso(r['record_date']) if r.get('record_date') else None))
    ordered=sorted(links.items(),key=lambda x:(0 if AMEND.search(x[1][1]) else 1,0 if x[1][2] is None else 1,-(x[1][2] or asof).toordinal()))
    for url,(code,title,rec) in ordered[:max_notices]:
        if time.monotonic()-start>950:break
        try:
            raw,final=get(url,DOMAIN);rs,h=parse_notice(raw,final,code,asof,rec);new[code]+=rs;audit['notices_verified']+=1;audit['event_rows']+=len(rs)
            if h:holds[code].append(h);audit['holds']+=1
        except Exception as e:
            err(url,e)
            if AMEND.search(title) and RIGHT.search(title):
                holds[code].append(dict(symbol=code,record_date=iso(rec),published=asof.isoformat(),url=url,title=title,reason='amendment_listed_but_detail_unverified'))
                audit['holds']+=1
    secondary=[]
    for name,url,domain in SECONDARY:
        try:
            raw,final=get(url,domain);rows=secondary_discovery(raw,final,name,codes,asof);secondary+=rows;audit['secondary'].append({'source':name,'candidates':len(rows),'status':'metadata_only'})
        except Exception as e:err(url,e);audit['secondary'].append({'source':name,'candidates':0,'status':'unavailable'})
    for code in sorted(set(new)|set(holds)):
        state=existing.get(code,dict(symbol=code,events=[],holds=[]));merged=merge_state(state,new[code],holds[code],asof)
        if merged!=state:atomic_json(root/'stock_events_auto'/f'{code}.json',merged)
    audit['symbols_with_new_events']=len([k for k,v in new.items() if v]);audit['coverage']='partial; dates and notice budget bounded; unrecognized layouts not published'
    atomic_json(out/'audit.json',audit);atomic_json(out/'secondary_candidates.json',secondary)
    atomic_json(out/'new_events.json',[r for rs in new.values() for r in rs]);atomic_json(out/'review_holds.json',[r for rs in holds.values() for r in rs]);print(json.dumps(audit,ensure_ascii=False))
    return audit

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path('data'));p.add_argument('--out',type=Path,default=Path('events_queue'));p.add_argument('--lookback',type=int,default=60);p.add_argument('--forward',type=int,default=30);p.add_argument('--max-notices',type=int,default=150);a=p.parse_args()
    if not 1<=a.lookback<=120 or not 0<=a.forward<=60 or not 1<=a.max_notices<=300:p.error('invalid bounds')
    r=collect(a.root,a.out,a.lookback,a.forward,a.max_notices);raise SystemExit(0 if r['calendar_pages'] or r['notices_verified'] else 2)
