"""Bounded, fail-closed report candidates. Never writes reviewed research or calls from UI."""
from __future__ import annotations
import argparse, hashlib, io, json, re, time, unicodedata
from datetime import date, datetime, timezone
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError
import research_collect_v3051 as old
import research_quality_v3054 as Q

SOURCES=old.SOURCES+(('ACBS','https://acbs.com.vn/trung-tam-phan-tich/bao-cao-doanh-nghiep','acbs.com.vn','/trung-tam-phan-tich/chi-tiet/'),)
# Only known public hostnames; new vendor/CDN needs explicit review, not generic redirects.
DOMAINS={x[0]:x[2] for x in SOURCES}|{'NHSV':'nhsv.vn'}
STOP=re.compile(r'^(?:báo cáo (?:phân tích doanh nghiệp\s*mới nhất|(?:có )?liên quan|khác|mới nhất)|nhiều người đọc nhất|có thể bạn quan tâm|bắt đầu hành trình|đăng ký nhận tin|related reports)',re.I)
TOPIC={ 'Pháp lý':r'pháp lý|giấy phép|chấp thuận|giao đất|tiền sử dụng đất', 'Tiến độ dự án':r'tiến độ|bàn giao|mở bán|khởi công|nghiệm thu', 'Đơn hàng':r'backlog|đơn hàng|hợp đồng', 'Tồn kho':r'tồn kho', 'Người mua trả trước':r'người mua trả tiền trước|presales|doanh số bán', 'Nợ và dòng tiền':r'nợ vay|dòng tiền|trái phiếu|đáo hạn', 'Ngân hàng':r'\bNIM\b|\bCASA\b|nợ xấu|nợ nhóm 2|bao phủ|tín dụng', 'Khai thác cho thuê':r'lấp đầy|\bNOI\b|giá thuê|cho thuê', 'KQKD':r'doanh thu|lợi nhuận|\bLNTT\b|\bLNST\b|\bTOI\b', 'Biên lợi nhuận':r'biên lợi nhuận|chi phí|biên lãi', 'Rủi ro':r'rủi ro|thách thức|áp lực', 'Dự phóng':r'dự phóng|dự kiến|kỳ vọng', 'Sản lượng':r'sản lượng|công suất', 'Chứng khoán':r'margin|tự doanh|thị phần|vốn khả dụng'}
DT=re.compile(r'(?<!\d)(\d{1,2})[/.\-](\d{1,2})[/.\-](20\d{2})(?!\d)')
TP=re.compile(r'(?:giá\s+(?:mục\s+tiêu|mt)|target\s+price)(?:\s+(?:1\s+năm|12\s+tháng))?\s*(?:là|đạt|lên|:|=)?\s*(?:VND\s*)?((?:\d{1,3}(?:[.,]\d{3})+|\d{4,7}))(?![\d.,])\s*(?:VND|VNĐ|đồng|đ)(?:\s*/\s*(?:cp|cổ phiếu|share))?',re.I)

def ticker(title,codes):
    t=unicodedata.normalize('NFC',title).strip()
    c=old.ticker(t,codes)
    if c:return c
    m=re.match(r'^(?:Cập nhật(?: nhanh)?|Câu chuyện đầu tư|Báo cáo(?: cập nhật)?)\s*[_:\-– ]*([A-Z0-9]{2,6})(?=\b|_)',t,re.I)
    if not m: m=re.match(r'^([A-Z0-9]{2,6})_(?:cập nhật|cap.nhat|report)',t,re.I)
    return m[1].upper() if m and m[1].upper() in codes else None

