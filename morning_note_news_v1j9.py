"""Bounded, public news discovery. Search hits are not evidence until original page is read.
No publisher authentication, redirect bypass, inferred date or opaque search links.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timedelta
from urllib.parse import urlsplit,urlencode
from urllib.request import Request,build_opener,HTTPRedirectHandler
import xml.etree.ElementTree as ET
import json,re
from html.parser import HTMLParser

HOSTS={'cafef.vn','vietnambiz.vn','tinnhanhchungkhoan.vn','vietstock.vn','vneconomy.vn','nguoiquansat.vn','bnews.vn','baodautu.vn','vietnamfinance.vn','vnexpress.net'}
EXTRA=['https://bnews.vn/rss/chung-khoan-33.rss','https://bnews.vn/rss/phan-tich-doanh-nghiep-41.rss','https://bnews.vn/rss/du-lieu-kinh-te-46.rss']

def allowed(url):
    try:
        p=urlsplit(url);h=p.hostname or ''
        return p.scheme=='https' and not p.username and not p.password and p.port in (None,443) and any(h==d or h.endswith('.'+d) for d in HOSTS)
    except ValueError:return False

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def read(url,*,search=False):
    if not (url.startswith('https://www.bing.com/search?') if search else allowed(url)):raise ValueError('Unapproved source')
    with build_opener(NoRedirect()).open(Request(url,headers={'User-Agent':'Mozilla/5.0','Accept':'application/rss+xml,text/html,application/xhtml+xml'}),timeout=7) as r:
        raw=r.read(2_000_001)
        if len(raw)>2_000_000:raise ValueError('Response too large')
        return raw.decode(r.headers.get_content_charset() or 'utf-8',errors='strict')

class Metadata(HTMLParser):
    def __init__(self):super().__init__();self.meta={};self.scripts=[];self.current=None
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='meta' and a.get('content'):
            key=a.get('property') or a.get('name') or a.get('itemprop')
            if key:self.meta.setdefault(key,a['content'])
        if tag=='script' and a.get('type')=='application/ld+json':self.current=[]
    def handle_data(self,s):
        if self.current is not None:self.current.append(s)
    def handle_endtag(self,tag):
        if tag=='script' and self.current is not None:self.scripts.append(''.join(self.current));self.current=None

def parse_article(html,url,cutoff,code):
    from morning_note_v1 import plain
    from morning_note_watch_v1j8 import matches
    from morning_note_twostage_v1j2 import at
    if not allowed(url):return None
    p=Metadata();p.feed(html);m=p.meta
    def nodes(x):
        if isinstance(x,list):
            for y in x:yield from nodes(y)
        elif isinstance(x,dict):
            yield x
            if '@graph' in x:yield from nodes(x['@graph'])
    article={}
    for script in p.scripts:
        try:
            for x in nodes(json.loads(script)):
                kinds=x.get('@type',[]);kinds=[kinds] if isinstance(kinds,str) else kinds
                if any(k in ('NewsArticle','Article','ReportageNewsArticle') for k in kinds):article=x;break
        except (ValueError,TypeError):continue
        if article:break
    title=plain(article.get('headline') or m.get('og:title'))
    desc=plain(article.get('description') or m.get('og:description') or m.get('description'))
    stamp=article.get('datePublished') or m.get('article:published_time') or m.get('datePublished')
    modified=article.get('dateModified') or m.get('article:modified_time')
    try:
        dt=at(stamp)
        if not cutoff-timedelta(hours=72)<=dt<=cutoff or (modified and at(modified)>cutoff):return None
    except (ValueError,TypeError):return None
    if not title or len(desc.split())<8 or not matches({'title':title,'desc':desc},code):return None
    return dict(title=title,desc=desc[:1200],link=url,date=dt,source=urlsplit(url).hostname)

def targeted(values,cutoff,*,reader=read):
    from morning_note_watch_v1j8 import symbols
    vals=symbols(values)
    if not vals:return [],[]
    def one(code):
        # Search each ticker separately; only inspect allowlisted original HTTPS pages.
        q=f'"{code}" cổ phiếu doanh thu lợi nhuận (site:vietnambiz.vn OR site:tinnhanhchungkhoan.vn OR site:cafef.vn OR site:vietstock.vn OR site:nguoiquansat.vn)'
        url='https://www.bing.com/search?'+urlencode({'q':q,'format':'rss','setlang':'vi-VN','mkt':'vi-VN'})
        rows=[];errors=[]
        try:
            links=list(dict.fromkeys(x.findtext('link') or '' for x in ET.fromstring(reader(url,search=True)).iter('item')))
        except Exception as exc:return [],[code+' search: '+type(exc).__name__]
        for link in [u for u in links if allowed(u)][:4]:
            try:
                row=parse_article(reader(link),link,cutoff,code)
                if row:rows.append(row)
            except Exception as exc:errors.append(code+' '+str(urlsplit(link).hostname)+': '+type(exc).__name__)
        if not rows:errors.append(code+' no verified fresh article')
        return rows,errors
    with ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(one,vals))
    return [r for rows,_ in results for r in rows],[e for _,errors in results for e in errors]

def extra_feeds():
    from morning_note_news_v1b import fetch
    rows,errors,_,_=fetch(EXTRA)
    return rows,errors

def live_quotes():
    from us_overnight_macro import _fetch_one
    from morning_note_twostage_v1j2 import INTL
    with ThreadPoolExecutor(max_workers=5) as pool:return list(pool.map(_fetch_one,INTL))
