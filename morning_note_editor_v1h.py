"""Shared presentation policy for web, image, PDF and copied text.
Original source metadata remains in the snapshot; never promote an unreviewed claim.
"""
import re
import unicodedata
from datetime import date, timedelta
from urllib.parse import urlsplit

PREFIX=re.compile(r'^(?:\s*(?:Góc nhìn từ nguồn tin|Góc nhìn)\s*:\s*)+',re.I)
SUFFIX=re.compile(r'\s*\(Xem bài gốc\)\s*$',re.I)


def clean_text(value):
    s=unicodedata.normalize('NFC',str(value or ''))
    s=PREFIX.sub('',s);s=SUFFIX.sub('',s).strip()
    # Do not complete an incomplete RSS fragment by inventing the rest.
    if s.endswith(('...','…')):
        s=s.rstrip('.… ')
        complete=list(re.finditer(r'[.!?](?:[”\"])?(?=\s+[A-ZÀ-ỸĐ])',s))
        s=s[:complete[-1].end()] if complete else ''
    return ' '.join(s.split())


def clean_story(row):
    from morning_note_v1 import fold
    x=dict(row); original=str(x.get('summary','')); title=str(x.get('title',''))
    x['title']=clean_text(title) or title.rstrip('.… ')
    x['summary']=clean_text(original)
    # Avoid a floating 'hôm nay' in an archived note; no guessed exact event date.
    x['summary']=re.sub(r'^Hôm nay là ngày đầu tiên\b','Trong phiên được đề cập, đây là ngày đầu tiên',x['summary'],flags=re.I)
    x['summary']=re.sub(r'^Hôm nay,\s*','Trong phiên được đề cập, ',x['summary'],flags=re.I)
    # An explicitly conditional lead must remain conditional, not reported as an event.
    if x['summary'] and re.search(r'\b(?:chi can|gia dinh|kich ban)\b',fold(x['summary'])) and not fold(x['summary']).startswith('kich ban'):
        x['summary']='Kịch bản phân tích: '+x['summary']
    return x


def title_without_ticker(row):
    title=str(row.get('title') or '')
    symbol=str(row.get('symbol') or '').strip()
    if not symbol:return title
    # Preserve multiple-issuer headlines such as "CIG, DCL ...".
    rest=re.sub(r'^'+re.escape(symbol)+r'(?:\s*[·:–—-]\s*|\s+)', '', title, count=1, flags=re.I).strip()
    return rest or title


def complete_lead(value, limit=500):
    """Keep a complete sentence from the original RSS lead if compact() lost it."""
    s=PREFIX.sub('',unicodedata.normalize('NFC',str(value or '')))
    s=SUFFIX.sub('',s).strip()
    # End at a real sentence boundary, not punctuation inside numbers or ellipses.
    for match in re.finditer(r'(?<!\.)[.!?](?![.\d])(?:[”\"])?(?=\s+[A-ZÀ-ỸĐ“\"]|$)',s):
        candidate=s[:match.end()].strip()
        if len(candidate)>limit:break
        if len(candidate)>=25 and not re.search(r'(?:\.{3}|…)',candidate):return candidate
    return ''


def company_priority(row):
    from morning_note_v1 import fold
    t=fold(str(row.get('title',''))+' '+str(row.get('summary','')))
    themes=(('loi nhuan','doanh thu','ket qua kinh doanh','bao cao tai chinh','lnst','lntt'),('thue','nghi dinh','chinh sach','quy dinh'),('du an','cong suat','ban giao','khoi cong','hop dong','dong luc','cap phep'),('co tuc','phat hanh','tang von','thau tom','sap nhap','m&a','chuyen san','prime board','standard board'),('co dong','dang ky mua','dang ky ban','khong hoan tat mua','khong hoan tat ban'),('giam san','tang tran','bien dong gia'))
    return next((60-i*10 for i,terms in enumerate(themes) if any(k in t for k in terms)),0)


