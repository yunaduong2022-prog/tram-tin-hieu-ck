"""Bounded public-document reader and reusable local research index.
No bypass, OCR, or automatic publication of unreviewed PDF evidence.
"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import date, datetime, timedelta
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from urllib.request import Request, build_opener
from urllib.parse import urlsplit
import argparse, json, re, sqlite3
import morning_note_research_v1e as e

from morning_note_research_v1i2 import SSI, SSI_MORNING, MBS, dated_card_links, direct_reports, previous_session
SOURCES={**e.SOURCES,'MBS':MBS,'SSI Research':SSI}
ROOT=Path(__file__).resolve().parent
WAREHOUSE=ROOT/'data'/'.min_research_private'/'research.sqlite3'
MAX_PDF=15_000_000
MAX_PAGES=60
SECTORS={'Ngân hàng':('ngan hang','banking'), 'Dầu khí':('dau khi','xang dau','oil and gas'),
         'Chứng khoán':('moi gioi chung khoan','nganh chung khoan'), 'Hàng không':('hang khong','aviation'),
         'Bất động sản':('bat dong san','bds','real estate'), 'Thép':('nganh thep','steel'), 'Phân bón':('phan bon','fertilizer')}
TOPICS={'Vĩ mô':('lai suat','ty gia','thue','chinh sach','gdp','cpi'), 'Kết quả kinh doanh':('loi nhuan','lnst','lntt','doanh thu','san luong'),
        'Triển vọng':('trien vong','du bao','ky vong','dong luc'), 'Rủi ro':('rui ro','thach thuc','ap luc'), 'M&A':('m&a','sap nhap','thuong vu')}

def tags(title):
    f=e.fold(title)
    return {'sectors':[k for k,vs in SECTORS.items() if any(re.search(r'(?<!\w)'+re.escape(v)+r'(?!\w)',f) for v in vs)],
            'topics':[k for k,vs in TOPICS.items() if any(re.search(r'(?<!\w)'+re.escape(v)+r'(?!\w)',f) for v in vs)]}

def pdf_bytes(source,url,timeout=12):
    if not e.valid_url(source,url):raise ValueError('unapproved host')
    req=Request(url,headers={'User-Agent':'MIN Research reader/1.0','Accept':'application/pdf'})
    with build_opener(e.SameHost()).open(req,timeout=timeout) as r:
        if not e.valid_url(source,r.geturl()):raise ValueError('redirect refused')
        raw=r.read(MAX_PDF+1)
    if len(raw)>MAX_PDF:raise ValueError('PDF too large')
    if not raw.startswith(b'%PDF-'):raise ValueError('not PDF')
    return raw

# Conservative structured candidates: explicit ticker and metric/year/direction/percentage.
# Only page-local lines; no cross-page or cross-column inference.
# Additional PDF-only candidates require an explicit ticker, metric, year and unit.
AMOUNT=re.compile(r'^([A-Z]{3,5})\s*:\s*(LNST|LNTT|Doanh thu|Lợi nhuận sau thuế|Lợi nhuận trước thuế|Sản lượng)\s+(?:(sơ bộ|ước tính|dự báo|kế hoạch)\s+)?(?:năm\s+)?(20\d{2})\s+(?:đạt|là|ước đạt)\s+(\d[\d.,]*)\s+(tỷ đồng|triệu đồng|triệu tấn|nghìn tấn|tấn)\b',re.I)
def observations(lines,source,page=None):
    out=[];seen=set()
    for line in lines:
        line=' '.join(line.split()).lstrip('•–- ')
        m=e.EARN.search(line)
        candidates=e.extract_observations([line],source) if m else []
        amount=AMOUNT.search(line) if page and not candidates else None
        if amount:
            symbol,metric,qualifier,year,value,unit=amount.groups(); symbol=symbol.upper()
            if symbol not in {'GDP','USD','VND','FED','CPI','VAT'}:
                metric=metric.lower(); qualifier=qualifier or 'số liệu nêu trong báo cáo'
                candidates=[dict(symbol=symbol,title=f'{symbol}: {metric} {year}',summary=f'{source}: {metric} năm {year}, {value} {unit.lower()} ({qualifier}).',kind='company')]

        for fact in candidates:
            key=(fact['symbol'],fact['summary'])
            if key in seen:continue
            seen.add(key)
            # Candidate evidence is a digest + location, not copied source prose.
            out.append({**fact,'page':page,'evidence_sha256':sha256(line.encode()).hexdigest(), 'review_state':'unreviewed'})
    return out[:8]

def pdf_detail(raw,row,*,page_hook=None):
    from pypdf import PdfReader
    if len(raw)>MAX_PDF or not raw.startswith(b'%PDF-'):raise ValueError('not bounded PDF')
    reader=PdfReader(BytesIO(raw),strict=False)
    if reader.is_encrypted:raise ValueError('encrypted PDF')
    pages=len(reader.pages)
    if pages>MAX_PAGES:raise ValueError('page limit')
    result={**row,'content_state':'empty','document_type':'pdf','page_count':pages,'text_pages':0,
            'document_sha256':sha256(raw).hexdigest(),'retrieved_at':datetime.now(e.VN).isoformat(),'observations':[],'page_topics':[],**tags(row['title'])}
    # PDF metadata dates are NOT publication dates. Never promote them to morning news.
    result.pop('published_at',None);result.pop('modified_at',None)
    for i,page in enumerate(reader.pages,1):
        text=page.extract_text() or ''
        if len(text)>200_000:raise ValueError('page text limit')
        if len(''.join(text.split()))>=30:result['text_pages']+=1
        result['observations'].extend(observations(text.splitlines(),row['source'],i))
        if page_hook is not None:page_hook(text,i)
        page_tags=tags(text)
        if page_tags['topics'] or page_tags['sectors']:result['page_topics'].append({'page':i,**page_tags})
    result['observations']=result['observations'][:12]
    for key in ('sectors','topics'):
        result[key]=sorted(set(result[key])|{tag for page in result['page_topics'] for tag in page[key]})
    result['content_state']='read' if result['text_pages'] else 'needs_ocr'
    return result


def collect(day,fetcher=e.get_html,pdf_fetcher=pdf_bytes,warehouse=None,*,pdf_reader=pdf_detail,html_reader=None,direct_pdf=False):
    def list_one(pair):
        source,url=pair
        try:
            # e.listing uses its configured base for relative links. Current endpoints share host.
            html=fetcher(source,url)
            rows=e.listing(html,source,base=url)
            if source=='MBS':
                rows=dated_card_links(html,source,url)
            if source=='SSI Research':
                rows=dated_card_links(html,source,url)
                if direct_pdf:
                    try:rows+=dated_card_links(fetcher(source,SSI_MORNING),source,SSI_MORNING)
                    except Exception:pass
                dates_by_url={}
                for r in rows:dates_by_url.setdefault(r['url'],set()).add(r['report_date'])
                rows=list({r['url']:r for r in rows if len(dates_by_url[r['url']])==1}.values())
            diagnostic={}
            if source==e.VPBANKS:
                from morning_note_sources_v1i1 import browser_enabled,browser_html
                diagnostic={'listing_mode':'html','html_bytes':len(html.encode('utf8'))}
                if not rows and fetcher is e.get_html and browser_enabled():
                    try:
                        rendered=browser_html(url)
                        rows=e.listing(rendered,source,base=url)
                        diagnostic.update(listing_mode='public_browser',rendered_bytes=len(rendered.encode('utf8')))
                    except Exception as exc:diagnostic['browser_error']=type(exc).__name__
                if not rows:diagnostic['detail']='No unambiguous report cards; check public page rendering and publication metadata'
            return rows,dict(source=source,state='ok' if rows else 'empty',count=len(rows),**diagnostic)
        except Exception as exc:return [],e.error_status(source,exc)
    rows=[];health=[]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for items,h in pool.map(list_one,SOURCES.items()):rows.extend(items);health.append(h)
    prior=e.eligible_refs(rows,day)
    selected=[];counts={}
    for r in prior:
        limit=3 if r['source']=='TCBS Research' else 2
        if counts.get(r['source'],0)>=limit:continue
        counts[r['source']]=counts.get(r['source'],0)+1;selected.append(r)
    def read(r):
        try:
            if urlsplit(r['url']).path.lower().endswith('.pdf'):return pdf_reader(pdf_fetcher(r['source'],r['url']),r)
            html=fetcher(r['source'],r['url'])
            if html_reader is not None:return html_reader(html,r)
            result=e.detail(html,r)
            result.update(document_type='html',document_sha256=sha256(html.encode()).hexdigest(),**tags(r['title']))
            return result
        except Exception as exc:return {**r,'content_state':e.error_status(r['source'],exc)['state'],'detail':e.error_status(r['source'],exc)['detail'],'observations':[],**tags(r['title'])}
    with ThreadPoolExecutor(max_workers=3) as pool: enriched={r['url']:r for r in pool.map(read,selected)}
    result=[enriched.get(r['url'],{**r,'content_state':'metadata','observations':[],**tags(r['title'])}) for r in prior]
    vp=next((h for h in health if h['source']==e.VPBANKS),None)
    if direct_pdf and vp and vp['state'] in ('ok','empty','error'):
        session=previous_session(day,ROOT/'data'/'index_prices.csv')
        completed={kind for kind,d in (('Morning Brief',day),('Daily Market Recap',session)) if d and any(r['source']==e.VPBANKS and r['report_date']==str(d) and r['content_state']=='read' and (kind.lower() in e.fold(r['title']) or kind.lower().replace(' ','%20') in r['url'].lower()) for r in result)}
        direct,attempts=direct_reports(day,session,pdf_fetcher,pdf_reader,existing=(r['url'] for r in result if r['content_state']=='read'),skip_kinds=completed)
        vp['direct_pdf_attempts']=attempts
        if direct:
            urls={r['url'] for r in direct}
            result=[r for r in result if r['url'] not in urls]+direct
            vp.update(state='ok',count=len({r['url'] for r in rows+direct if r['source']==e.VPBANKS}),detail='Direct PDF: issue date verified; publication time unknown; reference only')
    for h in health:
        relevant=[r for r in result if r['source']==h['source']]
        h.update(eligible_count=len(relevant), detail_read=sum(r['content_state']=='read' for r in relevant), facts_found=sum(len(r['observations']) for r in relevant),
                 pdf_read=sum(r.get('document_type')=='pdf' and r['content_state']=='read' for r in relevant),
                 detail_status=[{'url':r['url'],'state':r['content_state'],'detail':r.get('detail','')} for r in relevant])
    if warehouse is not None:store(warehouse,result)
    return result,health


def store(path,rows):
    """Local-only, versioned metadata and candidate facts; no PDF/body copies."""
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute('CREATE TABLE IF NOT EXISTS reports (url TEXT, revision TEXT, day TEXT, source TEXT, payload TEXT, PRIMARY KEY(url,revision))')
        for r in rows:
            if not e.valid_url(r.get('source'),r.get('url')):continue
            try:day=date.fromisoformat(r['report_date'])
            except (KeyError,ValueError,TypeError):continue
            revision=r.get('document_sha256') or sha256(json.dumps(r,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
            if r.get('extractor_version'):revision+=':'+str(r['extractor_version'])
            if r.get('extractor_revision'):revision+=':'+str(r['extractor_revision'])
            db.execute('INSERT OR IGNORE INTO reports VALUES (?,?,?,?,?)',(r['url'],revision,str(day),r['source'],json.dumps(r,ensure_ascii=False)))


def query(path=WAREHOUSE,*,symbol=None,sector=None,topic=None,source=None,before=None,limit=30):
    """Reusable API for stock/sector/macro modules. Date-only references, not point-in-time proof."""
    if not Path(path).exists():return []
    with closing(sqlite3.connect(path)) as db:
        rows=db.execute('SELECT payload FROM reports ORDER BY day DESC,rowid DESC').fetchall()
    out=[]; latest={}
    for (payload,) in rows:
        r=json.loads(payload);u=r['url']
        old=latest.get(u)
        # Never let a later metadata-only crawl hide an already-read document.
        if old is None or (old.get('content_state')!='read' and r.get('content_state')=='read'):
            latest[u]=r
    for r in latest.values():
        if before and date.fromisoformat(r['report_date'])>=before:continue
        if source and r['source']!=source:continue
        if sector and sector not in r.get('primary_sectors',r.get('sectors',[])):continue
        if topic and topic not in r.get('topics',[]) and not any(x.get('metric')==topic for x in r.get('research_candidates',[])):continue
        if symbol and not (re.search(r'(?<![A-Z0-9])'+re.escape(symbol.upper())+r'(?![A-Z0-9])',r['title']) or any(x.get('symbol')==symbol.upper() for x in r.get('observations',[])+r.get('research_candidates',[]))):continue
        out.append(r)
        if len(out)>=max(1,min(limit,200)):break
    return out


def main():
    p=argparse.ArgumentParser();p.add_argument('--day',type=date.fromisoformat,default=datetime.now(e.VN).date());p.add_argument('--out',type=Path,required=True);p.add_argument('--warehouse',type=Path,default=WAREHOUSE);a=p.parse_args()
    rows,health=collect(a.day,warehouse=a.warehouse)
    a.out.write_text(json.dumps({'note_day':str(a.day),'health':health,'reports':rows,'warehouse':str(a.warehouse),'reference_only':e.REFERENCE_ONLY},ensure_ascii=False,indent=2),encoding='utf-8')
    for h in health:print(h['source'],h['state'],'reports=',h['count'],'read=',h['detail_read'],'pdf=',h['pdf_read'],'facts=',h['facts_found'])
    print('REPORT SAVED:',a.out)
if __name__=='__main__':main()
