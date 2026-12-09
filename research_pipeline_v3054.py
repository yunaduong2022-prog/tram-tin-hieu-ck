"""Offline collector orchestration, rolling candidate archive and audit, no publication."""
import argparse,json
from pathlib import Path
from datetime import date
from collections import Counter
import research_collect_v3054 as C
import research_quality_v3054 as Q
import research_alphastock_v3053 as A
from research_review_v3052 import packet

def run(root,out,previous,selected,pages,limit,alpha,alpha_csv):
    out.mkdir(parents=True,exist_ok=True);codes=C.old.universe(root);asof=date.today()
    old=[]
    if previous:
        if previous.stat().st_size>100_000_000:raise ValueError('Archive exceeds 100 MB; export before continuing')
        old=json.loads(previous.read_text(encoding='utf-8'))
        if not isinstance(old,list):raise ValueError('Invalid archive')
    known={Q.identity(r) for r in old if isinstance(r,dict) and all(r.get(k) for k in ('symbol','broker','url'))}
    C.run(root,out,selected,limit,pages,known=known)
    rows=json.loads((out/'candidates.json').read_text(encoding='utf-8'));audit=json.loads((out/'audit.json').read_text(encoding='utf-8'))
    alpha_rows,aa=A.collect(codes,asof,enabled=alpha,csv_path=alpha_csv)
    if selected:alpha_rows=[r for r in alpha_rows if r['symbol'] in selected]
    rows+=alpha_rows
    rows=[Q.gate(r,codes) for r in rows]
    history=Q.archive([Q.gate(r,codes) for r in old],rows)
    # Reapply new gates to older records too. Metadata remains candidate-only.
    history=[Q.gate(r,codes) for r in history]
    rows=[Q.gate(r,codes) for r in rows]
    review=Q.review_rows(rows)
    for r in review:
        if r.get('quality')=='metadata_only':raise AssertionError('metadata not eligible')
    audit.update(alpha=aa,archive_previous=len(old),archive_count=len(history),archive_symbols=len({r['symbol'] for r in history}),archive_seed=str(previous.name) if previous else None,quality_counts=dict(Counter(r.get('quality','unknown') for r in rows)),review_documents=len(review),archive_review_documents=len(Q.review_rows(history)),candidate_count=len(rows),candidate_symbols=len({r['symbol'] for r in rows}),target_candidates=sum(r.get('target_vnd') is not None for r in rows),quarantine_reasons=dict(Counter(r.get('reason') for r in rows if r.get('quality')=='quarantined')),current_review_documents=len(Q.review_rows(rows)))
    audit['archive_identity_duplicates_removed']=len(old)+len(rows)-len(history)
    audit['pdf_documents_in_candidates']=sum(len(r.get('pdf_read',[])) for r in rows)
    audit['pdf_candidates_with_target']=sum(d.get('target_vnd') is not None for r in rows for d in r.get('pdf_read',[]))
    audit['pdf_pages_excluded']=sum(len(d.get('excluded_pages',[])) for r in rows for d in r.get('pdf_read',[]))
    for name,data in [('audit',audit),('candidates',rows),('archive',history),('review_packet',packet(review))]:Q.atomic_json(out/(name+'.json'),data)
    from research_dashboard_v3054 import export
    export(out,history,audit)
    print(json.dumps(audit,ensure_ascii=False));return bool(Q.review_rows(rows) or alpha_rows)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path('data'));p.add_argument('--out',type=Path,default=Path('research_queue'));p.add_argument('--previous',type=Path);p.add_argument('--symbols',default='');p.add_argument('--pages',type=int,default=10);p.add_argument('--limit',type=int,default=35);p.add_argument('--alpha-public',action='store_true');p.add_argument('--alpha-csv',type=Path);a=p.parse_args()
    if not 1<=a.pages<=12 or not 1<=a.limit<=40:p.error('pages 1..12; limit 1..40')
    raise SystemExit(0 if run(a.root,a.out,a.previous,[x.strip().upper() for x in a.symbols.split(',') if x.strip()],a.pages,a.limit,a.alpha_public,a.alpha_csv) else 2)