def useful_summary(row):
    from morning_note_v1 import fold
    body=str(row.get('summary','')).strip()
    if not body or fold(body).startswith(('chua co tom tat','khong tu tao tin','chua co noi dung')):return False
    # Keep short, complete factual leads; don't copy the headline as a filler.
    return len(body.split())>=5 and fold(body).strip('. ')!=fold(str(row.get('title',''))).strip('. ')


def exchange_event(row):
    """One listing-board transition story per edition, even across sections."""
    from morning_note_v1 import fold
    title=fold(str(row.get('title','')))
    return any(w in title for w in ('prime board','standard board','bang chinh','bang tieu chuan','chuyen san','chuyen tu hnx','chuyen sang hose','chuyen sang ho se','hose tiep nhan','hose nhan 299','hnx chuyen sang'))


def topic(row,group):
    from morning_note_v1 import fold
    t=fold(str(row.get('title','')))
    if group in ('macro','company') and exchange_event(row):return 'exchange'
    if group=='world':
        for label,words in [('wall',('pho wall','wall street','chung khoan my','dow jones','nasdaq')),('gold',('gia vang','vang the gioi')),('fed',('fed','lai suat my')),('trade',('thue quan','rao can thuong mai','thuong mai my','chip ai')),('fx',('usd','dxy','dong do la')),('oil',('gia dau','opec'))]:
            if any(w in t for w in words):return label
    if group=='macro':
        for label,words in [('rates',('lai suat lien ngan hang','lai suat qua dem','ty gia trung tam','nhnn')),('policy',('thue vat','nghi dinh','nghi quyet')),('exchange',('chuyen san','chuyen sang','prime board','standard board','chuyen tu hnx')),('fund',('tien gui','quy trai phieu','lai suat tiet kiem'))]:
            if any(w in t for w in words):return label
    return ''


def editorial_score(row,group):
    from morning_note_v1 import fold
    t=fold(str(row.get('title',''))+' '+str(row.get('summary','')))
    if group=='company':return company_priority(row)
    priorities={'world':{'wall':30,'fed':27,'fx':26,'trade':25,'oil':20,'gold':18},'macro':{'rates':32,'policy':31,'exchange':23,'fund':12}}
    score=priorities.get(group,{}).get(topic(row,group),10)
    if group=='macro' and any(w in t for w in ('gdp','cpi','fdi','tin dung','dau tu cong','lam phat')):score+=10
    return score


def display_groups(groups, *, company_limit=4):
    # V1J10J: new ranked company rows retain their seven-slot capacity in previews and archives.
    if any(isinstance(r,dict) and r.get("mn_unified_company") for r in groups.get("company",[])):
        company_limit=max(company_limit,7)
    # Presentation only: preserve immutable snapshot and original metadata.
    from morning_note_editor_v1c import duplicate
    from morning_note_revision_v1j1 import is_profile
    out={k:[] for k in ('world','macro','company')};seen=[]; exchange_seen=False
    for k in out:
        rows=[clean_story(x) for x in groups.get(k,[]) if isinstance(x,dict)]
        rows=[x for x in rows if useful_summary(x) and not (k=='world' and is_profile(x))]
        if not (k=='company' and 'watch' in groups):rows.sort(key=lambda x:editorial_score(x,k),reverse=True)
        topics=set()
        for row in rows:
            tag=topic(row,k)
            if tag=='exchange' and exchange_seen:continue
            if tag in {'gold','fund','exchange'} and tag in topics:continue
            if k=='company' and 'watch' in groups:
                from morning_note_watch_v1j8 import same
                if any(same(row,x) for x in seen):continue
            elif any(duplicate(row['title'],x['title']) or row.get('url') and row.get('url')==x.get('url') for x in seen):continue
            if tag:topics.add(tag)
            if tag=='exchange':exchange_seen=True
            seen.append(row);out[k].append(row)
            if len(out[k])==(company_limit if k=='company' else 4):break
    from morning_note_watch_v1j8 import preserve
    return preserve(groups,out)


