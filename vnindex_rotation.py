"""MIN rotation: transparent relative-return coordinates, not proprietary RRG/JdK."""
import math
import numpy as np
import pandas as pd
from vnindex_auto import C,V,INDEX_CODES,resample_period
from vnindex_period import session_index,HORIZONS,UNITS

COLORS={'Dẫn sóng':'#21b99a','Mới nổi':'#5895ed','Mất đà':'#e8ac45','Suy yếu':'#e66b80','Trung tính':'#9aa4b3','Thiếu dữ liệu':'#9aa4b3'}

def quadrant(x,y):
    if x is None or y is None or not np.isfinite([x,y]).all():return 'Thiếu dữ liệu'
    if abs(x)<1e-9 or abs(y)<1e-9:return 'Trung tính'
    return ('Dẫn sóng' if y>0 else 'Mất đà') if x>0 else ('Mới nổi' if y>0 else 'Suy yếu')

def calculate(index,raw,groups,tf):
    """Same cohort for every point of a given trail. No filling; shorten trail if coverage fails.
    X=100*(median/mean stock gross return / benchmark gross return - 1).
    Y=X(t)-X(t-1), same lookback and same cohort. Endpoints follow index candles.
    """
    h=HORIZONS[tf][1]; result={'lookback':h,'trails':{}}
    if raw is None or raw.empty or index.empty:return result
    g=resample_period(session_index(index),tf).tail(h+6).reset_index(drop=True)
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
        for k in range(min(5,len(g)-h-1),0,-1):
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

def table_rows(b,tf):
    maps=[{r['name']:r for r in b.get('ranks',{}).get(n,[])} for n in HORIZONS[tf]]
    trails=b.get('rotation',{}).get('trails',{})
    out=[]
    for name in set().union(*(m.keys() for m in maps),trails.keys()):
        data=[m.get(name) for m in maps]; current=data[0]; trail=trails.get(name); last=trail['points'][-1] if trail else None
        out.append(dict(name=name,returns=[x['ret'] if x else None for x in data],current=current,trail=trail,x=last['x'] if last else None,y=last['y'] if last else None,state=trail['state'] if trail else 'Thiếu dữ liệu'))
    return sorted(out,key=lambda r:(r['returns'][0] is None,-(r['returns'][0] or 0),r['name']))

def defaults(rows):
    chosen=[]
    for state in ('Dẫn sóng','Mới nổi','Mất đà','Suy yếu'):
        candidates=[r for r in rows if r['state']==state and r['trail']]
        if candidates:chosen.append(max(candidates,key=lambda r:abs(r['x'])+abs(r['y']))['name'])
    for r in rows:
        if len(chosen)>=5:break
        if r['trail'] and r['name'] not in chosen:chosen.append(r['name'])
    return chosen

def figure(rows,names,p):
    import plotly.graph_objects as go
    from html import escape
    selected=[r for r in rows if r['trail'] and r['name'] in names]
    points=[q for r in selected for q in r['trail']['points']]
    xx=max([abs(q['x']) for q in points]+[.5])*1.2; yy=max([abs(q['y']) for q in points]+[.5])*1.25
    fig=go.Figure()
    for x0,x1,y0,y1,state in [(-xx,0,0,yy,'Mới nổi'),(0,xx,0,yy,'Dẫn sóng'),(-xx,0,-yy,0,'Suy yếu'),(0,xx,-yy,0,'Mất đà')]:
        fig.add_shape(type='rect',x0=x0,x1=x1,y0=y0,y1=y1,fillcolor=COLORS[state],opacity=.12,line_width=0,layer='below')
        fig.add_annotation(x=x0+.04*xx if x0<0 else x1-.04*xx,y=y1-.06*yy if y1>0 else y0+.06*yy,text=state.upper(),showarrow=False,xanchor='left' if x0<0 else 'right',yanchor='top' if y1>0 else 'bottom',font=dict(color=COLORS[state],size=10))
    fig.add_hline(y=0,line_color=p['muted'],line_width=1);fig.add_vline(x=0,line_color=p['muted'],line_width=1)
    for r in selected:
        trail=r['trail']; pts=trail['points'];color=COLORS[r['state']];n=len(pts)
        fig.add_trace(go.Scatter(x=[q['x'] for q in pts],y=[q['y'] for q in pts],mode='lines+markers',name=r['name'],line=dict(color=color,width=1.6),marker=dict(color=color,size=[4]*(n-1)+[10],opacity=[.45]*(n-1)+[1],line=dict(color=p['bg'],width=1)),customdata=[[q['date'],trail['n'],trail['total']] for q in pts],hovertemplate='<b>'+escape(r['name'])+'</b><br>%{customdata[0]}<br>RS: %{x:.2f}%<br>ΔRS: %{y:.2f} đpt<br>%{customdata[1]}/%{customdata[2]} mã<extra></extra>'))
    fig.update_layout(height=335,margin=dict(l=8,r=8,t=4,b=4),paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font=dict(color=p['txt'],size=10),showlegend=False,xaxis=dict(title='RS so với VNINDEX (%)',range=[-xx,xx],gridcolor=p['line'],zeroline=False),yaxis=dict(title='ΔRS (điểm %)',range=[-yy,yy],gridcolor=p['line'],zeroline=False),hovermode='closest')
    return fig

def render(b,tf):
    import streamlit as st
    import theme
    from vnindex_brief import fmt,esc,tone
    p=theme.palette();unit=UNITS[tf];rows=table_rows(b,tf);trails=b.get('rotation',{}).get('trails',{})
    with st.container(border=True):
        st.markdown('**SỨC MẠNH & LUÂN CHUYỂN NGÀNH**')
        mode=st.segmented_control('Chế độ',['Bản đồ','Bảng sức mạnh'],default='Bản đồ',key='vnv_rotation_mode',label_visibility='collapsed') or 'Bản đồ'
        if mode=='Bản đồ':
            if not trails:st.caption('Chưa đủ lịch sử và độ phủ để tính RS/động lượng cùng mẫu.');return
            names=st.multiselect('Nhóm hiển thị (tối đa 8)',list(trails),default=defaults(rows),max_selections=8,key=f'vnv_rotation_names_{tf}')
            if names:
                st.plotly_chart(figure(rows,names,p),use_container_width=True,config={'displayModeBar':False},key=f'vnv_rotation_chart_{tf}')
                st.markdown(' · '.join(f'<span style="color:{COLORS[trails[n]["state"]]};font-size:12px">● {esc(n)}</span>' for n in names),unsafe_allow_html=True)
            else:st.caption('Chọn nhóm để hiển thị bản đồ.')
            st.caption(f'RS {HORIZONS[tf][1]} {unit} so với VNINDEX; ΔRS so với kỳ trước. Đuôi tối đa 5 kỳ, điểm lớn là mới nhất. Rê chuột để xem tên, ngày và độ phủ. Mô hình MIN, không phải RRG/JdK chuẩn.')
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
            if tr:st.caption(f'RS {fmt(r["x"],2,True)}% · ΔRS {fmt(r["y"],2,True)} điểm % · mẫu cố định {tr["n"]}/{tr["total"]} mã.')
            st.caption(f'Hiệu suất theo {unit}, — là thiếu dữ liệu. Trạng thái lấy từ bản đồ; tối thiểu 3 mã và 60% nhóm. Nhóm có thể trùng mã; không phải mua ròng.')
        if tf!='D' and not b.get('complete',True):st.caption('Kỳ hiện tại đang hình thành, tọa độ có thể thay đổi.')
