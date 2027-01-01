"""Morning-only RSS adapter. Explicit offsets, conservative topic ranking, no LLM claims."""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.request import Request, urlopen
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET
import re

VN = timezone(timedelta(hours=7))
WORLD = ('pho wall','wall street','dow jones','nasdaq','s&p 500','chung khoan my','chung khoan chau au','fed','ecb','boj','trung quoc','hoa ky','my','nhat ban','chau au','opec','toan cau','quoc te')
WORLD_FIN = ('chung khoan','co phieu','lai suat','lam phat','gia dau','gia vang','usd','dxy','ty gia','loi suat','trai phieu','thue quan','ban dan','chip','dat hiem','gdp','chinh sach tien te','thuong mai','fed','dow jones','nasdaq','s&p 500','pho wall','wall street','opec')
MACRO = ('lai suat','ty gia','tin dung','lam phat','thue vat','thue quan','gdp','ngan hang nha nuoc','nhnn','dau tu cong','ngan sach','fdi','xuat nhap khau','xuat khau','nhap khau','chinh sach tien te','thanh khoan lien ngan hang','nghi dinh','nghi quyet','chuyen san','nang hang','prime board','standard board','hose','hnx')
CORP = ('loi nhuan','doanh thu','co tuc','phat hanh','mua lai','bao cao tai chinh','ket qua kinh doanh','du an','hop dong','co phieu','co dong','giao dich','von dieu le','dau tu','thau tom','niem yet','mua','ban','giam san','tang tran')
NOISE = ('hop mu','do choi','giai tri','showbiz','tu vi','bong da','doc gi truoc gio','diem tin sang','tin nong hom nay')


def parse_rss(payload, source):
    from morning_note_v1 import plain
    out=[]
    for it in ET.fromstring(payload).iter('item'):
        try:
            dt=parsedate_to_datetime(it.findtext('pubDate') or '')
            if dt.tzinfo is None:continue # never guess an unspecified zone
            dt=dt.astimezone(VN)
        except (TypeError, ValueError, OverflowError):continue
        title=plain(it.findtext('title'))
        if title:
            desc=plain(it.findtext('description'))
            # Keep full first sentences for editorial recovery; mark actual truncation.
            if len(desc)>1600:desc=desc[:1600].rsplit(' ',1)[0]+'…'
            out.append(dict(title=title,desc=desc,link=(it.findtext('link') or '').strip(),date=dt,source=source))
    return out


def fetch(feeds=None,timeout=8):
    from news_feed import _feeds
    feeds=list(feeds or _feeds())
    def one(url):
        host=urlsplit(url).hostname or 'RSS'
        try:
            with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=timeout) as response:
                payload=response.read(2_000_001)
            if len(payload)>2_000_000:raise ValueError('RSS too large')
            return parse_rss(payload,host),None
        except Exception as exc:return [],f'{host}: {type(exc).__name__}'
    items=[];errors=[];ok=0
    with ThreadPoolExecutor(max_workers=min(8,max(1,len(feeds)))) as ex:
        for rows,err in ex.map(one,feeds):
            if err:errors.append(err)
            else:ok+=1;items.extend(rows)
    return items,errors,ok,len(feeds)


