"""Compact read-only dashboard; existing V3300 sample definitions retained."""
import html
import math
import pandas as pd
import investor_home_v3300 as h
import investor_data_v3305 as source_data
import investor_integration_v3306 as integration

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
    fig.update_layout(height=190,margin=dict(l=8,r=12,t=8,b=8),paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font=dict(color=fg,size=11),showlegend=False,yaxis=dict(range=axis,gridcolor=grid,zeroline=False,side='right',tickformat=',.0f'),xaxis=dict(showgrid=False,tickformat='%d/%m',nticks=5),hovermode='x',dragmode=False)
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

def render(st,raw,codes,asof,stale,is_eod,goto,open_symbol,dark,index_loader=None,heatmap=None,sector_loader=None,compact_heatmap=None,international_loader=None):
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
    if index_loader is not None:
        try: canonical=canonical_index(index_loader(),asof)
        except (TypeError,ValueError,KeyError,AttributeError,OSError): canonical=pd.Series(dtype=float)
        d['index'].pop('VNINDEX',None)
        if len(canonical) and canonical.index[-1]==d['date'] and pd.notna(canonical.iloc[-1]):
            prev=h._num(canonical.iloc[-2]) if len(canonical)>1 else None
            d['index']['VNINDEX']=(float(canonical.iloc[-1]),100*(canonical.iloc[-1]/prev-1) if prev else None)
    else:
        canonical=history(ix if not h._clean(ix).empty else raw,asof,'1N')
    left,right=st.columns([1.55,1],gap='small')
    with left:
        st.markdown('### Thị trường hôm nay')
        st.caption(f"EOD {d['date']:%d/%m/%Y} · {d['coverage']}/{d['universe']} mã có giá trong rổ MIN")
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
    ks.append(('Khớp lệnh ước tính · mẫu',h._fmt(l[0],1)+' tỷ' if l else '—',h._pct(l[2])+' so TB20' if l and l[2] is not None else 'Chưa đủ dữ liệu',sign(l[2]) if l else colors['muted']))
    label,tone=health(d['ma'])
    ks.append(('Sức khỏe · mẫu MIN',label, f'{b[0]} tăng / {b[2]} giảm' if b else 'Chưa đủ độ rộng',colors[tone]))
    for col,(name,val,desc,c) in zip(st.columns(len(ks),gap='small'),ks):
        col.markdown(f'<div class="min3kpi"><small>{esc(name)}</small><b style="color:{c}">{esc(val)}</b><small style="color:{c}">{esc(desc)}</small></div>',unsafe_allow_html=True)
    msg='Chưa đủ dữ liệu độ rộng.' if not b else 'Số mã giảm chiếm ưu thế.' if b[2]>b[0] else 'Số mã tăng chiếm ưu thế.' if b[0]>b[2] else 'Số mã tăng và giảm cân bằng.'
    if l and l[2] is not None:msg+=' Thanh khoản mẫu '+h._pct(l[2])+' so với bình quân 20 phiên trước.'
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
            head('Sức khỏe thị trường · mẫu MIN')
            if b:
                st.markdown(row('Độ rộng',f'{b[0]} tăng / {b[1]} ngang / {b[2]} giảm')+'<div class="min3track">'+''.join(f'<span style="width:{100*n/b[3]:.4f}%;background:{c}"></span>' for n,c in zip(b[:3],(colors['strong'],colors['neutral'],colors['weak'])))+'</div>',unsafe_allow_html=True)
                st.caption(f'{b[3]} mã đủ giá 2 phiên liên tiếp')
            else:st.caption('Độ rộng: chưa đủ dữ liệu.')
            for n,(above,total) in d['ma'].items():
                if total:
                    p=above/total*100; status=band(p); c=colors[status]
                    st.markdown(row(f'Trên MA{n} · {above}/{total}',h._fmt(p,1)+'%',c)+track(p,c),unsafe_allow_html=True)
                else:st.caption(f'MA{n}: chưa đủ dữ liệu')
            st.markdown(row('Đỉnh / đáy 252 phiên',f'{e[0]} / {e[1]}' if e else '—',sign(e[0]-e[1]) if e else colors['muted']),unsafe_allow_html=True)
            st.caption('Màu MA: <30% yếu · 30–60% trung tính · >60% mạnh (ngưỡng tham khảo).'+(f' Mẫu đỉnh/đáy: {e[2]} mã.' if e else ''))
    with k:
        with st.container(border=True):
            head('Dòng tiền giao dịch')
            for who,kind,metric in [('Khối ngoại','foreign','foreign_net'),('Tự doanh','proprietary','proprietary_net')]:
                flow=integration.flow_window(canonical.dropna().index,asof,kind)
                # Native archived totals are distinct from matching-only normalized supplement.
                # Fallback is kept separate, never blend two scopes or sources.
                if not flow['coverage']:
                    alt=source_data.flow_summary(supplemental,metric,canonical.dropna().index,asof)
                    if alt:flow={**flow,**alt,'scope':'HOSE cổ phiếu · chỉ khớp lệnh','history':[]}
                today,total=flow['today'],flow['total']
                st.markdown(row(who+' · phiên',h._fmt(today,1)+' tỷ' if today is not None else '—',sign(today))+row(who+' · 20 phiên',h._fmt(total,1)+' tỷ' if total is not None else '—',sign(total)),unsafe_allow_html=True)
                st.caption(f"{flow['source']} · {flow['scope']} · {flow['coverage']}/20 phiên")
                if today is None and flow['latest_date'] is not None:
                    st.caption(f"Gần nhất {flow['latest_date']:%d/%m}: {h._fmt(flow['latest_value'],1)} tỷ (không phải phiên hiện tại).")
                if flow['history'] and flow['coverage']:
                    st.plotly_chart(integration.spark(flow['history'],dark,bars=True),use_container_width=True,config={'displayModeBar':False},key='min3306_'+kind)
            st.caption('Thiếu phiên: —, không điền 0. Lũy kế chỉ khi đủ 20 phiên cùng nguồn và phạm vi.')
            go('Khối ngoại','Thị trường','Dòng tiền khối ngoại','min3303_foreign')
            go('Tự doanh','Thị trường','Dòng tiền tự doanh','min3303_prop')
            go('Vĩ mô & chính sách','Vĩ mô',None,'min3303_macro')
            st.caption('Số liệu chi tiết tại phân hệ gốc.')
    hm,sec=st.columns([1.55,1],gap='small')
    with hm:
        with st.container(border=True):
            head('Bản đồ nhiệt thị trường · EOD')
            if compact_heatmap is not None:
                with st.container(key='min3304-heatmap'):
                    compact_heatmap()
                st.caption('Chi tiết và bộ lọc ở Tổng quan thị trường.')
            elif heatmap is not None:
                heatmap()
            else:
                st.caption('Bản đồ nhiệt gốc chưa được kết nối trong môi trường này.')
            go('Mở tổng quan thị trường','Thị trường','Tổng quan','min3303_heatmap')
    with sec:
        with st.container(border=True):
            head('Ngành & cổ phiếu đáng chú ý')
            if sector_loader is not None:
                window=st.radio('Khung ngành',['Phiên','Tuần','Tháng','Quý'],horizontal=True,key='min3304_sector_period',label_visibility='collapsed')
                try:
                    leaders=sector_rows(sector_loader({'Phiên':1,'Tuần':5,'Tháng':20,'Quý':60}[window]))
                except (ImportError, OSError, ValueError, TypeError, KeyError, AttributeError) as ex:
                    leaders=[]
                    st.caption('Chưa đủ dữ liệu nguồn ngành hoặc hợp đồng nguồn thay đổi.')
                if leaders:
                    for name,change,rs,code,leading in leaders:
                        status=' · Dẫn sóng' if leading else ''
                        st.markdown(row(name+status,h._pct(change),sign(change))+row('RS kỳ · '+code, h._fmt(rs)+' đpt' if rs is not None else '—',sign(rs)),unsafe_allow_html=True)
                    st.caption('Thứ tự từ engine Dòng dẫn sóng MIN; mã dẫn đầu theo kỳ, không phải tín hiệu mua.')
                else: st.caption('Chưa có xếp hạng ngành hợp lệ cùng phiên.')
            else: st.caption('Chưa kết nối engine ngành trong môi trường này.')
            go('Sóng ngành dẫn dắt','Ngành','Dòng dẫn sóng','min3303_sector')
    # Use the original macro cache, supplied by app; no second network client.
    quotes=[]
    if international_loader is not None:
        try:quotes=integration.global_quotes(international_loader(),asof)
        except Exception:quotes=[]
    intl,cal=st.columns([1.8,1],gap='small')
    with intl:
        with st.container(border=True):
            head('Thị trường quốc tế · Mỹ & hàng hóa')
            if quotes:
                cols=st.columns(3,gap='small')
                for i,q in enumerate(quotes):
                    with cols[i%3]:
                        unit={'index':'','yield':'%','oil':' USD/thùng','gold':' USD/oz'}[q['unit']]
                        st.markdown(row(q['label'],h._fmt(q['value'])+unit)+row(q['date'].strftime('%d/%m/%Y'),h._pct(q['pct']),sign(q['pct'])),unsafe_allow_html=True)
                        st.plotly_chart(integration.spark(q['history'],dark),use_container_width=True,config={'displayModeBar':False},key='min3306_global_'+str(i))
                st.caption('Yahoo Finance (không chính thức) · cùng nguồn/cache Vĩ mô → Quốc tế · có thể tạm tính/trễ. Ngày theo thị trường; truy vấn '+quotes[0]['fetched']+' giờ VN.')
            else:
                # Keep previously supported, separately sourced supplemental index data.
                global_extra=[(code,source_data.index_quote(supplemental,code,asof,exact=False)) for code in source_data.GLOBAL_CODES]
                for code,q in global_extra:
                    if q:st.markdown(row(source_data.INDEX_LABELS[code],h._fmt(q['value'])+' · '+h._pct(q['pct']),sign(q['pct'])),unsafe_allow_html=True);st.caption(q['date'].strftime('%d/%m/%Y')+' · '+q['source'])
                if not any(q for _,q in global_extra):st.caption('Nguồn quốc tế chưa trả dữ liệu. Không thay bằng số giả.')
            def open_international():
                st.query_params['mvn_section']='Quốc tế'
                h.navigation(st,goto,'Vĩ mô',None)
            st.button('Xem phân tích quốc tế →',key='min3306_international',on_click=open_international,use_container_width=True)
    with cal:
        with st.container(border=True):
            head('Lịch kinh tế · sự kiện đáng chú ý')
            events=integration.upcoming()[:6]
            if not events:st.caption('Chưa có lịch mới trong bộ dữ liệu đã đối chiếu.')
            for when,title,provider,url,status in events:
                st.markdown(row(when.strftime('%d/%m/%Y %H:%M'),title),unsafe_allow_html=True)
                st.markdown(f'[{provider}]({url}) · {status}')
            st.caption('Giờ Việt Nam · lịch chọn lọc đối chiếu '+integration.CALENDAR_CHECKED+'; chưa tự đồng bộ. Không có dự báo hay kết quả chưa công bố.')
            st.markdown('[Lịch BLS](https://www.bls.gov/schedule/) · [Lịch Fed](https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm)')
    a,z=st.columns(2,gap='small')
    with a: go('Cổ phiếu theo dõi','Bộ lọc & Backtest','Watchlist','min3303_watch')
    with z: go('Bộ lọc cổ phiếu','Bộ lọc & Backtest','Lọc tất cả CP','min3303_screen')
    with st.expander('Nguồn & phạm vi thống kê',expanded=False):
        st.caption(f'VN-Index: chuỗi Nhận định VNINDEX khi được kết nối; các chỉ số khác: {source}. Rổ MIN không phải toàn HOSE. Độ rộng: chỉ mã có hai giá liền kề; MA và đỉnh/đáy yêu cầu chuỗi đủ phiên. Khớp lệnh ước tính từ giá đóng cửa × KL, giá nghìn đồng; không phải GTGD chính thức. Độ rộng và thanh khoản Trang chủ vẫn theo mẫu V3300; chưa đồng nhất với module Thị trường. HNX-Index và UPCoM chỉ hiển thị khi có giá cùng phiên; dữ liệu bổ sung tạm tính được ghi rõ. Dòng tiền dùng tổng CafeF theo VNINDEX và báo cáo HOSE cổ phiếu (khớp + thỏa thuận), ghi riêng phạm vi; dữ liệu bổ sung chỉ khớp lệnh được ghi riêng. Không ghép nguồn khi tính 20 phiên. Thẻ sức khỏe mô tả tỷ lệ trên MA, không phải điểm rủi ro engine. Không thay thế tín hiệu đầu tư.')
