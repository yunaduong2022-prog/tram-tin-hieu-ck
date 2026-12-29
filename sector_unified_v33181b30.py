"""Private preview: shared canonical cohort, reviewed broker evidence; no publication."""
import datetime as dt
from pathlib import Path
from urllib.parse import urlsplit
import pandas as pd
import sector_preview_v33181b28 as P
import sector_investment_v33181b29 as I
import min_sector_v3160 as C
import min_sector_full_v3161 as F

TABS=('Dòng dẫn sóng','Luân chuyển dòng tiền','Phân tích ngành')
ALIASES={'Tổng quan ngành':TABS[0],'Sức mạnh cổ phiếu':TABS[0],'Triển vọng ngành':TABS[2],'Tài chính & Định giá':TABS[2]}
FIELDS=['broker','report_date','horizon','report_url','sector','stance','thesis','risk','page','reviewed']
STANCES=('Khả quan','Trung lập','Kém khả quan')

def route(sub):
    sub=C.normalize_sub(sub)
    return ALIASES.get(sub,sub) if ALIASES.get(sub,sub) in TABS else TABS[0]

def heatmap_groups(doc,codes):
    """Return canonical labels only, never legacy/watchlist groups in preview."""
    wanted=set(codes)
    return {k:[c for c in v if c in wanted] for k,v in P.catalog(doc)['parents'].items() if wanted.intersection(v)}

def heatmap_context(doc,ctx):
    """Use observation roster, preserve price source; unknown quotes stay unknown."""
    cat=P.catalog(doc); codes=sorted(cat['rows']); out=dict(ctx)
    out['codes']=codes;out['catalog_complete']=False;out['public_catalog']=True;out['preview_catalog']=True
    out['quotes']={c:ctx['quotes'].get(c,{'pct':None,'state':'unknown','price':None,'source':'Chưa đủ dữ liệu'}) for c in codes}
    from sector_subindustry_v33181b35a import current_catalog, UNSPLIT
    research=current_catalog(doc)
    out['research_children']={c:r['child'] for c,r in research['rows'].items() if not r['state'].startswith('EXCLUDED_') and r['child']!=UNSPLIT}
    return out

def sessions(benchmark,asof,n):
    b=pd.Series(benchmark,dtype=float);b.index=pd.to_datetime(b.index,errors='coerce').normalize();end=pd.Timestamp(asof).normalize()
    b=b[~b.index.isna()&~b.index.duplicated(keep=False)].sort_index();b=b[(b.index<=end)&b.gt(0)&b.lt(float('inf'))]
    if len(b)<n or b.index[-1]!=end:return []
    return list(b.index[-n:])

def full_members(result,parent,child=None,cap_map=None,screener=None,min_cap=0):
    t=P.member_table(result,parent,child); cap_map=cap_map or {}; t['Vốn hóa TC (tỷ)']=pd.to_numeric(t['Mã'].map(cap_map),errors='coerce').where(lambda s:s.gt(0)&s.lt(float('inf')))
    # Same analytical window as P.calculate. Left join preserves missing-price members.
    stock=result.get('technical',pd.DataFrame())
    for field in ('Giá','Vị trí giá'):
        t[field]=t['Mã'].map(stock[field]) if field in stock else None
    sc=screener if isinstance(screener,pd.DataFrame) else pd.DataFrame()
    # Only scalar fields used by this view participate in duplicate detection.
    # The screener also carries list-valued alerts/reasons that pandas cannot hash.
    if 'Mã' in sc:
        fields=[c for c in ('Mã','Score','Điểm FA','Trạng thái FA') if c in sc]
        sc=sc.loc[:,fields].drop_duplicates().drop_duplicates('Mã',keep=False).set_index('Mã')
    else:
        sc=pd.DataFrame()
    for src,dst in [('Score','Điểm kỹ thuật'),('Điểm FA','Điểm FA'),('Trạng thái FA','Trạng thái FA')]:
        t[dst]=t['Mã'].map(sc[src]) if src in sc else None
    t['Trạng thái FA']=t['Trạng thái FA'].fillna('Chưa đánh giá')
    if min_cap>0:t=t[t['Vốn hóa TC (tỷ)'].ge(min_cap)]
    return t

