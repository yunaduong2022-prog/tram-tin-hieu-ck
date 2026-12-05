"""MIN rotation: transparent relative-return coordinates, not proprietary RRG/JdK."""
import math
import numpy as np
import pandas as pd
from vnindex_auto import C,V,INDEX_CODES,resample_period
from vnindex_period import session_index,HORIZONS,UNITS

SECTOR_COLORS=['#27c4a7','#63a5ff','#f5b942','#d08bff','#f77b91','#a3d65c','#59c8e9','#f59b66','#b8a5ff','#e7d65b','#e88fbc','#82b5a1','#f78252','#9baff0','#8fce82','#d1a06b','#63d4d0','#c3a3d9','#ffb4a0','#a2c4ff','#e7a6ec','#b6cf71','#7b94dc','#f4c2de','#c5a05a','#e9a3ce','#76d7ad','#f2b6a1','#a9bde4','#d6c77c','#b0dbed','#df9e73','#baa5d3','#b6e17e','#81b6cf','#f5a6b8']
COLORS={'Dẫn sóng':'#21b99a','Mới nổi':'#5895ed','Mất đà':'#e8ac45','Suy yếu':'#e66b80','Trung tính':'#9aa4b3','Thiếu dữ liệu':'#9aa4b3'}

STATES=('Dẫn sóng','Mới nổi','Mất đà','Suy yếu','Trung tính','Thiếu dữ liệu')
STATE_HELP={
    'Dẫn sóng':'Mạnh hơn thị trường, sức mạnh đang tăng.',
    'Mới nổi':'Còn yếu hơn thị trường nhưng đang cải thiện.',
    'Mất đà':'Còn mạnh hơn thị trường nhưng sức mạnh đang giảm.',
    'Suy yếu':'Yếu hơn thị trường và tiếp tục mất sức mạnh.',
    'Trung tính':'Nằm trên ranh giới giữa các vùng.',
    'Thiếu dữ liệu':'Chưa đủ lịch sử hoặc độ phủ để phân loại.',
}

def quadrant(x,y):
    if x is None or y is None or not np.isfinite([x,y]).all():return 'Thiếu dữ liệu'
    if abs(x)<1e-9 or abs(y)<1e-9:return 'Trung tính'
    return ('Dẫn sóng' if y>0 else 'Mất đà') if x>0 else ('Mới nổi' if y>0 else 'Suy yếu')

def calculate(index,raw,groups,tf):
    """Same cohort for every point of a given trail. No filling; shorten trail if coverage fails.
    X=100*(median/mean stock gross return / benchmark gross return - 1).
    Y=X(t)-X(t-1), same lookback and same cohort. Endpoints follow index candles.
    """
    h=HORIZONS[tf][1]; result={'lookback':h,'trails':{},'colors':{n:SECTOR_COLORS[i%len(SECTOR_COLORS)] for i,n in enumerate(sorted(groups))},'quality':{}}
    if raw is None or raw.empty or index.empty:return result
    d=session_index(index); result['quality']=sector_quality(d,raw,groups,tf)
    g=resample_period(d,tf).tail(h+11).reset_index(drop=True)
    if len(g)<h+2:return result
    dates=pd.DatetimeIndex(g['Ngày']); idx=pd.to_numeric(g[C],errors='coerce').to_numpy(float)
    if not np.isfinite(idx).all() or (idx<=0).any():return result
    r=raw[['Mã','Ngày',C]].copy();r['Mã']=r['Mã'].astype(str).str.strip().str.upper()
    r['Ngày']=pd.to_datetime(r['Ngày'],format='mixed',dayfirst=True,errors='coerce').dt.normalize()
    r=r[r['Ngày'].isin(dates)&r['Mã'].str.fullmatch(r'[A-Z0-9]{3}',na=False)&~r['Mã'].isin(INDEX_CODES|{'VN30','VN100','VNMIDCAP','VNSMALLCAP','HNXINDEX','UPCOMINDEX'})]
    r[C]=pd.to_numeric(r[C],errors='coerce').where(lambda x:np.isfinite(x)&(x>0))
    c=r.drop_duplicates(['Ngày','Mã'],keep='last').pivot(index='Ngày',columns='Mã',values=C).reindex(dates)
    for name,members in groups.items():
        members=sorted({str(x).strip().upper() for x in members}); required=max(3,math.ceil(len(members)*.6))
        vals=c.reindex(columns=members).to_numpy(float)
        for k in range(min(10,len(g)-h-1),0,-1):
            # k output points need k+1 rolling returns, all on a common cohort.
            ends=np.arange(len(g)-k-1,len(g)); starts=ends-h
            ok=np.isfinite(vals[np.unique(np.r_[ends,starts])]).all(axis=0)
            if ok.sum()<required:continue
            gross=vals[ends][:,ok]/vals[starts][:,ok]
            sector=np.median(gross,axis=1) if ok.sum()>=5 else gross.mean(axis=1)
            relative=100*(sector/(idx[ends]/idx[starts])-1)
            points=[dict(date=dates[t].strftime('%d/%m/%Y'),x=float(x),y=float(y)) for t,x,y in zip(ends[1:],relative[1:],np.diff(relative))]
            last=points[-1]
            result['trails'][name]=dict(points=points,n=int(ok.sum()),total=len(members),state=quadrant(last['x'],last['y']))
            break
    return result