def rank(items,cutoff,codes,*,limit=4):
    from morning_note_v1 import plain,fold
    from morning_note_editor_v1c import duplicate, compact
    from morning_note_editor_v1h import clean_story,company_priority,complete_lead,useful_summary,topic,editorial_score
    from morning_note_editor_v1d import company_name_hits
    from morning_note_revision_v1j1 import is_profile
    from stock_news_v3184 import select_news,canonical_url
    from news_feed import codes_regex,match_codes
    # Only explicit offsets enter this module, even when a caller supplies raw rows.
    from datetime import datetime
    safe=[]
    for x in items:
        if not isinstance(x,dict):continue
        try:dt=datetime.fromisoformat(str(x.get('date')).replace('Z','+00:00'))
        except (ValueError,TypeError):continue
        if dt.tzinfo is None:continue
        safe.append({**x,'date':dt.astimezone(VN)})
    lookup={canonical_url(x.get('link')):plain(x.get('desc')) for x in safe}
    groups={k:[] for k in ('world','macro','company')}; rx=codes_regex(codes)
    def count(text,terms):return sum(bool(re.search(r'(?<!\w)'+re.escape(t)+r'(?!\w)',text)) for t in terms)
    from morning_note_v1i import news_hours
    from morning_note_unified_v1j10j import active as unified_active
    for row in select_news(safe,30 if unified_active(cutoff) else 7,cutoff):
        if row['date']<cutoff-timedelta(hours=max(48,news_hours('company',cutoff))):continue
        title=fold(row['title']); desc=lookup.get(row['link'],''); full=title+' '+fold(desc)
        if count(title,NOISE):continue
        from morning_note_quality_v1j10g import compatible
        if not compatible(row['title'],desc):continue
        hits=match_codes({'title':row['title'],'desc':''},rx,codes)
        if not hits:
            # Only explicit ticker attribution in the lead, not arbitrary uppercase words.
            hits=[c for pair in re.findall(r'(?i:cổ phiếu|mã|CK)\s+([A-Z]{3,5})\b|\(([A-Z]{3,5})\)',desc) for c in pair if c in codes]
        named=company_name_hits(row['title'])
        hits=list(dict.fromkeys(hits+[c for c in named if c in codes]))
        # Common uppercase macro abbreviations must not become stock tickers.
        hits=[h for h in hits if h not in {'GDP','FDI','USD','VND','FED','VAT','CPI','HOSE','HNX','ETF','DXY'}]
        w=count(title,WORLD); wf=count(title,WORLD_FIN); mac=count(title,MACRO); corp=count(title,CORP)
        if (hits or named) and (corp or count(title,('prime board','standard board','chuyen san','von hoa'))):group='company';score=6+corp*2
        elif (w and (wf or count(full,WORLD_FIN)>=2)) or (count(title,('usd','dxy','gia vang the gioi','gia dau the gioi')) and not count(title,('viet nam','nhnn','ngan hang nha nuoc','ty gia trung tam','lien ngan hang','trong nuoc'))):group='world';score=4+w+wf*2
        elif mac:group='macro';score=4+mac*3+3*count(title,('lai suat','ty gia','tin dung','thue vat','nhnn','ngan hang nha nuoc','gdp','fdi','dau tu cong'))
        else:continue
        from morning_note_editorial_v1j4 import domestic_topic
        if group=='world' and domestic_topic({**row,'summary':desc}):group='macro';score=4+mac*3+10
        if group=='world' and is_profile(row):continue
        if group=='macro' and not mac and not domestic_topic({**row,'summary':desc}):continue
        from morning_note_v1i import news_hours
        if row['date']<cutoff-timedelta(hours=news_hours(group,cutoff)):continue
        # A local market intraday story is not domestic macro simply because it mentions HOSE.
        if group=='macro' and count(title,('phien sang','phien chieu','co phieu','dao chieu','giam san','tang tran')) and mac==count(title,('hose','hnx')):continue
        # Compact only after choosing the event representative; keep original lead for ranking.
        from morning_note_quality_v1j10g import company_weight
        if group=='company':
            score+=company_weight({'title':row['title'],'summary':desc})
            from morning_note_investment_v1j10h import active,evaluate
            if active(cutoff):
                quality=evaluate(dict(title=row['title'],summary=desc,url=row['link'],source=row['source'],published_at=row['date'].isoformat()),cutoff,hours=max(48,news_hours('company',cutoff)))
                if not quality['eligible']:continue
                # Research priority dominates keyword density and newest-first order.
                score=quality['score']*10+quality['source_tier']
        groups[group].append((score,row['date'],dict(title=row['title'],summary=desc,url=row['link'],source=row['source'],published_at=row['date'].isoformat(),symbol=hits[0] if group=='company' and hits else '')))
    out={}; seen=[]; exchange_seen=False
    for k,rows in groups.items():
        selected=[];topics=set()
        for _,_,x in sorted(rows,key=lambda z:(z[0]+editorial_score(z[2],k),z[1]),reverse=True):
            if any(duplicate(x['title'],t) for t in seen):continue
            edited=clean_story(compact(x))
            if not edited['summary']:
                # Recover a complete lead from the uncropped RSS text, not a fabricated claim.
                lead=complete_lead(x.get('summary',''))
                if lead:edited=clean_story({**edited,'summary':lead})
            if not useful_summary(edited) or not compatible(edited['title'],edited['summary']):continue
            tag=topic(edited,k)
            if tag=='exchange' and exchange_seen:continue
            if tag in {'gold','fund','exchange'} and tag in topics:continue
            if tag:topics.add(tag)
            if tag=='exchange':exchange_seen=True
            if k=='company':
                from morning_note_investment_v1j10h import active,annotate
                if active(cutoff):edited=annotate(edited,cutoff,hours=max(48,news_hours('company',cutoff)),add_note=True)
                if unified_active(cutoff):edited['mn_unified_company']=True
            seen.append(x['title']);selected.append(edited)
            if len(selected)>=limit:break
        out[k]=selected
    return out
