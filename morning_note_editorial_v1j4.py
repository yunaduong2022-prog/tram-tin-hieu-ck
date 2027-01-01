"""Conservative presentation classification, no invented text or claims."""
import re


def domestic_topic(row):
    from morning_note_v1 import fold
    t=fold(str(row.get('title','')))
    # Domestic locality with macro indicators outweighs generic USD keywords.
    place=re.search(r'\b(?:tp\.?\s*hcm|thanh pho ho chi minh|ha noi|viet nam|da nang|hai phong|binh duong|dong nai|hung yen|bac ninh|quang ninh)\b',t)
    from morning_note_quality_v1j10g import domestic_upgrade
    if domestic_upgrade(row):return True
    return bool(place and re.search(r'\b(?:fdi|grdp|gdp|dau tu cong|thu ngan sach|xuat khau|tin dung|von dau tu|tang truong kinh te)\b',t))


def meeting(row):
    from morning_note_v1 import fold
    t=fold(str(row.get('title',''))+' '+str(row.get('summary','')))
    if re.search(r'\b(?:dhdcd|dai hoi dong co dong|dai hoi co dong|dai hoi bat thuong)\b',t):
        sym=str(row.get('symbol') or '').upper()
        if sym:return sym, ('extraordinary' if 'bat thuong' in t else 'annual' if 'thuong nien' in t else 'unknown')
    return None


def curate(groups):
    from morning_note_editor_v1h import display_groups,editorial_score
    from morning_note_v1 import fold
    pool={k:list(groups.get(k,[])) for k in ('world','macro','company')}
    moved=[x for x in pool['world'] if domestic_topic(x)]
    pool['world']=[x for x in pool['world'] if not domestic_topic(x)];pool['macro']+=moved
    # One meeting representative per issuer/type, only where dates do not conflict.
    companies=[]
    def score(row):
        t=fold(row.get('title',''))
        return (editorial_score(row,'company')- (20 if 'giay moi' in t or 'tin nhan' in t else 0), str(row.get('published_at','')))
    for row in (pool['company'] if 'watch' in groups else sorted(pool['company'],key=score,reverse=True)):
        key=meeting(row)
        def same(x):
            other=meeting(x)
            if not key or not other or key[0]!=other[0] or (key[1]!=other[1] and 'unknown' not in (key[1],other[1])):return False
            a=set(re.findall(r'\b20\d{2}\b',str(row.get('title',''))+' '+str(row.get('summary',''))));b=set(re.findall(r'\b20\d{2}\b',str(x.get('title',''))+' '+str(x.get('summary',''))))
            return not(a and b and a.isdisjoint(b))
        if not any(same(x) for x in companies):companies.append(row)
    pool['company']=companies
    # Limit repetitive rate stories before the display layer truncates to four.
    rates=[];other=[]
    for row in pool['macro']:
        (rates if 'lai suat' in fold(row.get('title','')) else other).append(row)
    if rates:other.append(max(rates,key=lambda x:editorial_score(x,'macro')))
    pool['macro']=other
    from morning_note_watch_v1j8 import preserve
    if 'watch' in groups:pool['watch']=groups['watch']
    return preserve(groups,display_groups(pool))
