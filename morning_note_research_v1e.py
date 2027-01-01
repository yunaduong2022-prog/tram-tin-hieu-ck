"""Public research adapters and conservative research-to-note bridge.
No authentication bypass, raw report persistence, or replacement of MIN market facts.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, time, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit, urljoin
from urllib.request import Request, build_opener, HTTPRedirectHandler
import argparse, json, re, unicodedata
from morning_note_research_v1d import Tree, report_links, SOURCES as V1D

VN=timezone(timedelta(hours=7))
VPBANKS='VPBankS Research'
VPBANKS_BASE='https://www.vpbanks.com.vn/trung-tam-phan-tich'
SOURCES={**V1D,VPBANKS:VPBANKS_BASE,'SSI Research':'https://research.ssi.com.vn/bao-cao-ssi-ban-tin-thi-truong-42',
         'MBS':'https://www.mbs.com.vn/vi/trung-tam-nghien-cuu/bao-cao-phan-tich/chien-luoc-thi-truong/'}
REFERENCE_ONLY={
                'VNDIRECT Research':'https://dautu.vndirect.com.vn/dresearch/',
                'NHNN':'https://sbv.gov.vn/vi/t%E1%BB%B7-gi%C3%A1','Bộ Tài chính':'https://mof.gov.vn/',
                'Cục Thống kê':'https://www.nso.gov.vn/'}
# Manual editorial input must use the provider's official domain, not arbitrary URLs.
MANUAL_HOSTS={**{k:{urlsplit(v).hostname} for k,v in {**SOURCES,**REFERENCE_ONLY}.items()},
              'TCBS Research':{'www.tcbs.com.vn','tcbs.com.vn'},'SSI Research':{'research.ssi.com.vn','www.ssi.com.vn'},
              'VPBankS Research':{'www.vpbanks.com.vn','vpbanks.com.vn','hdsd.vpbanks.com.vn','s3.vpbanks.com.vn'},
              'VNDIRECT Research':{'dautu.vndirect.com.vn','www.vndirect.com.vn'},
              'NHNN':{'sbv.gov.vn','www.sbv.gov.vn'},'Bộ Tài chính':{'mof.gov.vn','www.mof.gov.vn'}}
DATE=re.compile(r'(?<!\d)(\d{1,2})[/-](\d{1,2})[/-](20\d{2})(?!\d)')

def fold(s):return ''.join(c for c in unicodedata.normalize('NFKD',str(s).lower().replace('đ','d')) if not unicodedata.combining(c))
def stamp(s):
    try:
        d=datetime.fromisoformat(str(s).replace('Z','+00:00'))
        return d.astimezone(VN) if d.tzinfo is not None else None
    except (TypeError,ValueError):return None

def valid_url(source,url):
    if not isinstance(source,str) or not isinstance(url,str):return False
    try:
        p=urlsplit(url)
        return p.scheme=='https' and p.hostname in MANUAL_HOSTS.get(source,set()) and not p.username and not p.password and p.port in (None,443)
    except (TypeError,ValueError):return False

class SameHost(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if urlsplit(newurl).hostname!=urlsplit(req.full_url).hostname or urlsplit(newurl).scheme!='https':
            raise HTTPError(req.full_url,code,'redirect refused',headers,fp)
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def get_html(source,url,timeout=8):
    if not valid_url(source,url):raise ValueError('unapproved host')
    with build_opener(SameHost()).open(Request(url,headers={'User-Agent':'MIN Morning Note research reader/1.0','Accept':'text/html,application/xhtml+xml'}),timeout=timeout) as r:
        if not valid_url(source,r.geturl()):raise ValueError('redirect refused')
        if r.headers.get_content_type() not in ('text/html','application/xhtml+xml'):raise ValueError('not HTML')
        raw=r.read(4_000_001)
        if len(raw)>4_000_000:raise ValueError('response too large')
        return raw.decode(r.headers.get_content_charset() or 'utf-8',errors='strict')

def error_status(source,exc):
    return dict(source=source,state='blocked' if isinstance(exc,HTTPError) and exc.code in (401,403,429) else 'error',
                detail=f'HTTP {exc.code}' if isinstance(exc,HTTPError) else type(exc).__name__,count=0)

def listing(html,source,base=None):
    if source==VPBANKS:return vp_listing(html,base or VPBANKS_BASE)
    if source in V1D:return report_links(html,source)
    base=base or SOURCES[source]
    tree=Tree();tree.feed(html);out={}
    for a in tree.root.nodes():
        if a.tag!='a':continue
        title=a.text(); u=urljoin(base,a.attrs.get('href',''));d=DATE.search(title)
        if not valid_url(source,u) or u.rstrip('/')==base.rstrip('/') or not d:continue
        t=fold(title)
        if not any(k in t for k in ('ban tin thi truong','chien luoc thi truong','nhan dinh thi truong')):continue
        try:day=date(int(d[3]),int(d[2]),int(d[1]))
        except ValueError:continue
        if len(title)>350:continue
        out[u]=dict(source=source,title=title,url=u,report_date=str(day))
    return sorted(out.values(),key=lambda x:x['report_date'],reverse=True)

# Public VPBankS report cards: category + report title + unambiguous date.
# No guessed endpoints, filename enumeration, or login/session access.
def vp_url(url):
    if not valid_url(VPBANKS,url):return False
    p=urlsplit(url)
    if p.hostname=='s3.vpbanks.com.vn':
        return p.path.startswith('/vpbanks/trung-tam-phan-tich/') and p.path.lower().endswith('.pdf')
    return p.hostname in {'www.vpbanks.com.vn','vpbanks.com.vn'} and p.path.startswith('/trung-tam-phan-tich/') and bool(p.path.rstrip('/').split('/')[-1])

def vp_category(text):
    return bool(re.search(r'\b(?:morning brief|morning note|ban tin sang|daily market recap)\b',fold(text)))

def vp_dates(text):
    out=set()
    for d,m,y in DATE.findall(text):
        try:out.add(date(int(y),int(m),int(d)))
        except ValueError:pass
    return out

def vp_time(text,day):
    # Only an explicit displayed time adjacent to the report date (Vietnamese site).
    times=set()
    for mt in re.finditer(r'(?<!\d)([0-2]?\d):([0-5]\d)\s+(\d{1,2})[/-](\d{1,2})[/-](20\d{2})(?!\d)',text):
        h,m,d,mo,y=map(int,mt.groups())
        if h<24 and (y,mo,d)==(day.year,day.month,day.day):times.add(datetime.combine(day,time(h,m),VN))
    return next(iter(times)) if len(times)==1 else None

def vp_listing(html,base=VPBANKS_BASE):
    tree=Tree();tree.feed(html);out={}
    for a in tree.root.nodes():
        if a.tag!='a':continue
        u=urljoin(base,a.attrs.get('href',''))
        if not vp_url(u):continue
        n=a
        # Do not collect a date or category from an adjacent report or navigation.
        for _ in range(5):
            if n is None or n.tag in ('','html','body','main','section','nav'):break
            text=n.text();dates=vp_dates(text)
            links={urljoin(base,x.attrs.get('href','')) for x in n.nodes() if x.tag=='a' and vp_url(urljoin(base,x.attrs.get('href','')))}
            html_links={v for v in links if not urlsplit(v).path.lower().endswith('.pdf')}
            pdf_links=links-html_links
            if len(dates)>1 or len(html_links)>1 or len(pdf_links)>1:break
            if len(dates)==1 and vp_category(text):
                d=next(iter(dates)); title=a.text()
                headings=[x.text() for x in n.nodes() if x.tag in ('h2','h3','h4','h5') and x.text() and not vp_category(x.text())]
                if len(headings)==1:title=headings[0]
                if not title or fold(title) in ('xem bao cao','tai file','tai ve','chi tiet','morning brief','morning note'):
                    headings=[x.text() for x in n.nodes() if x.tag in ('h2','h3','h4','h5') and x.text() and not vp_category(x.text())]
                    title=headings[0] if len(headings)==1 else 'VPBankS '+('Daily Market Recap' if 'daily market recap' in fold(text) else 'Morning Brief')+' '+d.strftime('%d/%m/%Y')
                if len(title)>350:break
                row=dict(source=VPBANKS,title=title,url=u,report_date=str(d))
                at=vp_time(text,d)
                if at:row['listing_published_at']=at.isoformat()
                out[u]=row;break
            n=n.parent
    return sorted(out.values(),key=lambda x:(x['report_date'],x.get('listing_published_at','')),reverse=True)

def vp_detail(html,row,retrieved=None,*,body_hook=None):
    # These reports use undated thematic headlines and marked world/macro sections.
    tree=Tree();tree.feed(html);expected=date.fromisoformat(row['report_date'])
    r={**row,'content_state':'empty','observations':[], 'retrieved_at':(retrieved or datetime.now(VN)).isoformat()}
    heading=next((n for n in tree.root.nodes() if n.tag in ('h1','h2') and fold(n.text())==fold(row['title'])),None)
    if heading is None:return r
    n=heading.parent
    while n and n.tag not in ('','html','body'):
        # Only a bounded article scope, not the entire site, and require report category/date.
        active=False; lines=[]; meta=[]
        for x in n.nodes():
            if x is heading:active=True;continue
            if x.tag in ('p','span','time','div','h2','h3') and len(x.text())<=160:meta.append(x.text())
            if not active or x.tag not in ('p','li','h2','h3','h4'):continue
            t=x.text(); ft=fold(t)
            if ft.startswith(('bao cao lien quan','bai viet lien quan','tin lien quan','bao cao khac','dang nhap','khuyen cao')):break
            if 10<=len(t)<=1600:lines.append(t)
        marks=[x for x in lines if any(k in fold(x) for k in ('tin chung khoan the gioi','tin vi mo trong nuoc','xu huong vn-index'))]
        date_ok=any(expected in vp_dates(x) for x in meta)
        if marks and date_ok and any(vp_category(x) for x in meta):
            r['content_state']='read'
            # Review queue only. No verbatim body, recommendations or auto-promoted figures.
            if body_hook:body_hook(list(dict.fromkeys(lines))[:100])
            return r
        n=n.parent
    return r


def eligible_refs(rows,day):
    out=[]; seen=set()
    for x in rows:
        if not isinstance(x,dict):continue
        try:d=date.fromisoformat(x['report_date']); source=x['source'];url=x['url'];title=x['title']
        except (KeyError,TypeError,ValueError):continue
        if not isinstance(source,str) or not valid_url(source,url) or not isinstance(title,str) or not title.strip() or not day-timedelta(days=7)<=d<=day or url in seen:continue
        if d==day:
            at=stamp(x.get('listing_published_at'))
            from morning_note_twostage_v1j2 import cutoff
            if source!=VPBANKS or not at or not datetime.combine(day,time(0),VN)<=at<=cutoff(day):continue
        if source==VPBANKS:
            at=stamp(x.get('listing_published_at'))
            if not vp_url(url) or (at and at.date()!=d):continue
        seen.add(url); r={k:x[k] for k in ('source','title','url','report_date')}
        for k in ('content_state','published_at','retrieved_at','detail','modified_at','document_type','document_sha256','listing_published_at','extractor_revision','discovery','publication_time_status'):
            if isinstance(x.get(k),str):r[k]=x[k]
        for k in ('reference_only','issue_date_verified'):
            if x.get(k) is True:r[k]=True
        for k in ('page_count','text_pages'):
            if isinstance(x.get(k),int) and 0<=x[k]<=60:r[k]=x[k]
        for k in ('sectors','topics'):
            if isinstance(x.get(k),list):r[k]=[v for v in x[k][:20] if isinstance(v,str)]
        if isinstance(x.get('observations'),list):
            r['observations']=[]
            for v in x['observations'][:12]:
                if not isinstance(v,dict) or not all(isinstance(v.get(k),str) for k in ('symbol','title','summary','kind')):continue
                item={k:v[k] for k in ('symbol','title','summary','kind')}
                if isinstance(v.get('page'),int) and 1<=v['page']<=60:item['page']=v['page']
                if isinstance(v.get('evidence_sha256'),str) and re.fullmatch('[0-9a-f]{64}',v['evidence_sha256']):item['evidence_sha256']=v['evidence_sha256']
                if v.get('review_state')=='unreviewed':item['review_state']='unreviewed'
                r['observations'].append(item)
        # V1G: retain the separate unreviewed research queue in historical drafts.
        if x.get('extractor_version') in ('v1g','v1h'):
            r['extractor_version']=x['extractor_version']
            for k in ('primary_sectors','primary_topics','mentioned_sectors','mentioned_symbols'):
                if isinstance(x.get(k),list):r[k]=[v[:100] for v in x[k][:30] if isinstance(v,str)]
            if isinstance(x.get('extraction_diagnostics'),dict):
                r['extraction_diagnostics']={k:v for k,v in x['extraction_diagnostics'].items() if isinstance(k,str) and isinstance(v,int) and 0<=v<=1000000}
            r['research_candidates']=[]
            if isinstance(x.get('research_candidates'),list):
                for v in x['research_candidates'][:40]:
                    if not isinstance(v,dict) or v.get('review_state')!='unreviewed' or v.get('kind') not in ('numeric','qualitative'):continue
                    if not isinstance(v.get('evidence_sha256'),str) or not re.fullmatch('[0-9a-f]{64}',v['evidence_sha256']):continue
                    if not isinstance(v.get('segment'),int) or not 1<=v['segment']<=20000:continue
                    if not all(isinstance(v.get(k),str) for k in ('symbol','metric','title','summary','assertion')):continue
                    item={k:v[k][:320] for k in ('symbol','metric','title','summary','assertion','kind','evidence_sha256','review_state')}
                    for k in ('period','value_text','unit','direction','comparison_basis','relationship','evidence_anchor'):
                        if isinstance(v.get(k),str):item[k]=v[k][:110]
                    for k in ('mentioned_symbols','report_symbols'):
                        if isinstance(v.get(k),list):item[k]=[s[:8] for s in v[k][:30] if isinstance(s,str)]
                    item['segment']=v['segment'];item['page']=v['page'] if isinstance(v.get('page'),int) and 1<=v['page']<=60 else None
                    r['research_candidates'].append(item)
        out.append(r)
    # Reserve a small slot for VPBankS without evicting other providers.
    vp=[r for r in out if r['source']==VPBANKS]
    other=[r for r in out if r['source']!=VPBANKS]
    return sorted(sorted(other,key=lambda x:x['report_date'],reverse=True)[:12]+sorted(vp,key=lambda x:x['report_date'],reverse=True)[:2],key=lambda x:x['report_date'],reverse=True)

# Recognize only explicit financial facts in the body; never promote technical targets or guesses.
EARN=re.compile(r'^([A-Z]{3,5})\s*:\s*(LNST(?: trước lợi ích CĐTS)?|LNTT|Lợi nhuận sau thuế|Lợi nhuận trước thuế|Doanh thu|Sản lượng)\s+(sơ bộ\s+)?(?:năm\s+)?(20\d{2})\s+(tăng|giảm)\s+(\d+(?:[.,]\d+)?)\s*%\s*(YoY|so với cùng kỳ|so cùng kỳ)\b',re.I)

def extract_observations(lines,source):
    out=[];seen=set()
    for line in lines:
        m=EARN.search(line.strip().lstrip('•*–- '))
        if not m:continue
        symbol,metric,prelim,year,direction,value,_=m.groups();symbol=symbol.upper()
        if symbol in seen or symbol in {'GDP','USD','VND','FED','CPI','VAT'}:continue
        seen.add(symbol)
        metric={'lnst':'lợi nhuận sau thuế','lntt':'lợi nhuận trước thuế','lnst truoc loi ich cdts':'lợi nhuận sau thuế trước lợi ích cổ đông thiểu số'}.get(fold(metric),metric.lower())
        out.append(dict(symbol=symbol,title=f'{symbol}: {metric.capitalize()} {"sơ bộ " if prelim else ""}{year} {direction.lower()} {value}%',summary=f'{source} cho biết {metric} {"sơ bộ " if prelim else ""}năm {year} {direction.lower()} {value}% so với cùng kỳ.',kind='company'))
        if len(out)>=4:break
    return out

def detail(html,row,retrieved=None,*,body_hook=None):
    """Require matching article heading and bounded article body. Never scrape navigation or login content."""
    if row['source']==VPBANKS:return vp_detail(html,row,retrieved,body_hook=body_hook)
    tree=Tree();tree.feed(html);source=row['source']; expected=date.fromisoformat(row['report_date']);r=dict(row)
    r.update(content_state='empty',observations=[],retrieved_at=(retrieved or datetime.now(VN)).isoformat())
    heading=None
    for n in tree.root.nodes():
        if n.tag not in ('h1','h2'):continue
        title=n.text();m=DATE.search(title)
        if m and (int(m[3]),int(m[2]),int(m[1]))==(expected.year,expected.month,expected.day) and fold(title)[:45] in fold(row['title']):heading=n;break
    if heading is None:return r
    # Vietcap pages have a public article lead/body before Froala attribution or tags.
    n=heading.parent; lines=[]
    while n and n.tag not in ('html','body',''):
        current=[];active=False
        for node in n.nodes():
            if node is heading:active=True;continue
            if not active:continue
            s=node.text() if node.tag in ('p','li','h2','h3','h4','div') else ''
            if s and fold(s).startswith(('powered by','tags:','tu van nhanh','dang nhap','bai viet lien quan')):break
            if node.tag in ('p','li') and 12<=len(s)<=1600:current.append(s)
        if current:
            lines=list(dict.fromkeys(current))
            if any(fold(x).startswith(('diem nhan thi truong','quan diem ky thuat')) for x in lines) or any(EARN.search(x.lstrip('•*–- ')) for x in lines):break
        n=n.parent
    if not lines:return r
    r['content_state']='read';r['observations']=extract_observations(lines,source)
    if body_hook is not None:
        # Independent candidate-only pass: prefer a bounded main/article scope,
        # never traverse body, navigation or related-report sections.
        selected=lines; n=heading.parent
        while n and n.tag not in ('html','body',''):
            active=False; current=[]
            for node in n.nodes():
                if node is heading:active=True;continue
                if not active:continue
                if node.tag not in ('p','li','h2','h3','h4','h5','div','section','tr'):continue
                text=node.text(); folded=fold(text)
                if folded.startswith(('powered by','tags:','tu van nhanh','dang nhap','bai viet lien quan','bao cao lien quan','tin lien quan','bai viet khac','bao cao khac')):break
                if node.tag in ('h2','h3') and folded.startswith('ban tin chung khoan') and DATE.search(text):break
                if node.tag in ('p','li','h2','h3','h4','h5','tr') and 10<=len(text)<=1600:
                    # Skip parent list/table containers if a child will supply the same text.
                    if node.tag=='li' and any(c.tag=='p' for c in node.nodes() if c is not node):continue
                    current.append(text)
            current=list(dict.fromkeys(current))
            if len(current)>len(selected):selected=current
            if n.tag in ('article','main'):break
            n=n.parent
        body_hook(selected[:300])
    # Only explicit offset-aware article publication metadata, not report date or crawl time.
    for key,field in [('article:published_time','published_at'),('article:modified_time','modified_at')]:
        times={stamp(node.attrs.get('content')) for node in tree.root.nodes() if node.tag=='meta' and node.attrs.get('property','').lower()==key}
        times.discard(None)
        if len(times)==1:
            t=next(iter(times))
            if t.date()>=expected and t<=stamp(r['retrieved_at']):r[field]=t.isoformat()
    return r

def collect(day,fetcher=get_html):
    def one(pair):
        source,url=pair
        try:
            rows=listing(fetcher(source,url),source)
            return rows,dict(source=source,state='ok' if rows else 'empty',count=len(rows))
        except Exception as exc:return [],error_status(source,exc)
    rows=[];health=[]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for items,h in pool.map(one,SOURCES.items()):rows.extend(items);health.append(h)
    prior=eligible_refs(rows,day)
    # Two most recent HTML detail links per accessible source; no retries of 403 or PDF scraping.
    selected=[];counts={}
    for r in prior:
        if r['url'].lower().split('?')[0].endswith('.pdf') or counts.get(r['source'],0)>=2:continue
        counts[r['source']]=counts.get(r['source'],0)+1;selected.append(r)
    def read(r):
        try:return detail(fetcher(r['source'],r['url']),r)
        except Exception as exc:return {**r,'content_state':error_status(r['source'],exc)['state'],'detail':error_status(r['source'],exc)['detail'],'observations':[]}
    with ThreadPoolExecutor(max_workers=4) as pool: enriched={r['url']:r for r in pool.map(read,selected)}
    result=[enriched.get(r['url'],{**r,'content_state':'metadata','observations':[]}) for r in prior]
    for h in health:
        h['detail_read']=sum(x['source']==h['source'] and x['content_state']=='read' for x in result)
        h['facts_found']=sum(len(x['observations']) for x in result if x['source']==h['source'])
    return result,health

def manual_notes(path,cutoff,codes):
    """Owner-authored notes only, explicit consent/verification and offset required. No public upload."""
    try:rows=json.loads(Path(path).read_text(encoding='utf-8-sig'))
    except (OSError,ValueError):return []
    out=[]
    if not isinstance(rows,list):return out
    for x in rows[:100]:
        if not isinstance(x,dict) or x.get('approved') is not True or x.get('rights_confirmed') is not True:continue
        at=stamp(x.get('published_at'));source=x.get('source');url=x.get('url');group=x.get('group')
        t=x.get('title');s=x.get('summary');symbol=x.get('symbol','')
        if not at or not cutoff-timedelta(hours=72)<=at<=cutoff or not isinstance(source,str) or not valid_url(source,url) or group not in ('world','macro','company'):continue
        if not isinstance(t,str) or not isinstance(s,str) or not 1<=len(t)<=110 or not 1<=len(s)<=320:continue
        if group=='company' and symbol not in codes:continue
        out.append((group,dict(title=t,summary=s,source=source,url=url,published_at=at.isoformat(),symbol=symbol if group=='company' else '')))
    return out

def merge_verified(groups,research,cutoff,codes,manual=(),*,editorial_v1j=False,previous=()):
    if editorial_v1j:
        from morning_note_editorial_v1j import merge_for_note
        return merge_for_note(groups,research,cutoff,codes,manual,previous)
    from morning_note_editor_v1c import duplicate
    result={k:list(groups.get(k,[])) for k in ('world','macro','company')};candidates=list(manual)
    for r in research:
        at=stamp(r.get('published_at'))
        modified=stamp(r.get('modified_at'))
        if r.get('reference_only') or r.get('source') in (VPBANKS,'SSI Research','MBS') or r.get('document_type')=='pdf' or not at or not cutoff-timedelta(hours=72)<=at<=cutoff or (modified and modified>cutoff) or not valid_url(r.get('source'),r.get('url')) or r.get('content_state')!='read':continue
        for x in r.get('observations',[]):
            if x.get('symbol') not in codes:continue
            candidates.append(('company',dict(title=x['title'],summary=x['summary'],symbol=x['symbol'],source=r['source'],url=r['url'],published_at=at.isoformat())))
    # Max one research item per section; preserve three existing news and avoid same issuer/event.
    for k in result:
        for group,x in candidates:
            if k!=group:continue
            existing=[y for rows in result.values() for y in rows]
            if any(duplicate(x['title'],y['title']) or x['url']==y['url'] or (x['symbol'] and x['symbol']==y.get('symbol')) for y in existing):continue
            result[k]=[x]+result[k][:3];break
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--day',type=date.fromisoformat,default=datetime.now(VN).date());p.add_argument('--out',type=Path);a=p.parse_args()
    rows,health=collect(a.day); doc={'note_day':str(a.day),'health':health,'reports':rows,'reference_only':REFERENCE_ONLY}
    text=json.dumps(doc,ensure_ascii=False,indent=2)
    if a.out:a.out.write_text(text,encoding='utf-8'); print('REPORT SAVED:',a.out)
    else:print(text)

if __name__=='__main__':main()