def sector_quality(d,raw,groups,tf):
    """Close × volume estimate, common cohort with complete observations. No filling."""
    from vnindex_period import FREQ
    if raw is None or raw.empty or V not in raw or d.empty:return {}
    days=pd.DatetimeIndex(d['Ngày']); n=1 if tf=='D' else int((days.to_period(FREQ[tf])==days[-1].to_period(FREQ[tf])).sum())
    base=20 if tf=='D' else n
    if len(days)<n+base:return {}
    dates=days[-n-base:]
    r=raw[['Mã','Ngày',C,V]].copy();r['Ngày']=pd.to_datetime(r['Ngày'],format='mixed',dayfirst=True,errors='coerce').dt.normalize();r['Mã']=r['Mã'].astype(str).str.strip().str.upper();r=r[r['Ngày'].isin(dates)&~r['Mã'].isin(INDEX_CODES)].drop_duplicates(['Ngày','Mã'],keep='last')
    c=pd.to_numeric(r[C],errors='coerce');v=pd.to_numeric(r[V],errors='coerce');r['value']=(c*v).where(np.isfinite(c)&np.isfinite(v)&(c>0)&(v>=0)&np.isfinite(c*v))
    values=r.pivot(index='Ngày',columns='Mã',values='value').reindex(dates)
    out={}
    for name,members in groups.items():
        members=sorted({str(m).strip().upper() for m in members});v=values.reindex(columns=members);v=v.loc[:,v.notna().all()]
        if len(v.columns)<max(3,math.ceil(.6*len(members))):continue
        prior=float(v.iloc[:base].sum(axis=1).mean());current=float(v.iloc[base:].sum(axis=1).mean())
        if prior>0:out[name]=dict(change=100*(current/prior-1),n=len(v.columns),total=len(members),sessions=n,base=base)
    return out

def table_rows(b,tf):
    maps=[{r['name']:r for r in b.get('ranks',{}).get(n,[])} for n in HORIZONS[tf]]
    trails=b.get('rotation',{}).get('trails',{})
    out=[]
    for name in set().union(*(m.keys() for m in maps),trails.keys(),b.get('rotation',{}).get('colors',{}).keys()):
        data=[m.get(name) for m in maps]; current=data[0]; trail=trails.get(name); last=trail['points'][-1] if trail else None
        out.append(dict(name=name,returns=[x['ret'] if x else None for x in data],current=current,trail=trail,x=last['x'] if last else None,y=last['y'] if last else None,state=trail['state'] if trail else 'Thiếu dữ liệu',color=b.get('rotation',{}).get('colors',{}).get(name,SECTOR_COLORS[sum(map(ord,name))%len(SECTOR_COLORS)]),quality=b.get('rotation',{}).get('quality',{}).get(name)))
    return sorted(out,key=lambda r:(r['returns'][0] is None,-(r['returns'][0] or 0),r['name']))

def grouped_states(rows):
    """Every configured group appears exactly once, independently of map selection."""
    groups={state:[] for state in STATES}
    for row in rows:
        state=row['state'] if row['state'] in groups else 'Thiếu dữ liệu'
        groups[state].append(row)
    return groups


def state_names_html(items,p,state):
    """Compact, escaped names; no hidden groups or truncated lists."""
    from html import escape
    names=', '.join(escape(r['name']) for r in items) if items else 'Không có nhóm'
    return f'<div style="font-size:12px;line-height:1.35;color:{COLORS.get(state,p["txt"])};overflow-wrap:anywhere;margin:0 0 4px">{names}</div>'


