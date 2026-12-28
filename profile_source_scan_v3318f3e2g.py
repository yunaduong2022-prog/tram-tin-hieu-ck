"""Read-only public VSDC discovery, catalog-wide matching. No automatic promotion.
Run manually or in the F3E2G local validation wrapper. No secrets or API keys.
"""
import argparse,json,re,unicodedata
from datetime import datetime,timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin,urlsplit
from urllib.request import build_opener,HTTPRedirectHandler,Request

INDEX=('https://vsdc.vn/vi','https://vsdc.vn/vi/tin-thi-truong-co-so')
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None

def fetch(url):
    u=urlsplit(url)
    if u.scheme!='https' or u.netloc!='vsdc.vn':raise ValueError('unexpected origin')
    with build_opener(NoRedirect()).open(Request(url,headers={'User-Agent':'MIN-Profile-Research/1.0'}),timeout=12) as r:
        if r.headers.get_content_type()!='text/html':raise ValueError('unexpected content type')
        b=r.read(2_000_001)
        if len(b)>2_000_000:raise ValueError('response too large')
        return b.decode(r.headers.get_content_charset() or 'utf-8',errors='strict')

class Links(HTMLParser):
    def __init__(self):super().__init__();self.current=None;self.links=[]
    def handle_starttag(self,tag,attrs):
        if tag=='a':self.current=[dict(attrs).get('href',''),[]]
    def handle_data(self,data):
        if self.current:self.current[1].append(data)
    def handle_endtag(self,tag):
        if tag=='a' and self.current:
            self.links.append((self.current[0],' '.join(' '.join(self.current[1]).split())));self.current=None

def norm(x):return unicodedata.normalize('NFC',x).casefold()

def discover(html,base,codes):
    p=Links();p.feed(html);out={}
    for href,title in p.links:
        url=urljoin(base,href);u=urlsplit(url);t=norm(title)
        if u.scheme!='https' or u.netloc!='vsdc.vn' or not re.fullmatch(r'/vi/ad1?/\d+',u.path) or u.query:continue
        m=re.match(r'^([A-Z][A-Z0-9]{2})\s*:',title)
        if 'tỷ lệ sở hữu nước ngoài' in t and 'công bố' in t:
            kind='foreign_ownership_notice';symbol=None
        elif m and m[1] in codes:
            symbol=m[1];kind='issuer_notice'
        else:continue
        out[url]={'url':url,'title':title,'symbol':symbol,'kind':kind,'status':'NEEDS_REVIEW'}
    return list(out.values())

def scan(codes,fetcher=fetch):
    found={};pages=[]
    for url in INDEX:
        try:
            rows=discover(fetcher(url),url,set(codes));found.update({r['url']:r for r in rows});pages.append({'url':url,'status':'FETCHED','candidate_count':len(rows)})
        except Exception as e:pages.append({'url':url,'status':'UNAVAILABLE','error_type':type(e).__name__})
    return {'retrieved_utc':datetime.now(timezone.utc).isoformat(),'catalog_count':len(codes),'pages':pages,'candidates':list(found.values()),'note':'Index discovery only, limited to visible notices. Room attachments and issuer documents are not parsed or promoted; empty results do not prove absence of changes.'}

def main():
    import company_profile_sources_v3318f3e2e as E
    p=argparse.ArgumentParser();p.add_argument('--data-root',type=Path,default=Path(__file__).resolve().parent/'data');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    cat=E.catalog(a.data_root,E.today());codes=sorted((cat or {}).get('stocks',{}))
    if not codes:raise SystemExit('No current SSI catalog')
    out=scan(codes);a.output.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8');print('VSDC candidates:',len(out['candidates']),'pages:',out['pages'])
if __name__=='__main__':main()
