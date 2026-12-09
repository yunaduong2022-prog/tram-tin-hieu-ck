"""Bounded public report discovery. Candidates are NOT approved evidence.
Run offline from Streamlit; no credentials, no private APIs, no main writes.
"""
from __future__ import annotations
import argparse,csv,hashlib,io,json,re,time
from datetime import datetime,timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin,urlsplit
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.robotparser import RobotFileParser

SOURCES=(('Vietcap','https://www.vietcap.com.vn/trung-tam-phan-tich/','vietcap.com.vn','/trung-tam-phan-tich/'),('Shinhan','https://shinhansec.com.vn/bao-cao-chuyen-sau?cat=company','shinhansec.com.vn','/vi/trung-tam-nghien-cuu/'),('DSC','https://www.dsc.com.vn/bao-cao-phan-tich','dsc.com.vn','/bao-cao-phan-tich/'))
MAX_BYTES=12*1024*1024
class Links(HTMLParser):
    def __init__(self): super().__init__(convert_charrefs=True);self.links=[];self.parts=[];self.href=None;self.skip=0;self.text=[]
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style'): self.skip+=1
        if tag=='a': self.href=dict(attrs).get('href');self.parts=[]
    def handle_endtag(self,tag):
        if tag in ('script','style') and self.skip:self.skip-=1
        if tag=='a' and self.href:self.links.append((self.href,' '.join(self.parts)));self.href=None
    def handle_data(self,data):
        if self.skip:return
        if self.href:self.parts.append(data.strip())
        if data.strip():self.text.append(data.strip())

def allowed(url,domain):
    try:
        p=urlsplit(url);return p.scheme=='https' and p.hostname in (domain,'www.'+domain) and not p.username and not p.password and p.port in (None,443)
    except ValueError:return False

class SafeRedirect(HTTPRedirectHandler):
    def __init__(self,domain):self.domain=domain
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not allowed(newurl,self.domain):raise ValueError('Redirect outside source')
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def fetch(url,domain):
    if not allowed(url,domain): raise ValueError('URL not allowed')
    op=build_opener(SafeRedirect(domain))
    with op.open(Request(url,headers={'User-Agent':'MINTradingResearch/1.0','Accept':'text/html,application/pdf,text/plain'}),timeout=15) as r:
        b=r.read(MAX_BYTES+1)
        if len(b)>MAX_BYTES:raise ValueError('File too large')
        return b,r.headers.get_content_type()

def permitted(url,domain,cache):
    p=urlsplit(url);origin=p.scheme+'://'+p.netloc
    if origin not in cache:
        try:
            raw,_=fetch(origin+'/robots.txt',domain);robot=RobotFileParser();robot.parse(raw.decode('utf-8','replace').splitlines());cache[origin]=robot
        except Exception:cache[origin]=None # fail closed on unavailable policy
    robot=cache[origin];return robot is not None and robot.can_fetch('MINTradingResearch',url)

def ticker(title,codes):
    # Only explicit report heading prefix; do not match market news ticker lists.
    m=re.match(r'^\s*\[?([A-Z][A-Z0-9]{1,5})\s*(?=[\]/:\-–(]|\[)',title)
    return m[1] if m and m[1] in codes else None

def candidate_links(raw,index,domain,prefix,codes):
    p=Links();p.feed(raw.decode('utf-8','replace'));out={}
    for href,title in p.links:
        title=' '.join(title.split());url=urljoin(index,href).split('#')[0]
        code=ticker(title,codes)
        if code and allowed(url,domain) and (urlsplit(url).path.startswith(prefix) or urlsplit(url).path.lower().endswith('.pdf')) and url!=index:
            out[url]=(code,title[:240])
    return out

def extract(raw,kind):
    if raw.startswith(b'%PDF-'):
        from pypdf import PdfReader
        pdf=PdfReader(io.BytesIO(raw));return '\n'.join((p.extract_text() or '')[:20000] for p in pdf.pages[:10])[:150000]
    if kind!='text/html':raise ValueError('Unsupported document type')
    p=Links();p.feed(raw.decode('utf-8','replace'));return '\n'.join(p.text)[:150000]

