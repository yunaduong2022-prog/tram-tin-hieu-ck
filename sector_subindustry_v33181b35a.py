"""B35A presentation/research layer. Canonical parents and scoring unchanged."""
import datetime as dt
from collections import Counter
from numbers import Real
import pandas as pd
import numpy as np
import sector_subindustry_v33181b35 as B
from sector_icb_mapping_v33181b25 import key
from sector_subindustry_rules_v33181b35a import CONTEXTS, RULES
import sector_subindustry_rules_v33181b35b as NEW
import sector_subindustry_rules_v33181b35c as NEXT

ALL=B.ALL
PENDING=B.PENDING
UNSPLIT='Không chia nhóm'
NO_SPLIT=frozenset({'Chứng khoán'})
REVIEW_DATE=dt.date(2026,12,29)

def _classify_b35a(row, day):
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

def _classify_b35b(row, day):
    rec=_classify_b35a(row,day)
    if rec['state'].startswith('EXCLUDED_') or rec['state']=='UNSPLIT_POLICY':return rec
    symbol=row['symbol']; source=NEW.SOURCES.get(symbol)
    def matches(i):
        parent,path=NEW.CONTEXTS[i]
        return row['parent']==parent and key(row['icb'])==key(path)
    if source and matches(source[0]) and 0<=(day-REVIEW_DATE).days<=90:
        i,child,url,exposures=source
        # BTP is the only explicit refinement of existing source evidence; never change canonical mapping.
        if rec['state'] in ('NEEDS_REVIEW','EDITORIAL_CANDIDATE','ICB_RESEARCH','LEGACY_CANDIDATE') or (symbol=='BTP' and rec['state']=='SOURCE_RESEARCH' and rec['child']=='Nhiệt điện'):
            rec.update(child=child,state='SOURCE_RESEARCH',source=url,reviewed=REVIEW_DATE.isoformat(),exposures=exposures)
            return rec
    candidate=NEW.CANDIDATES.get(symbol)
    if candidate and rec['state']=='NEEDS_REVIEW' and matches(candidate[0]):
        rec.update(child=candidate[1],state='EDITORIAL_CANDIDATE',source='MIN B35B: ứng viên biên tập; cần kiểm tra hoạt động/BCTC',reviewed='',exposures=())
    return rec


def classify(row, day):
    rec=_classify_b35b(row,day)
    # Guard exact parent and full path; never alter canonical or existing approved research.
    if row['exchange']!='HOSE' or rec['state'] not in ('NEEDS_REVIEW','MULTI_BUSINESS_REVIEW'):
        return rec
    symbol=row['symbol']; source=NEXT.SOURCES.get(symbol)
    def matches(i):
        parent,path=NEXT.CONTEXTS[i]
        return row['parent']==parent and key(row['icb'])==key(path)
    if source and matches(source[0]) and 0<=(day-REVIEW_DATE).days<=90:
        i,child,url,exposures=source
        rec.update(child=child,state='SOURCE_RESEARCH',source=url,reviewed=REVIEW_DATE.isoformat(),exposures=exposures)
        return rec
    candidate=NEXT.CANDIDATES.get(symbol)
    if candidate and rec['state']=='NEEDS_REVIEW' and matches(candidate[0]):
        rec.update(child=candidate[1],state='EDITORIAL_CANDIDATE',source='MIN B35C: ứng viên biên tập chưa xác minh độc lập; cần đối chiếu hồ sơ/BCTC',reviewed='',exposures=())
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
    table=pd.DataFrame(out,columns=['Nhóm con MIN','Số mã','Độ phủ','% kỳ','RS kỳ','GTGD tăng (%)','Độ phủ GTGD','Bằng chứng'])
    table['_pending']=table['Nhóm con MIN'].eq(PENDING)
    return table.sort_values(['_pending','RS kỳ'],ascending=[True,False],na_position='last',kind='stable').drop(columns='_pending')

def coverage_message(metric, total, label):
    """Threshold explanation for each metric; never invent values for missing prices."""
    raw=metric.get(label,'0/0')
    good=int(str(raw).split('/')[0]); required=max(2,(3*total+4)//5)
    pct=100*good/total if total else 0
    return f'{good}/{total} ({pct:.1f}%)' + (f' · cần thêm {required-good} mã đủ dữ liệu' if total>=2 and good<required else ' · nhóm chỉ có 1 mã, không tính KPI' if total==1 else '')


def classification_summary(cat):
    rows=[]
    for parent,groups in cat['groups'].items():
        n=sum(map(len,groups.values())); pending=len(groups.get(PENDING,[])); unsplit=len(groups.get(UNSPLIT,[]))
        grouped=n-pending-unsplit
        candidates=sum(cat['rows'][c]['state'] in ('EDITORIAL_CANDIDATE','LEGACY_CANDIDATE','ICB_RESEARCH') for codes in groups.values() for c in codes)
        rows.append({'Ngành':parent,'Số mã':n,'Có nhóm':grouped,'Không chia':unsplit,'Chờ rà soát':pending,'Ứng viên chưa xác minh độc lập':candidates,'Độ phủ phân nhóm (%)':100*(grouped+unsplit)/n if n else np.nan})
    return pd.DataFrame(rows,columns=['Ngành','Số mã','Có nhóm','Không chia','Chờ rà soát','Ứng viên chưa xác minh độc lập','Độ phủ phân nhóm (%)'])


def full_classification_export(cat):
    """Internal audit includes every row, including canonical, no-split and conflicts."""
    rows=[{'Mã':c,'Sàn theo nguồn':r['exchange'],'Ngành':r['parent'],'Nhóm con MIN':r['child'],'Ngành con chuẩn':r['canonical_child'],'Trạng thái':r['state'],'Nguồn':r['source'],'Rà soát':r['reviewed'],'Nhóm chuyên đề có nguồn':' | '.join(r['exposures'])} for c,r in sorted(cat['rows'].items())]
    return pd.DataFrame(rows,columns=['Mã','Sàn theo nguồn','Ngành','Nhóm con MIN','Ngành con chuẩn','Trạng thái','Nguồn','Rà soát','Nhóm chuyên đề có nguồn'])


def review_queue(cat):
    rows=[]
    for c,r in sorted(cat['rows'].items()):
        if r['state'] in ('CANONICAL','SOURCE_RESEARCH','UNSPLIT_POLICY'):continue
        rows.append({'Mã':c,'Sàn theo nguồn':r['exchange'],'Ngành':r['parent'],'Nhóm con MIN':r['child'],'Trạng thái':r['state'],'Nguồn':r['source'],'Rà soát':r['reviewed']})
    return pd.DataFrame(rows,columns=['Mã','Sàn theo nguồn','Ngành','Nhóm con MIN','Trạng thái','Nguồn','Rà soát'])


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
    print(json.dumps({'version':'B35C','observed_date':doc['observed_date'],'review_date':day.isoformat(),'coverage':coverage(doc,day)},ensure_ascii=False,indent=2))