def coverage_html(rows,p):
    from html import escape
    groups=grouped_states(rows)
    covered=len(rows)-len(groups['Thiếu dữ liệu'])
    extras=' · '.join(f'{len(groups[state])} {escape(state.lower())}' for state in STATES[4:] if groups[state])
    return f'<div style="font-size:11px;color:{p["muted"]};line-height:1.35">{covered}/{len(rows)} nhóm đủ RS'+(f' · {extras}' if extras else '')+'</div>'


def filter_options(rows,state):
    """Limit chart choices to the chosen state, not the summary counts."""
    return [r['name'] for r in rows if r['trail'] and (state is None or r['state']==state)]


def filter_defaults(rows,state):
    return filter_options(rows,state)[:8] if state else defaults(rows)


def render_state_cards(st,rows,p,tf):
    groups=grouped_states(rows)
    filter_key=f'vnv_rotation_filter_{tf}'
    active=st.session_state.get(filter_key)
    if active not in STATES[:4] or not filter_options(rows,active):
        active=None
        st.session_state[filter_key]=None
    def select_state(state):
        selected=None if state==st.session_state.get(filter_key) else state
        st.session_state[filter_key]=selected
        st.session_state.pop(f'vnv_rotation_names_{tf}_{selected or "all"}',None)
        st.session_state['vnv_rotation_mode']='Bản đồ'
    for states in (STATES[:2],STATES[2:4]):
        cols=st.columns(2,gap='small')
        for col,state in zip(cols,states):
            with col:
                items=groups[state]
                dot={'Dẫn sóng':'🟢','Mới nổi':'🔵','Mất đà':'🟡','Suy yếu':'🔴'}[state]
                label=f'{dot} {state} ({len(items)})'+(' ✓' if active==state else '')
                st.button(label,key=f'vnv_rotation_state_{tf}_{state}',on_click=select_state,args=(state,),disabled=not items,use_container_width=True,help=STATE_HELP[state])
                st.markdown(state_names_html(items,p,state),unsafe_allow_html=True)
    st.markdown(coverage_html(rows,p),unsafe_allow_html=True)
    return active


def defaults(rows):
    chosen=[]
    for state in ('Dẫn sóng','Mới nổi','Mất đà','Suy yếu'):
        candidates=[r for r in rows if r['state']==state and r['trail']]
        if candidates:chosen.append(max(candidates,key=lambda r:abs(r['x'])+abs(r['y']))['name'])
    for r in rows:
        if len(chosen)>=5:break
        if r['trail'] and r['name'] not in chosen:chosen.append(r['name'])
    return chosen

