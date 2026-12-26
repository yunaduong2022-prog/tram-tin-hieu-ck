"""Read-only ICB audit; no mutation of catalog mapping, snapshots or publish gates."""
import collections
import csv
import json
from pathlib import Path

STATES = ('min_label', 'unmapped_icb', 'icb_conflict', 'missing_icb')
BOARDS = ('HOSE', 'HNX', 'UPCOM')


def coverage(rows):
    from sector_universe_v33181 import NO_CHILD
    rows = list(rows)
    def counts(items):
        states = collections.Counter(r['mapping'] for r in items)
        if set(states) - set(STATES):
            raise ValueError('Unknown mapping state')
        n = len(items)
        return dict(total=n, icb_matched=sum(bool(r['icb']) for r in items),
                    min_mapped=states['min_label'], child_mapped=sum(r['mapping']=='min_label' and r['child']!=NO_CHILD for r in items),
                    unmapped_icb=states['unmapped_icb'], icb_conflict=states['icb_conflict'], missing_icb=states['missing_icb'],
                    min_mapping_pct=round(100*states['min_label']/n, 2) if n else None)
    if len({r['symbol'] for r in rows}) != len(rows) or any(r['exchange'] not in BOARDS for r in rows):
        raise ValueError('Duplicate symbol or unknown board')
    return {'ALL':counts(rows), **{b:counts([r for r in rows if r['exchange']==b]) for b in BOARDS}}


def path_json(path):
    return json.dumps(path, ensure_ascii=False, separators=(',', ':'))


def write_csv(path, fields, records):
    # Excel-safe text: provider strings are untrusted. Never evaluate formulas.
    def safe(x):
        if isinstance(x,str) and x.lstrip().startswith(('=', '+', '-', '@', '\t', '\r')):
            return "'"+x
        return x
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in records:
            w.writerow({k:safe(r.get(k,'')) for k in fields})


def write_audit(directory, doc, report):
    from sector_universe_v33181 import TAX, NO_CHILD
    from sector_master_v33181b2 import EXTRA, legacy_mapping
    from sector_icb_mapping_v33181b25 import RULES, REVISION
    out=Path(directory)
    out.mkdir(parents=True, exist_ok=True)
    rows=doc['rows']; cov=coverage(rows)
    conflicts=report['icb_diagnostic']['active_conflicts']
    if set(conflicts)!=set(doc.get('icb_conflict_symbols', [])):
        raise ValueError('Conflict audit mismatch')
    bypath=collections.defaultdict(list)
    detailed=[]
    for r in sorted(rows,key=lambda x:(x['exchange'],x['symbol'])):
        p=r['icb']; sym=r['symbol']
        detailed.append(dict(symbol=sym,exchange=r['exchange'],mapping=r['mapping'],parent=r['parent'],child=r['child'],
                             icb_path=path_json(p),conflict_paths=path_json(conflicts[sym]) if sym in conflicts else '',
                             **{f'icb_lv{i}_{k}':next((v[j] for v in p if v[0]==i),'') for i in range(1,5) for k,j in [('code',1),('name',2)]}))
        if r['mapping']=='unmapped_icb':bypath[path_json(p)].append(r)
    fields=['symbol','exchange','mapping','parent','child','icb_path','conflict_paths']+[f'icb_lv{i}_{k}' for i in range(1,5) for k in ('code','name')]
    write_csv(out/'catalog_audit.csv',fields,detailed)
    write_csv(out/'hose_audit.csv',fields,[r for r in detailed if r['exchange']=='HOSE'])
    write_csv(out/'unmapped_symbols.csv',fields,[r for r in detailed if r['mapping']=='unmapped_icb'])
    write_csv(out/'icb_conflicts.csv',fields,[r for r in detailed if r['mapping']=='icb_conflict'])
    write_csv(out/'missing_icb.csv',fields,[r for r in detailed if r['mapping']=='missing_icb'])
    reviews=[]
    for path, items in bypath.items():
        bs=collections.Counter(r['exchange'] for r in items)
        reviews.append(dict(icb_path=path,total=len(items),**{b:bs[b] for b in BOARDS},
                            proposed_parent='',proposed_child='',evidence='',review_status='NEEDS_REVIEW'))
    reviews.sort(key=lambda r:(-r['HOSE'],-r['total'],r['icb_path']))
    write_csv(out/'icb_mapping_review.csv',['icb_path','total',*BOARDS,'proposed_parent','proposed_child','evidence','review_status'],reviews)
    taxonomy=sorted(set(TAX.values())|set(EXTRA.values())|(set(RULES.values()) if doc.get("mapping_revision")==REVISION else set()))
    write_csv(out/'min_taxonomy.csv',['parent','child'],[dict(parent=p,child=c) for p,c in taxonomy])
    write_csv(out/'coverage_by_board.csv',['exchange',*cov['ALL'].keys()],[dict(exchange=b,**v) for b,v in cov.items()])
    invalid=report['catalog_diagnostic'].get('vci_invalid_details',[])
    write_csv(out/'vci_quarantine.csv',['symbol','raw_board','safe_to_quarantine'],invalid)
    summary=dict(version=doc.get('mapping_revision') or 'V33181B24',observed_at=doc['observed_at'],coverage=cov,
                 distinct_unmapped_paths=len(reviews),publication_blocked_by_icb=bool(conflicts),
                 published=False,scope='read_only_probe',listing_status='not_verified',
                 mapping_changes_applied=sum(r['mapping']=='min_label' and legacy_mapping(r['icb'])[2]=='unmapped_icb' for r in rows),quarantined_vci_rows=len(invalid))
    (out/'coverage.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return summary
