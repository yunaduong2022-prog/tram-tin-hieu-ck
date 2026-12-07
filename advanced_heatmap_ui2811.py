"""Read-only heatmap presentation. No financial calculations or filter changes."""
from html import escape
import math

MODES = ('Nhóm ngành', 'Treemap', 'Ô bằng nhau')
WEIGHTS = {'Vốn hóa': ('cap', 'tỷ đồng'), 'GTGD ước tính': ('value', 'tỷ đồng'), 'Khối lượng': ('volume', 'CP')}
SORTS = {'Mã A → Z': ('code', False), 'Vốn hóa': ('cap', True), '% thay đổi': ('pct', True), 'RS': ('rs', True), 'Thanh khoản': ('value', True)}
LEGEND = {'ceiling':'Trần', 'up':'Tăng', 'flat':'Tham chiếu', 'down':'Giảm', 'floor':'Sàn', 'unknown':'Thiếu dữ liệu'}
COLORS = {'ceiling':('#E28BF0','#83249A',(192,76,209)), 'up':('#91E6AB','#166534',(34,139,74)), 'flat':('#E7C45E','#805B00',(198,151,37)), 'down':('#F4A0AC','#A52840',(192,68,92)), 'floor':('#60D5EF','#075E78',(25,150,183)), 'unknown':('#A7B5C9','#52675E',(128,139,151))}
OTHER = 'Khác / chưa phân loại'
SECTOR_SORTS = ('Vốn hóa', 'Hiệu suất ngành', 'Số lượng mã', 'A → Z')


def number(v):
    try:
        f=float(v)
        return f if math.isfinite(f) else None
    except (TypeError, ValueError, OverflowError):
        return None


def positive(v):
    x=number(v)
    return x if x is not None and x>0 else None


def nonnegative(v):
    x=number(v)
    return x if x is not None and x>=0 else None


def sector_map(groups):
    """Use the first configured non-ecosystem industry; never duplicate a ticker."""
    result={}
    for group,codes in groups.items():
        if group.startswith('Họ ') or group in ('VN30','Danh mục cũ của bạn'):
            continue
        for code in codes:
            result.setdefault(str(code).strip().upper(),group)
    return result


def prepare(rows, latest_rows, caps, funds, groups, classify, fa_key='Điểm FA'):
    sectors=sector_map(groups)
    latest={str(r['Mã']).strip().upper():r for r in latest_rows}
    out=[]; seen=set()
    for r in rows:
        code=str(r['Mã']).strip().upper()
        if not code or code in seen: continue
        seen.add(code)
        price=positive(r.get('Giá'))
        p=classify(code,r.get('Giá'),r.get('Chg_%'))
        state=p.state if p.state in LEGEND else 'unknown'
        pct=number(p.pct)
        bar=latest.get(code,{})
        close=positive(bar.get('Giá đóng cửa'))
        # Volume is from the current EOD bar only; do not join a stale price to new volume.
        volume=nonnegative(bar.get('Khối lượng khớp lệnh')) if price is not None and close is not None and math.isclose(price,close,rel_tol=1e-7,abs_tol=1e-7) else None
        value=price*volume/1e6 if volume is not None else None # thousand VND × shares / 1e6 = billion VND
        name=(funds.get(code) or {}).get('Tên công ty','')
        name=name.strip() if isinstance(name,str) and name.strip().lower() not in ('nan','none','-') else ''
        out.append(dict(code=code,sector=sectors.get(code,OTHER),name=name,price=price,pct=pct,state=state,
                        estimated=state in ('ceiling','floor') and not p.verified,cap=positive(caps.get(code)),
                        volume=volume,value=value,fa=number(r.get(fa_key)),rs=number(r.get('RS20',r.get('RS vs VNI')))))
    return out


def order(rows,sort):
    field,desc=SORTS[sort]
    if field=='code':return sorted(rows,key=lambda r:r['code'])
    return sorted(rows,key=lambda r:(r[field] is None,-r[field] if r[field] is not None and desc else 0,r['code']))


def fmt(x,dec=2):return '—' if x is None else f'{x:,.{dec}f}'


def volume_short(x):
    if x is None:return '—'
    if x>=1e9:return f'{x/1e9:.1f}B'
    if x>=1e6:return f'{x/1e6:.1f}M'
    if x>=1e3:return f'{x/1e3:.1f}K'
    return fmt(x,0)


