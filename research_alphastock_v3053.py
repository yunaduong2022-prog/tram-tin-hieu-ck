"""AlphaStock adapter. Explicit public table or authorized CSV only; no guessed API."""
import csv, io, re, hashlib, json
from datetime import date
from html.parser import HTMLParser
from urllib.parse import urlsplit,urljoin
from pathlib import Path
import research_collect_v3052 as C
URL='https://ai.alphastock.vn/tong-hop-bao-cao-phan-tich'
FIELDS={'symbol':{'mã','mã cp','mã cổ phiếu','symbol'},'broker':{'ctck','công ty chứng khoán','đơn vị phát hành','broker'},'date':{'ngày báo cáo','ngày phát hành','ngày công bố','date'},'target_vnd':{'giá mục tiêu (đ)','giá mục tiêu (vnd)','giá mục tiêu (đồng)','target_vnd'},'rating':{'khuyến nghị','rating'},'url':{'báo cáo gốc','đường dẫn báo cáo','url'},'title':{'tiêu đề','title'}}
BROKERS={'ACBS','BSC','BVSC','DSC','FPTS','HSC','KBSV','MBS','NHSV','SHINHAN','SSI','TCBS','VCBS','VIETCAP','VNDIRECT','VDSC','VPS','YUANTA','VCSC','PHS','VFS','MIRAE ASSET','MAS','AGR','ABS','SHS','KIS','VCI','VIX','ORS','TPS','VFS','FSC','MSI','LPBS','DAS','DNSE','EVS'}
ALIASES={'VCSC':'VIETCAP','VCI':'VIETCAP','MAS':'MIRAE ASSET'}
class Table(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.rows=[];self.row=None;self.cell=None;self.depth=0;self.skip=0
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style'):self.skip+=1
        if self.skip:return
        if tag=='table':self.depth+=1
        if self.depth!=1:return
        if tag=='tr':self.row=[]
        if tag in ('th','td') and self.row is not None:self.cell=['',None]
        if tag=='a' and self.cell is not None:self.cell[1]=dict(attrs).get('href')
    def handle_data(self,s):
        if not self.skip and self.cell is not None:self.cell[0]+=s+' '
    def handle_endtag(self,tag):
        if tag in ('script','style') and self.skip:self.skip-=1;return
        if self.skip:return
        if self.depth==1:
            if tag in ('td','th') and self.cell is not None:self.row.append(self.cell);self.cell=None
            if tag=='tr' and self.row is not None:self.rows.append(self.row);self.row=None
            if tag=='table':self.rows.append([])
        if tag=='table':self.depth=max(0,self.depth-1)
def table_rows(raw):
    p=Table();p.feed(raw.decode('utf-8','replace'));mapping={};out=[]
    for row in p.rows:
        if not row:mapping={};continue
        h={k:i for i,(v,_) in enumerate(row) for k,names in FIELDS.items() if ' '.join(v.casefold().split()) in names}
        if {'symbol','broker','date','target_vnd','url'}<=h.keys():mapping=h;continue
        if mapping and len(row)>max(mapping.values()):
            out.append({k:(urljoin(URL,row[i][1]) if k=='url' and row[i][1] else row[i][0].strip()) for k,i in mapping.items()})
    return out

def normalize(r,codes,asof):
    code=str(r.get('symbol','')).strip().upper();broker=str(r.get('broker','')).strip().upper();broker=ALIASES.get(broker,broker)
    if code not in codes or broker not in BROKERS:raise ValueError('unknown symbol/broker')
    try:d=date.fromisoformat(str(r.get('date','')).strip())
    except ValueError:
        ds=C.dates(str(r.get('date','')),asof)
        if len(ds)!=1:raise ValueError('date missing or ambiguous')
        d=date.fromisoformat(next(iter(ds)))
    if d>asof:raise ValueError('future date')
    s=str(r.get('target_vnd','')).strip()
    if not re.fullmatch(r'\d{4,7}|\d{1,3}(?:[.,]\d{3})+',s):raise ValueError('explicit VND integer required')
    v=int(re.sub(r'\D','',s))
    if not 100<=v<=10_000_000:raise ValueError('target range')
    u=str(r.get('url','')).strip();p=urlsplit(u)
    if p.scheme!='https' or not p.hostname or p.username or p.password or p.port not in (None,443) or u==URL:raise ValueError('original report URL required')
    core=dict(symbol=code,broker=broker,report_date=d.isoformat(),target_vnd=v,rating=str(r.get('rating','')).strip()[:60],url=u,title=str(r.get('title',''))[:240],discovery_source='AlphaStock',discovery_url=URL)
    return dict(core,sha256=hashlib.sha256(json.dumps(core,sort_keys=True).encode()).hexdigest(),reviewed=False,status='pending_review',scoped=False,quality='metadata_only',reason='original_report_not_verified',evidence=[],pdf_read=[])
def collect(codes,asof,*,enabled=False,csv_path=None):
    audit={'source':'AlphaStock','url':URL,'status':'not_enabled_permission_unconfirmed','read':0,'errors':[]};rows=[]
    try:
        if csv_path:
            if Path(csv_path).stat().st_size>2_000_000:raise ValueError('CSV too large')
            with open(csv_path,encoding='utf-8-sig',newline='') as f: raw=list(csv.DictReader(f))
        elif enabled:
            b,kind,_=C.fetch(URL,'ai.alphastock.vn',{})
            if kind!='text/html':raise ValueError('not public HTML')
            raw=table_rows(b)
        else:return rows,audit
        for i,r in enumerate(raw[:2000],1):
            try: rows.append(normalize(r,codes,asof))
            except (ValueError,TypeError) as e:audit['errors'].append({'row':i,'error':str(e)})
        audit.update(status='pending_original_review' if rows else 'no_supported_public_rows',read=len(rows),discovered=len(raw))
    except Exception as e:audit.update(status='unavailable',errors=[{'error':type(e).__name__+': '+str(e)[:160]}])
    return rows,audit
