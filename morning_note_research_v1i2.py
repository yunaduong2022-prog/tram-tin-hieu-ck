"""Public research fallback: exact issue PDFs, date proof, no publication-time inference."""
from datetime import date, datetime, timedelta
from urllib.parse import urljoin, urlsplit, quote
from urllib.error import HTTPError
from io import BytesIO
import csv, re
from pathlib import Path

VP='VPBankS Research'
ROOT='https://s3.vpbanks.com.vn/vpbanks/trung-tam-phan-tich/'
SSI='https://research.ssi.com.vn/bao-cao-ssi-ban-tin-thi-truong-42'
SSI_MORNING='https://research.ssi.com.vn/bao-cao-ssi-ban-tin-sang-41'
MBS='https://www.mbs.com.vn/bao-cao-chien-luoc-thi-truong/'

def previous_session(day,path):
    found=set()
    try:
        with Path(path).open(encoding='utf-8-sig',newline='') as fp:
            for row in csv.DictReader(fp):
                if str(row.get('Mã','')).upper().replace('-','')!='VNINDEX':continue
                try:d=datetime.strptime(row['Ngày'],'%d/%m/%Y').date()
                except (KeyError,ValueError):continue
                if day-timedelta(days=7)<=d<day:found.add(d)
    except OSError:return None
    # Match the existing Morning Note conservative EOD gate. Missing previous
    # weekday can mean stale data or a holiday; do not substitute another session.
    expected=day-timedelta(days=1)
    while expected.weekday()>=5:expected-=timedelta(days=1)
    return expected if expected in found else None

def targets(day,session):
    """At most three requests based on observed public filename conventions."""
    yield 'Morning Brief',day,ROOT+quote('Morning Brief/Morning brief_'+day.strftime('%Y.%m.%d')+'.pdf')
    yield 'Morning Brief',day,ROOT+quote('Morning Brief/Morning brief_'+day.strftime('%d.%m.%Y')+'.pdf')
    if session and day-timedelta(days=7)<=session<day:
        yield 'Daily Market Recap',session,ROOT+quote('Daily recap/Daily Market Recap '+session.strftime('%d.%m.%Y')+'.pdf')

DATE_LINE=re.compile(r'(\d{1,2})[/.\-](\d{1,2})[/.\-](20\d{2})')
ISO_LINE=re.compile(r'(20\d{2})[/.\-](\d{1,2})[/.\-](\d{1,2})')

def cover_date(raw,kind):
    from pypdf import PdfReader
    if len(raw)>15_000_000 or not raw.startswith(b'%PDF-'):raise ValueError('not bounded PDF')
    reader=PdfReader(BytesIO(raw),strict=False)
    if reader.is_encrypted or not 1<=len(reader.pages)<=60:raise ValueError('unsupported PDF')
    text=reader.pages[0].extract_text() or ''
    if len(text)>200000:raise ValueError('page text limit')
    compact=re.sub(r'\s+','',text).lower()
    if re.sub(r'\s+','',kind).lower() not in compact or 'vpbanks' not in compact:raise ValueError('report identity missing')
    dates=set()
    for line in text.splitlines():
        s=re.sub(r'\s+','',line).lower().strip(' :|')
        s=re.sub(r'^(?:ngày|date|morningbrief|dailymarketrecap|vpbanks\|marketstrategy|vpbanksecurities\|marketstrategy)[:|\-]*','',s)
        m=DATE_LINE.fullmatch(s);iso=ISO_LINE.fullmatch(s)
        try:
            if m:dates.add(date(int(m[3]),int(m[2]),int(m[1])))
            elif iso:dates.add(date(int(iso[1]),int(iso[2]),int(iso[3])))
        except ValueError:pass
    if len(dates)!=1:raise ValueError('cover issue date missing or ambiguous')
    return next(iter(dates))

def direct_reports(day,session,pdf_fetcher,pdf_reader,existing=(),skip_kinds=()):
    from morning_note_research_v1e import error_status,vp_url
    found=[];attempts=[];completed=set(skip_kinds);existing=set(existing)
    for kind,expected,url in targets(day,session):
        if kind in completed or url in existing or not vp_url(url):continue
        try:
            raw=pdf_fetcher(VP,url)
            if cover_date(raw,kind)!=expected:raise ValueError('cover issue date mismatch')
            row=dict(source=VP,title=f'VPBankS {kind} {expected:%d/%m/%Y}',url=url,report_date=str(expected),discovery='direct_pdf',issue_date_verified=True,publication_time_status='unknown',reference_only=True)
            item=pdf_reader(raw,row)
            if item.get('content_state')!='read':raise ValueError('PDF not readable')
            found.append(item);completed.add(kind)
            attempts.append(dict(url=url,state='read',report_date=str(expected),publication_time_status='unknown'))
        except Exception as exc:
            attempts.append(dict(url=url,state=error_status(VP,exc)['state'],detail=str(exc)[:160] if isinstance(exc,ValueError) else error_status(VP,exc)['detail']))
            if isinstance(exc,HTTPError) and exc.code in (401,403,429):break
    return found,attempts

def dated_card_links(html,source,base):
    """Strict card-scoped public metadata. No login or paywall bypass."""
    import morning_note_research_v1e as e
    from morning_note_research_v1d import Tree
    tree=Tree();tree.feed(html);out={};ambiguous=set()
    for a in tree.root.nodes():
        if a.tag!='a':continue
        url=urljoin(base,a.attrs.get('href',''))
        if not e.valid_url(source,url) or url.rstrip('/')==base.rstrip('/') or urlsplit(url).path in ('','/'):continue
        n=a
        for _ in range(4):
            if not n or n.tag in ('','html','body','main','section','nav'):break
            text=n.text();dates=e.vp_dates(text)
            headings=[x.text() for x in n.nodes() if x.tag in ('h2','h3','h4','h5') and x.text()]
            title=a.text() if len(a.text())>=15 else (headings[0] if len(headings)==1 else '')
            if not title:title=next((x.attrs.get('alt','') for x in a.nodes() if x.tag=='img'),'')
            links={urljoin(base,x.attrs.get('href','')) for x in n.nodes() if x.tag=='a' and e.valid_url(source,urljoin(base,x.attrs.get('href','')))}
            if len(dates)>1 or len(links)>1:break
            if len(dates)==1 and 15<=len(title)<=350 and any(k in e.fold(title) for k in ('ban tin sang','ban tin thi truong','chien luoc thi truong','nhan dinh thi truong','bao cao kinh te vi mo')):
                d=next(iter(dates))
                if url in out and out[url]['report_date']!=str(d):ambiguous.add(url)
                else:out[url]=dict(source=source,title=title,url=url,report_date=str(d))
                break
            n=n.parent
    return sorted((r for u,r in out.items() if u not in ambiguous),key=lambda r:r['report_date'],reverse=True)
