"""Read-only fallback sources. Aggregate references are never reconciled ledgers."""
from datetime import date
from decimal import Decimal
from pathlib import Path
from urllib.request import Request, build_opener
from urllib.parse import urlsplit
import json, re, os
from morning_note_research_v1e import SameHost, fold
from morning_note_research_v1d import Tree

SERIES='https://dulieukinhte.com/du-lieu-dong/mua-ban-rong-khoi-ngoai-hose-36787'
STOCKBIZ='https://web.stockbiz.vn/IndicesStats.aspx'
REF_SOURCE='Dữ Liệu Kinh Tế / Stockbiz (tham khảo)'

def get_public(url):
    if url not in (SERIES,STOCKBIZ):raise ValueError('unapproved URL')
    with build_opener(SameHost()).open(Request(url,headers={'User-Agent':'MIN Morning Note reader/1.0','Accept':'text/html'}),timeout=10) as r:
        if r.headers.get_content_type()!='text/html':raise ValueError('not HTML')
        raw=r.read(4_000_001)
        if len(raw)>4_000_000:raise ValueError('too large')
        return raw.decode(r.headers.get_content_charset() or 'utf8')

def table_rows(html):
    t=Tree();t.feed(html)
    for table in t.root.nodes():
        if table.tag=='table':
            yield [[c.text() for c in tr.parts if getattr(c,'tag',None) in ('th','td')] for tr in table.nodes() if tr.tag=='tr']

def vn_decimal(text):
    if not re.fullmatch(r'-?\d+(?:\.\d{3})*(?:,\d+)?',text):raise ValueError('unknown numeric format')
    return Decimal(text.replace('.','').replace(',','.'))

def parse_series(html,day):
    d=date.fromisoformat(str(day)).strftime('%d-%m-%Y'); values=[]
    tree=Tree();tree.feed(html); page=fold(tree.root.text())
    if not re.search(r'mua ban rong khoi ngoai hose',page) or not re.search(r'\bty\b',page):return None
    for rows in table_rows(html):
        for i,header in enumerate(rows):
            if header and fold(header[0])=='chi tieu' and header.count(d)==1:
                idx=header.index(d)
                for row in rows[i+1:]:
                    if len(row)==len(header) and fold(row[0])=='mua/ban rong hose':
                        try:values.append(vn_decimal(row[idx]))
                        except ValueError:return None
    return values[0] if len(values)==1 and abs(values[0])<=100000 else None

def parse_stockbiz(html,day):
    d=date.fromisoformat(str(day)).strftime('%d/%m/%Y'); values=[]
    for rows in table_rows(html):
        for i,header in enumerate(rows):
            h=[fold(x) for x in header]
            required=['ngay','vn-index','gia tri nn mua','gia tri nn ban']
            if not all(h.count(k)==1 for k in required):continue
            di,ci,bi,si=(h.index(k) for k in required)
            for row in rows[i+1:]:
                if len(row)!=len(h) or row[di]!=d:continue
                try:
                    a,z=[vn_decimal(re.fullmatch(r'([\d.,]+)\s+ty',fold(row[j])).group(1)) for j in (bi,si)]
                    close=vn_decimal(row[ci]) if ',' in row[ci] else Decimal(row[ci])
                    if a>=0 and z>=0 and close>0:values.append((a-z,close))
                except (AttributeError,ValueError,ArithmeticError):return None
    return values[0] if len(values)==1 else None

def crosschecked(day,close,fetcher=get_public):
    """Require two same-date sources and matching VNINDEX close. Return net only."""
    a=parse_series(fetcher(SERIES),day); b=parse_stockbiz(fetcher(STOCKBIZ),day)
    if a is None or b is None:raise ValueError('public table missing or unrecognized')
    if abs(b[1]-Decimal(str(close)))>Decimal('0.02') or abs(a-b[0])>Decimal('1'):return None
    return dict(net=int(a*10**9),source=REF_SOURCE,detail_reconciled=False,reference_only=True)

def reference(day,root,*,allow_fetch=False,close=None):
    if allow_fetch and close is not None:
        try:
            row=crosschecked(day,close)
            return row  # explicit parse or cross-source disagreement: do not mask it with a snapshot
        except Exception:pass
    try:
        doc=json.loads((Path(root)/'min_morning_note'/'foreign_reference_v1i1'/f'{day}.json').read_text(encoding='utf8'))
        if doc['session']!=str(day) or doc['market']!='HOSE' or doc['unit']!='VND' or doc['review_state']!='reference_only':return None
        if doc['sources']!=[SERIES,STOCKBIZ] or type(doc['net']) is not int or type(doc['crosscheck_net']) is not int or abs(doc['net']-doc['crosscheck_net'])>10**9:return None
        if close is not None and abs(Decimal(str(close))-Decimal(str(doc['close'])))>Decimal('0.02'):return None
        return dict(net=doc['net'],source=REF_SOURCE,detail_reconciled=False,reference_only=True)
    except (OSError,ValueError,TypeError,KeyError,ArithmeticError):return None

def browser_html(url,*,timeout=12000):
    """Opt-in public JS render, anonymous context, no auth or challenge bypass."""
    from morning_note_research_v1e import VPBANKS_BASE,vp_url
    if url!=VPBANKS_BASE and not vp_url(url):raise ValueError('unapproved VPBankS URL')
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        try:
            context=browser.new_context(accept_downloads=False)
            page=context.new_page()
            response=page.goto(url,wait_until='domcontentloaded',timeout=timeout)
            if response is None or response.status>=400:raise ValueError('VPBankS public page unavailable')
            if urlsplit(page.url).hostname not in ('www.vpbanks.com.vn','vpbanks.com.vn') or urlsplit(page.url).scheme!='https':raise ValueError('redirect refused')
            try:page.wait_for_function("""() => [...document.querySelectorAll('a')].some(a => /\\/trung-tam-phan-tich\\/.+/.test(a.getAttribute('href')||'') && a.innerText.trim()) && /Morning Brief|Daily Market Recap|Bản tin sáng/i.test(document.body.innerText)""",timeout=timeout)
            except Exception:pass
            html=page.content()
            if len(html.encode('utf8'))>4_000_000:raise ValueError('rendered page too large')
            return html
        finally:browser.close()

def browser_enabled():return os.getenv('MIN_MN_VP_BROWSER','').lower()=='true'