TARGET=re.compile(r'(?:giá\s+(?:mục\s+tiêu|mt)|target price)\s*[:\-]?\s*(?:vnd\s*)?([\d]{1,3}(?:[.,]\d{3})+|\d{4,7})\s*(?:đồng|vnd|đ|vnđ)?',re.I)
DATE=re.compile(r'\b(\d{1,2})[/-](\d{1,2})[/-](20\d{2})\b')
def hints(text):
    targets=sorted({int(re.sub(r'\D','',m.group(1))) for m in TARGET.finditer(text) if 100<=int(re.sub(r'\D','',m.group(1)))<=10_000_000})
    days=set()
    for m in DATE.finditer(text[:10000]):
        try: days.add(datetime(int(m[3]),int(m[2]),int(m[1])).date().isoformat())
        except ValueError:pass
    # Dates/targets are candidates only; no publication-date inference or automatic valuation.
    return {'possible_targets_vnd':targets[:20],'possible_dates':sorted(days)[:30], 'topics':[k for k in ('pháp lý','tiến độ','hàng tồn kho','người mua trả tiền trước','nợ vay','dòng tiền','rủi ro','luận điểm','NIM','CASA','margin','backlog') if k.casefold() in text.casefold()]}

def evidence_hints(text):
    out=[]
    for line in text.splitlines():
        line=' '.join(line.split())
        if len(line)<30: continue
        for key in ('luận điểm','rủi ro','pháp lý','tiến độ','hàng tồn kho','người mua trả tiền trước','nợ vay','backlog','NIM','CASA'):
            if key.casefold() in line.casefold() and not any(x['topic']==key for x in out):
                start=max(0,line.casefold().find(key.casefold())-35)
                out.append({'topic':key,'excerpt':line[start:start+125]})
                break
        if len(out)>=6: break
    return out

def universe(root):
    with (root/'company_directory.csv').open(encoding='utf-8-sig',newline='') as f:return {r['symbol'].strip().upper() for r in csv.DictReader(f) if re.fullmatch(r'[A-Z0-9]{1,12}',r['symbol'].strip().upper())}

def run(root,out,max_per_source=12):
    codes=universe(root);out.mkdir(parents=True,exist_ok=True);robots={};records=[];audit=[]
    for broker,index,domain,prefix in SOURCES:
        stats={'source':broker,'index':index,'discovered':0,'read':0,'errors':[]}
        try:
            if not permitted(index,domain,robots):raise ValueError('robots policy unavailable or disallowed')
            raw,_=fetch(index,domain);links=candidate_links(raw,index,domain,prefix,codes);stats['discovered']=len(links)
            for url,(code,title) in list(links.items())[:max_per_source]:
                try:
                    time.sleep(1.5)
                    if not permitted(url,domain,robots):raise ValueError('robots denied')
                    raw,kind=fetch(url,domain);text=extract(raw,kind)
                    # If HTML links a same-domain PDF, record candidate link for subsequent review.
                    pdfs=[]
                    if kind=='text/html' and not raw.startswith(b'%PDF-'):
                        parser=Links();parser.feed(raw.decode('utf-8','replace'))
                        pdfs=sorted({urljoin(url,h) for h,_ in parser.links if allowed(urljoin(url,h),domain) and urlsplit(urljoin(url,h)).path.lower().endswith('.pdf')})[:5]
                    info=hints(title+'\n'+text);clues=evidence_hints(text);pdf_read=[]
                    for pdf in pdfs[:1]:
                        if not permitted(pdf,domain,robots):continue
                        try:
                            time.sleep(1.5);b,k=fetch(pdf,domain);pt=extract(b,k);h=hints(pt)
                            for field in info:info[field]=sorted(set(info[field]+h[field]))[:30]
                            clues=(clues+evidence_hints(pt))[:8]
                            pdf_read.append({'url':pdf,'sha256':hashlib.sha256(b).hexdigest(),'text_available':bool(pt.strip())})
                        except Exception as e:stats['errors'].append({'url':pdf,'error':type(e).__name__+': '+str(e)[:180]})
                    records.append(dict(symbol=code,broker=broker,url=url,title=title,reviewed=False,status='pending_review',sha256=hashlib.sha256(raw).hexdigest(),text_available=bool(text.strip()),pdf_links=pdfs,pdf_read=pdf_read,evidence_hints=clues,**info));stats['read']+=1
                except Exception as e:stats['errors'].append({'url':url,'error':type(e).__name__+': '+str(e)[:180]})
        except Exception as e:stats['errors'].append({'url':index,'error':type(e).__name__+': '+str(e)[:180]})
        audit.append(stats)
    meta=dict(run_at=datetime.now(timezone.utc).isoformat(),universe_size=len(codes),candidate_count=len(records),candidate_symbols=len({r['symbol'] for r in records}),sources=audit)
    (out/'candidates.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8');(out/'audit.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(meta,ensure_ascii=False));return bool(records)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path('data'));p.add_argument('--out',type=Path,default=Path('research_queue'));p.add_argument('--limit',type=int,default=12);a=p.parse_args()
    if not 1<=a.limit<=30:p.error('limit 1..30')
    raise SystemExit(0 if run(a.root,a.out,a.limit) else 2)
