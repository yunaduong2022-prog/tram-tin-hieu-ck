"""Immutable approved-only Morning Note sync. No network/news collection."""
from copy import deepcopy
from datetime import date
from pathlib import Path
import json

DEMO=date(2026,12,31)
EXPECTED=['IDC','DPM','QNS','PVT','GVR','PVS','HDG']


def editions_for_render(public,local,day,now):
    from morning_note_editions_v1j7 import load_editions
    # A local owner can retain newer private editions. Visitors only read public storage.
    if local is not None:
        rows=load_editions(local,day,now)
        if rows:return rows
    return load_editions(public,day,now)


def public_history(root,now):
    from morning_note_history_v1h1 import history
    from morning_note_editions_v1j7 import classify,OFFICIAL
    return {d:r for d,r in history((root,),now).items() if classify(d,now.date(),r)==OFFICIAL}


def view_signature(day,quotes,session,facts,groups,opinion):
    from morning_note_unified_v1j10j import public_for_export
    from morning_note_v1 import LABELS
    g=public_for_export(groups,day)
    def story(r):return {k:r.get(k,'') for k in ('symbol','title','summary')}
    return dict(session=str(session),quotes={k:{f:q.get(f) for f in ('price','points','change','day')} for k,_ in LABELS if (q:=quotes.get(k))},facts=[list(f) for f in facts],opinion=opinion,groups={k:[story(r) for r in g.get(k,[])] for k in ('world','macro','company')},watch=[{'symbol':s['symbol'],'story':story(s['story']) if s.get('story') else None} for s in g.get('watch',[])])


def signature(day,row):
    return view_signature(day,**{k:row[k] for k in ('quotes','session','facts','groups','opinion')})


def check_demo(day,sig):
    if day!=DEMO:return
    g=sig['groups']; symbols=[r['symbol'] for r in g['company']]
    if symbols!=EXPECTED or len(g['world'])!=3 or len(g['macro'])!=4 or not sig['opinion'].strip() or sig['watch']:
        raise ValueError('31/12 does not match the reviewed 3/4/7 layout, opinion or company order')
    values={'VNINDEX':1574.46,'VN30':1670.04,'DX-Y.NYB':107.02,'GC=F':3541.70}
    for k,v in values.items():
        if abs(float(sig['quotes'][k]['price'])-v)>.005:raise ValueError('31/12 differs from reviewed quote: '+k)
    if sig['session']!='2026-12-30':raise ValueError('31/12 previous session mismatch')


def approved_doc(local,day,now):
    from morning_note_editions_v1j7 import edition_dirs,load_editions,OFFICIAL,state_of
    paths=edition_dirs(local,day)
    if not paths:return None
    rows=load_editions(local,day,now)
    if not rows or rows[0]['edition']['version']!=int(paths[0].name):raise ValueError('Latest local edition is invalid; no fallback to an older revision')
    doc=json.loads((paths[0]/f'{day}.json').read_text(encoding='utf-8-sig'))
    if state_of(doc.get('status'))!=OFFICIAL or doc['v1j7'].get('owner_confirmed') is not True:raise ValueError('Not an owner-approved edition')
    return doc,rows[0]


def public_doc(doc):
    """Only fields required for the reviewed public article; never copy stages/audits/private review queues."""
    keys=('schema','date','cutoff','created_at','session','status','opinion')
    out={k:deepcopy(doc[k]) for k in keys}
    out['v1j7']={k:deepcopy(doc['v1j7'][k]) for k in ('version','owner_confirmed','approved_at','reconstructed','previous_edition') if k in doc['v1j7']}
    from morning_note_v1 import LABELS
    out['quotes']={k:{f:deepcopy(q[f]) for f in ('price','points','change','day','source') if f in q} for k,_ in LABELS if (q:=doc['quotes'].get(k))}
    out['facts']=deepcopy(doc['facts'])
    def row(r):return {k:deepcopy(r[k]) for k in ('title','summary','symbol','url','source','published_at','mn_unified_company') if k in r}
    for k in ('world','macro','company'):out[k]=[row(r) for r in doc[k]]
    if 'watch' in doc:
        unified=date.fromisoformat(doc['date'])>DEMO or any(r.get('mn_unified_company') for r in out['company'])
        out['watch']=[] if unified else [{'symbol':s['symbol'],'story':row(s['story']) if s.get('story') else None} for s in doc['watch']]
    out['research']=[];out['research_health']=[]
    return out


def sync_into(root,day,now,doc,local_row):
    from morning_note_archive_v1b import save_once,load
    from morning_note_editions_v1j7 import load_editions
    from tempfile import TemporaryDirectory
    payload=public_doc(doc); version=payload['v1j7']['version']; expected=signature(day,local_row);check_demo(day,expected)
    # Validate using the actual public archive reader BEFORE creating the release file.
    with TemporaryDirectory() as td:
        f=save_once(Path(td),payload)
        reread=load(f.parent,day,now)
        if reread is None or signature(day,reread)!=expected:raise ValueError('Public serialization would change visible content; no write')
    folder=Path(root)/'manual_editions_v1j7'/str(day)/f'{version:03}'
    target=folder/f'{day}.json'
    existing=load_editions(root,day,now)
    if existing and existing[0]['edition']['version']>version:raise ValueError('Public version is newer; no overwrite')
    if target.exists():
        if json.loads(target.read_text(encoding='utf-8-sig'))!=payload:raise ValueError('Archive version collision; create a new approved edition')
        return target,False
    save_once(folder,payload)
    return target,True