class Scope(HTMLParser):
    """Capture text blocks and links only after matching report H1, before related cards."""
    BLOCK={'h1','h2','h3','h4','h5','p','div','section','article','li','tr','br','time','footer','aside','nav'}
    def __init__(self,code,codes):
        super().__init__(convert_charrefs=True);self.code=code;self.codes=codes;self.buf=[];self.tag='';self.active=False;self.done=False;self.started=False;self.blocks=[];self.links=[];self.anchor=None;self.skip=[];self.scope_title='';self.header_dates=[]
    def flush(self):
        s=' '.join(' '.join(self.buf).split());self.buf=[]
        if not s:return
        if self.tag=='h1':
            if self.active:self.done=True;self.active=False;return
            if not self.started and ticker(s,self.codes)==self.code:self.active=True;self.started=True;self.scope_title=s
            return
        if not self.active:return
        if STOP.search(s):self.active=False;self.done=True;return
        self.blocks.append(s)
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if self.skip:
            if tag in ('script','style','noscript','nav','aside'):self.skip.append(tag)
            return
        if tag in ('script','style','noscript','nav','aside','footer'):
            self.flush()
            if tag in ('aside','footer') and self.active:self.active=False;self.done=True
            self.skip.append(tag);return
        if tag in self.BLOCK:self.flush();self.tag=tag
        if self.active:
            if tag=='time' and a.get('datetime') and len(self.blocks)<=3:self.header_dates.append(a['datetime'][:10])
            if tag=='a':self.anchor=[a.get('href',''),[]]
            if tag in ('iframe','embed','object'):
                self.links.append((a.get('src') or a.get('data') or '', 'PDF preview'))
    def handle_endtag(self,tag):
        if self.skip:
            if tag==self.skip[-1]:self.skip.pop()
            return
        if tag=='a' and self.anchor:
            if self.active:self.links.append((self.anchor[0],' '.join(self.anchor[1])))
            self.anchor=None
        if tag in self.BLOCK:self.flush();self.tag=''
        if tag=='article' and self.active:self.active=False;self.done=True
    def handle_data(self,data):
        if self.skip:return
        if data.strip():self.buf.append(data.strip())
        if self.anchor:self.anchor[1].append(data.strip())

def dates(s,asof):
    out=set()
    for m in DT.finditer(s):
        try:
            d=date(int(m[3]),int(m[2]),int(m[1]));
            if d<=asof:out.add(d.isoformat())
        except ValueError:pass
    return out

def header_date(blocks,asof,metadata=()):
    vals=set()
    # Dates must occur in standalone header/date/category lines, not narrative or title.
    for b in blocks[:5]:
        if len(b)>85 or not DT.search(b):continue
        rest=DT.sub('',b)
        rest=re.sub(r'\b\d{1,2}:\d{2}(?::\d{2})?\b|doanh nghiệp|báo cáo phân tích|sáng|chiều|AM|PM|ngày phát hành|ngày báo cáo|ngày công bố|[\s•:–\-]+','',rest,flags=re.I)
        if not rest:vals |= dates(b,asof)
    for x in metadata:
        try:
            d=date.fromisoformat(x)
            if d<=asof:vals.add(d.isoformat())
        except ValueError:pass
    return next(iter(vals)) if len(vals)==1 else None

def clues(blocks):
    out=[]
    for i,b in enumerate(blocks):
        if not 25<=len(b)<=1800:continue
        tags=[t for t,rx in TOPIC.items() if re.search(rx,b,re.I)]
        if tags:out.append({'block':i,'topics':tags,'excerpt':b if len(b)<=1200 else b[:1200].rsplit(' ',1)[0], 'truncated':len(b)>1200,'kind':'forecast_or_opinion' if re.search(TOPIC['Dự phóng'],b,re.I) else 'unclassified'})
    return out[:24]

def target(blocks):
    return Q.target(blocks)

def pdf_links(links,url,domain):
    out=[]
    for h,t in links:
        u=urljoin(url,h).split('#')[0]
        if not h or not old.allowed(u,domain):continue
        if urlsplit(u).path.lower().endswith('.pdf') or re.search(r'^(?:tải xuống|tải (?:báo cáo|pdf)|download|xem trước|pdf preview|xem pdf)$',t.strip(),re.I):
            if u not in out:out.append(u)
    return out[:3]

