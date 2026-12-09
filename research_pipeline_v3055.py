"""Post-process original collector results, count final quality, deduplicate review queue."""
import argparse,csv,json
from pathlib import Path
from collections import Counter
from urllib.parse import urlsplit,urlunsplit,quote
import research_pipeline_v3054 as P
import research_quality_v3054 as Q
import research_collect_v3054 as C
from research_review_v3052 import packet
from research_dashboard_v3054 import export
from research_sources_v3055 import collect

def safe_url(u):
    p=urlsplit(u);return urlunsplit((p.scheme,p.netloc,quote(p.path,safe='/%:@!$&\'()*+,;=-._~'),quote(p.query,safe='=&%+/:?@,;'),''))

def target_rows(rows):
    for r in rows:
        docs=[d for d in [r]+r.get('pdf_read',[]) if d.get('scoped') and d.get('target_vnd') is not None]
        if not docs:continue
        values={d['target_vnd'] for d in docs}; dates={d.get('report_date') or d.get('linked_html_date') for d in docs}-{None}
        if len(values)!=1 or len(dates)>1:continue
        yield dict(symbol=r['symbol'],broker=r['broker'],report_id=r['report_id'],report_date=next(iter(dates),''),target_vnd=next(iter(values)),evidence_count=len(docs),url=r['url'],evidence_urls=' | '.join(dict.fromkeys(d['url'] for d in docs)),status='pending_review')

def finalize(out,rows,history,audit):
    for s in audit.get('sources',[]):
        rr=[r for r in rows if r['broker']==s['source']]; pdfs=[d for r in rr for d in [r]+r.get('pdf_read',[]) if d.get('pages')];s['pdf_read']=sum(d.get('scoped') is True for d in pdfs);s['pdf_attempted']=len(pdfs);s['scoped']=sum(r.get('scoped') is True for r in rr)
    audit.update(candidate_count=len(rows),candidate_symbols=len({r['symbol'] for r in rows}),archive_count=len(history),archive_symbols=len({r['symbol'] for r in history}),quality_counts=dict(Counter(r.get('quality','unknown') for r in rows)),archive_review_documents=len(Q.review_rows(history)),review_documents=len(Q.review_rows(history)),current_review_documents=len(Q.review_rows(rows)),target_review_reports=len(list(target_rows(history))))
    for n,v in [('audit',audit),('candidates',rows),('archive',history),('review_packet',packet(Q.review_rows(history)))]:Q.atomic_json(out/(n+'.json'),v)
    export(out,history,audit)
    fields=['symbol','broker','report_id','report_date','target_vnd','evidence_count','url','evidence_urls','status']
    with (out/'target_review.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(target_rows(history))

def run(root,out,previous,selected,pages,limit,alpha,alpha_csv):
    # Existing URL permission and redirect checks remain in force.
    original=C.fetch
    def fetch(u,domain,robots):return original(safe_url(u),domain,robots)
    C.fetch=fetch
    try:
        success=P.run(root,out,previous,selected,pages,limit,alpha,alpha_csv)
        read=lambda n:json.loads((out/(n+'.json')).read_text(encoding='utf-8'))
        rows=read('candidates');history=read('archive');audit=read('audit');extra,sources=collect(C.old.universe(root),selected);audit['sources']+=sources
        rows=Q.archive([],rows+extra);history=Q.archive(history,extra);finalize(out,rows,history,audit)
        return success or bool(extra)
    finally:C.fetch=original
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path('data'));p.add_argument('--out',type=Path,default=Path('research_queue'));p.add_argument('--previous',type=Path);p.add_argument('--symbols',default='');p.add_argument('--pages',type=int,default=10);p.add_argument('--limit',type=int,default=35);p.add_argument('--alpha-public',action='store_true');p.add_argument('--alpha-csv',type=Path);a=p.parse_args()
    if not 1<=a.pages<=12 or not 1<=a.limit<=40:p.error('pages 1..12; limit 1..40')
    raise SystemExit(0 if run(a.root,a.out,a.previous,[x.strip().upper() for x in a.symbols.split(',') if x.strip()],a.pages,a.limit,a.alpha_public,a.alpha_csv) else 2)