def pct_text(r):
    p=r['pct']
    return ('—' if p is None else '0.00%' if r['state']=='flat' and abs(p)<1e-8 else f'{p:+.2f}%')+('*' if r['estimated'] else '')


def tip(r):
    return (f"{r['code']} · {r['name'] or 'Chưa có tên'} | {r['sector']} | {LEGEND[r['state']]} {pct_text(r)} | "
            f"Giá: {fmt(r['price'])} nghìn | Vốn hóa: {fmt(r['cap'],0)} tỷ | KL: {fmt(r['volume'],0)} CP | "
            f"GTGD ước tính: {fmt(r['value'])} tỷ | FA: {fmt(r['fa'])} | RS: {fmt(r['rs'])}")


def palette(r,dark):
    d,l,rgb=COLORS[r['state']]
    magnitude=min(abs(r['pct'] or 0)/7,1)
    a=((.10+.25*magnitude) if dark else (.08+.20*magnitude)) if r['state'] in ('up','down','floor','ceiling') else (.12 if dark else .10)
    base=(37,46,58) if dark else (245,248,247)
    bg='#'+''.join(f'{round(x*(1-a)+y*a):02x}' for x,y in zip(base,rgb))
    return (d if dark else l),bg


def legend_html(dark):
    return '<div style="display:flex;flex-wrap:wrap;gap:6px 14px;font-size:12px;margin:4px 0 12px">'+''.join(
        f'<span style="color:{v[0 if dark else 1]}">● {LEGEND[k]}</span>' for k,v in COLORS.items())+'</div>'


def tiles_html(rows,dark,grouped=False,expanded=False,sector_sort="Vốn hóa"):
    def tile(r):
        fg,bg=palette(r,dark); t=escape(tip(r),quote=True)
        if grouped:
            return (f'<div title="{t}" style="background:{bg};color:{fg};border-radius:4px;padding:5px 7px;display:grid;grid-template-columns:1fr 1fr 1fr 1.2fr;gap:4px;align-items:center;font-size:12px;font-variant-numeric:tabular-nums">'
                    f'<b>{escape(r["code"])}</b><span>{fmt(r["price"])}</span><span>{pct_text(r)}</span><span style="text-align:right">{volume_short(r["volume"])}</span></div>')
        return (f'<div title="{t}" style="background:{bg};color:{fg};border:1px solid {fg}66;border-radius:5px;padding:8px;text-align:center;font-size:12px">'
                f'<b>{escape(r["code"])}</b><div>{pct_text(r)}</div></div>')
    if not grouped:
        return '<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(78px,1fr));gap:5px">'+''.join(map(tile,rows))+'</div>'
    groups={}
    for r in rows:groups.setdefault(r['sector'],[]).append(r)
    # Masonry via native CSS multicolumn: independent vertical stacks, responsive width.
    chunks=[]
    for name,members in order_sectors(groups,sector_sort):
        mean,count=sector_performance(members)
        fg=COLORS['unknown' if mean is None else 'up' if mean>0 else 'down' if mean<0 else 'flat'][0 if dark else 1]
        summary='—' if mean is None else f'{mean:+.2f}%'
        coverage=f'{count}/{len(members)} mã có % EOD'
        card='#1D2531' if dark else '#FFFFFF'
        line='#34404F' if dark else '#CEDBD5'
        muted='#A8B5C5' if dark else '#52675E'
        chunks.append(f'<section style="display:inline-block;width:100%;box-sizing:border-box;vertical-align:top;break-inside:avoid;margin:0 0 8px;background:var(--card,{card});border:1px solid var(--line,{line});border-radius:8px;padding:8px;min-width:0">'
                      f'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:6px"><b style="overflow-wrap:anywhere">{escape(name)}</b><b title="Trung bình cộng % EOD của các mã có dữ liệu trong nhóm" style="color:{fg};white-space:nowrap">{summary}</b></div>'
                      f'<div style="font-size:11px;color:{muted};padding-top:3px">{coverage}</div>'
                      f'<div style="display:grid;grid-template-columns:1fr 1fr 1fr 1.2fr;gap:4px;font-size:11px;color:{muted};padding:6px 7px"><span>Mã</span><span>Giá</span><span>%</span><span style="text-align:right">KL (CP)</span></div>'
                      f'<div style="display:grid;gap:3px;max-height:{650 if expanded else 390}px;overflow-y:auto">'+''.join(map(tile,members))+'</div></section>')
    return '<div style="columns:235px 4;column-gap:8px;column-fill:balance;padding-top:8px">'+''.join(chunks)+'</div>'