def html_candidate(raw,url,code,codes,domain,asof):
    p=Scope(code,codes);p.feed(raw.decode('utf-8','replace'));p.flush()
    # No scope or no end marker: fail closed (do not fall back to full website text).
    if not p.started or not p.done:return dict(scoped=False,report_date=None,target_vnd=None,target_blocks=[],evidence=[],pdf_links=[],reason='unconfirmed_report_scope')
    blocks=p.blocks[:240]
    broker=next((b for b,d in DOMAINS.items() if d==domain),None)
    # Keep the original strict HTML boundary for foreign/unresolved issuer content.
    classes=[Q.classify(x,code,codes,broker) for x in p.blocks]
    if any(k in ('foreign','ambiguous') for k in classes):
        return dict(scoped=False,report_date=None,target_vnd=None,target_blocks=[],target_evidence=[],evidence=[],pdf_links=pdf_links(p.links,url,domain),reason='unresolved_html_issuer_context')
    blocks=[x for x,k in zip(p.blocks,classes) if k=='issuer'][:240]
    d=header_date(blocks,asof,p.header_dates);v,refs=target(blocks)
    return dict(scoped=True,context_checked_v3054=True,report_date=d,target_vnd=v if d else None,target_blocks=refs if d else [],target_evidence=[blocks[i][:1200] for i in refs[:3]] if d else [],evidence=clues(blocks),peer_evidence=[{'excerpt':x[:1200]} for x,k in zip(p.blocks,classes) if k=='peer'][:20],pdf_links=pdf_links(p.links,url,domain),reason='' if d else 'publication_date_unconfirmed')


def pdf_text_candidate(pages,code,asof,codes=(),broker=None):
    # Cover identity must precede any peer data; exact ticker in a cover label or title.
    if not pages:return dict(scoped=False,report_date=None,target_vnd=None,evidence=[],reason='pdf_empty')
    cover=pages[0][:3000];token=re.escape(code)
    if not (re.search(r'(?im)(?:^|\b(?:HOSE|HNX|UPCOM|ticker|mã cổ phiếu)\s*[:.)-]?\s*)'+token+r'(?![A-Z0-9])',cover) or re.search(r'(?m)^\s*'+token+r'\s*[-–:|]',cover)):
        return dict(scoped=False,report_date=None,target_vnd=None,evidence=[],reason='pdf_symbol_unconfirmed',pages=len(pages))
    head=pages[0].splitlines()[:30];d=header_date(head,asof)
    if not d:
        vals=set()
        for line in head:
            if re.search(r'ngày báo cáo|ngày phát hành|report date|publication date|^\s*ngày\s',line,re.I) or re.fullmatch(r'\s*'+DT.pattern+r'\s*',line):vals |= dates(line,asof)
        d=next(iter(vals)) if len(vals)==1 else None
    ev=[];peers=[];excluded=[];clean=[];target_pages=[];context_lost=False
    for i,p in enumerate(pages,1):
        blocks=Q.paragraphs(p);classes=[Q.classify(x,code,codes,broker) for x in blocks]
        if Q.PEER.search(p):
            classes=['peer' if k=='ambiguous' and len(Q.other_symbols(x,code,codes,broker))>=1 and re.search(r'\d',x) and not Q.SUBJECT.search(x) and not re.search(r'doanh thu|lợi nhuận|công bố|ghi nhận|dự kiến|dòng tiền',x,re.I) else k for x,k in zip(blocks,classes)]
        # An unresolved foreign subject can contaminate unnamed paragraphs on the same page.
        # Drop the entire page rather than assigning those paragraphs to the issuer.
        if any(k in ('foreign','ambiguous') for k in classes):
            excluded.append({'page':i,'reason':'unresolved_issuer_context'});context_lost=True;continue
        if context_lost:
            if not re.search(r'(?m)^\s*'+token+r'\s*[-–:|]',p[:600]):
                excluded.append({'page':i,'reason':'issuer_context_not_reestablished'});continue
            context_lost=False
        for x,k in zip(blocks,classes):
            if k=='peer':peers.append({'page':i,'excerpt':x[:1200]});continue
            clean.append(x);target_pages.append(i)
            for e in clues([x]):ev.append(dict(e,page=i,block=len(clean)-1))
    if not clean or 1 in [x['page'] for x in excluded]:
        return dict(scoped=False,report_date=None,target_vnd=None,evidence=[],reason='pdf_cover_context_unresolved',pages=len(pages),excluded_pages=excluded,peer_evidence=peers[:30])
    v,refs=target(clean)
    # Store target even without date as unconfirmed candidate; never use for consensus until reviewed.
    rating=None;rating_match=re.search(r'(?:khuyến nghị|recommendation)\s*[: ]*\s*(MUA|BÁN|NẮM GIỮ|KHẢ QUAN|TRUNG LẬP|BUY|HOLD|SELL)(?!\w)',cover,re.I)
    if rating_match:rating=rating_match[1]
    price_match=re.search(r'(?:giá hiện tại|current price)\s*\(VND\)\s*('+Q.NUM+r')(?![\d.,])',cover,re.I)
    price=int(re.sub(r'\D','',price_match[1])) if price_match else None
    return dict(scoped=True,context_checked_v3054=True,report_date=d,target_vnd=v,target_blocks=refs,target_evidence=[clean[j][:1200] for j in refs[:3]],target_pages=[target_pages[j] for j in refs[:3]],evidence=ev[:60],peer_evidence=peers[:30],excluded_pages=excluded,pages=len(pages),rating=rating,report_price_vnd=price,reason='' if d else 'publication_date_unconfirmed')

