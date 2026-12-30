"""Read-only inventory and review queue for the existing company profile store.
No network, no inferred facts, no changes to financial/price stores.
"""
import argparse
import csv
import json
from collections import Counter
from datetime import date
from pathlib import Path

import company_profile_sources_v3318f3e2e as E
import company_profile_v3318f3e2f as F
from company_profile_latest_v3318f3e2g import freshness

FIELDS = E.FIELDS + tuple(k for k in F.SECTIONS if k != 'identity')
LABELS = dict(zip(FIELDS, ('Tên pháp lý','Năm thành lập','Ngày niêm yết','Trụ sở','Website','Vốn điều lệ','CP lưu hành','Free-float','Room ngoại','Cổ đông lớn','Cơ cấu sở hữu','Ban lãnh đạo','Công ty con/liên kết','CP đăng ký')))
SOURCES = dict.fromkeys(FIELDS, 'Công bố doanh nghiệp / báo cáo thường niên')
SOURCES.update(registered_shares='VSDC',foreign_room_pct='HOSE / VSDC / SSI (đúng định nghĩa và ngày)',free_float_pct='Nguồn công bố free-float trực tiếp',listed='HOSE / công bố niêm yết',charter_capital_bn='BCTC / công bố thay đổi vốn',shares_outstanding='BCTC / công bố CP lưu hành',subsidiaries='Thuyết minh BCTC')

def field_rows(fields, sections, asof):
    rows=[]
    for k in FIELDS:
        r=fields.get(k,{}) if k in E.FIELDS else sections.get(k,{})
        stamp=r.get('date') if k in E.FIELDS else r.get('as_of')
        state=freshness(k,stamp,asof)
        if r and not stamp:state='UNDATED_REFERENCE'
        rows.append(dict(field=k,label=LABELS[k],status=state,as_of=stamp or '',source=r.get('source',''),url=r.get('url',''),suggested_source=SOURCES[k]))
    return rows

def inventory(root,asof):
    root=Path(root)
    cat=E.catalog(root,asof)
    if not cat or not cat.get('stocks'):raise ValueError('No usable dated SSI HOSE catalog; cannot assess coverage')
    from security_master import evidence
    known=evidence(root,asof.isoformat())
    stocks=cat['stocks']
    codes=set(stocks)|{c for c,r in known.items() if r.get('exchange')=='HOSE' and r.get('security_type')=='stock'}
    codes={c for c in codes if not (c in known and (known[c].get('exchange')!='HOSE' or known[c].get('security_type')=='other'))}
    refs=F.references(root,asof,{'stocks':dict.fromkeys(codes)})
    counts=Counter(); detail=[];queue=[]
    for code in sorted(codes):
        items=F.records(root,code,asof)
        fields=F.fields(root,code,asof,items)
        sections=F.archive(root,code,asof,items)
        rows=field_rows(fields,sections,asof)
        for r in rows:
            counts[(r['field'],r['status'])]+=1
            if r['status'] in ('MISSING','UNDATED_REFERENCE','REVIEW_DUE'):
                candidate=refs.get(code,{}) if r['field']=='shares_outstanding' else {}
                queue.append(dict(symbol=code,**r,local_candidate=candidate.get('value',''),local_candidate_date=candidate.get('as_of','')))
        detail.append(dict(symbol=code,catalog_name=stocks.get(code,{}).get('name',''),scope_source=known.get(code,{}).get('source') or 'SSI_PUBLIC_CATALOG',dated_fields=sum(r['status'] not in ('MISSING','UNDATED_REFERENCE') for r in rows),review_fields=sum(r['status'] in ('MISSING','UNDATED_REFERENCE','REVIEW_DUE') for r in rows)))
    return dict(as_of=asof.isoformat(),catalog_date=cat['date'],catalog_complete=cat.get('complete',False),scope='HOSE_OBSERVED_NOT_CERTIFIED',symbols=len(codes),coverage={k:{s:counts[k,s] for s in ('MISSING','UNDATED_REFERENCE','REVIEW_DUE','DATED_OBSERVATION','DATED_REFERENCE')} for k in FIELDS},detail=detail,queue=queue,production_writes=0)

def render(st,fields,sections,asof):
    rows=field_rows(fields,sections,asof)
    dated=sum(r['status'] not in ('MISSING','UNDATED_REFERENCE') for r in rows)
    due=sum(r['status']=='REVIEW_DUE' for r in rows)
    st.caption(f'Hồ sơ có ngày số liệu: {dated}/{len(rows)} trường · {due} cần rà soát mới. Không phải xác nhận dữ liệu hiện hành.')
    labels={'MISSING':'Chưa có dữ liệu','UNDATED_REFERENCE':'Tham chiếu chưa rõ ngày','REVIEW_DUE':'Cần rà soát mới','DATED_OBSERVATION':'Quan sát có ngày','DATED_REFERENCE':'Tham chiếu có ngày'}
    with st.expander('Độ phủ hồ sơ & nguồn cần bổ sung'):
        st.dataframe([{'Trường':r['label'],'Trạng thái':labels[r['status']],'Ngày số liệu':r['as_of'] or '—','Nguồn lưu trữ':r['source'] or '—','Nguồn cần kiểm tra':r['suggested_source']} for r in rows],hide_index=True,use_container_width=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,default=Path(__file__).resolve().parent);p.add_argument('--as-of',type=date.fromisoformat,default=E.today());p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    root=a.repo.resolve();out=a.out.resolve()
    if out==root or root in out.parents: p.error('Report must be outside repository')
    result=inventory(root/'data',a.as_of);out.mkdir(parents=True,exist_ok=False)
    for name,rows in [('coverage',result.pop('detail')),('review_queue',result.pop('queue'))]:
        with (out/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
            if rows:
                w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    (out/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
