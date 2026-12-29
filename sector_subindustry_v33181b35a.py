"""B35A presentation/research layer. Canonical parents and scoring unchanged."""
import datetime as dt
from collections import Counter
from numbers import Real
import pandas as pd
import numpy as np
import sector_subindustry_v33181b35 as B
from sector_icb_mapping_v33181b25 import key
from sector_subindustry_rules_v33181b35a import CONTEXTS, RULES

ALL=B.ALL
PENDING=B.PENDING
UNSPLIT='Không chia nhóm'
NO_SPLIT=frozenset({'Chứng khoán'})
REVIEW_DATE=dt.date(2026,12,29)

def classify(row, day):
    rec=B.classify(row,day)
    if rec['state'].startswith('EXCLUDED_'):return rec
    parent=row['parent']; symbol=row['symbol']
    if parent in NO_SPLIT:
        rec.update(child=UNSPLIT,state='UNSPLIT_POLICY',source='MIN: giữ chung toàn ngành',reviewed='',exposures=())
        return rec
    ref=RULES.get(symbol)
    if not ref:return rec
    i,child,url=ref; p,path=CONTEXTS[i]
    if p!=parent or key(path)!=key(row['icb']):return rec
    # Do not overwrite canonical or issuer evidence, or resolve explicit multi-business ambiguity.
    if rec['state'] in ('CANONICAL','SOURCE_RESEARCH','MULTI_BUSINESS_REVIEW','ISSUER_REVIEW_EXPIRED'):return rec
    if url:
        if 0<=(day-REVIEW_DATE).days<=90:
            rec.update(child=child,state='SOURCE_RESEARCH',source=url,reviewed=REVIEW_DATE.isoformat(),exposures=())
    elif rec['state'] in ('NEEDS_REVIEW','ICB_RESEARCH','LEGACY_CANDIDATE','ISSUER_CONTEXT_CHANGED'):
        rec.update(child=child,state='EDITORIAL_CANDIDATE',source='MIN B35A: ứng viên biên tập, cần đối chiếu BCTC/hoạt động',reviewed='',exposures=())
    return rec

def catalog(doc, board='HOSE', review_day=None):
    day=review_day or dt.date.fromisoformat(doc['observed_date'])
    rows={};groups={}
    for raw in doc['rows']:
        if board is not None and raw['exchange']!=board:continue
        r=classify(raw,day); c=r['symbol']
        if c in rows:raise ValueError('duplicate subindustry symbol')
        rows[c]=r
        if not r['state'].startswith('EXCLUDED_'):groups.setdefault(r['parent'],{}).setdefault(r['child'],[]).append(c)
    return {'rows':rows,'groups':{p:{c:sorted(v) for c,v in sorted(g.items())} for p,g in sorted(groups.items())}}

def current_catalog(doc,board='HOSE'):
    today=dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).date()
    return catalog(doc,board,max(today,dt.date.fromisoformat(doc['observed_date'])))

members=B.members
evidence_table=B.evidence_table

def options(cat,parent):
    groups=cat['groups'].get(parent,{})
    return [ALL,*sorted((c for c in groups if c not in (PENDING,UNSPLIT))),*([PENDING] if PENDING in groups else [])] if parent not in NO_SPLIT and any(c not in (PENDING,UNSPLIT) for c in groups) else [ALL]

def label(cat,parent,child):
    return f'{child} ({len(members(cat,parent,child))} mã)'

def group_metrics(result,codes,child):
    # Match period_leaders: equal-weight returns; paired turnover ratio, not mean of percentages.
    codes=sorted(set(codes)); n=len(codes)
    cols=['% kỳ','RS kỳ','GTGD TB (tỷ)','GTGD trước']
    t=result['stocks'].reindex(index=codes,columns=cols).apply(pd.to_numeric,errors='coerce').replace([np.inf,-np.inf],np.nan)
    ret=t['% kỳ'].dropna(); pair=t[['GTGD TB (tỷ)','GTGD trước']].dropna();pair=pair[(pair['GTGD trước']>0)&(pair['GTGD TB (tỷ)']>=0)]
    adequate=lambda k: n>0 and k>=2 and k/n>=.6 and child not in (PENDING,UNSPLIT) and not result.get('reason')
    return {'Nhóm con MIN':child,'Số mã':n,'Độ phủ':f'{len(ret)}/{n}','% kỳ':ret.mean() if adequate(len(ret)) else np.nan,'RS kỳ':t.loc[ret.index,'RS kỳ'].mean() if adequate(len(ret)) and t.loc[ret.index,'RS kỳ'].notna().all() else np.nan,'GTGD tăng (%)':100*(pair['GTGD TB (tỷ)'].sum()/pair['GTGD trước'].sum()-1) if adequate(len(pair)) else np.nan,'Độ phủ GTGD':f'{len(pair)}/{n}'}

def groups_table(result,cat,parent):
    out=[]
    if parent not in NO_SPLIT:
        for child,codes in cat['groups'].get(parent,{}).items():
            r=group_metrics(result,codes,child);states=Counter(cat['rows'][c]['state'] for c in codes)
            r['Bằng chứng']=', '.join(f'{k}: {v}' for k,v in sorted(states.items()));out.append(r)
    return pd.DataFrame(out,columns=['Nhóm con MIN','Số mã','Độ phủ','% kỳ','RS kỳ','GTGD tăng (%)','Độ phủ GTGD','Bằng chứng']).sort_values('RS kỳ',ascending=False,na_position='last',kind='stable')

def display_missing(view):
    """Only for UI: native Streamlit null cells show None. Use formatted text for affected columns."""
    view=view.copy();signed={'% kỳ','RS kỳ','GTGD tăng (%)'}
    for c in view:
        if not view[c].isna().any():continue
        if pd.api.types.is_numeric_dtype(view[c]) or (len(view[c].dropna()) and view[c].dropna().map(lambda v:isinstance(v,Real) and not isinstance(v,(bool,np.bool_))).all()):
            fmt='{:+.2f}' if c in signed else '{:,.2f}'
            view[c]=view[c].map(lambda v:'—' if pd.isna(v) else fmt.format(v))
        else:view[c]=view[c].where(view[c].notna(),'—')
    return view


def coverage(doc, day=None):
    """Count each ticker once, separate intentional unsplit from reviewed/unknown."""
    c=catalog(doc,None,day);out=[]
    for board in ['ALL',*sorted({r['exchange'] for r in c['rows'].values()})]:
        rows=[r for r in c['rows'].values() if board=='ALL' or r['exchange']==board]
        counts=Counter('excluded' if r['state'].startswith('EXCLUDED_') else 'unsplit' if r['child']==UNSPLIT else 'pending' if r['child']==PENDING else 'grouped' for r in rows)
        out.append({'board':board,'total':len(rows),**{k:counts[k] for k in ['grouped','unsplit','pending','excluded']},'states':dict(Counter(r['state'] for r in rows))})
    return out


if __name__=='__main__':
    import argparse,json
    from sector_preview_v33181b28 import load_private
    p=argparse.ArgumentParser(description='Read-only aggregate audit of a private B25 snapshot')
    p.add_argument('--snapshot',required=True);args=p.parse_args()
    doc=load_private(args.snapshot,'127.0.0.1')
    day=max(dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).date(),dt.date.fromisoformat(doc['observed_date']))
    print(json.dumps({'version':'B35A','observed_date':doc['observed_date'],'review_date':day.isoformat(),'coverage':coverage(doc,day)},ensure_ascii=False,indent=2))