def pdf_candidate(raw,code,asof,codes=(),broker=None):
    from pypdf import PdfReader
    if not raw.startswith(b'%PDF-'):raise ValueError('not a PDF')
    reader=PdfReader(io.BytesIO(raw));pages=[(p.extract_text() or '')[:25000] for p in reader.pages[:15]]
    return pdf_text_candidate(pages,code,asof,codes,broker)

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None

def fetch(url,domain,robots):
    for _ in range(4):
        if not old.allowed(url,domain) or not old.permitted(url,domain,robots):raise ValueError('robots policy unavailable or disallowed')
        try:
            with build_opener(NoRedirect()).open(Request(url,headers={'User-Agent':'MINTradingResearch/1.0','Accept':'text/html,application/pdf'}),timeout=12) as r:
                raw=r.read(old.MAX_BYTES+1)
                if len(raw)>old.MAX_BYTES:raise ValueError('size limit')
                return raw,r.headers.get_content_type(),url
        except HTTPError as e:
            if e.code not in (301,302,303,307,308) or not e.headers.get('Location'):raise
            url=urljoin(url,e.headers['Location'])
    raise ValueError('redirect limit')

def discover(raw,index,domain,prefix,codes):
    p=old.Links();p.feed(raw.decode('utf-8','replace'));out={}
    for h,t in p.links:
        u=urljoin(index,h).split('#')[0];c=ticker(t,codes)
        if c and old.allowed(u,domain) and (urlsplit(u).path.startswith(prefix) or urlsplit(u).path.lower().endswith('.pdf')) and u!=index:out[u]=(c,' '.join(t.split())[:240])
    return out

def reviewed_seeds(root,codes,selected):
    for p in sorted((root/'stock_research').glob('*.json')):
        if p.stem not in codes or (selected and p.stem not in selected) or p.stat().st_size>256000:continue
        try:r=json.loads(p.read_text(encoding='utf-8-sig'))
        except (ValueError,OSError):continue
        if r.get('symbol')!=p.stem:continue
        for k in ('profile','thesis','risks','catalysts','targets'):
            for x in r.get(k,[]):
                if not isinstance(x,dict) or x.get('reviewed') is not True:continue
                b=str(x.get('source','')).split(' · ')[0];u=x.get('url','');domain=DOMAINS.get(b)
                if domain and old.allowed(u,domain):yield b,u,p.stem,p.stem+' - tài liệu đã lưu'