def lead_kpi(row):
    """Only explicitly paired financial metric + percentage. No inferred growth.
    A period/status label is carried from the same text, not assumed.
    """
    body=str(row.get('summary','')); title=str(row.get('title',''))
    # Keep qualifiers on preliminary/forecast targets, and don't confuse CĐTS with LNST.
    from morning_note_v1 import fold
    full=title+' '+body
    metric=r'(lợi nhuận trước thuế|LNTT|lợi nhuận sau thuế|LNST|doanh thu)'
    # Only clear financial metrics followed by directional verbs and percentages.
    m=re.search(metric+r'\s*(?:(?:ước|sơ bộ|dự kiến|dự báo|năm|quý|cả năm|20\d{2}|Q[1-4]|[1-4]/20\d{2})\s*){0,5}(tăng|giảm|[+−-])\s*(\d+(?:[.,]\d+)?\s*%)',full,re.I)
    if not m:
        if re.search(r'\b(?:neu|gia dinh|kich ban|co the|ky vong)\b',fold(full)):return None
        # Explicit share registration, not executed purchase.
        reg=re.search(r'đăng ký mua(?: thêm)?\s+(\d+(?:[.,]\d+)?\s*(?:triệu|nghìn|tỷ)?)\s+cổ phiếu',full,re.I)
        if reg:return reg[1].strip(),'Cổ phiếu đăng ký mua'
        return None
    if re.search(r'(?:trước|sau) lợi ích|CĐTS|cổ đông thiểu số',full,re.I):return None
    if re.search(r'(?:vượt|so với)\s*kế hoạch',full[m.end():m.end()+35],re.I):return None
    name={'loi nhuan truoc thue':'LNTT','lntt':'LNTT','loi nhuan sau thue':'LNST','lnst':'LNST','doanh thu':'Doanh thu'}[fold(m[1])]
    context=fold(full)
    if re.search(r'\b(?:neu|gia dinh|kich ban|co the|ky vong)\b',context):return None
    status='Sơ bộ' if 'so bo' in context else 'Dự báo' if 'du bao' in context else 'Ước tính' if any(x in context for x in ('uoc','du kien')) else 'Kết quả công bố' if 'cong bo' in context else 'Theo thông tin công bố'
    years=set(re.findall(r'\b20\d{2}\b',full)); period=(' · '+next(iter(years))) if len(years)==1 else ''
    return name+' '+('+' if m[2].lower() in ('tăng','+') else '−')+m[3].replace(' ',''),status+period


def lead_heading(row):
    """Hide only a headline that is entirely the already displayed KPI.

    Keep distinct headlines (including comparison basis and other context).
    """
    from morning_note_v1 import fold
    title=str(row.get('title',''))
    t=fold(title).strip(' .')
    code=fold(str(row.get('symbol','')))
    if code:t=re.sub(r'^'+re.escape(code)+r'\s*[:·–-]\s*','',t)
    if re.search(r'dang ky mua(?: them)?\s+\d+(?:[.,]\d+)?\s*(?:trieu|nghin|ty)?\s+co phieu',t):
        # Keep issuer and context in the summary; the metric already states the event.
        return '' if re.search(r'dang ky mua(?: them)?\s+\d+(?:[.,]\d+)?\s*(?:trieu|nghin|ty)?\s+co phieu',fold(str(row.get('summary','')))) else title
    simple=r'(?:loi nhuan truoc thue|lntt|loi nhuan sau thue|lnst|doanh thu)\s*(?:(?:uoc|so bo|du kien|du bao|nam|quy|ca nam|20\d{2}|q[1-4]|[1-4]/20\d{2})\s*){0,5}(?:tang|giam|[+−-])\s*\d+(?:[.,]\d+)?\s*%'
    # A quarter or comparison-basis label is not carried by every KPI renderer.
    if re.search(r'\b(?:quy|q[1-4])\b|[1-4]/20\d{2}',t):return title
    return '' if re.fullmatch(simple,t) else title


