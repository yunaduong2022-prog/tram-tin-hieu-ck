"""Read-only stock-page adapter to the shared sector engine. No signal or FA writes."""
from html import escape
from math import isfinite

PERIODS = {1:'Phiên',5:'Tuần',20:'Tháng',60:'Quý'}

def num(value):
    try:
        x=float(value)
        return x if isfinite(x) else None
    except (TypeError, ValueError, OverflowError): return None

def fmt(value, decimals=2, signed=False):
    x=num(value)
    if x is None: return '—'
    return format(x, f'{"+" if signed else ""},.{decimals}f').translate(str.maketrans(',.','.,'))

def price_value(value):
    """Shared sector EOD close, already in thousands VND; no rescaling."""
    x=num(value)
    return x if x is not None and x>0 else None

def scope_for(code, groups):
    return [g for g, members in groups.items() if code in members]

def select_rows(records, code, period, limit):
    """Keep shared sector table ordering. Only comparable rows get a rank."""
    rs=f'RS {period}'; eligible=[]; missing=[]; seen=set()
    for item in records:
        r=dict(item); c=str(r.get('Mã','')).strip().upper()
        if not c or c in seen: raise ValueError('Duplicate or invalid sector ticker')
        seen.add(c); r['Mã']=c
        if num(r.get(rs)) is None: r['rank']=None; missing.append(r)
        else: r['rank']=len(eligible)+1; eligible.append(r)
    rows=(eligible+missing) if limit is None else eligible[:limit]
    current=next((r for r in eligible+missing if r['Mã']==code),None)
    if current is not None and all(r['Mã']!=code for r in rows): rows.append(current)
    return rows,current,len(eligible)

