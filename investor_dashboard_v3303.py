"""Compact read-only dashboard; existing V3300 sample definitions retained."""
import html
import math
import pandas as pd
import investor_home_v3300 as h
import investor_data_v3305 as source_data
import investor_integration_v3306 as integration
import investor_compact_v3307 as compact
import investor_final_v3308 as final
import hose_market_v3309 as hs
from datetime import datetime

PERIODS={'1T':21,'3T':63,'6T':126,'1N':252}

def band(p):
    return 'weak' if p<30 else 'strong' if p>60 else 'neutral'

def price_range(s):
    s=pd.to_numeric(s,errors='coerce').dropna(); s=s[s.map(math.isfinite)]
    if s.empty: return None
    lo,hi=float(s.min()),float(s.max()); pad=max((hi-lo)*.12,abs(hi)*.003,1.)
    return [lo-pad,hi+pad]

def history(raw, asof, period):
    x=h._clean(raw); x=x[(x[h.CODE]=='VNINDEX') & (x[h.DAY]<=pd.Timestamp(asof).normalize())]
    return x.set_index(h.DAY)[h.CLOSE].tail(PERIODS[period])

def canonical_index(frame, asof):
    """Adapt only recognized date/close schemas of the original VNINDEX loader."""
    if not isinstance(frame,pd.DataFrame): return pd.Series(dtype=float)
    x=frame.copy()
    if h.CODE in x: x=x[x[h.CODE].astype(str).str.upper().str.strip().eq('VNINDEX')]
    close=next((k for k in (h.CLOSE,'Close','close') if k in x),None)
    date=next((k for k in (h.DAY,'Date','date','time','Time','datetime','Datetime') if k in x),None)
    if close is None or (date is None and not isinstance(x.index,pd.DatetimeIndex)): return pd.Series(dtype=float)
    dates=x[date] if date is not None else x.index
    if pd.api.types.is_numeric_dtype(dates): return pd.Series(dtype=float)
    t=pd.to_datetime(dates,errors='coerce')
    idx=pd.DatetimeIndex(t)
    if idx.tz is not None: idx=idx.tz_convert('Asia/Ho_Chi_Minh').tz_localize(None)
    y=pd.to_numeric(x[close],errors='coerce').astype(float)
    q=pd.Series(y.to_numpy(),index=idx.normalize());q=q[~q.index.isna()]
    q=q[~q.index.duplicated(keep=False)].sort_index()
    q=q.where(q.map(lambda v: math.isfinite(v) and v>0))
    return q.loc[q.index<=pd.Timestamp(asof).normalize()]

def chart(s,dark):
    import plotly.graph_objects as go
    vals=s.dropna(); axis=price_range(vals)
    fg='#B9C7D4' if dark else '#526574'; grid='#34414e' if dark else '#d9e5e2'
    color=('#ee7583' if dark else '#b52d43') if len(vals)>1 and vals.iloc[-1]<vals.iloc[0] else ('#43c4a0' if dark else '#007a55')
    fig=go.Figure(go.Scatter(x=s.index,y=s.values,mode='lines',line=dict(color=color,width=2),connectgaps=False,hovertemplate='%{x|%d/%m/%Y}<br>%{y:,.2f} điểm<extra></extra>'))
    fig.update_layout(height=218,margin=dict(l=8,r=12,t=8,b=8),paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font=dict(color=fg,size=11),showlegend=False,yaxis=dict(range=axis,gridcolor=grid,zeroline=False,side='right',tickformat=',.0f'),xaxis=dict(showgrid=False,tickformat='%d/%m',nticks=5),hovermode='x',dragmode=False)
    return fig

