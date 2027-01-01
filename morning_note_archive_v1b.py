"""Immutable per-day draft snapshots. A snapshot is not human-reviewed research."""
from datetime import date,datetime,time,timedelta
from pathlib import Path
import json, os, tempfile


def load(root, day, cutoff):
    from morning_note_v1 import read_json, num, LABELS
    from stock_news_v3184 import date_value,canonical_url
    doc=read_json(Path(root)/(str(day)+'.json'))
    if doc.get('schema')!=2 or doc.get('date')!=str(day):return None
    at=date_value(doc.get('cutoff')); created=date_value(doc.get('created_at'))
    if at is None or at>cutoff or created is None or created<at:return None
    try:session=date.fromisoformat(doc['session'])
    except (ValueError,TypeError,KeyError):return None
    if session>=day:return None
    quotes={}
    raw_quotes=doc.get('quotes')
    if not isinstance(raw_quotes,dict):return None
    for code,_ in LABELS:
        q=raw_quotes.get(code,{})
        if not isinstance(q,dict):continue
        try:d=date.fromisoformat(q['day'])
        except (ValueError,KeyError,TypeError):continue
        if d>=day or (code in ('VNINDEX','VN30') and d!=session) or num(q.get('price')) is None or num(q['price'])<=0:continue
        quotes[code]={'price':num(q['price']),'points':num(q.get('points')),'change':num(q.get('change')),'day':str(d),'source':str(q.get('source',''))}
    if not {'VNINDEX','VN30'}<=quotes.keys():return None
    groups={k:[] for k in ('world','macro','company')}
    for k in groups:
        rows=doc.get(k,[])
        if not isinstance(rows,list):continue
        for x in rows[:(7 if k=='company' and (day>=date(2027,1,1) or any(isinstance(r,dict) and r.get('mn_unified_company') for r in rows)) else 4)]:
            if not isinstance(x,dict):continue
            dt=date_value(x.get('published_at')); url=canonical_url(x.get('url'))
            if dt is None or dt>at or not url or not x.get('title') or not x.get('source'):continue
            groups[k].append(dict(title=str(x['title']),summary=str(x.get('summary','')),url=url,source=str(x['source']),published_at=dt.isoformat(),symbol=str(x.get('symbol','')),**({'mn_unified_company':True} if k=='company' and (day>=date(2027,1,1) or x.get('mn_unified_company')) else {})))
    from morning_note_watch_v1j8 import preserve
    try:groups=preserve(doc,groups,at)
    except (ValueError,KeyError,TypeError):return None
    raw_facts=doc.get('facts',[])
    facts=[tuple(str(v) for v in f) for f in raw_facts if isinstance(f,list) and len(f)==3] if isinstance(raw_facts,list) else []
    from morning_note_research_v1e import eligible_refs
    research=eligible_refs(doc.get('research',[]) if isinstance(doc.get('research'),list) else [],day)
    health=doc.get('research_health',[])
    health=[x for x in health if isinstance(x,dict)] if isinstance(health,list) else []
    from morning_note_opinion_v1j6 import clean
    try:opinion=clean(doc.get('opinion',''))
    except ValueError:return None
    return dict(opinion=opinion,quotes=quotes,session=session,facts=facts,groups=groups,status=str(doc.get('status','')),cutoff=at,research=research,research_health=health)


def snapshot(day,cutoff,quotes,session,facts,groups,status,now,research=None,research_health=None):
    # Direct same-day reports with no proven publication time are for live review,
    # not part of the immutable point-in-time note. Preserve other historical references.
    research=[r for r in (research or []) if not (r.get('discovery')=='direct_pdf' and r.get('report_date')==str(day) and r.get('publication_time_status')=='unknown')]
    return dict(schema=2,date=str(day),cutoff=cutoff.isoformat(),created_at=now.isoformat(),session=str(session),quotes=quotes,facts=facts,status=status,research=research or [],research_health=research_health or [],**groups)


def save_once(root,doc):
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    day=date.fromisoformat(doc['date']); target=root/(str(day)+'.json')
    # Atomic no-overwrite publication: use hard link on same filesystem.
    fd,path=tempfile.mkstemp(dir=root,suffix='.tmp')
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:json.dump(doc,f,ensure_ascii=False,indent=2,allow_nan=False)
        os.link(path,target)
    finally:
        os.unlink(path)
    return target


def eligible(day,cutoff,quotes,session,groups,ok,total,now):
    from morning_note_v1 import VN
    from morning_note_twostage_v1j2 import cutoff as scheduled_cutoff
    if day.weekday()>=5 or day!=now.astimezone(VN).date() or cutoff!=scheduled_cutoff(day) or now<cutoff:return False
    from morning_note_editor_v1h import display_groups
    groups=display_groups(groups)
    # Do not assume a holiday schedule: older-than-previous-weekday is ambiguous and needs review.
    prev=day-timedelta(days=1)
    while prev.weekday()>=5:prev-=timedelta(days=1)
    if session!=prev or ok<=0 or ok!=total or not all(groups.get(k) for k in ('world','macro','company')):return False
    from morning_note_v1 import LABELS,num
    for code,_ in LABELS:
        q=quotes.get(code,{})
        try:d=date.fromisoformat(q['day'])
        except (KeyError,TypeError,ValueError):return False
        if num(q.get('price')) is None or num(q['price'])<=0 or not 1<=(day-d).days<=4:return False
        if code in ('VNINDEX','VN30') and d!=session:return False
    return True