def render_html(rows, current, count, total, code, sector, period, day, dark, benchmark, openable=()):
    e=lambda x:escape(str(x),quote=True)
    colors=('#19232f','#253242','#e6eef6','#a8b8c6','#354759','#6bd5b1','#ff8493','#eac17b','#91b6ff') if dark else ('#ffffff','#f0f5f4','#182c42','#526678','#dce6e3','#00794c','#bf2036','#805900','#2759a1')
    panel,soft,fg,muted,line,green,red,amber,blue=colors
    css=f'''<style>.v3189{{color:{fg};font:inherit;--p:{panel};--s:{soft};--m:{muted};--l:{line};--g:{green};--r:{red};--a:{amber};--b:{blue}}}.v3189 .vtitle{{background:{'linear-gradient(90deg,#214b47,#19232f)' if dark else 'linear-gradient(90deg,#163b70,#00814b)'};color:#fff;padding:12px 14px;border-radius:7px;font-weight:700}}.v3189 .vkpis{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:10px 0}}.v3189 .vk,.v3189 .vp{{background:var(--p);border:1px solid var(--l);border-radius:8px;padding:12px;min-width:0}}.v3189 .vk strong{{font-size:21px;display:block}}.v3189 small{{color:var(--m);font-size:12px}}.v3189 .vgrid{{display:grid;grid-template-columns:minmax(0,2.4fr) minmax(0,1fr);gap:12px;align-items:start}}.v3189 .vscroll{{overflow-x:auto}}.v3189 table{{border-collapse:collapse;width:100%;font-size:12px;white-space:nowrap;color:{fg}}}.v3189 th,.v3189 td{{text-align:right;padding:7px 6px;border-bottom:1px solid var(--l)}}.v3189 th{{background:var(--s);color:var(--m)}}.v3189 th:nth-child(-n+2),.v3189 td:nth-child(-n+2){{text-align:left}}.v3189 .vme{{background:var(--s);font-weight:700;outline:1px solid var(--b);outline-offset:-1px}}.v3189 .vbar{{display:grid;grid-template-columns:42px minmax(0,1fr) 68px;gap:6px;align-items:center;margin:9px 0;font-size:12px}}.v3189 .vtrack{{height:13px;background:var(--s);position:relative;border-radius:3px;overflow:hidden}}.v3189 .vtrack:after{{content:'';position:absolute;left:50%;top:0;height:100%;border-left:1px solid var(--m)}}.v3189 .vfill{{position:absolute;top:2px;height:9px;border-radius:2px}}.v3189 .vnote{{color:var(--m);font-size:12px;margin:8px 0 0}}@media(max-width:900px){{.v3189 .vgrid{{grid-template-columns:minmax(0,1fr)}}}}@media(max-width:450px){{.v3189 .vkpis{{grid-template-columns:1fr}}}}</style>'''
    cur=current or {}; rank=cur.get('rank'); rskey=f'RS {period}'
    def value(x,dec=2,signed=False,suffix=''):
        n=num(x);return '—' if n is None else fmt(n,dec,signed)+suffix
    def colored(x,dec=2,suffix=''):
        n=num(x); c=green if n is not None and n>0 else red if n is not None and n<0 else fg
        return f'<span style="color:{c}">{value(n,dec,True,suffix)}</span>'
    def price_cell(r):
        x=price_value(r.get('Giá')); change=num(r.get('% phiên'))
        c=green if x is not None and change is not None and change>0 else red if x is not None and change is not None and change<0 else fg
        return f'<span class="vprice" style="color:{c}">{value(x)}</span>'
    def tone(r):
        n=num(r.get('RS20')); return green if n is not None and n>=1.05 else red if n is not None and n<.95 else amber if n is not None else muted
    kpis=[('Hạng trong ngành',f'{rank}/{count}' if rank is not None else '—',f'{count}/{total} đủ RS · {max(0,total-count)} thiếu'),('RS20 · tỷ số',value(cur.get('RS20'),2),'Mốc tham chiếu 1,00'),('Điểm FA',str(cur.get('FA') or '—'),'Điểm engine hiện có')]
    kpis.insert(2,("RS "+PERIODS[period]+" · đpt",value(cur.get(rskey),2,True),"So với chuẩn kỳ chọn"))
    kp=''.join(f'<div class="vk"><small>{e(a)}</small><strong>{e(b)}</strong><small>{e(c)}</small></div>' for a,b,c in kpis)
    heads=['Hạng','Mã CP','Giá','% phiên','Vốn hóa (tỷ)','FA','Score KT¹','RS20','RS '+PERIODS[period]+' (đpt)','Vol/MA20','Xu hướng','Trạng thái']
    tr=[]; bars=[]
    import re
    from urllib.parse import urlencode
    openable=set(openable)
    bound=max([abs(num(r.get(rskey)) or 0) for r in rows]+[.01])
    for r in rows:
        c=r['Mã']; me=c==code; n=num(r.get(rskey)); status=r.get('Trạng thái') or '—'
        ticker=e(c+(' ◂' if me else ''))
        if not me and c in openable and re.fullmatch(r'[A-Z0-9]{3}',c):
            ticker=f'<a style="color:{blue};font-weight:650" href="?{urlencode({"min3155_code":c})}">{ticker}</a>'
        fa=str(r.get('FA') or '—'); fa_grade=re.search(r' ([ABCD])\*?$',fa); fa_color={'A':green,'B':green,'C':amber,'D':red}.get(fa_grade.group(1),fg) if fa_grade else fg
        vals=[e(r.get('rank') or '—'),ticker,price_cell(r),colored(r.get('% phiên'),2,'%'),value(r.get('Vốn hóa (tỷ)'),0),f'<span style="color:{fa_color}">{e(fa)}</span>',value(r.get('Điểm kỹ thuật'),1),value(r.get('RS20')),colored(n),value(r.get('Vol/MA20'),2,suffix='x'),e(r.get('Xu hướng') or '—'),f'<span style="color:{tone(r)}">{e(status)}</span>']
        tr.append('<tr'+(' class="vme"' if me else '')+'>'+''.join('<td>'+v+'</td>' for v in vals)+'</tr>')
        w=abs(n)/bound*50 if n is not None else 0; left=50-w if n is not None and n<0 else 50
        color=blue if me else green if n is not None and n>=0 else red
        bars.append(f'<div class="vbar"><b>{e(c)}</b><div class="vtrack"><div class="vfill" style="left:{left:.4f}%;width:{w:.4f}%;background:{color}"></div></div><span>{colored(n)}</span></div>')
    note=(f'{code} xếp hạng {rank}/{count} theo thứ tự bảng Sức mạnh ngành.' if rank else f'{code}: chưa đủ dữ liệu xếp hạng kỳ chọn.')
    if num(cur.get(rskey)) is not None: note+=f' RS kỳ {value(cur[rskey],2,True)} điểm phần trăm so với chuẩn so sánh.'
    from research_ui_v3197 import SECTOR_CSS
    return css+SECTOR_CSS+'<style>.v3189 .vkpis{grid-template-columns:repeat(4,minmax(0,1fr))}@media(max-width:650px){.v3189 .vkpis{grid-template-columns:repeat(2,minmax(0,1fr))}}</style>'+f'<section class="v3189"><div class="vtitle">TOP CỔ PHIẾU MẠNH · {e(sector.upper())}</div><p class="vnote">EOD {e(day)} · {e(PERIODS[period])} ({period} phiên) · {e(benchmark)}</p><div class="vkpis">{kp}</div><div class="vgrid"><div class="vp"><b>Xếp hạng sức mạnh ngành</b><div class="vscroll"><table><thead><tr>'+''.join('<th>'+e(h)+'</th>' for h in heads)+'</tr></thead><tbody>'+''.join(tr)+'</tbody></table></div></div><div class="vp"><b>RS kỳ · điểm phần trăm</b>'+(''.join(bars) or '<p>Chưa có dữ liệu.</p>')+'<small>Vạch giữa = 0; bên trái yếu hơn chuẩn, bên phải mạnh hơn chuẩn.</small></div></div><p class="vnote">'+e(note)+'</p><p class="vnote">¹ Score KT là Score gốc của bộ lọc, không phải điểm TA /100. RS kỳ = chênh lệch hiệu suất (đpt); RS20 là tỷ số, &gt;1 là mạnh hơn VN-Index khi có chỉ số thật. FA * là tham khảo/khác EOD; — thiếu dữ liệu. Giá: đóng cửa EOD (nghìn đồng/CP), cùng phiên xếp hạng. Vốn hóa từ Stock Master. Không phải tín hiệu mua/bán.</p></section>'

