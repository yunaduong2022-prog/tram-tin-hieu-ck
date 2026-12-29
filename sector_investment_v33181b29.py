"""B29: read-only investment lenses and coverage diagnostics. No canonical mutations."""
import datetime as dt
from pathlib import Path
import pandas as pd
import sector_preview_v33181b28 as P
import min_sector_leaders_v3163 as L
from sector_icb_mapping_v33181b25 import key
from sector_subindustry_v33181b27 import REVIEW_DATE, REVIEW_DAYS

# Evidence for business exposure, not an approved canonical classification or weight.
CHEM_PATH=((1,'1000','Nguyên vật liệu'),(2,'1300','Hóa chất'),(3,'1350','Hóa chất'),(4,'1353','Nhựa, cao su & sợi'))
STEEL_PATH=((1,'1000','Nguyên vật liệu'),(2,'1700','Tài nguyên Cơ bản'),(3,'1750','Kim loại'),(4,'1757','Thép và sản phẩm thép'))
EXTRA={
 'PHR':('Hóa chất',CHEM_PATH,('Cao su','BĐS khu công nghiệp'),'https://noibo.phr.vn/gioi-thieu.aspx?pid=1','Trồng và chế biến cao su; đầu tư hạ tầng khu công nghiệp.'),
 'AAA':('Hóa chất',CHEM_PATH,('Nhựa & bao bì',),'https://quote.anphatbioplastics.com/','Danh mục sản phẩm bao bì của doanh nghiệp; không suy ra tỷ trọng doanh thu.'),
 'HPG':('Thép',STEEL_PATH,('Thép xây dựng','HRC','Tôn mạ & ống thép'),'https://www.hoaphat.com.vn/introduce','Gang thép và các sản phẩm thép; không gán tỷ trọng.'),
}


def themes(doc, current=False):
    """Only dated issuer-supported exposures; not ICB-only candidates. Exclude conflicts."""
    cat=P.catalog(doc); day=dt.date.fromisoformat(doc['observed_date']); by={r['symbol']:r for r in doc['rows'] if r['exchange']=='HOSE'}
    if current:day=max(day,dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).date())
    legacy_valid=0 <= (day-REVIEW_DATE).days <= REVIEW_DAYS
    out={}
    for code,row in cat['rows'].items():
        if not legacy_valid or by[code]['mapping']!='min_label':continue
        if code in EXTRA:
            parent,path,labels,url,note=EXTRA[code]
            if row['parent']!=parent or key(by[code]['icb'])!=key(path):continue
        elif row['state'] in ('ISSUER_CANDIDATE','MULTI_BUSINESS_REVIEW') and row['evidence_url']:
            labels=tuple(x.strip() for x in row['proposed_child'].split('|') if x.strip())
            url,note=row['evidence_url'],row['reason']
        else:continue
        out[code]=dict(groups=tuple(dict.fromkeys(labels)),url=url,note=note,reviewed=REVIEW_DATE.isoformat(),state='RESEARCH_ONLY')
    from sector_subindustry_v33181b35 import exposures
    for code,rec in exposures(doc,review_day=day).items():
        if code in out:
            # Keep original evidence for its labels; add a separate note for any extra evidence.
            prev=out[code]; extra=tuple(g for g in rec['exposures'] if g not in prev['groups'])
            if extra:
                prev['groups']=tuple(dict.fromkeys((*prev['groups'],*extra)))
                prev['note'] += ' | B35: '+rec['source']+' (nhóm bổ sung, chưa xác định tỷ trọng).'
        else:
            out[code]=dict(groups=rec['exposures'],url=rec['source'],note='Hoạt động có bằng chứng; nhóm nghiên cứu, không xác định tỷ trọng.',reviewed=rec['reviewed'],state='RESEARCH_ONLY')
    from sector_subindustry_v33181b35a import classify as classify_research
    from sector_subindustry_rules_v33181b35c import SOURCES as B35C_SOURCES
    for code in sorted(set(by).intersection(B35C_SOURCES)):
        rec=classify_research(by[code],day)
        if rec['state']!='SOURCE_RESEARCH' or rec['source']!=B35C_SOURCES[code][2]:continue
        if code in out:
            prev=out[code]
            prev['groups']=tuple(dict.fromkeys((*prev['groups'],*rec['exposures'])))
            prev['note']+=' | B35C: '+rec['source']+' (hoạt động nghiên cứu, không xác định tỷ trọng).'
        else:
            out[code]=dict(groups=rec['exposures'],url=rec['source'],note='B35C: hoạt động có nguồn doanh nghiệp; không xác định tỷ trọng.',reviewed=rec['reviewed'],state='RESEARCH_ONLY')
    from sector_subindustry_rules_v33181b35d import SOURCES as B35D_SOURCES
    for code in sorted(set(by).intersection(B35D_SOURCES)):
        rec=classify_research(by[code],day)
        if rec['state']!='SOURCE_RESEARCH' or rec['source']!=B35D_SOURCES[code][2]:continue
        if code in out:
            prev=out[code]
            prev['groups']=tuple(dict.fromkeys((*prev['groups'],*rec['exposures'])))
            prev['note']+=' | B35D: '+rec['source']+' (hoạt động nghiên cứu, không xác định tỷ trọng).'
        else:
            out[code]=dict(groups=rec['exposures'],url=rec['source'],note='B35D: hoạt động có nguồn; không xác định tỷ trọng.',reviewed=rec['reviewed'],state='RESEARCH_ONLY')
    return out