def sector_performance(rows):
    """Equal-weight EOD price changes, only finite known observations; no imputation."""
    values=[number(r.get('pct')) for r in rows if r.get('state')!='unknown']
    values=[v for v in values if v is not None]
    return (math.fsum(values)/len(values),len(values)) if values else (None,0)


def order_sectors(groups,sort):
    def key(item):
        name,members=item
        if sort=='Vốn hóa':
            vals=[positive(r.get('cap')) for r in members]
            vals=[v for v in vals if v is not None]
            score=math.fsum(vals) if vals else None
        elif sort=='Hiệu suất ngành':score=sector_performance(members)[0]
        elif sort=='Số lượng mã':score=len(members)
        else:score=0
        return (name==OTHER,score is None,-score if score is not None else 0,name.casefold())
    return sorted(groups.items(),key=key)


def tree_color(r,dark):
    """Stronger, but muted, treemap-only palette; retain semantic price class."""
    rgb={'ceiling':(166,83,185),'up':(42,158,91),'flat':(155,124,45),
         'down':(187,77,96),'floor':(36,143,173),'unknown':(115,130,150)}[r['state']]
    magnitude=min(abs(number(r.get('pct')) or 0)/7,1)
    if r['state']=='unknown':a=.22 if dark else .16
    elif r['state']=='flat':a=.48 if dark else .30
    else:a=(.36+.37*magnitude) if dark else (.23+.35*magnitude)
    base=(37,46,58) if dark else (245,248,247)
    return '#'+''.join(f'{round(x*(1-a)+y*a):02x}' for x,y in zip(base,rgb))


def tree_payload(rows,weight,grouped,dark):
    field,unit=WEIGHTS[weight]
    visible=[r for r in rows if positive(r[field]) is not None]
    excluded=[r for r in rows if positive(r[field]) is None]
    result={k:[] for k in ('ids','labels','parents','values','colors','hovertext','text')}
    def add(i,l,p,v,c,h,t):
        for k,x in zip(result,(i,l,p,v,c,h,t)):result[k].append(x)
    base='#252E3A' if dark else '#E1EBE5'
    if visible:
        total=sum(r[field] for r in visible)
        add('root','Rổ mã','',total,base,f'{fmt(total)} {unit}','')
        groups={}
        for r in visible:groups.setdefault(r['sector'] if grouped else '',[]).append(r)
        for i,(g,members) in enumerate(sorted(groups.items(),key=lambda x:(x[0]==OTHER,-sum(r[field] for r in x[1]),x[0]))):
            parent='root'
            if grouped:
                parent=f'g:{i}';value=sum(r[field] for r in members)
                mean,count=sector_performance(members)
                change='—' if mean is None else f'{mean:+.2f}%'
                add(parent,escape(g)+' · '+change,'root',value,base,f'{len(members)} mã · {fmt(value)} {unit}<br>TB % EOD: {change} ({count}/{len(members)} mã có %)',change)
            for r in members:
                add('s:'+r['code'],escape(r['code']),parent,r[field],tree_color(r,dark),escape(tip(r)).replace(' | ','<br>'),pct_text(r))
    return result,excluded


def figure(payload,dark,expanded=False):
    import plotly.graph_objects as go
    p=payload
    fig=go.Figure(go.Treemap(ids=p['ids'],labels=p['labels'],parents=p['parents'],values=p['values'],branchvalues='total',
                             marker=dict(colors=p['colors'],line=dict(color='#151922' if dark else '#FFFFFF',width=1)),
                             text=p['text'],texttemplate=[('<b>%{label}</b><br>%{text}' if i.startswith('s:') else '%{label}') for i in p['ids']],textposition='middle center',hovertext=p['hovertext'],hovertemplate='%{hovertext}<extra></extra>',
                             textfont=dict(color='#EDF2F7' if dark else '#19342C',size=14),pathbar=dict(visible=True,textfont=dict(size=12)),sort=False,tiling=dict(pad=1,packing='squarify')))
    fig.update_layout(height=850 if expanded else 580,margin=dict(t=8,b=4,l=0,r=0),paper_bgcolor='rgba(0,0,0,0)',font=dict(color='#EDF2F7' if dark else '#19342C'))
    return fig