def figure(rows,names,p,length=5):
    import plotly.graph_objects as go
    from html import escape
    selected=[r for r in rows if r['trail'] and r['name'] in names]
    points=[q for r in selected for q in r['trail']['points'][-length:]]
    xx=max([abs(q['x']) for q in points]+[.5])*1.2; yy=max([abs(q['y']) for q in points]+[.5])*1.25
    fig=go.Figure()
    for x0,x1,y0,y1,state in [(-xx,0,0,yy,'Mới nổi'),(0,xx,0,yy,'Dẫn sóng'),(-xx,0,-yy,0,'Suy yếu'),(0,xx,-yy,0,'Mất đà')]:
        fig.add_shape(type='rect',x0=x0,x1=x1,y0=y0,y1=y1,fillcolor=COLORS[state],opacity=.19,line_width=0,layer='below')
        fig.add_annotation(x=x0+.04*xx if x0<0 else x1-.04*xx,y=y1-.06*yy if y1>0 else y0+.06*yy,text=state.upper(),showarrow=False,xanchor='left' if x0<0 else 'right',yanchor='top' if y1>0 else 'bottom',font=dict(color=COLORS[state],size=11))
    fig.add_hline(y=0,line_color=p['muted'],line_width=1);fig.add_vline(x=0,line_color=p['muted'],line_width=1)
    for r in selected:
        trail=r['trail']; pts=trail['points'][-length:];color=r['color'];n=len(pts)
        fig.add_trace(go.Scatter(x=[q['x'] for q in pts],y=[q['y'] for q in pts],mode='markers',name=r['name'],line=dict(color=color,width=1.6),marker=dict(color=color,size=[4]*(n-1)+[11],opacity=[.25+.55*i/max(1,n-1) for i in range(n-1)]+[1],line=dict(color=p['bg'],width=1)),customdata=[[q['date'],trail['n'],trail['total'],quadrant(q['x'],q['y'])] for q in pts],hovertemplate='<b>'+escape(r['name'])+'</b><br>%{customdata[0]}<br>Sức mạnh: %{x:.2f}%<br>Động lượng: %{y:.2f} đpt<br>%{customdata[3]} · %{customdata[1]}/%{customdata[2]} mã<extra></extra>'))
        for i,(a,z) in enumerate(zip(pts,pts[1:])):
            fig.add_shape(type='line',x0=a['x'],y0=a['y'],x1=z['x'],y1=z['y'],line=dict(color=color,width=1.8),opacity=.22+.68*(i+1)/max(1,n-1),layer='below')
        if n>1 and (pts[-1]['x'],pts[-1]['y'])!=(pts[-2]['x'],pts[-2]['y']):
            fig.add_annotation(x=pts[-1]['x'],y=pts[-1]['y'],ax=pts[-2]['x'],ay=pts[-2]['y'],xref='x',yref='y',axref='x',ayref='y',text='',showarrow=True,arrowhead=2,arrowsize=1.1,arrowwidth=1.3,arrowcolor=color,standoff=5)
    # Endpoint labels use a deterministic greedy placement in normalized plot space.
    occupied=[]
    for r in selected:
        q=r['trail']['points'][-1];x=q['x']/xx;y=q['y']/yy
        label=escape(r['name']);w=min(.90,.071*len(r['name'])+.09);h=.15
        choices=[(0,.14),(0,-.14),(.25,.16),(-.25,.16),(.25,-.16),(-.25,-.16),(0,.32),(0,-.32)]
        # Keep labels within axes and away from quadrant headings, other labels and endpoints.
        candidates=[]
        for dx,dy in choices:
            lx=max(-.96+w/2,min(.96-w/2,x+dx));ly=max(-.76,min(.76,y+dy))
            box=(lx-w/2,lx+w/2,ly-h/2,ly+h/2)
            overlaps=sum(max(0,min(box[1],z[1])-max(box[0],z[0]))*max(0,min(box[3],z[3])-max(box[2],z[2])) for z in occupied)
            candidates.append((overlaps,abs(lx-x)+abs(ly-y),lx,ly,box))
        overlap,_,lx,ly,box=min(candidates)
        if overlap>0:continue # legend/hover still identify dense points
        occupied.append(box)
        fig.add_annotation(x=q['x'],y=q['y'],ax=lx*xx,ay=ly*yy,xref='x',yref='y',axref='x',ayref='y',text=label,showarrow=True,arrowhead=0,arrowwidth=.6,arrowcolor=r['color'],font=dict(color=r['color'],size=12),bgcolor=p['bg'],borderpad=1)
    fig.update_layout(height=310,margin=dict(l=8,r=8,t=4,b=4),paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font=dict(color=p['txt'],size=11),showlegend=False,xaxis=dict(title='Sức mạnh so với VNINDEX (%)',range=[-xx,xx],gridcolor=p['line'],zeroline=False),yaxis=dict(title='Động lượng sức mạnh (điểm %)',range=[-yy,yy],gridcolor=p['line'],zeroline=False),hovermode='closest')
    return fig

