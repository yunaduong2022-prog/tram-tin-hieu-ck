"""Bounded public article discovery and evidence-aware leads for Morning Note.
No access-control bypass, guessed publication times, or automatic research approval.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timedelta,timezone
from urllib.parse import urlsplit, urlencode, urljoin
from urllib.request import Request, build_opener, HTTPRedirectHandler
from html.parser import HTMLParser
import codecs,json,re,unicodedata,zlib,xml.etree.ElementTree as ET
from morning_note_news_v1j9 import allowed, Metadata

SEARCH_HOST='www.bing.com'
TOPICS=(('world','chứng khoán thế giới Fed lãi suất dầu vàng kinh tế quốc tế'),
        ('macro','Việt Nam kinh tế vĩ mô lãi suất tỷ giá tín dụng đầu tư công FDI'),
        ('company','doanh nghiệp niêm yết kết quả kinh doanh cổ tức dự án công bố thông tin'))
SITES='(site:cafef.vn OR site:vietstock.vn OR site:vietnambiz.vn OR site:tinnhanhchungkhoan.vn OR site:vneconomy.vn OR site:bnews.vn OR site:nguoiquansat.vn OR site:baodautu.vn)'
MAX_PAGE=2_000_000

def decode_page(raw, declared=None, content_encoding=None):
    """Strict decoding; prefer Unicode BOM/valid UTF-8, then explicit charset hints."""
    if raw.startswith(b'\x1f\x8b') or content_encoding in ('gzip','deflate'):
        decoder=zlib.decompressobj(16+zlib.MAX_WBITS if raw.startswith(b'\x1f\x8b') or content_encoding=='gzip' else zlib.MAX_WBITS)
        raw=decoder.decompress(raw,MAX_PAGE+1)
        if len(raw)>MAX_PAGE or decoder.unconsumed_tail or not decoder.eof:raise ValueError('Invalid or oversized compressed response')
    if raw.startswith((codecs.BOM_UTF32_LE,codecs.BOM_UTF32_BE)):
        encodings=['utf-32']
    elif raw.startswith((codecs.BOM_UTF16_LE,codecs.BOM_UTF16_BE)):
        encodings=['utf-16']
    else:
        hint=re.search(rb'(?:charset|encoding)\s*=\s*["\']?([a-zA-Z0-9_-]+)',raw[:8192],re.I)
        encodings=['utf-8-sig',hint.group(1).decode('ascii') if hint else None,declared,'cp1258']
    for encoding in dict.fromkeys(encodings):
        if not encoding:continue
        try:
            value=unicodedata.normalize('NFC',raw.decode(encoding,errors='strict'))
            if '\x00' in value or '\ufffd' in value or any(ord(c)<32 and c not in '\t\n\r' for c in value):continue
            if not value.lstrip().startswith('<'):continue
            return value
        except (LookupError,UnicodeError):continue
    raise UnicodeDecodeError('news-html',raw,0,min(len(raw),1),'No valid supported HTML/XML charset')


class ArticleMetadata(Metadata):
    """Explicitly marked publication/update times only; ignore unrelated sidebar times."""
    def __init__(self):
        super().__init__();self.published=[];self.modified=[];self.capture=None
    def handle_starttag(self,tag,attrs):
        super().handle_starttag(tag,attrs);a=dict(attrs)
        if tag=='meta':
            key=str(a.get('property') or a.get('name') or a.get('itemprop') or '').casefold()
            if a.get('content'):
                if key in ('article:published_time','datepublished','pubdate','publishdate','publication_date','og:published_time','dc.date.issued'):self.published.append(a['content'])
                if key in ('article:modified_time','datemodified','last-modified','og:updated_time'):self.modified.append(a['content'])
        if tag in ('time','span','div','p') and not self.capture:
            marker=' '.join(str(a.get(k) or '') for k in ('itemprop','class','id')).casefold()
            dest=self.modified if re.search(r'datemodified|updated|modified',marker) else self.published if re.search(r'datepublished|published|pubdate|publish-date|date-publish|article-date|publish-time|time-publish',marker) else None
            if dest is not None:
                if a.get('datetime'):dest.append(a['datetime'])
                else:self.capture=(dest,[],tag)
    def handle_data(self,s):
        super().handle_data(s)
        if self.capture:self.capture[1].append(s)
    def handle_endtag(self,tag):
        super().handle_endtag(tag)
        if self.capture and tag==self.capture[2]:
            dest,parts,_=self.capture;visible=' '.join(parts)
            if article_stamp(visible):dest.append(visible)
            self.capture=None


def article_stamp(value):
    from morning_note_editorial_v1j import stamp
    from email.utils import parsedate_to_datetime
    at=stamp(value)
    if at:return at
    try:
        parsed=parsedate_to_datetime(str(value))
        if parsed.tzinfo is not None:return parsed.astimezone(timezone(timedelta(hours=7)))
    except (ValueError,TypeError,OverflowError):pass
    # A visible Vietnamese timestamp must explicitly state GMT/UTC+7.
    text=' '.join(str(value).split())
    if not re.search(r'(?:GMT|UTC)\s*\+0?7(?::00)?\b',text,re.I):return None
    day=re.search(r'\b(\d{1,2})[/-](\d{1,2})[/-](20\d{2})\b',text)
    clock=re.search(r'\b(\d{1,2}):(\d{2})(?::(\d{2}))?\b',re.sub(r'(?:GMT|UTC)\s*\+0?7(?::00)?\b','',text,flags=re.I))
    if day and clock:
        try:return datetime(int(day[3]),int(day[2]),int(day[1]),int(clock[1]),int(clock[2]),int(clock[3] or 0),tzinfo=timezone(timedelta(hours=7)))
        except ValueError:pass
    return None


def resolve_stamps(values):
    """Require at least one offset-aware time. Naive duplicates only corroborate it."""
    values=[v for v in values if v]
    explicit=[at for v in values if (at:=article_stamp(v)) is not None]
    if not explicit or len(set(explicit))!=1:return None
    at=explicit[0]
    for v in values:
        if article_stamp(v):continue
        text=str(v).strip()
        try:
            if re.fullmatch(r'20\d{2}-\d{2}-\d{2}',text):
                if datetime.fromisoformat(text).date()!=at.date():return None
            else:
                naive=datetime.fromisoformat(text)
                if naive.tzinfo is not None or naive!=at.replace(tzinfo=None):return None
        except (ValueError,TypeError):return None
    return at

class SafeRedirect(HTTPRedirectHandler):
    max_redirections=3
    max_repeats=1
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        target=urljoin(req.full_url,newurl)
        if not allowed(target):raise ValueError('Redirect outside approved publishers')
        return super().redirect_request(req,fp,code,msg,headers,target)

def read(url,*,search=False):
    p=urlsplit(url)
    if search:
        if not (p.scheme=='https' and p.netloc==SEARCH_HOST and p.path=='/search'):raise ValueError('Invalid search')
    elif not allowed(url):raise ValueError('Invalid publisher')
    # A search service cannot redirect us to an opaque intermediary.
    from morning_note_news_v1j9 import NoRedirect
    with build_opener(NoRedirect() if search else SafeRedirect()).open(Request(url,headers={'User-Agent':'Mozilla/5.0','Accept':'application/rss+xml,text/html,application/xhtml+xml'}),timeout=7) as r:
        raw=r.read(MAX_PAGE+1);final=r.geturl()
        if len(raw)>MAX_PAGE or (not search and not allowed(final)):raise ValueError('Invalid response')
        return decode_page(raw,r.headers.get_content_charset(),r.headers.get('Content-Encoding','').lower()),final

def response(reader,url,search=False):
    result=reader(url,search=search)
    return result if isinstance(result,tuple) else (result,url)

class Body(HTMLParser):
    # Only semantic article containers, never arbitrary sidebar / navigation text.
    def __init__(self):super().__init__();self.stack=[];self.paras=[];self.current=None
    def handle_starttag(self,tag,attrs):
        a=dict(attrs);marker=' '.join((a.get('class','') or '',a.get('id','') or '')).lower()
        parent=self.stack[-1] if self.stack else ('',False,False)
        active=parent[1] or tag=='article' or a.get('itemprop')=='articleBody' or bool(re.search(r'(?<![\w-])(?:article-body|article-content|detail-content|content-detail|detail__content|detail-content-body|fck_detail|detail-cmain|maincontent|news-content)(?![\w-])',marker))
        blocked=parent[2] or tag in ('script','style','nav','aside','footer','header','figure','table') or bool(re.search(r'comment|related|recommend|advert|social|caption',marker))
        if tag not in ('area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'):
            self.stack.append((tag,active,blocked))
        if tag=='p' and active and not blocked:self.current=[]
    def handle_data(self,s):
        if self.current is not None and not (self.stack and self.stack[-1][2]):self.current.append(s)
    def handle_endtag(self,tag):
        if tag=='p' and self.current is not None:self.paras.append(' '.join(self.current));self.current=None
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i][0]==tag:del self.stack[i:];break

def nodes(x):
    if isinstance(x,list):
        for y in x:yield from nodes(y)
    elif isinstance(x,dict):
        yield x
        if '@graph' in x:yield from nodes(x['@graph'])

MATERIAL=('doanh thu','loi nhuan','co tuc','du an','hop dong','san luong','lai suat','ty gia','tin dung','gdp','fdi','giai ngan','lam phat','fed','dau','vang','dow jones','nasdaq','s&p 500','thue','von','xuat khau','ngan sach','ftse','msci')
QUALIFIERS=('du kien','uoc tinh','uoc dat','ke hoach','muc tieu','du bao','de xuat','so bo','ky vong','co the','nhan dinh')

def lead(title,desc,body,code=''):
    from morning_note_v1 import plain,fold
    from morning_note_watch_v1j8 import matches
    from morning_note_editor_v1h import useful_summary
    # Each candidate is a complete sentence. No joining unrelated figures or removing qualifiers.
    all_text=[plain(x) for x in body if isinstance(x,str)]
    from morning_note_quality_v1j10g import alignment,anchors
    title_fold=fold(title); scored=[]
    sentences=[x.strip() for p in all_text for x in re.split(r'(?<=[.!?])\s+(?=[A-ZÀ-ỸĐ“\"])',p) if x.strip()]
    required=anchors(title)
    candidates=sentences+[a+' '+b for a,b in zip(sentences,sentences[1:]) if len(required)>1 and required&anchors(a) and required&anchors(b) and required<=(anchors(a)|anchors(b)) and a[-1:] in '.!?' and b[-1:] in '.!?' and len(a)+len(b)+1<=300]
    for i,s in enumerate(candidates):
        s=s.strip();t=fold(s)
        if not 45<=len(s)<=300 or len(s.split())<8 or s[-1:] not in '.!?' or '…' in s or '...' in s:continue
        if code and not matches({'title':s,'desc':s},code):continue
        if not useful_summary({'title':title,'summary':s}):continue
        if t==title_fold or not any(k in t for k in MATERIAL):continue
        # A headline/description forecasting an outcome must not be rewritten as a reported result.
        if any(q in fold(title+' '+desc) for q in QUALIFIERS) and not any(q in t for q in QUALIFIERS):continue
        relevance=alignment(title,s,code)
        if relevance is None:continue
        points=4*bool(re.search(r'\d',s))+sum(k in t for k in MATERIAL)+2*bool(re.search(r'\d\s*(?:%|tỷ|triệu|điểm)',s))
        scored.append((relevance, -int(i>=len(sentences)), points,-i,s))
    return max(scored)[-1] if scored else ''

def parse_article(html,url,cutoff,code='',*,hours=48):
    from morning_note_v1 import plain
    from morning_note_editorial_v1j import stamp
    from morning_note_watch_v1j8 import matches
    if not allowed(url):return None,'unapproved_url'
    p=ArticleMetadata();p.feed(html);m=p.meta;articles=[]
    for script in p.scripts:
        try:
            for x in nodes(json.loads(script)):
                types=x.get('@type',[]);types=[types] if isinstance(types,str) else types
                if isinstance(types,list) and any(t in ('NewsArticle','Article','ReportageNewsArticle','AnalysisNewsArticle') for t in types):articles.append(x)
        except (ValueError,TypeError):continue
    a=articles[0] if len(articles)==1 else {}
    if len(articles)>1:return None,'ambiguous_article'
    dt=resolve_stamps([a.get('datePublished'),*p.published])
    if dt is None:return None,'unverified_time'
    modified_values=[v for v in [a.get('dateModified'),*p.modified] if v]
    modified=resolve_stamps(modified_values) if modified_values else None
    if dt>cutoff or (modified_values and (modified is None or modified>cutoff)):return None,'after_cutoff'
    if dt<cutoff-timedelta(hours=hours):return None,'outside_window'
    title=plain(a.get('headline') or m.get('og:title'));desc=plain(a.get('description') or m.get('og:description') or m.get('description'))
    if not title:return None,'missing_title'
    body=Body();body.feed(html);paragraphs=body.paras
    if isinstance(a.get('articleBody'),str):paragraphs=[a['articleBody']]+paragraphs
    if not paragraphs:return None,'no_article_body'
    # Sector research may discuss an issuer in its body but not in its title.
    if code and not (matches({'title':title,'desc':desc},code) or any(matches({'title':part,'desc':part},code) for part in paragraphs)):
        return None,'issuer_mismatch'
    summary=lead(title,desc,paragraphs,code)
    if not summary:return None,'no_complete_material_lead'
    return dict(title=title,desc=summary,link=url,date=dt,source=urlsplit(url).hostname,body_verified=True,**({'symbol':code} if code else {})),'verified_body'

# V1J10C: distinguish original articles from issuer profiles, indices and categories.
ENGINE_VERSION='V1J10G'
WATCH_SITES=('cafef.vn','vietstock.vn','vietnambiz.vn','tinnhanhchungkhoan.vn')


def url_kind(url):
    if not allowed(url):return 'blocked'
    p=urlsplit(url);h=p.hostname or '';path=p.path.lower().rstrip('/')
    if not path or h.startswith('banggia.') or path.startswith(('/bang-gia','/rss','/tim-kiem','/search','/tag/','/tags/','/video/')):return 'navigation'
    if h.endswith('cafef.vn') and re.fullmatch(r'/du-lieu/[a-z0-9]+-\d+/[^/]+\.chn',path):return 'article'
    if h=='finance.vietstock.vn' or (h.endswith('cafef.vn') and path.startswith('/du-lieu/')):
        return 'listing'
    if h.endswith('cafef.vn'):
        return 'article' if re.search(r'-\d{8,}\.chn$',path) else 'navigation'
    if h.endswith('vietstock.vn'):
        return 'article' if re.search(r'-\d{5,}\.htm[l]?$',path) else 'navigation'
    if h.endswith('vnexpress.net'):
        return 'article' if re.search(r'-\d{5,}\.html$',path) else 'navigation'
    if h.endswith('bnews.vn'):
        return 'article' if re.search(r'/\d{4,}\.html$',path) else 'navigation'
    if path.rsplit('/',1)[-1] in {'chung-khoan.htm','thi-truong.htm','tai-chinh.htm','kinh-te.htm','doanh-nghiep.htm','kinh-doanh.htm','trang-chu.htm'}:return 'navigation'
    return 'article' if re.search(r'\.(?:htm[l]?|chn|amp)$',path) else 'navigation'


class ListingLinks(HTMLParser):
    def __init__(self):super().__init__();self.links=[];self.current=None
    def handle_starttag(self,tag,attrs):
        if tag=='a':
            a=dict(attrs);self.current=(a.get('href') or '',[a.get('title') or ''])
    def handle_data(self,text):
        if self.current:self.current[1].append(text)
    def handle_endtag(self,tag):
        if tag=='a' and self.current:
            u,parts=self.current;self.links.append((u,' '.join(parts)));self.current=None


def listing_articles(html,base,code):
    from morning_note_watch_v1j8 import matches
    from morning_note_v1 import fold
    from stock_news_v3184 import canonical_url
    parser=ListingLinks();parser.feed(html);out=[]
    for href,text in parser.links:
        url=canonical_url(urljoin(base,href))
        if url_kind(url)!='article':continue
        slug=urlsplit(url).path.replace('-',' ').replace('_',' ')
        # An issuer-specific profile may include unrelated recommendations. Require a matching headline/slug.
        if not (matches({'title':text,'desc':''},code) or matches({'title':slug.upper(),'desc':''},code) or matches({'title':fold(slug),'desc':''},code)):continue
        if url not in out:out.append(url)
    return out[:12]


def discover(raw,values,cutoff,*,reader=read,include_topics=True):
    from morning_note_watch_v1j8 import symbols,matches
    from morning_note_v1i import fresh_rows,news_hours
    from morning_note_editor_v1d import company_names
    from stock_news_v3184 import canonical_url
    from morning_note_watch_v1j10d import issuer_profile,unwrap_search_url
    vals=symbols(values);raw=list(raw);tasks=[]
    for code in vals:
        aliases=[name for name,c in company_names().items() if c==code]
        name={'GVR':'Cao su Việt Nam','PVS':'PTSC','HDG':'Hà Đô'}.get(code,min(aliases,key=len) if aliases else code)
        # Independent single-domain queries; avoid nested Boolean syntax/date operators
        # in RSS search which can return no usable issuer hits. The article cutoff is authoritative.
        for i,domain in enumerate(WATCH_SITES):
            term=code if i<2 else name
            tasks.append((code,f'{term} cổ phiếu site:{domain}'))
    if include_topics:tasks.extend((key,q+' '+SITES) for key,q in TOPICS)
    def search(task):
        key,q=task;url='https://www.bing.com/search?'+urlencode({'q':q,'format':'rss','setlang':'vi-VN','mkt':'vi-VN'})
        record={'section':key,'query':q,'returned':0,'article_links':0,'listing_links':0,'ignored':0}
        try:
            html,_=response(reader,url,True)
            links=list(dict.fromkeys(x.findtext('link') or '' for x in ET.fromstring(html).iter('item')))
            record['returned']=len(links)
            record['raw_urls']=links[:10]
            links=list(dict.fromkeys(unwrap_search_url(u) for u in links))
            record['resolved_urls']=links[:10]
            articles=list(dict.fromkeys(canonical_url(u) for u in links if url_kind(u)=='article'))[:10]
            listings=list(dict.fromkeys(canonical_url(u) for u in links if key in vals and url_kind(u)=='listing'))[:3]
            record.update(article_links=len(articles),listing_links=len(listings),ignored=sum(url_kind(u) not in ('article','listing') for u in links),state='ok' if articles or listings else 'no_candidate')
            return key,articles,listings,record,None
        except Exception as exc:
            record['state']=type(exc).__name__
            return key,[],[],record,key+' search: '+type(exc).__name__
    with ThreadPoolExecutor(max_workers=6) as ex:found=list(ex.map(search,tasks))
    errors=[e for _,_,_,_,e in found if e];queues={key:[] for key,_ in tasks};listings={key:[] for key in vals}
    fresh=fresh_rows(raw,cutoff,raw=True,hours=max(72,news_hours('company',cutoff)))
    watch_fresh=fresh_rows(raw,cutoff,raw=True,hours=news_hours('watch',cutoff))
    for key in vals:
        queues[key].extend(canonical_url(r.get('link')) for r in watch_fresh if matches(r,key) and url_kind(r.get('link',''))=='article')
    if include_topics:
        from morning_note_news_v1b import rank
        from morning_note_research_v1g import load_codes
        selected=rank(fresh,cutoff,load_codes()|set(vals),limit=8)
        for key,_ in TOPICS:queues[key].extend(canonical_url(r['url']) for r in selected[key] if url_kind(r.get('url',''))=='article')
    sources={key:[links] for key,links in queues.items()}
    for key,links,pages,_,_ in found:
        sources[key].append(links)
        if key in listings:listings[key].extend(pages)
    # Always visit the public issuer news/profile page, independent of RSS search quality.
    for key in vals:
        profile=issuer_profile(key)
        if profile:listings[key].insert(0,profile)
    listing_jobs=[(key,u) for key,urls in listings.items() for u in list(dict.fromkeys(urls))[:3]]
    def expand(job):
        key,u=job
        try:
            html,final=response(reader,u)
            if url_kind(final)=='listing':
                links=listing_articles(html,final,key)
                return key,u,links,'expanded' if links else 'no_issuer_article_links'
            if url_kind(final)=='article':return key,u,[canonical_url(final)],'redirected_article'
            return key,u,[],'not_listing'
        except Exception as exc:return key,u,[],type(exc).__name__
    with ThreadPoolExecutor(max_workers=6) as ex:expanded=list(ex.map(expand,listing_jobs))
    listing_audit=[]
    for key,u,links,state in expanded:
        sources[key].append(links);listing_audit.append({'section':key,'url':u,'state':state,'article_links':len(links)})
    # Independent public corporate category pages; never treat category HTML as news.
    category_audit=[]
    if include_topics and cutoff.date().isoformat()>='2026-12-31':
        from morning_note_research_v1j10i import CATEGORY_PAGES,category_links
        def category(page):
            try:
                html,final=response(reader,page)
                links=category_links(html,final)
                return page,links,'ok' if links else 'empty'
            except Exception as exc:return page,[],type(exc).__name__
        with ThreadPoolExecutor(max_workers=3) as ex:
            for page,links,state in ex.map(category,CATEGORY_PAGES):
                sources['company'].append(links)
                category_audit.append(dict(url=page,state=state,article_links=len(links)))
    # Per-section budgets: even with a busy world feed each tracked issuer keeps its own slots.
    # Also rotate sources within each issuer: feed or first search cannot fill every slot.
    queues={k:list(dict.fromkeys(batch[i] for i in range(max(map(len,batches),default=0)) for batch in batches if i<len(batch) and batch[i]))[:(18 if k in vals else 10)] for k,batches in sources.items()};jobs={}
    for i in range(18):
        for key,urls in queues.items():
            if i<len(urls):jobs.setdefault(urls[i],set()).add(key)
    def inspect(job):
        u,keys=job
        try:
            html,final=response(reader,u);results=[];states=[]
            if url_kind(final)!='article':return u,[],[(k,'not_article') for k in sorted(keys)]
            for key in sorted(keys):
                r,state=parse_article(html,final,cutoff,key if key in vals else '',hours=news_hours('watch',cutoff) if key in vals else 24 if key=='world' else news_hours('company',cutoff) if key=='company' else 48)
                states.append((key,state))
                if r:results.append((key,r))
            return u,results,states
        except Exception as exc:return u,[],[(k,type(exc).__name__) for k in sorted(keys)]
    with ThreadPoolExecutor(max_workers=8) as ex:checked=list(ex.map(inspect,jobs.items()))
    accepted={};rejected=set();states={};hits=set();details=[]
    for u,rows,ss in checked:
        for key,state in ss:
            states[state]=states.get(state,0)+1
            details.append({'url':u,'section':key,'state':state})
        if any(state in ('after_cutoff','not_article') for _,state in ss) and not rows:rejected.add(canonical_url(u))
        for key,r in rows:
            hits.add(key);accepted[canonical_url(r['link'])]=r;rejected.add(canonical_url(u))
    for key in vals:
        if key not in hits:errors.append(key+' no verified full article within watch window')
    from morning_note_quality_v1j10g import compatible
    combined=[]
    for r in raw:
        if url_kind(r.get('link','')) in ('listing','navigation') or canonical_url(r.get('link')) in rejected or canonical_url(r.get('link')) in accepted:continue
        if not compatible(r.get('title',''),r.get('desc','')):
            states['headline_topic_mismatch']=states.get('headline_topic_mismatch',0)+1
            continue
        combined.append(r)
    combined+=list(accepted.values())
    # Keep source key stable for existing UI and validators; version recorded separately.
    audit={'source':'News Intelligence V1J10B','engine_version':ENGINE_VERSION,'state':'ok' if accepted else 'empty','detail_read':len(checked),'candidates_found':len(accepted),'detail':f'{len(tasks)} truy vấn · {len(checked)} URL · {len(accepted)} bài đọc được nội dung','diagnostics':states,'url_diagnostics':details,'search_diagnostics':[r for _,_,_,r,_ in found],'listing_diagnostics':listing_audit,'research_category_diagnostics':category_audit,'watch_coverage':{k:{'article_urls':len(queues.get(k,[])),'verified':sum(x['section']==k and x['state']=='verified_body' for x in details)} for k in vals},'watch_verified':sorted(hits.intersection(vals))}
    return combined,errors,audit


def refresh_payload(payload,cutoff,vals,codes,*,archive,previous=(),day=None):
    """Explicit draft-only retry at its existing observation cutoff. No EOD/quotes writes."""
    from copy import deepcopy
    from pathlib import Path
    from morning_note_news_v1b import fetch,rank
    from morning_note_news_v1j9 import extra_feeds
    from morning_note_v1i import fresh_rows,news_hours,watch_archive
    from morning_note_watch_v1j8 import watch_rows,candidate_rows,select
    from morning_note_twostage_v1j2 import aligned_wall
    from morning_note_editorial_v1j import merge_for_note,stamp
    from morning_note_research_v1e import manual_notes
    from morning_note_research_v1g import collect
    from stock_news_v3184 import canonical_url
    result=deepcopy(payload);old=payload.get('groups',{})
    rows,errors,ok,total=fetch();extra,errs=extra_feeds();rows+=extra;errors+=errs
    # The previous draft remains a valid fallback at its original time, except when
    # the reader positively establishes a later article update/publication.
    for x in sum((list(old.get(k,[])) for k in ('world','macro','company')),[])+watch_rows(old):
        dt=stamp(x.get('published_at'))
        if dt and x.get('source') and allowed(x.get('url','')):
            rows.append(dict(title=x['title'],desc=x['summary'],link=x['url'],date=dt,source=x['source']))
    rows,err,audit=discover(rows,vals,cutoff);errors+=err
    try:reports,health=collect(day or cutoff.date(),codes=codes)
    except Exception as exc:reports=[];health=[{'source':'Research','state':'error','detail':type(exc).__name__}]
    groups=rank(fresh_rows(rows,cutoff,previous,raw=True,hours=news_hours('company',cutoff)),cutoff,codes,limit=24)
    pool=list(groups['company'])+candidate_rows(rows,cutoff,vals,previous)
    groups=merge_for_note(groups,reports,cutoff,codes,manual_notes(Path(archive)/'research_editorial.json',cutoff,codes),previous)
    groups=aligned_wall(groups,payload.get('quotes',{}),cutoff)
    groups=select(groups,vals,cutoff,pool=pool,previous=previous,watch_history=watch_archive((archive,),day or cutoff.date(),cutoff))
    from morning_note_watch_v1j10d import fill_reviewed_watch
    from morning_note_watch_v1j8 import same
    groups,reviewed=fill_reviewed_watch(groups,vals,cutoff,day or cutoff.date(),same=same)
    audit['watch_editorially_reviewed']=reviewed
    audit['watch_final_count']=len(watch_rows(groups))
    from morning_note_investment_v1j10h import active,selection_audit
    if active(cutoff):audit['investment_research']=selection_audit(groups,cutoff,pool=pool)
    # Do not commit an empty/poorer retry, or replace a usable watch card with missing data.
    if any(len(groups[k])<len(old.get(k,[])) for k in ('world','macro','company')) or len(watch_rows(groups))<len(watch_rows(old)):
        raise ValueError('Retry coverage decreased; original draft retained')
    refs=[{k:r[k] for k in ('source','title','url','report_date','published_at','document_type','content_state','discovery','publication_time_status') if k in r} for r in reports if stamp(r.get('published_at')) and stamp(r.get('published_at'))<=cutoff and not r.get('reference_only')]
    result.update(groups=groups,rss_ok=ok,rss_total=total,rss_errors=errors,research=refs or payload.get('research',[]),research_health=[audit]+health)
    return result
