"""Public research discovery; metadata/links only, not a license to republish reports.
Date-only listings are references, never represented as timed morning news.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import date,timedelta
from html.parser import HTMLParser
from urllib.parse import urljoin,urlsplit
from urllib.request import Request,urlopen
import re

SOURCES={
    'TCBS Research':'https://www.tcbs.com.vn/thong-tin/bao-cao-phan-tich/',
    'Vietcap':'https://www.vietcap.com.vn/trung-tam-phan-tich',
}
REFERENCE_ONLY={
    'SSI Research':'https://research.ssi.com.vn/goi-san-pham-32',
    'VPBankS Research':'https://www.vpbanks.com.vn/trung-tam-phan-tich',
    'MBS (ví dụ bản tin công khai)':'https://www.mbs.com.vn/vi/trung-tam-nghien-cuu/bao-cao-phan-tich/ban-tin-phai-sinh/ban-tin-phai-sinh-02-01-2020-giang-co-trong-bien-hep/',
}
DATE=re.compile(r'(?<!\d)(\d{2}/\d{2}/\d{4})(?!\d)')

class Node:
    def __init__(self,tag='',attrs=(),parent=None):
        self.tag=tag;self.attrs=dict(attrs);self.parent=parent;self.parts=[]
    def nodes(self):
        yield self
        for p in self.parts:
            if isinstance(p,Node):yield from p.nodes()
    def text(self):return ' '.join(' '.join(p.text() if isinstance(p,Node) else p for p in self.parts).split())

class Tree(HTMLParser):
    void={'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}
    def __init__(self):super().__init__(convert_charrefs=True);self.root=Node();self.current=self.root
    def handle_starttag(self,tag,attrs):
        n=Node(tag,attrs,self.current);self.current.parts.append(n)
        if tag not in self.void:self.current=n
    def handle_startendtag(self,tag,attrs):self.current.parts.append(Node(tag,attrs,self.current))
    def handle_endtag(self,tag):
        n=self.current
        while n.parent:
            if n.tag==tag:self.current=n.parent;return
            n=n.parent
    def handle_data(self,data):
        if self.current.tag not in {'script','style'} and data.strip():self.current.parts.append(data.strip())


def report_links(payload,source):
    """Parse the observed public listing shapes. Fail closed on ambiguous date/title."""
    from morning_note_v1 import fold
    base=SOURCES[source]; tree=Tree();tree.feed(payload);out={}
    host=urlsplit(base).hostname
    def link(n):
        u=urljoin(base,n.attrs.get('href',''));p=urlsplit(u)
        return u if p.scheme=='https' and p.hostname==host and not p.username and not p.password else ''
    for a in tree.root.nodes():
        if a.tag!='a':continue
        u=link(a)
        if not u:continue
        if source=='TCBS Research':
            if not urlsplit(u).path.lower().endswith('.pdf'):continue
            # Walk to nearest card containing a date, exactly one distinct PDF and a title.
            n=a.parent; found=False
            while n and n.tag not in {'body','html',''}:
                dt=set(DATE.findall(n.text())); pdfs={link(x) for x in n.nodes() if x.tag=='a' and urlsplit(link(x)).path.lower().endswith('.pdf')}
                if len(dt)>1 or len(pdfs)>1:break
                if len(dt)==1 and pdfs=={u}:
                    texts=[x.text() for x in n.nodes() if x.tag in {'h2','h3','h4','h5','h6'}]
                    if not texts:
                        texts=[p for x in n.nodes() for p in x.parts if isinstance(p,str)]
                    titles=[t for t in texts if 18<=len(t)<=300 and not t.startswith('#') and not DATE.fullmatch(t) and not fold(t).startswith(('xem bao cao','tai file','cap nhat su kien lon','gap go doanh nghiep'))]
                    # Category names are not report titles.
                    titles=[t for t in titles if fold(t) not in {'bao cao thuong nien','cap nhat ket qua kinh doanh'}]
                    if titles:
                        title=max(titles,key=len); day=next(iter(dt));found=True;break
                n=n.parent
            else:continue
            if not found:continue
        else:
            title=a.text()
            if not fold(title).startswith('ban tin chung khoan'):continue
            matches=DATE.findall(title)
            if not matches:continue
            day=matches[0];title=re.split(r'\s+Thị Trường\s+\d{2}/\d{2}/\d{4}',title,maxsplit=1)[0]
        try:d=date(int(day[6:]),int(day[3:5]),int(day[:2]))
        except ValueError:continue
        out[u]={'source':source,'title':title,'url':u,'report_date':str(d)}
    return sorted(out.values(),key=lambda x:x['report_date'],reverse=True)


def fetch_research(timeout=7):
    def one(pair):
        name,url=pair
        try:
            with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=timeout) as r:
                if urlsplit(r.geturl()).hostname!=urlsplit(url).hostname:raise ValueError('redirect')
                raw=r.read(4_000_001)
            if len(raw)>4_000_000:raise ValueError('listing too large')
            rows=report_links(raw.decode('utf-8',errors='replace'),name)
            return rows,{'source':name,'state':'ok' if rows else 'empty','count':len(rows)}
        except Exception as exc:return [],{'source':name,'state':'error','detail':type(exc).__name__,'count':0}
    items=[];health=[]
    with ThreadPoolExecutor(max_workers=2) as pool:
        for rows,status in pool.map(one,SOURCES.items()):items.extend(rows);health.append(status)
    return items,health


def before_day(rows,day):
    """Previous dates only; report date is not proof of publication time."""
    out=[];seen=set()
    for x in rows:
        try:
            d=date.fromisoformat(x['report_date']);source=x['source'];u=x['url'];p=urlsplit(u)
            if source not in SOURCES or p.scheme!='https' or p.hostname!=urlsplit(SOURCES[source]).hostname or p.username or p.password or not day-timedelta(days=7)<=d<day or not x['title'] or u in seen:continue
        except (KeyError,ValueError,TypeError):continue
        seen.add(u);out.append({k:str(x[k]) for k in ('source','title','url','report_date')})
    return sorted(out,key=lambda x:x['report_date'],reverse=True)[:8]


if __name__=='__main__':
    import json
    rows,health=fetch_research()
    print(json.dumps({'health':health,'reports':rows[:10]},ensure_ascii=False,indent=2))
