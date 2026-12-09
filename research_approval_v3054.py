"""Prepare a local target-only review export. Explicit human attestation required.
Never writes data/stock_research or publishes to GitHub. No bulk auto-approval.
"""
import argparse,json
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit
from research_quality_v3054 import atomic_json

def prepare(archive,decisions,asof=None):
    asof=asof or date.today();docs={}
    for r in archive:
        for d in [r]+r.get('pdf_read',[]):
            key=(r.get('report_id'),d.get('sha256'),d.get('url'))
            if all(key):docs[key]=(r,d)
    out={};seen=set()
    for a in decisions:
        if a.get('verified_original') is not True or not str(a.get('reviewer','')).strip():raise ValueError('Explicit human review of original required')
        k=(a.get('report_id'),a.get('sha256'),a.get('url'))
        if k not in docs or k in seen:raise ValueError('Unknown or duplicate document decision')
        seen.add(k);r,d=docs[k]
        if not d.get('scoped') or d.get('quality') in ('quarantined','metadata_only') or d.get('target_vnd') is None:raise ValueError('Document not eligible for target review')
        if not d.get('target_evidence'):raise ValueError('Target evidence missing')
        stamp=date.fromisoformat(str(a.get('report_date')))
        if stamp>asof or (d.get('report_date') and d['report_date']!=stamp.isoformat()) or (d.get('linked_html_date') and d['linked_html_date']!=stamp.isoformat()):raise ValueError('Date mismatch or future date')
        v=a.get('target_vnd')
        if type(v) is not int or v!=d['target_vnd']:raise ValueError('Target differs from candidate; re-extract and review first')
        u=urlsplit(d['url'])
        if u.scheme!='https' or not u.hostname or u.username or u.password:raise ValueError('Invalid original URL')
        out.setdefault(r['symbol'],[]).append(dict(broker=r['broker'],target_vnd=v,rating=str(a.get('rating') or d.get('rating') or '')[:60],date=stamp.isoformat(),source=r['broker']+' · báo cáo gốc đã đối chiếu',url=d['url'],reviewed=True,reviewer=str(a['reviewer']),reviewed_on=asof.isoformat(),report_id=r['report_id'],sha256=d['sha256']))
    return {'status':'local_review_export_not_published','symbols':out}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--decisions',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    if a.out.exists() or 'stock_research' in a.out.resolve().parts:raise SystemExit('Use a new output outside published research directory')
    atomic_json(a.out,prepare(json.loads(a.archive.read_text(encoding='utf-8-sig')),json.loads(a.decisions.read_text(encoding='utf-8-sig'))))