def theme_members(theme_map, label):
    return sorted(c for c,r in theme_map.items() if label in r['groups'])


def reference_metadata(root=P.ROOT):
    """Local reference metadata, not point-in-time market cap. Ambiguous duplicates omitted."""
    def read(name,code,field):
        try:
            d=pd.read_csv(Path(root)/'data'/name,usecols=[code,field]);d[code]=d[code].astype(str).str.upper().str.strip()
            return d.drop_duplicates().drop_duplicates(code,keep=False).set_index(code)[field].to_dict()
        except (OSError,ValueError,KeyError):return {}
    return read('company_directory.csv','symbol','company_name'),read('stock_metadata.csv','Mã','Vốn hóa TT')


def enrich(table,names,caps):
    t=table.copy();t['Tên doanh nghiệp']=t['Mã'].map(names)
    cap=pd.to_numeric(t['Mã'].map(caps),errors='coerce');t['Vốn hóa TC (tỷ)']=cap.where(cap.gt(0)&cap.lt(float('inf')))
    return t


def theme_table(result,theme_map,label):
    """Individual metrics only, no synthetic theme index, score or turnover totals."""
    codes=theme_members(theme_map,label);rows=result['catalog']['rows'];s=result['stocks']
    t=pd.DataFrame([{'Mã':c,'Ngành chính':rows[c]['parent'],'Trạng thái':'Nghiên cứu'} for c in codes if c in rows],columns=['Mã','Ngành chính','Trạng thái']).set_index('Mã')
    return t.join(s.reindex(columns=['% kỳ','RS kỳ','GTGD TB (tỷ)','GTGD tăng (%)']),how='left').sort_values('% kỳ',ascending=False,na_position='last',kind='stable').reset_index()


def sector_table(result,order='RS kỳ'):
    d=result['sectors'].copy()
    if d.empty:
        d=pd.DataFrame([{'Ngành':p,'Rổ':len(codes),'Mã đủ kỳ':0} for p,codes in result['catalog']['parents'].items()])
    if d.empty:return d
    for c in ('% kỳ','RS kỳ','GTGD tăng (%)','Điểm ngành'):
        if c not in d:d[c]=float('nan')
    d['Độ phủ']=d['Mã đủ kỳ'].astype(str)+'/'+d['Rổ'].astype(str)
    if order not in ('RS kỳ','% kỳ','Điểm ngành'):raise ValueError('Invalid ranking')
    return d.sort_values(order,ascending=False,na_position='last',kind='stable').reset_index(drop=True)


def note(row):
    if row is None:return 'Chưa có đủ dữ liệu đánh giá ngành.'
    p,r,v=(row.get(k) for k in ('% kỳ','RS kỳ','GTGD tăng (%)'))
    a=[]
    if pd.notna(p):a.append(f'Hiệu suất bình quân {p:+.2f}%')
    else:a.append('Chưa đủ độ phủ hiệu suất ngành')
    if pd.notna(r):a.append(f'RS {r:+.2f} điểm % so với VN-Index')
    if pd.notna(p) and pd.notna(r) and p<0<r:a.append('ngành vẫn giảm nhưng giảm ít hơn thị trường')
    if pd.notna(v):a.append(f'GTGD bình quân {v:+.2f}% so kỳ trước (không phải mua ròng)')
    else:a.append('chưa đủ dữ liệu so sánh GTGD')
    return '; '.join(a)+'.'


def price_gap_audit(doc,raw,asof,benchmark):
    """Identify missing endpoint by exact common session; preserve all observed HOSE codes."""
    cat=P.catalog(doc);codes=sorted(cat['rows']);end=pd.Timestamp(asof).normalize()
    b=pd.Series(benchmark,dtype=float);b.index=pd.to_datetime(b.index,errors='coerce').normalize()
    b=b[~b.index.isna()&~b.index.duplicated(keep=False)].sort_index();b=b[(b.index<=end)&b.gt(0)&b.lt(float('inf'))]
    x=raw[['Mã','Ngày','Giá đóng cửa','Khối lượng khớp lệnh']].copy();x['Ngày']=pd.to_datetime(x['Ngày'],dayfirst=True,errors='coerce').dt.normalize();x['Mã']=x['Mã'].astype(str).str.upper().str.strip();x=x[x['Mã'].isin(codes)&x['Ngày'].isin(b.index[-121:])]
    if not x.empty:p,_=L.price_panels(x,end)
    else:p=pd.DataFrame()
    p=p.reindex(index=b.index[-121:],columns=codes)
    out=[]
    for period,n in P.PERIODS.items():
        valid=len(b)>n and b.index[-1]==end and end.date()<=dt.date.fromisoformat(doc['observed_date'])
        for c in codes:
            if not valid:reason='THIẾU LỊCH VNINDEX / SNAPSHOT'
            elif not p[c].notna().any():reason='KHÔNG CÓ GIÁ HỢP LỆ TRONG CỬA SỔ'
            elif pd.isna(p[c].iloc[-1]):reason='THIẾU GIÁ CUỐI KỲ'
            elif pd.isna(p[c].iloc[-n-1]):reason='THIẾU GIÁ ĐẦU KỲ'
            else:reason='ĐỦ GIÁ HAI MỐC'
            out.append({'Mã':c,'Kỳ':period,'Ngày cuối':str(end.date()),'Ngày đầu':str(b.index[-n-1].date()) if valid else '', 'Trạng thái':reason})
    return pd.DataFrame(out)
