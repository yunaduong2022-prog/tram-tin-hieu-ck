"""Conservative editorial helpers: retain source facts, no invented conclusions.
Optional AI rewrites only in the trusted publisher when explicitly configured.
"""
import re
from html import escape
from collections import Counter

# Entity + event rules, not a blanket merge of all stories about the same entity.
EVENTS = (
    ('trump_fed_cut', ('trump','fed'), ('giam lai suat','cat giam lai suat','ha lai suat','ha lai','noi long'), ()),
    ('china_us_trade_probe', ('trung quoc','my'), ('dieu tra','rao can thuong mai'), ()),
    ('us_market_down', (), ('pho wall','chung khoan my','wall street','dow jones','nasdaq'), ('giam diem','mat diem','di xuong','bi ban','lao doc')),
    ('vn_exchange_transfer', (), ('chuyen san','chuyen sang hose','chuyen tu hnx','hop nhat hai san'), ('hose','hnx','san')),
)
STOP=set('ong ba tong thong lai da dang se cua ve cho trong va voi cac nhung mot tu den tren khi nay thi duoc bi nhung tiep tuc'.split())
NUM=re.compile(r'(?<!\w)[+-]?\d+(?:[.,:/–-]\d+)*(?:\s?%)?')
HIGHLIGHT=re.compile(r'(?<!\w)[+-]?\d+(?:[.,:/–-]\d+)*(?:\s*(?:%|tỷ\s+(?:đồng|USD)|triệu\s+(?:đồng|USD|cổ phiếu|tấn)|tỷ|triệu|điểm|USD|đồng))?',re.I)


def event_key(title):
    from morning_note_v1 import fold
    t=fold(title)
    for key,all_terms,any_terms,extra in EVENTS:
        if all(x in t for x in all_terms) and any(x in t for x in any_terms) and (not extra or any(x in t for x in extra)):
            return key
    return ''


def duplicate(a,b):
    from morning_note_v1 import fold
    ka,kb=event_key(a),event_key(b)
    if ka and ka==kb:return True
    ta,tb=(set(re.findall(r'\w+',fold(t)))-STOP for t in (a,b))
    if not ta or not tb:return False
    # Avoid merging vague short headlines merely because of one shared word.
    return len(ta&tb)>=4 and (len(ta&tb)/len(ta|tb)>=.58 or len(ta&tb)/min(len(ta),len(tb))>=.82)


def compact(row):
    """Extractive shortening; never invent facts or complete a truncated sentence."""
    from morning_note_v1 import plain,fold
    x=dict(row); title=plain(x.get('title','')); body=plain(x.get('summary',''))
    title=re.sub(r'^(?:Tin nóng|Điểm tin|Cập nhật)\s*[:–-]\s*','',title,flags=re.I)
    # Remove a known attribution prefix without dropping the actual event.
    title=re.sub(r'^Tổng thống Trump lại ', 'Ông Trump ',title,flags=re.I)
    title=re.sub(r'^Ông Trump lại ', 'Ông Trump ',title,flags=re.I)
    if len(title)>112:
        # Only break at an editorial separator; don't cut a numeric claim in half.
        parts=re.split(r'\s*:\s+|\s+[–—]\s+',title,maxsplit=1)
        if len(parts)>1 and 35<=len(parts[0])<=100:
            # Preserve the omitted detail in the summary if it wasn't already there.
            tail=parts[1].strip(); title=parts[0].strip()
            if fold(tail) not in fold(body): body=(tail+'. '+body).strip()
    sentences=re.split(r'(?<=[.!?])\s+(?=[A-ZÀ-ỸĐ“\"])',body)
    selected=[]
    for s in sentences:
        if not s.strip():continue
        if len(' '.join(selected+[s]))>260 and selected:break
        selected.append(s)
        if len(selected)>=2:break
    summary=' '.join(selected).strip()
    if len(summary)>330:
        # Prefer a complete clause if present, otherwise retain explicit ellipsis.
        end=max(summary.rfind('; ',0,300),summary.rfind('. ',0,300))
        summary=summary[:end+1] if end>=120 else summary[:310].rsplit(' ',1)[0]+'…'
    x.update(title=title,summary=summary)
    return x


def bold_numbers(text):
    text=str(text or ''); out=[]; start=0
    for m in HIGHLIGHT.finditer(text):
        out.extend((escape(text[start:m.start()]),'<strong>'+escape(m.group())+'</strong>'));start=m.end()
    out.append(escape(text[start:]));return ''.join(out)


def company_priority(row):
    from morning_note_v1 import fold
    t=fold(row.get('title','')+' '+row.get('summary',''))
    themes=(('loi nhuan','doanh thu','ket qua kinh doanh','bao cao tai chinh'),('phat hanh','co tuc','thau tom','hop dong','du an','cap phep'),('co dong','dang ky mua','dang ky ban','von dieu le'))
    score=sum(w for terms,w in zip(themes,(8,5,3)) if any(k in t for k in terms))
    if re.search(r'\d',t):score+=1
    return score


def editorial_groups(groups):
    """Conservative dedupe for live items, with one lead corporate story."""
    out={k:[] for k in ('world','macro','company')}
    seen=[]
    for k in out:
        rows=groups.get(k,[])
        for row in rows:
            if any(duplicate(row['title'],r['title']) for r in seen):continue
            seen.append(row);out[k].append(compact(row))
            if len(out[k])==4:break
    out['company'].sort(key=company_priority,reverse=True)
    return out