def scale_html(dark):
    # Actual treemap colors; +/-7% is the saturation cap, not a price limit.
    samples=[(p,'down' if p<0 else 'up' if p>0 else 'flat') for p in (-7,-4,-1,0,1,4,7)]
    cells=''.join(f'<div style="flex:1;min-width:0;text-align:center"><div style="height:12px;background:{tree_color(dict(state=k,pct=p),dark)}"></div><span>{p:+g}%</span></div>' for p,k in samples)
    return '<div style="font-size:11px;padding:8px 0 12px"><div style="display:flex;gap:1px">'+cells+'</div><div style="padding-top:4px">Màu nền bão hòa từ |7%|; trần/sàn theo trạng thái giá, không theo thang này.</div></div>'


def render(rows,dark,key,default_mode,on_open):
    import streamlit as st
    if not rows:
        st.info('Không có mã trong phạm vi hiển thị.');return
    # Mode-specific sort keys prevent a previous grid A-Z selection overriding the new sector default.
    a,b,c,d,e=st.columns([1.15,1.05,1.35,.85,.65],gap='small',vertical_alignment='bottom')
    mode=a.selectbox('Kiểu bản đồ',MODES,index=MODES.index(default_mode),key=key+'_mode')
    default_sort='Vốn hóa' if mode=='Treemap' else '% thay đổi' if mode=='Nhóm ngành' else 'Mã A → Z'
    sort=b.selectbox('Sắp xếp',list(SORTS),index=list(SORTS).index(default_sort),key=key+'_sort_'+str(MODES.index(mode)))
    weight=c.selectbox('Kích thước ô',list(WEIGHTS),index=0,key=key+'_weight') if mode=='Treemap' else 'Vốn hóa'
    sector_sort=c.selectbox('Sắp xếp ngành',SECTOR_SORTS,index=0,key=key+'_sector_sort') if mode=='Nhóm ngành' else 'Vốn hóa'
    grouped=d.checkbox('Nhóm ngành',value=True,key=key+'_group') if mode=='Treemap' else mode=='Nhóm ngành'
    expanded=e.checkbox('Phóng to',value=False,key=key+'_expanded') if mode!='Ô bằng nhau' else False
    rows=order(rows,sort)
    with st.expander('Thông tin & phương pháp tính',expanded=False):
        st.write('Mỗi mã thuộc một ngành theo thứ tự cấu hình. Giá nghìn đồng, KL khớp lệnh (CP; K = nghìn, M = triệu, B = tỷ). Hiệu suất ngành = trung bình cộng % EOD của mã có dữ liệu trong nhóm hiển thị (Treemap: mã có trọng số dương); không phải RS hay chỉ số theo vốn hóa. Vốn hóa ngành = tổng vốn hóa đã biết của các mã trong nhóm. GTGD ước tính = giá đóng cửa × KL khớp lệnh.')
    intro=(f'<div style="padding:8px 0 14px;line-height:1.5;font-size:12px">{legend_html(dark)}'
           f'{len(rows)} mã · Giá EOD · * = trần/sàn ước tính</div>')
    if mode=='Treemap':
        st.markdown(intro,unsafe_allow_html=True)
        payload,excluded=tree_payload(rows,weight,grouped,dark)
        if payload['ids']:
            st.plotly_chart(figure(payload,dark,expanded),use_container_width=True,key=key+'_plot',config={'displaylogo':False})
            st.markdown(scale_html(dark),unsafe_allow_html=True)
        else:st.info('Không có trọng số dương hợp lệ cho chế độ này. Chọn cách hiển thị khác.')
        st.caption(f'{len(rows)-len(excluded)}/{len(rows)} mã có trọng số dương. GTGD = giá đóng cửa × KL khớp lệnh, chỉ là ước tính.')
        if excluded:
            with st.expander(f'{len(excluded)} mã thiếu trọng số hoặc bằng 0 (không vẽ theo diện tích)',expanded=False):
                st.markdown(tiles_html(excluded,dark),unsafe_allow_html=True)
    else:
        st.markdown(intro+tiles_html(rows,dark,grouped,expanded,sector_sort),unsafe_allow_html=True)
    a,b=st.columns([3,1],gap='small')
    code=a.selectbox('Xem biểu đồ chi tiết', [r['code'] for r in rows],key=key+'_detail')
    if b.button('Mở biểu đồ',key=key+'_open',use_container_width=True) and code:
        on_open(code)


TREND_FIELDS=('Tăng','Giảm','Lẫn lộn','Chưa đủ dữ liệu')
FA_GRADES=('Rất tốt','Tốt','Khá','Trung bình','Yếu','Chưa đánh giá')