def esc(x): return html.escape(str(x),quote=True)
CSS='''<style>
.st-key-min3300-home [data-testid="stVerticalBlock"]{gap:.48rem}
.st-key-min3300-home [data-testid="stHorizontalBlock"]{gap:.65rem}
.st-key-min3300-home [data-testid="stVerticalBlockBorderWrapper"]{border-radius:10px}
.st-key-min3300-home .min3title{font-weight:750;font-size:16px;margin:0 0 5px;color:var(--txt2,inherit)}
.st-key-min3300-home .min3kpi{border:1px solid var(--line,#82958b44);border-radius:9px;background:linear-gradient(115deg,var(--tag-green-bg,#16846a20),var(--card,#18232e));padding:7px 11px;min-height:67px;box-sizing:border-box}
.min3kpi small,.min3muted{color:var(--muted,inherit);font-size:11px;line-height:1.4}.min3kpi b{display:block;font-size:clamp(18px,1.6vw,26px);font-weight:800;line-height:1.25;margin:2px 0}
.min3track{display:flex;overflow:hidden;height:8px;background:var(--bar,#8883);border-radius:8px;margin:5px 0 7px}.min3track span{height:100%}
.min3row{display:flex;align-items:center;justify-content:space-between;gap:5px;font-size:12px;margin-top:5px}.min3row b{font-variant-numeric:tabular-nums}
.min3tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(59px,1fr));gap:4px;margin:4px 0}.min3tile{padding:6px 3px;text-align:center;border-radius:4px;font-size:11px;line-height:1.35;border:1px solid currentColor}.min3tile b{display:block;font-size:13px}
.min3note{padding:9px 12px;border-left:3px solid var(--accent,#28a98a);background:var(--card2,#8881);border-radius:5px;font-size:13px;color:var(--txt,inherit)}
 .st-key-min3304-heatmap [data-testid="stSelectbox"],.st-key-min3304-heatmap [data-testid="stCheckbox"],.st-key-min3304-heatmap [data-testid="stExpander"],.st-key-min3304-heatmap [data-testid="stButton"],.st-key-min3304-heatmap [data-testid="stRadio"],.st-key-min3304-heatmap [data-testid="stSegmentedControl"]{display:none}
.st-key-min3300-home .min3kpi{background:linear-gradient(115deg,var(--tag-green-bg,#16846a20),var(--card,transparent))}
.st-key-min3300-home .min3note{padding:6px 9px}
 .st-key-min3300-home .min7group{font-size:10px;letter-spacing:.035em;text-transform:uppercase;color:var(--muted,inherit);margin:5px 0 1px}
.st-key-min3300-home .min7quote{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr) auto;gap:5px;align-items:center;font-size:11px;line-height:1.35;padding:4px 0;border-bottom:1px solid var(--line,#8883)}
.st-key-min3300-home .min7quote b{text-align:right;font-variant-numeric:tabular-nums}.min7quote small{display:block;font-size:10px;color:var(--muted,inherit)}
.st-key-min3300-home .min7flow{padding:5px 0;border-bottom:1px solid var(--line,#8883);font-size:11px;line-height:1.35}.min7flow strong{font-size:16px;font-variant-numeric:tabular-nums}.min7flow small{display:block;color:var(--muted,inherit);font-size:10px}
.st-key-min3300-home .min7sector{font-size:12px;line-height:1.35;padding:5px 0}.min7sector small{font-size:10px;color:var(--muted,inherit)}
.st-key-min3300-home .min7event{padding:4px 0;font-size:11px;line-height:1.35;border-bottom:1px solid var(--line,#8883)}.min7event small{color:var(--muted,inherit)}
.st-key-min3300-home .min7event a{color:var(--accent,inherit)}
.stApp:has(.st-key-min3300-home) :is(.block-container,[data-testid="stMainBlockContainer"]){padding-top:2.8rem!important;}
.st-key-min3300-home .min7quote{grid-template-columns:minmax(0,1fr) auto auto;line-height:1.2;padding:2px 0;font-size:11px}
.st-key-min3300-home .min7group{margin:3px 0 1px}
.st-key-min3300-home .min7quote small{font-size:10px}
.st-key-min3300-home .min8spark{display:inline-flex;align-items:center;gap:4px}
.st-key-min3300-home .min3kpi{background:linear-gradient(110deg,var(--tag-green-bg,#16846a20),var(--card,transparent));min-height:68px}
.st-key-min3300-home .min7sector{padding:2px 0}
</style>'''

def index_change(value,pct):
    if value is None or pct is None or pct<=-100: return 'Chưa có thay đổi cùng phiên'
    delta=value-value/(1+pct/100)
    return ('+' if delta>0 else '')+h._fmt(delta)+' điểm ('+h._pct(pct)+')'