def source_name(value):
    s=str(value or '').strip(); low=s.casefold()
    for needles,name in [(('yahoo finance',),'Yahoo Finance'),(('vtc news','vtcnews'),'VTC News'),(('tin24h',),'Tin24h'),(('cafef',),'CafeF'),(('vietstock',),'Vietstock'),(('vneconomy',),'VnEconomy'),(('vnexpress',),'VnExpress'),(('cafebiz',),'CafeBiz'),(('tcbs',),'TCBS'),(('vietcap',),'Vietcap'),(('ssi',),'SSI'),(('mbs',),'MBS'),(('hose',),'HOSE'),(('min','index_prices.csv'),'Kho MIN')]:
        if any(n in low for n in needles):return name
    if 'người quan sát' in low or 'nguoiquansat' in low:return 'Người Quan Sát'
    if s.startswith(('https://','http://')):s=urlsplit(s).hostname or ''
    return s.split(' · ')[0].strip()[:80]


def source_line(quotes,facts,groups):
    vals=[q.get('source','') for q in quotes.values() if q.get('price') is not None]
    vals.extend(src for _,val,src in facts if val and src)
    vals.extend(x.get('source','') for k in ('world','macro','company') for x in groups.get(k,[]))
    from morning_note_watch_v1j8 import watch_rows
    vals.extend(x.get('source','') for x in watch_rows(groups))
    names=list(dict.fromkeys(name for x in vals for name in ([source_name(x),'Tin24h'] if 'tin24h' in str(x).casefold() and 'vtc news' in str(x).casefold() else [source_name(x)]) if name))
    return 'Nguồn: '+(', '.join(names) if names else 'Chưa có dữ liệu nguồn')+'.'


def cautions(day,quotes,session,facts):
    notes=[]
    if session:
        days={str(q.get('day')) for code,q in quotes.items() if code not in ('VNINDEX','VN30') and q.get('price') is not None and q.get('day')}
        if days and days!={str(session)}:notes.append('Chỉ số quốc tế theo phiên: '+', '.join(sorted(days))+'.')
    if any('chi tiết chưa khớp tổng' in str(s) for _,_,s in facts):notes.append('Khối ngoại: tổng và chi tiết chưa đối soát khớp.')
    if any(k=='Đối chiếu tổng GTGD' for k,_,_ in facts):notes.append('Tổng GTGD giữa các nguồn có chênh lệch; sử dụng đồng nhất nguồn có cơ cấu.')
    if any(k=='GT khớp lệnh HOSE' and 'Người Quan Sát' in str(s) for k,_,s in facts):notes.append('Thanh khoản theo bảng thống kê VN-Index; chưa phải xác nhận trực tiếp từ HOSE.')
    if str(session)=='2026-12-28' and any(k.startswith('Khớp lệnh so') for k,_,_ in facts):notes.append('Phiên chuyển sàn; phạm vi giao dịch thay đổi so với phiên trước.')
    if any(k=='Độ rộng' and 'Lệch' in str(v) for k,v,_ in facts):notes.append('Độ rộng chưa sử dụng do lệch nguồn.')
    return ' '.join(notes)