def trend_html(rows,total,dark):
    colors=('#287D50','#984957','#79602B','#4B5563') if dark else ('#4A9968','#CC7889','#AA873B','#788492')
    fg='#EDF2F7' if dark else '#19342C'
    parts=[f'<div style="padding:10px 0 16px;color:{fg};font-size:13px"><b>Phân bố xu hướng · {total} mã</b>']
    for r in rows:
        n=sum(r[k] for k in TREND_FIELDS)
        parts.append(f'<div style="padding-top:10px;display:flex;justify-content:space-between;gap:8px"><b>{escape(r["Khung"])}</b><span>{(r["Tăng"]/n*100 if n else 0):.1f}% mã tăng</span></div>')
        parts.append('<div style="display:flex;overflow:hidden;border-radius:5px;height:25px;margin:4px 0">')
        for k,c in zip(TREND_FIELDS,colors):
            v=r[k];pct=v/n*100 if n else 0
            if v:parts.append(f'<div title="{escape(k)}: {v} ({pct:.1f}%)" style="width:{pct:.8f}%;background:{c};display:flex;align-items:center;justify-content:center;color:white;font-size:11px;overflow:hidden">{v if pct>=9 else ""}</div>')
        parts.append('</div>')
    parts.append('<div style="display:flex;flex-wrap:wrap;gap:8px 16px;padding-top:8px">'+''.join(f'<span><span style="color:{c}">●</span> {k}</span>' for k,c in zip(TREND_FIELDS,colors))+'</div></div>')
    return ''.join(parts)


def fa_color(grade,dark):
    palette=('#4ADE80','#86D9A0','#83B4EF','#E7C45E','#F87171','#A7B5C9') if dark else ('#047857','#166534','#1D4ED8','#805B00','#B91C1C','#52675E')
    return dict(zip(FA_GRADES,palette)).get(str(grade),palette[-1])


def fa_summary(records,score,grade,status):
    counts={k:0 for k in FA_GRADES};other=0;scored=0;full=0;statuses={}
    for r in records:
        g=str(r.get(grade))
        if g in counts:counts[g]+=1
        else:other+=1
        if number(r.get(score)) is not None:scored+=1
        v=r.get(status)
        label=str(v).strip() if v is not None else ''
        if label.lower() in ('','nan','none','<na>','nat'):label='Chưa rõ trạng thái'
        if ' '.join(label.casefold().split()) in ('đủ chỉ tiêu','đủ chỉ tiêu fa'):full+=1
        statuses[label]=statuses.get(label,0)+1
    return dict(total=len(records),scored=scored,full=full,grades=counts,other=other,statuses=statuses)


def fa_summary_html(summary,dark):
    n=summary['total']; fg='#EDF2F7' if dark else '#19342C';muted='#A8B5C5' if dark else '#52675E'
    line='#34404F' if dark else '#CEDBD5';card='#1D2531' if dark else '#FFFFFF'
    def metric(label,value):
        return f'<div style="border:1px solid {line};background:{card};padding:8px;border-radius:6px"><span style="font-size:11px;color:{muted}">{label}</span><br><b style="font-size:18px">{value}/{n}</b><span style="font-size:11px;color:{muted}"> · {value/n*100 if n else 0:.1f}%</span></div>'
    metrics=metric('Có điểm FA',summary['scored'])+metric('Chưa có điểm FA',n-summary['scored'])+metric('Trạng thái Đủ chỉ tiêu',summary['full'])
    grades=''.join(f'<span style="color:{fa_color(k,dark)};white-space:nowrap"><b>{escape(k)}</b> {v}</span>' for k,v in summary['grades'].items())
    if summary['other']:grades+=f'<span>Khác / chưa rõ: {summary["other"]}</span>'
    return f'<div style="color:{fg};padding:8px 0 16px;font-size:13px"><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(155px,1fr));gap:6px">{metrics}</div><div style="display:flex;flex-wrap:wrap;gap:8px 18px;padding-top:12px">{grades}</div></div>'


def fa_styler(frame,score,grade,cap,dark):
    # Work on display copy; preserve numeric dtypes for native sorting.
    def style_row(row):
        c=fa_color(row.get(grade),dark)
        return ['color:'+c+';font-weight:700' if col in (score,grade) else '' for col in row.index]
    formats={c:'{:,.2f}' for c in ('Giá',score) if c in frame.columns}
    if cap in frame.columns:formats[cap]='{:,.0f}'
    return frame.style.format(formats,na_rep='—').apply(style_row,axis=1)
