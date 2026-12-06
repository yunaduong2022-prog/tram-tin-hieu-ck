"""Read-only heatmap presentation. No financial calculations or filter changes."""
from html import escape
import math

MODES = ('Nhóm ngành', 'Treemap', 'Ô bằng nhau')
WEIGHTS = {'Vốn hóa': ('cap', 'tỷ đồng'), 'GTGD ước tính': ('value', 'tỷ đồng'), 'Khối lượng': ('volume', 'CP')}
SORTS = {'Mã A → Z': ('code', False), 'Vốn hóa': ('cap', True), '% thay đổi': ('pct', True), 'RS': ('rs', True), 'Thanh khoản': ('value', True)}
LEGEND = {'ceiling':'Trần', 'up':'Tăng', 'flat':'Tham chiếu', 'down':'Giảm', 'floor':'Sàn', 'unknown':'Thiếu dữ liệu'}
COLORS = {'ceiling':('#E28BF0','#83249A',(192,76,209)), 'up':('#91E6AB','#166534',(34,139,74)), 'flat':('#E7C45E','#805B00',(198,151,37)), 'down':('#F4A0AC','#A52840',(192,68,92)), 'floor':('#60D5EF','#075E78',(25,150,183)), 'unknown':('#A7B5C9','#52675E',(128,139,151))}
OTHER = 'Khác / chưa phân loại'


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


def tiles_html(rows,dark,grouped=False):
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
    # Fixed-width responsive cards; scroll within each card to avoid one very tall industry stretching the grid.
    chunks=[]
    for name,members in sorted(groups.items(),key=lambda x:(x[0]==OTHER,x[0])):
        chunks.append(f'<section style="background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px;min-width:0"><b>{escape(name)} · {len(members)} mã</b>'
                      '<div style="display:grid;grid-template-columns:1fr 1fr 1fr 1.2fr;gap:4px;font-size:11px;color:var(--muted);padding:6px 7px"><span>Mã</span><span>Giá</span><span>%</span><span style="text-align:right">KL (CP)</span></div>'
                      '<div style="display:grid;gap:3px;max-height:390px;overflow-y:auto">'+''.join(map(tile,members))+'</div></section>')
    return '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,235px),1fr));gap:8px;align-items:start">'+''.join(chunks)+'</div>'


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
        add('root','Rổ mã hiển thị','',total,base,f'{fmt(total)} {unit}','')
        groups={}
        for r in visible:groups.setdefault(r['sector'] if grouped else '',[]).append(r)
        for i,(g,members) in enumerate(groups.items()):
            parent='root'
            if grouped:
                parent=f'g:{i}';value=sum(r[field] for r in members)
                add(parent,escape(g),'root',value,base,f'{len(members)} mã · {fmt(value)} {unit}','')
            for r in members:
                add('s:'+r['code'],escape(r['code']),parent,r[field],palette(r,dark)[1],escape(tip(r)).replace(' | ','<br>'),pct_text(r))
    return result,excluded


def figure(payload,dark):
    import plotly.graph_objects as go
    p=payload
    fig=go.Figure(go.Treemap(ids=p['ids'],labels=p['labels'],parents=p['parents'],values=p['values'],branchvalues='total',
                             marker=dict(colors=p['colors'],line=dict(color='#151922' if dark else '#FFFFFF',width=1)),
                             text=p['text'],texttemplate='%{label}<br>%{text}',hovertext=p['hovertext'],hovertemplate='%{hovertext}<extra></extra>',
                             textfont=dict(color='#EDF2F7' if dark else '#19342C'),sort=False,tiling=dict(pad=2)))
    fig.update_layout(height=580,margin=dict(t=16,b=4,l=0,r=0),paper_bgcolor='rgba(0,0,0,0)',font=dict(color='#EDF2F7' if dark else '#19342C'),uniformtext=dict(minsize=10,mode='hide'))
    return fig


def render(rows,dark,key,default_mode,on_open):
    import streamlit as st
    if not rows:
        st.info('Không có mã trong phạm vi hiển thị.');return
    a,b,c=st.columns([1.3,1,1],gap='small')
    mode=a.selectbox('Kiểu bản đồ',MODES,index=MODES.index(default_mode),key=key+'_mode')
    sort=b.selectbox('Sắp xếp bản đồ',list(SORTS),index=1 if default_mode=='Treemap' else 0,key=key+'_sort')
    grouped=c.checkbox('Phân nhóm ngành',value=True,key=key+'_group') if mode=='Treemap' else mode=='Nhóm ngành'
    rows=order(rows,sort)
    st.markdown(legend_html(dark),unsafe_allow_html=True)
    st.caption(f'{len(rows)} mã · Màu theo giá EOD; * = trần/sàn ước tính. Mỗi mã thuộc một ngành theo thứ tự cấu hình; không nhân đôi vốn hóa. Giá nghìn đồng, KL khớp lệnh (CP; K = nghìn, M = triệu, B = tỷ).')
    if mode=='Treemap':
        weight=st.segmented_control('Kích thước ô',list(WEIGHTS),default='Vốn hóa',key=key+'_weight') or 'Vốn hóa'
        payload,excluded=tree_payload(rows,weight,grouped,dark)
        if payload['ids']:
            st.plotly_chart(figure(payload,dark),use_container_width=True,key=key+'_plot',config={'displaylogo':False})
        else:st.info('Không có trọng số dương hợp lệ cho chế độ này. Chọn cách hiển thị khác.')
        st.caption(f'{len(rows)-len(excluded)}/{len(rows)} mã có trọng số dương. GTGD = giá đóng cửa × KL khớp lệnh, chỉ là ước tính.')
        if excluded:
            with st.expander(f'{len(excluded)} mã thiếu trọng số hoặc bằng 0 (không vẽ theo diện tích)',expanded=False):
                st.markdown(tiles_html(excluded,dark),unsafe_allow_html=True)
    else:
        st.markdown(tiles_html(rows,dark,grouped),unsafe_allow_html=True)
    a,b=st.columns([3,1],gap='small')
    code=a.selectbox('Xem biểu đồ chi tiết', [r['code'] for r in rows],key=key+'_detail')
    if b.button('Mở biểu đồ',key=key+'_open',use_container_width=True) and code:
        on_open(code)
