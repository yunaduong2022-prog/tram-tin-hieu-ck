"""Dated public issuer facts and per-field freshness audit. No market-engine writes."""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from collections import Counter
from urllib.parse import urlsplit
import json,re

FOLDER='company_profile_v3318f3e2g'
# Explicitly reviewed public factual extracts only. No vendor exports or copied reports.
PUBLIC_SOURCES={'HPG':{'file.hoaphat.com.vn','www.hoaphat.com.vn'}}
FRESH_DAYS={'foreign_room_pct':3,'free_float_pct':120,'shares_outstanding':120,'charter_capital_bn':120,'shareholders':180,'ownership_groups':90,'management':365,'subsidiaries':180,'registered_shares':120}

def public_records(root,code,asof):
    import company_profile_v3318f3e2f as F
    if code not in PUBLIC_SOURCES:return []
    out=[]
    for p in sorted((Path(root)/FOLDER/code).glob('*.json')):
        try:
            if not p.is_file() or p.is_symlink() or p.stat().st_size>200_000:continue
            obj=json.loads(p.read_text(encoding='utf-8-sig'))
            if obj.get('schema')!=1 or obj.get('symbol')!=code or obj.get('record_class')!='public_issuer_facts' or obj.get('review_status')!='primary_document_checked':continue
            retrieved=date.fromisoformat(obj['retrieved'])
            for k in ('identity','shareholders','management','subsidiaries'):
                s=obj.get(k)
                if not F.valid_section(k,s,asof):continue
                u=urlsplit(s['url'])
                if u.scheme!='https' or u.hostname not in PUBLIC_SOURCES[code] or u.username or u.password or date.fromisoformat(s['published'])>retrieved:continue
                # Daily fields require their own verified feed, not PDF seed.
                if k=='identity' and set(s['fields']) & {'foreign_room_pct','free_float_pct'}:continue
                if k=='shareholders' and s.get('scope')!='partial_disclosed_group':continue
                out.append((k,dict(s,retrieved=obj['retrieved'])))
        except (OSError,ValueError,TypeError,AttributeError,KeyError,UnicodeError):continue
    return out

def freshness(k,stamp,asof):
    try:age=(asof-date.fromisoformat(stamp)).days
    except (TypeError,ValueError):return 'MISSING'
    if age<0:return 'MISSING'
    if k not in FRESH_DAYS:return 'DATED_REFERENCE'
    return 'REVIEW_DUE' if age>FRESH_DAYS[k] else 'DATED_OBSERVATION'

def history(items):
    rows=[];seen=set()
    for k,s in items:
        if not isinstance(s,dict):continue
        fields=s.get('fields',{}) if k=='identity' else {k:s.get('value',len(s.get('rows',[])) if isinstance(s.get('rows'),list) else s.get('values'))}
        if not isinstance(fields,dict):continue
        for field,v in fields.items():
            row={'field':field,'value':v,'as_of':s.get('as_of'),'published':s.get('published'),'retrieved':s.get('retrieved'),'source':s.get('source'),'url':s.get('url')}
            key=json.dumps(row,sort_keys=True,ensure_ascii=False)
            if key not in seen:rows.append(row);seen.add(key)
    return sorted(rows,key=lambda r:(r['as_of'] or '',r['published'] or '',r['field']),reverse=True)

def coverage(root,asof):
    import company_profile_v3318f3e2f as F
    import company_profile_sources_v3318f3e2e as E
    cat=E.catalog(root,asof);codes=sorted((cat or {}).get('stocks',{}));rows=[];summary=Counter()
    for c in codes:
        items=F.records(root,c,asof);fields=F.fields(root,c,asof,items);sections=F.archive(root,c,asof,items)
        checks={k:freshness(k,fields.get(k,{}).get('date'),asof) for k in E.FIELDS}
        checks.update({k:freshness(k,sections.get(k,{}).get('as_of'),asof) for k in F.SECTIONS if k!='identity'})
        for k,v in checks.items():summary[k+'__'+v]+=1
        rows.append({'symbol':c,'status':checks,'history_count':len(history(items))})
    return {'asof':asof.isoformat(),'catalog_date':(cat or {}).get('date'),'catalog_count':len(codes),'status_counts':dict(summary),'rows':rows,'note':'Dated observations only; freshness thresholds flag review, not guarantee no subsequent disclosure.'}