def public_cautions(day,quotes,session,facts):
    """Compact reader-facing caveats; full diagnostics stay in the data panel."""
    notes=[]
    try:
        expected=day-timedelta(days=1)
        while expected.weekday()>=5:expected-=timedelta(days=1)
        if session is None:notes.append('Chưa có phiên VN xác minh.')
        elif str(session)!=str(expected):notes.append('Phiên VN có thể cũ hoặc nghỉ lễ; cần đối chiếu.')
    except (TypeError,AttributeError):pass
    if any(quotes.get(code,{}).get('price') is None for code in ('VNINDEX','VN30','^DJI','^GSPC','^IXIC','DX-Y.NYB','GC=F')):
        notes.append('Thiếu chỉ số.')
    detail=cautions(day,quotes,session,facts)
    if 'Chỉ số quốc tế theo phiên:' in detail:notes.append('Phiên quốc tế khác phiên VN.')
    if 'chưa đối soát' in detail:notes.append('Khối ngoại chưa đối soát.')
    if 'chênh lệch' in detail or 'chưa phải xác nhận trực tiếp' in detail:notes.append('Thanh khoản còn chênh nguồn hoặc chưa xác nhận HOSE.')
    if 'Phiên chuyển sàn' in detail:notes.append('So sánh thanh khoản khác phạm vi do chuyển sàn.')
    if 'Độ rộng chưa sử dụng' in detail:notes.append('Độ rộng thiếu xác minh.')
    return ' '.join(notes)


def draft_notice(status=''):
    # Internal review status stays in the surrounding UI and archive, not the contact strip.
    from morning_note_editions_v1j7 import state_of,OFFICIAL,REVIEW,REVISED,REBUILT,marker
    state=state_of(status)
    if state==OFFICIAL and marker(OFFICIAL) in status:
        return ('Bản phục dựng đã xác nhận lại. ' if 'phục dựng lịch sử' in status else '')+'Nội dung tham khảo, không phải khuyến nghị đầu tư.'
    if state==REVISED:return 'Nội dung tham khảo, không phải khuyến nghị đầu tư.'
    if state in (REVIEW,REBUILT):return state+' – chưa chốt, không phát hành. Nội dung tham khảo, không phải khuyến nghị đầu tư.'
    if 'Bản nháp V1J4' in str(status):return 'BẢN NHÁP – chưa chốt, không phát hành. '+('Chỉ số quốc tế tạm tính. ' if ' · evening · ' in status else '')+'Nội dung tham khảo, không phải khuyến nghị đầu tư.'
    prefix='Bản phục dựng lịch sử, có thể thiếu tin. ' if 'phục dựng' in str(status).casefold() else ''
    if 'bản xem chưa chốt' in str(status).casefold():prefix+='Bản xem chưa chốt; giá theo lần truy xuất. '
    capture=re.search(r'giá ngày lấy lúc (\d{2}:\d{2}) GMT\+7',str(status))
    if capture:prefix+='Giá ngày ghi nhận lúc '+capture[1]+' GMT+7. '
    late=re.search(r'V1J3 · chốt tự động lúc (\d{2}:\d{2}) GMT\+7',str(status))
    if late and late[1]>'07:30':prefix+='Chốt lúc '+late[1]+' GMT+7. '
    return prefix+'Nội dung tham khảo, không phải khuyến nghị đầu tư.'


def public_backfill(groups, day, cutoff, root=None):
    """Explicit dated public-source supplements; never import into other dates."""
    from pathlib import Path
    from datetime import datetime
    from morning_note_v1 import ROOT, read_json
    from stock_news_v3184 import canonical_url
    doc=read_json(Path(root or ROOT/'data'/'min_morning_note')/'editorial_backfill_v1h3'/(str(day)+'.json'))
    if doc.get('date')!=str(day):return groups,False
    out={k:list(groups.get(k,[])) for k in ('world','macro','company')};used=False
    for k in out:
        rows=doc.get(k,[])
        if not isinstance(rows,list):continue
        for row in rows:
            if not isinstance(row,dict) or not row.get('source') or not canonical_url(row.get('url')) or not useful_summary(row):continue
            try:at=datetime.fromisoformat(row['published_at'])
            except (ValueError,TypeError,KeyError):continue
            if at.tzinfo is None or at>cutoff or (cutoff-at).total_seconds()>48*3600:continue
            out[k].insert(0,dict(row));used=True
    return display_groups(out),used