def health(ma):
    # Conservative display-only summary; never changes engine risk score.
    ratios=[100*ma[n][0]/ma[n][1] for n in (20,50,200) if n in ma and ma[n][1]>0]
    if len(ratios)!=3:return 'Chưa đủ dữ liệu','muted'
    states=[band(p) for p in ratios]
    if all(x=='weak' for x in states):return 'YẾU','weak'
    if all(x=='strong' for x in states):return 'MẠNH','strong'
    return 'PHÂN HÓA','neutral'

def sector_rows(table):
    if not isinstance(table,pd.DataFrame) or not {'Ngành','% kỳ','RS kỳ','Mã dẫn đầu','Dẫn sóng'}.issubset(table.columns):return []
    result=[]
    for _,r in table.iterrows():
        change=h._num(r['% kỳ']);rs=h._num(r['RS kỳ'])
        if change is None or rs is None or pd.isna(r['Ngành']):continue
        code=str(r['Mã dẫn đầu']) if pd.notna(r['Mã dẫn đầu']) else '—'
        result.append((str(r['Ngành']),change,rs,code,bool(r['Dẫn sóng']) if pd.notna(r['Dẫn sóng']) else False))
        if len(result)==5:break
    return result

def render(st,raw,codes,asof,stale,is_eod,goto,open_symbol,dark,index_loader=None,heatmap=None,sector_loader=None,compact_heatmap=None,international_loader=None,hose_scope=None):
    st.markdown(CSS,unsafe_allow_html=True)
    colors={'weak':'#ef7885' if dark else '#b52d43','neutral':'#e5b86a' if dark else '#895c00','strong':'#63d2af' if dark else '#087d52','muted':'var(--muted,inherit)'}
    def head(t):st.markdown('<div class="min3title">'+esc(t)+'</div>',unsafe_allow_html=True)
    def go(label,main,sub,key):st.button(label+' →',key=key,on_click=h.navigation,args=(st,goto,main,sub),use_container_width=True)
    def track(p,c):return f'<div class="min3track"><span style="width:{max(0,min(100,p)):.3f}%;background:{c}"></span></div>'
    def row(a,b,c='inherit'):return f'<div class="min3row"><span>{esc(a)}</span><b style="color:{c}">{esc(b)}</b></div>'
    def sign(v):return colors['strong'] if v is not None and v>0 else colors['weak'] if v is not None and v<0 else colors['neutral'] if v==0 else colors['muted']
    if not is_eod:
        st.info('Trang chủ sử dụng dữ liệu EOD. Chọn nguồn EOD để xem thống kê.');h._links(st,goto);return
    ix,source=h.read_index(raw); d=h.calculate(raw,ix,codes,asof)
    b,l,e=d['breadth'],d['liquidity'],d['extremes']
    supplemental=source_data.load(asof)
    index_frame=None
    if index_loader is not None:
        try:
            index_frame=index_loader();canonical=canonical_index(index_frame,asof)
        except (TypeError,ValueError,KeyError,AttributeError,OSError): canonical=pd.Series(dtype=float)
        d['index'].pop('VNINDEX',None)
        if len(canonical) and canonical.index[-1]==d['date'] and pd.notna(canonical.iloc[-1]):
            prev=h._num(canonical.iloc[-2]) if len(canonical)>1 else None
            d['index']['VNINDEX']=(float(canonical.iloc[-1]),100*(canonical.iloc[-1]/prev-1) if prev else None)
    else:
        canonical=history(ix if not h._clean(ix).empty else raw,asof,'1N')
    market=final.official_market(canonical,asof)
    official=market.get('breadth')
    if hose_scope is not None:
        d.update({k:hose_scope['stats'][k] for k in ('ma','extremes')})
        e=d['extremes']; l=None
        b=(official['up'],official['flat'],official['down'],official['up']+official['flat']+official['down']) if official else None
    dist=final.distribution(canonical,final.canonical_volume(index_frame,canonical)) if len(canonical) and canonical.index[-1]==d['date'] else None
    left,right=st.columns([1.55,1],gap='small')
    with left:
        st.markdown('### Thị trường hôm nay')
        st.caption(f"EOD {d['date']:%d/%m/%Y} · "+(hs.scope_caption(hose_scope) if hose_scope is not None else f"{d['coverage']}/{d['universe']} mã có giá trong rổ MIN"))
    with right:
        sel,action=st.columns([2,1],gap='small')
        with sel: choice=st.selectbox('Mã cổ phiếu',sorted(set(codes)),index=None,placeholder='Nhập mã cổ phiếu',key='min3300_symbol',label_visibility='collapsed')
        with action: st.button('Xem phân tích →',key='min3300_open',disabled=not choice,on_click=lambda:open_symbol(choice),use_container_width=True)
    if stale: st.warning('Dữ liệu EOD có thể đã cũ; xem ngày ghi trên từng thống kê.')
    ks=[]
    for code,label in [('VNINDEX','VN-Index'),('VN30','VN30'),('HNXINDEX','HNX-Index'),('UPCOMINDEX','UPCoM')]:
        q=d['index'].get(code)
        extra=None
        if code=='UPCOMINDEX' and q is None:
            # Existing store may use UPCOM rather than UPCOMINDEX. Never use stock proxies.
            x=h._clean(ix); x=x[(x[h.CODE]=='UPCOM') & (x[h.DAY]<=d['date'])]
            if len(x) and x[h.DAY].iloc[-1]==d['date'] and pd.notna(x[h.CLOSE].iloc[-1]):
                v=float(x[h.CLOSE].iloc[-1]); prev=h._num(x[h.CLOSE].iloc[-2]) if len(x)>1 and len(canonical)>1 and x[h.DAY].iloc[-2]==canonical.index[-2] else None
                q=(v,100*(v/prev-1) if prev else None)
        if q is None and code in ('HNXINDEX','UPCOMINDEX'):
            extra=source_data.index_quote(supplemental,code,asof)
            if extra is None and code=='UPCOMINDEX':extra=source_data.index_quote(supplemental,'UPCOM',asof)
            if extra:q=(extra['value'],extra['pct'] if len(canonical)>1 and extra['previous_date']==canonical.index[-2] else None)
        if q is None and code in ('HNXINDEX','UPCOMINDEX'):continue
        v,p=q if q else (None,None)
        desc=index_change(v,p)
        if extra:desc+=' · '+extra['source']+(' · Tạm tính' if extra['status']=='provisional' else '')
        ks.append((label,h._fmt(v),desc,sign(p)))
    if market.get('matched') is not None:
        p=market.get('matched_pct');ks.append(('Khớp lệnh HOSE · '+('CafeF' if str(market.get('matched_source','')).startswith('CafeF') else 'SSI' if str(market.get('matched_source','')).startswith('SSI') else 'NQS'),h._fmt(market['matched'],1)+' tỷ',h._pct(p)+' so TB20' if p is not None else 'Chưa đủ 20 phiên trước',sign(p)))
    elif hose_scope is not None:
        ks.append(('Khớp lệnh HOSE','—','Chưa có tổng khớp lệnh xác minh cùng phiên',colors['muted']))
    else:
        ks.append(('Khớp lệnh ước tính · mẫu',h._fmt(l[0],1)+' tỷ' if l else '—',h._pct(l[2])+' so TB20' if l and l[2] is not None else 'Chưa đủ dữ liệu',sign(l[2]) if l else colors['muted']))
    label,tone=health(d['ma'])
    if hose_scope is not None and (not hose_scope['catalog_complete'] or any(total < .8*len(hose_scope['codes']) for above,total in d['ma'].values())):
        label,tone='Chưa đủ dữ liệu','muted'
    ks.append(('Sức khỏe HOSE' if hose_scope is not None else 'Sức khỏe · mẫu MIN',label, f'{b[0]} tăng / {b[2]} giảm' if b else 'Chưa đủ độ rộng',colors[tone]))
    for col,(name,val,desc,c) in zip(st.columns(len(ks),gap='small'),ks):
        col.markdown(f'<div class="min3kpi"><small>{esc(name)}</small><b style="color:{c}">{esc(val)}</b><small style="color:{c}">{esc(desc)}</small></div>',unsafe_allow_html=True)
    # Same verified HOSE split as Morning Note and the liquidity page.
    if market.get('matched') is not None and market.get('deal') is not None:
        st.caption('HOSE · Tổng GTGD '+h._fmt(market['total'],1)+' tỷ · Khớp lệnh '+h._fmt(market['matched'],1)+' tỷ · Thỏa thuận '+h._fmt(market['deal'],1)+' tỷ ('+h._fmt(market['deal_share'],1)+'%) · '+str(market['matched_source']))
    elif hose_scope is not None:
        st.caption('HOSE · Chưa xác minh riêng giá trị khớp lệnh và thỏa thuận cùng phiên.')
    msg='Chưa đủ dữ liệu độ rộng.' if not b else 'Số mã giảm chiếm ưu thế.' if b[2]>b[0] else 'Số mã tăng chiếm ưu thế.' if b[0]>b[2] else 'Số mã tăng và giảm cân bằng.'
    if hose_scope is not None:
        if market.get('matched_pct') is not None:msg+=' Khớp lệnh HOSE '+h._pct(market['matched_pct'])+' so TB20.'
    elif l and l[2] is not None:msg+=' Thanh khoản mẫu '+h._pct(l[2])+' so với bình quân 20 phiên trước.'
    st.markdown('<div class="min3note"><b>Đọc nhanh:</b> '+esc(msg)+'</div>',unsafe_allow_html=True)
    a,z,k=st.columns([1.45,1.12,.9],gap='small')
    with a:
        with st.container(border=True):
            head('Diễn biến VN-Index')
            period=st.radio('Khoảng thời gian',list(PERIODS),index=1,horizontal=True,key='min3303_period',label_visibility='collapsed')
            s=canonical.tail(PERIODS[period])
            if s.notna().sum()>1:
                st.plotly_chart(chart(s,dark),use_container_width=True,config={'displayModeBar':False},key='min3303_chart')
                st.caption(f"{s.notna().sum()} phiên có giá · đến {s.dropna().index[-1]:%d/%m/%Y} · {'Nhận định VNINDEX' if index_loader else 'kho chỉ số'}")
            else:st.caption('Chưa đủ lịch sử VN-Index.')
            go('Biểu đồ Ichimoku đầy đủ','Thị trường','Nhận định VNINDEX','min3300_market')
    with z:
        with st.container(border=True):
            head('Sức khỏe thị trường')
            if official:
                st.markdown(row('Độ rộng HOSE',f'{official["up"]} tăng / {official["flat"]} ngang / {official["down"]} giảm'),unsafe_allow_html=True)
                st.markdown(row('Trần / sàn',f'{official["ceiling"]} / {official["floor"]}') ,unsafe_allow_html=True)
                st.caption(str(market['breadth_source'])+' · cùng phiên')
            else:st.caption('Độ rộng HOSE: chưa có bản ghi xác minh cùng phiên.')
            if b and b[3] and hose_scope is not None:
                st.markdown('<div class="min3track">'+''.join(f'<span style="width:{100*n/b[3]:.4f}%;background:{c}"></span>' for n,c in zip(b[:3],(colors['strong'],colors['neutral'],colors['weak'])))+'</div>',unsafe_allow_html=True)
            elif b and hose_scope is None:
                st.markdown(row('Độ rộng mẫu MIN',f'{b[0]} tăng / {b[1]} ngang / {b[2]} giảm')+'<div class="min3track">'+''.join(f'<span style="width:{100*n/b[3]:.4f}%;background:{c}"></span>' for n,c in zip(b[:3],(colors['strong'],colors['neutral'],colors['weak'])))+'</div>',unsafe_allow_html=True)
                st.caption(f'{b[3]} mã đủ giá 2 phiên liên tiếp')
            else:st.caption('Độ rộng: chưa đủ dữ liệu.')
            if hose_scope is not None:st.caption(hs.scope_caption(hose_scope)+' · '+hose_scope['basis'])
            for n,(above,total) in d['ma'].items():
                if total:
                    p=above/total*100; status=band(p); c=colors[status]
                    st.markdown(row(f'Trên MA{n} · {above}/{total}',h._fmt(p,1)+'%',c)+track(p,c),unsafe_allow_html=True)
                    if hose_scope is not None:st.caption(hose_scope['metric_sources'][n])
                else:st.caption(f'MA{n}: chưa đủ dữ liệu')
            st.markdown(row('Đỉnh / đáy 252 phiên',f'{e[0]} / {e[1]}' if e else '—',sign(e[0]-e[1]) if e else colors['muted']),unsafe_allow_html=True)
            st.markdown(row('Chênh lệch đỉnh / đáy',str(e[0]-e[1]) if e else '—',sign(e[0]-e[1]) if e else colors['muted']),unsafe_allow_html=True)
            st.markdown(row('Phiên giảm có KL tăng · 25 phiên',str(dist) if dist is not None else '—',colors['muted']),unsafe_allow_html=True)
            st.caption('Quy tắc tham khảo: VN-Index giảm ≥0,2% và KL khớp lệnh cao hơn phiên trước; cần đủ 26 phiên có dữ liệu; không phải điểm rủi ro.')
            st.caption('Màu MA: <30% yếu · 30–60% trung tính · >60% mạnh (ngưỡng tham khảo).'+(f' Mẫu đỉnh/đáy: {e[2]} mã.' if e else ''))
    with k:
        with st.container(border=True):
            head('Thị trường quốc tế · Mỹ & hàng hóa')
            quotes=[]
            if international_loader is not None:
                try:quotes=integration.global_quotes(international_loader(),asof)
                except Exception:quotes=[]
            if quotes:
                groups=[]
                for name,items in compact.global_groups(quotes):
                    if not items:continue
                    groups.append('<div class="min7group">'+esc(name)+'</div>')
                    for q in items:
                        unit={'index':'','yield':'%','oil':' USD/thùng','gold':' USD/oz'}[q['unit']]
                        age=(pd.Timestamp(asof).normalize()-q['date']).days
                        tag=' · kiểm tra độ trễ' if age>=2 else ''
                        groups.append(f'<div class="min7quote"><span>{esc(q["label"])}<small>{q["date"]:%d/%m}{esc(tag)}</small></span><b>{esc(h._fmt(q["value"])+unit)}</b><b style="color:{sign(q["pct"])}">{esc(h._pct(q["pct"]))}</b></div>')
                st.markdown(''.join(groups),unsafe_allow_html=True)
                with st.expander('Xu hướng 12 quan sát',expanded=False):
                    for q in quotes:
                        color=sign(q['pct']);st.markdown(row(q['label'],h._pct(q['pct']),color)+final.spark_svg(q['history'],color),unsafe_allow_html=True)
                st.caption('Yahoo Finance · có thể trễ · '+quotes[0]['fetched']+' giờ VN. Màu theo biến động phiên.')
            else:
                global_extra=[(code,source_data.index_quote(supplemental,code,asof,exact=False)) for code in source_data.GLOBAL_CODES]
                for code,q in global_extra:
                    if q:st.markdown(row(source_data.INDEX_LABELS[code],h._fmt(q['value'])+' · '+h._pct(q['pct']),sign(q['pct'])),unsafe_allow_html=True);st.caption(q['date'].strftime('%d/%m/%Y')+' · '+q['source'])
                if not any(q for _,q in global_extra):st.caption('Nguồn quốc tế chưa trả dữ liệu. Không thay bằng số giả.')
            def open_international():
                st.query_params['mvn_section']='Quốc tế'
                h.navigation(st,goto,'Vĩ mô',None)
            st.button('Xem phân tích quốc tế →',key='min3306_international',on_click=open_international,use_container_width=True)
    with a:
        with st.container(border=True):
            head('Bản đồ nhiệt thị trường · EOD' if hose_scope is None else 'Bản đồ nhiệt HOSE · EOD')
            if compact_heatmap is not None:
                with st.container(key='min3304-heatmap',border=False):
                    compact_heatmap()
                st.caption('Bản xem nhanh · toàn bộ khung bản đồ. Chi tiết và bộ lọc ở Tổng quan thị trường.')
            elif heatmap is not None:
                heatmap()
            else:
                st.caption('Bản đồ nhiệt gốc chưa được kết nối trong môi trường này.')
            go('Mở tổng quan thị trường','Thị trường','Tổng quan','min3303_heatmap')
    with z:
        with st.container(border=True):
            head('Ngành & cổ phiếu đáng chú ý')
            from sector_preview_v33181b28 import configured as _b28_configured
            _b28_doc = _b28_configured(st, asof) if is_eod else None
            if _b28_doc is not None:
                from sector_preview_ui_v33181b28 import home as _b28_home
                _b28_home(st,_b28_doc,raw,asof,goto,open_symbol,set(codes))
                with st.expander('Triển vọng ngành · đồng thuận CTCK',expanded=False):
                    from sector_unified_ui_v33181b30 import consensus
                    consensus(st,_b28_doc,goto,compact=True)
            else:
                if hose_scope is not None:st.caption('Chỉ cổ phiếu HOSE có lịch sử trong kho; xếp hạng theo engine gốc.')
                if sector_loader is not None:
                    window=st.radio('Khung ngành',['Phiên','Tuần','Tháng','Quý'],horizontal=True,key='min3304_sector_period',label_visibility='collapsed')
                    try:
                        sector_table=sector_loader({'Phiên':1,'Tuần':5,'Tháng':20,'Quý':60}[window]);leaders=sector_rows(sector_table)
                    except (ImportError,OSError,ValueError,TypeError,KeyError,AttributeError):sector_table=None;leaders=[]
                    if leaders:
                        headers=st.columns([2.2,1,0.9,0.85],gap='small')
                        for col,label in zip(headers,['Ngành','% kỳ','Mã','RS đpt']):col.markdown('<div class="min7group">'+esc(label)+'</div>',unsafe_allow_html=True)
                        valid_codes=set(codes) if hose_scope is None else set(codes)&set(hose_scope['codes'])
                        for i,(name,change,rs,code,leading) in enumerate(leaders):
                            aa,bb,cc,dd=st.columns([2.2,1,0.9,0.85],gap='small')
                            with aa:
                                status='<br><small>Dẫn sóng</small>' if leading else ''
                                st.markdown(f'<div class="min7sector"><b>{esc(name)}</b>{status}</div>',unsafe_allow_html=True)
                            with bb:st.markdown(f'<div class="min7sector" style="color:{sign(change)}"><b>{esc(h._pct(change))}</b></div>',unsafe_allow_html=True)
                            with cc:
                                if code in valid_codes:st.button(code,key=f'min3307_stock_{i}_{code}',on_click=open_symbol,args=(code,),use_container_width=True)
                                else:st.caption(code or '—')
                                for extra in final.ranked_codes(sector_table,name,code,valid_codes)[1:]:
                                    st.button(extra,key=f'min3308_stock_{i}_{extra}',on_click=open_symbol,args=(extra,),use_container_width=True)
                            with dd:st.markdown(f'<div class="min7sector" style="color:{sign(rs)}">{esc(h._fmt(rs))}</div>',unsafe_allow_html=True)
                        st.caption('Thứ tự từ engine Dòng dẫn sóng MIN; tối đa 3 mã khi có bảng hạng cùng ngành/kỳ; RS đpt của ngành. Không phải tín hiệu mua.')
                    else:st.caption('Chưa có xếp hạng ngành hợp lệ cùng phiên.')
                else:st.caption('Chưa kết nối engine ngành trong môi trường này.')
                go('Sóng ngành dẫn dắt','Ngành','Dòng dẫn sóng','min3303_sector')
    with k:
        with st.container(border=True):
            head('Dòng tiền giao dịch')
            for who,kind,metric,key,sub in [('Khối ngoại','foreign','foreign_net','min3303_foreign','Dòng tiền khối ngoại'),('Tự doanh','proprietary','proprietary_net','min3303_prop','Dòng tiền tự doanh')]:
                flow=compact.flow_window(canonical.dropna().index,asof,kind)
                flow=final.choose_flow(flow,final.existing_csv_flow(canonical.dropna().index,asof,kind))
                if not flow['coverage']:
                    alt=source_data.flow_summary(supplemental,metric,canonical.dropna().index,asof)
                    if alt:flow={**flow,**alt,'scope':'HOSE cổ phiếu · chỉ khớp lệnh','history':[]}
                today,total=flow['today'],flow['total']
                latest=f"Gần nhất {flow['latest_date']:%d/%m}: {h._fmt(flow['latest_value'],1)} tỷ" if today is None and flow['latest_date'] is not None else ''
                txt=f'<div class="min7flow"><b>{esc(who)} · phiên</b><br><strong style="color:{sign(today)}">{esc(h._fmt(today,1)+" tỷ" if today is not None else "—")}</strong>{row("20 phiên",h._fmt(total,1)+" tỷ" if total is not None else "—",sign(total))}<small>{flow["coverage"]}/20 phiên · {esc(latest)}</small><small>{esc(flow["source"])} · {esc(flow["scope"])}</small>'
                if flow['history'] and flow['coverage']:txt+=compact.bars_html(flow['history'],dark)
                st.markdown(txt+'</div>',unsafe_allow_html=True)
                go(who,'Thị trường',sub,key)
            st.caption('—: thiếu/chưa xác minh; không điền 0. Lũy kế khi đủ 20 phiên cùng nguồn/phạm vi.')
        with st.container(border=True):
            head('Lịch kinh tế')
            now=datetime.now(compact.VN)
            events,status=compact.calendar_events(now)
            for title,items in compact.calendar_groups(events,now):
                st.markdown('<div class="min7group">'+esc(title)+'</div>',unsafe_allow_html=True)
                if not items:st.caption('Chưa có sự kiện trong lịch đã xác minh.')
                for when,event,provider,url,state in items[:(3 if title=='Sắp tới' else 5)]:
                    st.markdown(f'<div class="min7event"><b>{when:%d/%m %H:%M}</b> · {esc(event)}<br><small><a href="{esc(url)}" target="_blank" rel="noopener noreferrer">{esc(provider)}</a> · {esc(state)}</small></div>',unsafe_allow_html=True)
            st.caption('Giờ VN · '+status+'. Chưa có nguồn dự báo/kỳ trước/kết quả tự động.')
            go('Vĩ mô & chính sách','Vĩ mô',None,'min3303_macro')
            with st.expander('Lịch doanh nghiệp Việt Nam · đã xác nhận',expanded=False):
                domestic=final.corporate_calendar()
                for day,code,title,provider,url in domestic:
                    st.markdown(f'<div class="min7event"><b>{day:%d/%m} · {esc(code)}</b> · {esc(title)}<br><small><a href="{esc(url)}" target="_blank" rel="noopener noreferrer">{esc(provider)}</a></small></div>',unsafe_allow_html=True)
                if not domestic:st.caption('Chưa có thông báo doanh nghiệp phù hợp trong kho đã xác nhận.')
                st.caption('Lịch doanh nghiệp khác lịch công bố vĩ mô; không tự điền ngày dự kiến.')
    a,z=st.columns(2,gap='small')
    with a: go('Cổ phiếu theo dõi','Bộ lọc & Backtest','Watchlist','min3303_watch')
    with z: go('Bộ lọc cổ phiếu','Bộ lọc & Backtest','Lọc tất cả CP','min3303_screen')
    with st.expander('Nguồn & phạm vi thống kê',expanded=False):
        if hose_scope is not None:st.caption('Phạm vi HOSE: '+hs.scope_caption(hose_scope)+' · '+hose_scope['basis']+f' · SSI lịch sử {hose_scope["ssi_days"]}/252 phiên. Không lấy rổ MIN thay số liệu HOSE; MA và đỉnh/đáy chỉ tính mã đủ dữ liệu. Dòng tiền ghi rõ nguồn/phương thức; không cộng lẫn phạm vi.')
        else:st.caption(f'VN-Index: chuỗi Nhận định VNINDEX khi được kết nối; các chỉ số khác: {source}. Rổ MIN không phải toàn HOSE. Độ rộng: chỉ mã có hai giá liền kề; MA và đỉnh/đáy yêu cầu chuỗi đủ phiên. Khớp lệnh ước tính từ giá đóng cửa × KL, giá nghìn đồng; không phải GTGD chính thức. Độ rộng HOSE và khớp lệnh SSI chỉ xuất hiện khi có bản ghi đúng phiên; thống kê MA, đỉnh/đáy và mẫu MIN giữ riêng. Không ghép phạm vi. HNX-Index và UPCoM chỉ hiển thị khi có giá cùng phiên; dữ liệu bổ sung tạm tính được ghi rõ. Dòng tiền dùng tổng CafeF theo VNINDEX và báo cáo HOSE cổ phiếu (khớp + thỏa thuận), ghi riêng phạm vi; dữ liệu bổ sung chỉ khớp lệnh được ghi riêng. Không ghép nguồn khi tính 20 phiên. Thẻ sức khỏe mô tả tỷ lệ trên MA, không phải điểm rủi ro engine. Không thay thế tín hiệu đầu tư.')