def render(st, code, groups, raw, mkt, benchmark, screener, frames_d, day, caps, fa_lookup, dark, open_symbol=None):
    import pandas as pd
    import min_sector_v3160 as sector_engine
    from engine import _rs
    from stock_strength_v3152 import metrics_for_bars,PRICE,HIGH,LOW,VOL
    from stock_navigation_v311 import anchor
    anchor(st,'sector-strength')
    grouped=sector_engine.groups_for(groups); names=scope_for(code,grouped)
    if not names:
        st.subheader('TOP cổ phiếu mạnh cùng ngành');st.caption('Mã chưa có phân ngành trong module Ngành.');return
    with st.container(key='min3189_strength'):
        a,b,c=st.columns([2,3,2]); name=a.selectbox('Ngành',names,key='min3189_sector_'+code)
        period=b.radio('Khung sức mạnh',tuple(PERIODS),index=2,format_func=PERIODS.get,horizontal=True,key='min3189_period_'+code)
        limit=c.selectbox('Phạm vi',(5,10,None),format_func=lambda n:f'TOP {n}' if n else 'Toàn ngành',key='min3189_limit_'+code)
        members=grouped[name]; day=pd.Timestamp(day).normalize()
        if pd.isna(day):st.info('Chưa có ngày dữ liệu EOD.');return
        d=raw.loc[raw['Mã'].isin(members),['Mã','Ngày',PRICE,HIGH,LOW,VOL]].copy()
        d['Ngày']=pd.to_datetime(d['Ngày'],errors='coerce').dt.normalize();d=d[d['Ngày'].le(day)]
        # Match the shared engine's market calendar: include other stocks' dates, not just this sector.
        all_raw=raw[['Mã','Ngày',PRICE,VOL]].copy()
        _, stock, actual=sector_engine.analytics(all_raw,mkt,{name:members},day)
        if actual is None or pd.Timestamp(actual).normalize()!=day or stock.empty:
            st.info('Chưa đủ dữ liệu cùng phiên EOD để xếp hạng ngành.');return
        table=sector_engine.stock_table(stock,members,caps,screener,0,period)
        required={'Mã','Giá',f'RS {period}','Điểm kỹ thuật','Vốn hóa (tỷ)'}
        if not required.issubset(table.columns):raise ValueError('Sector table contract differs')
        shown,current,n=select_rows(table.to_dict('records'),code,period,limit)
        if current is None:
            current={'Mã':code,'rank':None,'Vốn hóa (tỷ)':caps.get(code)}
            shown.append(current)
        # The screener may use a proxy. Never label proxy as VN-Index or compute its ratio.
        real_index='vn-index' in str(benchmark).lower() and 'proxy' not in str(benchmark).lower()
        index=pd.Series(mkt).copy();index.index=pd.to_datetime(index.index,errors='coerce').normalize();index=index.sort_index()
        sc=screener.drop_duplicates('Mã',keep=False).set_index('Mã')
        for r in shown:
            symbol=r['Mã']; s=sc.loc[symbol] if symbol in sc.index else {}; g=d[d['Mã'].eq(symbol)].sort_values('Ngày')
            fresh=not g.empty and g['Ngày'].iat[-1]==day and not g['Ngày'].duplicated().any()
            r['Giá']=price_value(r.get('Giá')) if fresh else None
            r['% phiên']=stock.loc[symbol,'% 1p'] if symbol in stock.index else None
            r['FA']=fa_lookup(symbol) if fa_lookup else '—'
            # Reuse grade thresholds; partial /85 must not be assigned an A–D grade.
            import re
            match=re.fullmatch(r'(\d+(?:\.\d+)?)/100(\*)?',str(r['FA']))
            if match:
                from vip_picks import grade_of
                from port_fa import SYMBOLS,score_grade
                value=float(match.group(1));grade=score_grade(value) if symbol in SYMBOLS else grade_of(value)
                r['FA']=f'{match.group(1)} {grade}' + (match.group(2) or '')
            r['RS20']=r['RS60']=r['Vol/MA20']=None;r['Xu hướng']=r['Trạng thái']='—'
            if not fresh:r['Điểm kỹ thuật']=None
            if fresh:
                for k in (20,60):
                    # Guard exact endpoint dates before calling the existing ratio formula.
                    dates=g['Ngày'].tail(k+1).tolist()
                    if real_index and len(dates)==k+1 and not index.index.has_duplicates and dates==index.loc[:day].tail(k+1).index.tolist() and all(num(x) is not None and num(x)>0 for x in index.reindex(dates)) and all(num(x) is not None and num(x)>0 for x in g[PRICE].tail(k+1)):
                        r[f'RS{k}']=num(_rs(g,index,k))
                bars=list(g[['Ngày',PRICE,HIGH,LOW,VOL]].tail(250).itertuples(index=False,name=None))
                r['Vol/MA20']=metrics_for_bars(bars,[],day).get('x20')
                score=num(s.get('Score')); align=str(s.get('MA align',''))
                if align=='Đã align':r['Xu hướng']='Tăng'
                elif score is not None:r['Xu hướng']='Tích lũy' if score>=4 else 'Trung tính'
                rs=r['RS20']
                if rs is not None:r['Trạng thái']='Khỏe' if rs>=1.05 else 'Theo dõi' if rs>=.95 else 'Yếu / chờ'
        # `current` is the same row object as the displayed selected row when present.
        st.html(render_html(shown,current,n,len(set(members)),code,name,period,str(day.date()),dark,benchmark,openable=sc.index))
        st.caption('Hạng theo MIN Sector: điểm kỹ thuật giảm dần, sau đó RS kỳ chọn giảm dần; không tự xếp lại theo RS20. Loại khỏi hạng các mã thiếu RS kỳ chọn. Nếu nguồn chuẩn là proxy, RS kỳ chỉ so với proxy.')
        choices=[r['Mã'] for r in shown if r['Mã']!=code and r['Mã'] in sc.index]
        if choices and open_symbol:
            x,y=st.columns([3,1]); selected=x.selectbox('Mở phân tích mã cùng ngành',choices,key='min3189_open_'+code)
            if y.button('Xem cổ phiếu',key='min3189_go_'+code):open_symbol(selected)