def calculate(doc,raw,asof,benchmark,n):
    return P.calculate(doc,raw,asof,benchmark,n)

def broker_summary(records,parents,asof,horizon):
    """One reviewed report per CTCK/horizon (latest <= asof); missing mention is not neutral.
    Explicit local editorial review, not an automated assertion of authenticity.
    """
    if not set(FIELDS).issubset(records.columns):raise ValueError('Thiếu cột mẫu CTCK')
    x=records[FIELDS].fillna('').astype(str).apply(lambda s:s.str.strip())
    x=x[(x['reviewed'].str.casefold()=='yes')&(x.horizon==str(horizon))].copy()
    x['date']=pd.to_datetime(x.report_date,format='%Y-%m-%d',errors='coerce');x=x[x.date.le(pd.Timestamp(asof).normalize())]
    if x.empty:return pd.DataFrame(),x,0
    def valid_url(s):
        try:u=urlsplit(s);return u.scheme=='https' and bool(u.hostname) and not u.username and not u.password
        except ValueError:return False
    if not (x.broker.ne('')&x.report_url.map(valid_url)&x.page.ne('')&x.sector.isin(parents)&x.stance.isin(STANCES)&x.thesis.ne('')).all():raise ValueError('Bản ghi đã duyệt thiếu bằng chứng/nhãn hợp lệ')
    x['broker_key']=x.broker.str.casefold();x=x[x.date.eq(x.groupby('broker_key').date.transform('max'))].drop_duplicates()
    if x.groupby('broker_key').report_url.nunique().gt(1).any() or x.duplicated(['broker_key','sector']).any():raise ValueError('CTCK có nhiều báo cáo/nhận định trùng cùng ngày; cần biên tập')
    total=x.broker_key.nunique();rows=[]
    for p in parents:
        sub=x[x.sector==p]; counts=sub.stance.value_counts();row={'Ngành':p,**{s:int(counts.get(s,0)) for s in STANCES},'Chưa có ý kiến đúng phạm vi':total-len(sub),'Số CTCK':total}
        rows.append(row)
    return pd.DataFrame(rows).sort_values(['Khả quan','Ngành'],ascending=[False,True]),x,total

def local_reports(path,address,root=P.ROOT):
    if not path:return pd.DataFrame(columns=FIELDS)
    p=Path(path).expanduser().resolve(strict=True)
    if address not in ('127.0.0.1','::1','localhost') or p.is_relative_to(Path(root).resolve()) or p.suffix.lower()!='.csv':raise ValueError('CSV CTCK chỉ đọc nội bộ ngoài repo')
    return pd.read_csv(p,dtype=str,keep_default_na=False,encoding='utf-8-sig')

def valuation_snapshot(members,funds,asof):
    # Read existing fundamentals file with date instead of undated guessed ratios.
    if not isinstance(funds,pd.DataFrame) or not {'Mã','Cập nhật','P/E','P/B'}.issubset(funds):return pd.DataFrame()
    x=funds.copy();x['Mã']=x['Mã'].astype(str).str.upper().str.strip();x['Ngày nguồn']=pd.to_datetime(x['Cập nhật'],dayfirst=True,errors='coerce');x=x[x['Mã'].isin(members)&x['Ngày nguồn'].le(pd.Timestamp(asof).normalize())];x=x[x['Ngày nguồn'].eq(x.groupby('Mã')['Ngày nguồn'].transform('max'))].drop_duplicates().drop_duplicates('Mã',keep=False)
    for c in ('P/E','P/B'):x[c]=pd.to_numeric(x[c],errors='coerce').where(lambda v:v.gt(0)&v.lt(float('inf')))
    return x[['Mã','Ngày nguồn','P/E','P/B']]