def run(root,out,selected=(),limit=12,pages=3,known=()):
    codes=old.universe(root);selected=set(selected)
    if selected-codes:raise ValueError('Unknown ticker: '+','.join(sorted(selected-codes)))
    out.mkdir(parents=True,exist_ok=True);robots={};records=[];audit=[];seen=set();asof=date.today();queue={}
    def error(s,u,e):s['errors'].append({'url':u,'error':type(e).__name__+': '+str(e)[:150]})
    for b,index,dom,prefix in SOURCES:
        s={'source':b,'discovered':0,'read':0,'scoped':0,'pdf_read':0,'errors':[]};audit.append(s);q=queue.setdefault(b,{})
        indexes=[index]+([index+'/page/'+str(i) for i in range(2,pages+1)] if b=='ACBS' else [])
        for idx in indexes:
            try:
                raw,_,final=fetch(idx,dom,robots);links=discover(raw,final,dom,prefix,codes);q.update({u:(c,t) for u,(c,t) in links.items() if not selected or c in selected});time.sleep(1)
            except Exception as e:error(s,idx,e)
    for b,u,c,t in reviewed_seeds(root,codes,selected):queue.setdefault(b,{}).setdefault(u,(c,t))
    for b,links in queue.items():
        s=next((x for x in audit if x['source']==b),None)
        if s is None:s={'source':b,'discovered':0,'read':0,'scoped':0,'pdf_read':0,'errors':[]};audit.append(s)
        s['discovered']=len(links);dom=DOMAINS[b]
        ordered=list(links.items());front=ordered[:min(8,limit)];tail=ordered[len(front):]
        # Refresh recent reports first, then crawl unseen older reports.
        tail.sort(key=lambda x: Q.identity({'symbol':x[1][0],'broker':b,'url':x[0]}) in known)
        for u,(c,t) in (front+tail)[:limit]:
            if (c,u) in seen:continue
            seen.add((c,u))
            try:
                time.sleep(1);raw,kind,final=fetch(u,dom,robots)
                if raw.startswith(b'%PDF-'):info=pdf_candidate(raw,c,asof,codes,b);s['pdf_read']+=bool(info.get('scoped') and info.get('pages'))
                elif kind=='text/html':info=html_candidate(raw,final,c,codes,dom,asof)
                else:raise ValueError('unsupported document')
                pdfs=[]
                for link in info.get('pdf_links',[])[:1]:
                    try:
                        time.sleep(1);p,_,pu=fetch(link,dom,robots);pi=pdf_candidate(p,c,asof,codes,b);pdfs.append(dict(pi,url=pu,sha256=hashlib.sha256(p).hexdigest()));s['pdf_read']+=bool(pi.get('scoped') and pi.get('pages'))
                    except Exception as e:error(s,link,e)
                records.append(Q.gate(dict(symbol=c,broker=b,url=final,title=t,sha256=hashlib.sha256(raw).hexdigest(),reviewed=False,status='pending_review',pdf_read=pdfs,**info),codes));s['read']+=1;s['scoped']+=bool(info.get('scoped'))
            except Exception as e:error(s,u,e)
    meta=dict(run_at=datetime.now(timezone.utc).isoformat(),universe_size=len(codes),requested=sorted(selected),candidate_count=len(records),scoped_count=sum(r['scoped'] for r in records),candidate_symbols=len({r['symbol'] for r in records}),target_candidates=sum(r.get('target_vnd') is not None for r in records),sources=audit)
    for name,obj in [('audit',meta),('candidates',records)]: (out/(name+'.json')).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(meta,ensure_ascii=False));return bool(Q.review_rows(records))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path('data'));p.add_argument('--out',type=Path,default=Path('research_queue'));p.add_argument('--symbols',default='');p.add_argument('--limit',type=int,default=12);p.add_argument('--pages',type=int,default=3);a=p.parse_args()
    if not 1<=a.limit<=40 or not 1<=a.pages<=12:p.error('limit 1..40; pages 1..12')
    raise SystemExit(0 if run(a.root,a.out,[x.strip().upper() for x in a.symbols.split(',') if x.strip()],a.limit,a.pages) else 2)