def render(b,tf):
    import streamlit as st
    import theme
    from vnindex_brief import fmt,esc,tone
    p=theme.palette();unit=UNITS[tf];rows=table_rows(b,tf);trails=b.get('rotation',{}).get('trails',{})
    with st.container(border=True):
        title_col, settings_col = st.columns([5, 1], gap='small', vertical_alignment='center')
        title_col.markdown('**SỨC MẠNH & LUÂN CHUYỂN NGÀNH**')
        if st.session_state.get('vnv_rotation_mode') not in (None,'Bản đồ','Bảng sức mạnh'):
            st.session_state['vnv_rotation_mode']='Bản đồ'
        mode=st.segmented_control('Chế độ',['Bản đồ','Bảng sức mạnh'],default='Bản đồ',key='vnv_rotation_mode',label_visibility='collapsed') or 'Bản đồ'
        active=render_state_cards(st,rows,p,tf)
        if mode=='Bản đồ':
            if not trails:st.caption('Chưa đủ lịch sử và độ phủ để tính RS/động lượng cùng mẫu.');return
            with settings_col.popover('⚙'):
                st.markdown('**Cài đặt bản đồ**')
                options=filter_options(rows,active)
                key=f'vnv_rotation_names_{tf}_{active or "all"}'
                if key in st.session_state:
                    old=st.session_state[key]
                    clean=[n for n in old if n in options][:8]
                    if clean!=old:st.session_state[key]=clean or filter_defaults(rows,active)
                names=st.multiselect('Nhóm hiển thị (tối đa 8)',options,default=filter_defaults(rows,active),max_selections=8,key=key)
                length=st.segmented_control('Lịch sử luân chuyển',[3,5,10],default=5,key='vnv_rotation_length') or 5
                st.caption('Điểm lớn và mũi tên là mới nhất. Rê chuột để xem tên, ngày và độ phủ.')
                for state in STATES[:4]:st.caption(state+': '+STATE_HELP[state])
            if active:
                st.caption(f'Đang lọc {active}: {len(names)}/{len(options)} ngành trên bản đồ. Nhấn lại ô đang lọc để trở về mặc định.'+(' Tối đa 8 ngành; đổi lựa chọn trong ⚙.' if len(options)>8 else ''))
            if names:
                st.plotly_chart(figure(rows,names,p,length),use_container_width=True,config={'displayModeBar':False},key=f'vnv_rotation_chart_{tf}')
                st.markdown(' · '.join(f'<span style="color:{b["rotation"]["colors"][n]};font-size:12px">● {esc(n)}</span>' for n in names),unsafe_allow_html=True)
            else:st.caption('Chọn nhóm để hiển thị bản đồ.')
            st.caption(f'Sức mạnh {HORIZONS[tf][1]} {unit} so với VNINDEX; động lượng là thay đổi sức mạnh so với kỳ trước. Điểm lớn: mới nhất. Mô hình MIN (không phải RRG/JdK).')
        else:
            if not rows:st.caption('Chưa đủ dữ liệu nhóm ngành.');return
            def cell(v):
                color=p['green'] if v is not None and v>0 else p['red'] if v is not None and v<0 else p['muted']
                return f'<td style="text-align:right;color:{color};white-space:nowrap">{fmt(v,2,True)+("%" if v is not None else "")}</td>'
            headers=''.join(f'<th style="text-align:right">{n}</th>' for n in HORIZONS[tf])
            body=''.join(f'<tr><td>{esc(r["name"])}</td>'+''.join(cell(v) for v in r['returns'])+f'<td style="color:{COLORS[r["state"]]}">{esc(r["state"])}</td></tr>' for r in rows)
            st.markdown(f'<div style="max-height:300px;overflow:auto;font-size:12px"><table style="width:100%;font-size:12px"><thead style="position:sticky;top:0;background:{p["card"]}"><tr><th>Ngành</th>{headers}<th>Trạng thái</th></tr></thead><tbody>{body}</tbody></table></div>',unsafe_allow_html=True)
            name=st.selectbox('Chi tiết ngành', [r['name'] for r in rows],key=f'vnv_rotation_detail_{tf}')
            r=next(x for x in rows if x['name']==name);cur=r['current'];tr=r['trail']
            if cur:
                st.caption(f'{cur["n"]}/{cur["total"]} mã có giá hai đầu kỳ · {cur["positive"]:.0%} mã tăng')
                st.markdown(' · '.join(f'<span style="color:{p["green"] if v>0 else p["red"]}">{esc(k)} {fmt(v,2,True)}%</span>' for k,v in cur['codes']) or 'Không có mã nổi bật cùng chiều.',unsafe_allow_html=True)
            q=r.get('quality')
            if q:st.caption(f'GTGD ước tính giá đóng cửa × KL: {fmt(q["change"],2,True)}% so với bình quân {q["base"]} phiên liền trước kỳ; mẫu cố định {q["n"]}/{q["total"]} mã.')
            else:st.caption('Chưa đủ dữ liệu thanh khoản cùng mẫu.')
            if tr:st.caption(f'RS {fmt(r["x"],2,True)}% · ΔRS {fmt(r["y"],2,True)} điểm % · mẫu cố định {tr["n"]}/{tr["total"]} mã.')
            st.caption(f'Hiệu suất theo {unit}, — là thiếu dữ liệu. Trạng thái lấy từ bản đồ; tối thiểu 3 mã và 60% nhóm. Nhóm có thể trùng mã; không phải mua ròng.')
        if tf!='D' and not b.get('complete',True):st.caption('Kỳ hiện tại đang hình thành, tọa độ có thể thay đổi.')
