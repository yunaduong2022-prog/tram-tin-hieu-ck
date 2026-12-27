"""PHR read-only flow dashboard. No network, writes, or changes to market collectors."""
from datetime import date,timedelta
from pathlib import Path
from html import escape
import json
import pandas as pd
from stock_flow_v3160 import day,num,price_maps

MODES=('Phiên','Tuần','Tháng','Quý')
FILES={'foreign':'foreign_stock_flow.csv','proprietary':'proprietary_flow.csv'}
LABEL={'foreign':'Khối ngoại','proprietary':'Tự doanh'}
FIELDS=('buy_val','sell_val','net_val')

def source_ok(kind,source):
    if kind=='foreign':return source.startswith(('SSI_IBOARD_PUBLIC_FOREIGN','VNSTOCK5_VCI_FOREIGN'))
    return source=='HOSE_PROPRIETARY_REPORT_VND' or source.startswith(('CAFEF_','VNSTOCK5_VCI_PROPRIETARY'))

def clean_row(row):
    v={k:num(row.get(k)) for k in FIELDS}
    if v['net_val'] is None or any(x is not None and abs(x)>1e16 for x in v.values()):return None
    b,s,n=(v[k] for k in FIELDS)
    if any(x is not None and x<0 for x in (b,s)):return None
    if b is not None and s is not None and abs(b-s-n)>max(1e6,.005*max(abs(b),abs(s),abs(n))):return None
    return dict(v,source=str(row['data_source']))

def read_history(root,kind,code,asof):
    from proprietary_flow_collector import validate,InvalidSource
    p=Path(root)/FILES[kind];out={};status='Thiếu file R2';rejected=0
    if p.is_file():
        try:
            d=validate(pd.read_csv(p,encoding='utf-8-sig',dtype={'symbol':str,'trading_date':str},low_memory=False))
            status='File R2 hợp lệ'
            for r in d.loc[d.symbol.eq(code)&d.trading_date.le(asof)].to_dict('records'):
                v=clean_row(r) if source_ok(kind,str(r['data_source'])) else None
                if v is not None:out[r['trading_date']]=v
                else:rejected+=1
        except (OSError,ValueError,TypeError,KeyError,InvalidSource,OverflowError):status='File R2 không hợp lệ'
    # Only explicit reconciled per-ticker HOSE records. Never infer absence = zero.
    # A bad canonical file is not silently bypassed. Existing canonical observations win.
    fallback=0
    if kind=='proprietary' and status!='File R2 không hợp lệ':
        for f in sorted((Path(root)/'hose_proprietary_daily').glob('????-??-??.json')):
            dt=day(f.stem)
            if not dt or dt>asof or dt in out:continue
            try:
                obj=json.loads(f.read_text(encoding='utf-8-sig'))
                if not isinstance(obj,dict) or obj.get('schema')!=1 or obj.get('date')!=dt or obj.get('market')!='HOSE' or obj.get('detail_valid') is not True or obj.get('detail_reconciled') is not True:continue
                rows=obj.get('detail_rows');
                if not isinstance(rows,list) or len(rows)!=obj.get('detail_count') or not all(isinstance(r,dict) for r in rows):continue
                matches=[r for r in rows if r.get('symbol')==code]
                if len(matches)!=1:continue
                r=matches[0];v=clean_row(dict(buy_val=r.get('buy'),sell_val=r.get('sell'),net_val=r.get('net'),data_source='HOSE_PROPRIETARY_REPORT_VND'))
                if v is not None and v['buy_val'] is not None and v['sell_val'] is not None and abs(v['buy_val']-v['sell_val']-v['net_val'])<1:
                    out[dt]=v;fallback+=1
            except (OSError,ValueError,TypeError,KeyError):continue
    return out,dict(status=status,rejected=rejected,fallback=fallback,latest=max(out,default=None),count=len(out))

def sessions(daily,root,asof):
    dates=set()
    for frame in (daily,):
        if frame is not None and {'Mã','Ngày'}.issubset(frame):
            dates.update(day(x) for x in frame.loc[frame['Mã'].astype(str).str.upper().eq('VNINDEX'),'Ngày'].drop_duplicates())
    try:
        idx=pd.read_csv(Path(root)/'index_prices.csv',usecols=['Mã','Ngày'],encoding='utf-8-sig')
        dates.update(day(x) for x in idx.loc[idx['Mã'].astype(str).str.upper().eq('VNINDEX'),'Ngày'].drop_duplicates())
    except (OSError,ValueError,KeyError):pass
    return sorted(d for d in dates if d and d<=asof)

def select_period(dates,asof,mode):
    if mode not in MODES:raise ValueError('Unknown period')
    if not dates or dates[-1]!=asof:return [],False
    d=date.fromisoformat(asof)
    if mode=='Phiên':return [asof],True
    start=d-timedelta(days=d.weekday()) if mode=='Tuần' else d.replace(day=1) if mode=='Tháng' else d.replace(month=1+3*((d.month-1)//3),day=1)
    start=start.isoformat()
    return [x for x in dates if start<=x<=asof],any(x<start for x in dates)

def series(hist,dates,field):return [hist.get(d,{}).get(field) for d in dates]
def total(vals,complete=True):return sum(vals) if complete and vals and all(v is not None for v in vals) else None

def cumulative(vals,complete=True):
    # Stop at first gap, never carry across a missing session.
    out=[];running=0;ok=complete
    for v in vals:
        ok=ok and v is not None
        if ok:running+=v
        out.append(running if ok else None)
    return out

def model(daily,code,asof,mode,root='data'):
    asof=day(asof)
    if not asof:return None
    all_dates=sessions(daily,root,asof);dates,known=select_period(all_dates,asof,mode)
    # Session KPI = exact session; chart/table includes 20 observed sessions for context.
    chart_dates=all_dates[-20:] if mode=='Phiên' and dates else dates
    turn,px=price_maps(daily,[code],sorted(set(chart_dates+all_dates[-21:]))) if daily is not None else ({},{})
    turnover=turn.get(code,{});prices=px.get(code,{})
    totals={};hist={};audit={}
    for kind in FILES:
        hist[kind],audit[kind]=read_history(root,kind,code,asof)
        vals=series(hist[kind],dates,'net_val');totals[kind]=total(vals,known)
        audit[kind]['covered']=sum(v is not None for v in vals)
    tv=total([turnover.get(d) for d in dates],known);avg=tv/len(dates) if tv is not None else None
    base=all_dates[-20:];b=total([turnover.get(d) for d in base],len(base)==20 and bool(dates));baseavg=b/20 if b is not None else None
    ratio=avg/baseavg*100 if avg is not None and baseavg and baseavg>0 else None
    return dict(asof=asof,dates=dates,chart_dates=chart_dates,all_dates=all_dates,known=known,hist=hist,audit=audit,totals=totals,avg=avg,ratio=ratio,turnover=turnover,prices=prices,mode=mode)

def fmt(v,unit=' tỷ',sign=False):
    if v is None:return '—'
    digits=4 if 0<abs(v)<.01 else 2
    return (f'{v:+,.{digits}f}' if sign else f'{v:,.{digits}f}').replace(',','_').replace('.',',').replace('_','.')+unit

def flow_fmt(v, sign=False):
    if v is None:return '—'
    if 0<abs(v)<1e8:return fmt(v/1e6,' triệu',sign=sign)
    return fmt(v/1e9,' tỷ',sign=sign)

def latest_run(vals):
    """Most recent contiguous observed segment, even if latest session is missing.
    Never bridge gaps, no inferred zeros, and disclose the exact segment dates.
    """
    end=next((i for i in range(len(vals)-1,-1,-1) if vals[i] is not None),None)
    out=[None]*len(vals)
    if end is None:return out,None,None
    start=end
    while start>0 and vals[start-1] is not None:start-=1
    running=0
    for i in range(start,end+1):
        running+=vals[i];out[i]=running
    return out,start,end

def run_caption(m,kind):
    ds=m['chart_dates'];vs=series(m['hist'][kind],ds,'net_val')
    _,a,b=latest_run(vs)
    if a is None:return LABEL[kind]+': chưa có dữ liệu.'
    return f"{LABEL[kind]}: {ds[a]} → {ds[b]} · {b-a+1}/{len(ds)} phiên liên tiếp"+(' · chưa tới phiên EOD' if ds[b]!=m['asof'] else '')+('. Chỉ 1 phiên, chưa xác định xu hướng.' if a==b else '.')

def window_summary(m,n):
    dates=m['all_dates'];ds=dates[-n:];complete=len(ds)==n and bool(ds) and ds[-1]==m['asof']
    prev=m['prices'].get(dates[-n-1]) if complete and len(dates)>n else None
    last=m['prices'].get(ds[-1]) if ds else None
    ret=(last/prev-1)*100 if prev is not None and prev>0 and last is not None else None
    tv=total([m['turnover'].get(d) for d in ds],complete)
    result={'return':ret,'avg':tv/n if tv is not None else None,'expected':n,'calendar_complete':complete}
    for k in FILES:
        vals=series(m['hist'][k],ds,'net_val'); net=total(vals,complete)
        result[k]={'net':net,'coverage':sum(v is not None for v in vals),'buy':sum(v>0 for v in vals) if net is not None else None,'sell':sum(v<0 for v in vals) if net is not None else None}
    return result

def summary_html(m,dark):
    p=palette(dark);windows=[window_summary(m,n) for n in (5,10,20)]
    def signed(v,formatted):
        color=p['green'] if v is not None and v>0 else p['red'] if v is not None and v<0 else p['muted'] if v is None else p['text']
        return f'<span style="color:{color};font-weight:650">{escape(formatted)}</span>'
    rows=[('Biến động giá đóng cửa',[signed(w['return'],fmt(w['return'],'%',True)) for w in windows]),('GTGD bình quân ước tính',[escape(fmt(w['avg'])) for w in windows])]
    for k in FILES:
        rows.append((LABEL[k]+' mua/bán ròng',[signed(w[k]['net'],flow_fmt(w[k]['net'],True))+f'<small style="display:block;color:{p["muted"]}">{w[k]["coverage"]}/{w["expected"]} phiên</small>' for w in windows]))
        rows.append((LABEL[k]+' · số phiên mua / bán ròng',[f'{w[k]["buy"]} / {w[k]["sell"]}' if w[k]['net'] is not None else '—' for w in windows]))
    header=''.join(f'<th scope="col" style="text-align:right;padding:4px 8px">{n} phiên</th>' for n in (5,10,20))
    body=''.join('<tr><th scope="row" style="text-align:left;padding:4px 8px;font-weight:500">'+escape(label)+'</th>'+''.join(f'<td style="text-align:right;padding:4px 8px;white-space:nowrap">{v}</td>' for v in vals)+'</tr>' for label,vals in rows)
    return f'<div class="min-f2a-summary" style="background:linear-gradient(130deg,{p["card"]},{p["panel"]});border:1px solid {p["line"]};border-radius:9px;padding:9px 12px;color:{p["text"]};overflow-x:auto"><b>Tổng hợp dòng tiền 5 / 10 / 20 phiên</b><table style="width:100%;border-collapse:collapse;margin-top:5px;font-size:13px"><thead><tr><th scope="col" style="text-align:left;padding:4px 8px;color:{p["muted"]}">Chỉ tiêu</th>{header}</tr></thead><tbody>{body}</tbody></table></div>'

def trend_text(m):
    out=[]
    for k in FILES:
        v=m['totals'][k]
        if v is None:out.append(LABEL[k]+' chưa đủ dữ liệu kỳ chọn')
        elif v==0:out.append(LABEL[k]+' ròng bằng 0')
        else:out.append(LABEL[k]+(' mua ròng ' if v>0 else ' bán ròng ')+flow_fmt(abs(v)))
    a,b=(m['totals'][k] for k in FILES)
    if a is not None and b is not None:
        out.append('Hai nhóm cùng mua ròng' if a>0 and b>0 else 'Hai nhóm cùng bán ròng' if a<0 and b<0 else 'Hai nhóm trái chiều' if a*b<0 else 'Có nhóm ròng bằng 0')
    else:out.append('chưa kết luận đồng thuận')
    if m['ratio'] is not None:out.append('GTGD ước tính bằng '+fmt(m['ratio'],'%')+' TB20 phiên')
    # Compare disjoint five-session windows for foreign only when both are complete.
    ds=m['all_dates'][-10:]
    if len(ds)==10 and ds[-1]==m['asof']:
        for k in FILES:
            a=total(series(m['hist'][k],ds[:5],'net_val'));b=total(series(m['hist'][k],ds[5:],'net_val'))
            if a is not None and b is not None:
                out.append(LABEL[k]+': ròng 5 phiên gần nhất '+flow_fmt(b,True)+' so với 5 phiên trước '+flow_fmt(a,True))
    return '; '.join(out)+'.'

def cumulative_cards(m,dark):
    p=palette(dark);ds=m['chart_dates'];cards=[]
    for k in FILES:
        vals,a,b=latest_run(series(m['hist'][k],ds,'net_val'))
        v=vals[b] if b is not None else None
        color=p['green'] if v is not None and v>0 else p['red'] if v is not None and v<0 else p['text']
        if a is None:sub='Chưa có dữ liệu';note='Không tính lũy kế'
        else:
            sub=f'{ds[a]} → {ds[b]} · {b-a+1}/{len(ds)} phiên liên tiếp'
            note='Chỉ 1 phiên, chưa xác định xu hướng' if a==b else 'Tổng chuỗi liên tục gần nhất'
            if ds[b]!=m['asof']:note+=' · chưa tới EOD'
        cards.append(f'<div style="background:linear-gradient(130deg,{p["card"]},{p["panel"]});border:1px solid {p["line"]};border-radius:8px;padding:8px 11px"><div style="font-size:12px;color:{p["muted"]}">{LABEL[k]}</div><b style="font-size:21px;color:{color}">{escape(flow_fmt(v,True))}</b><div style="font-size:12px;color:{p["muted"]}">{escape(sub)}</div><div style="font-size:12px;color:{p["gold"] if a is None or a==b or ds[b]!=m["asof"] else p["muted"]}">{escape(note)}</div></div>')
    return '<style>.min-f2b-cumulative{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}@media(max-width:600px){.min-f2b-cumulative{grid-template-columns:1fr}}</style><div class="min-f2b-cumulative">'+''.join(cards)+'</div>'

def trend_rows(m):
    rows=[];ds=m['all_dates'][-10:]
    for k in FILES:
        v=m['totals'][k]; title=LABEL[k]
        if v is None: detail='Chưa đủ dữ liệu kỳ chọn.'; tone='gold'
        elif v==0:detail='Mua bán ròng bằng 0 trong kỳ chọn.';tone='muted'
        else:detail=('Mua ròng ' if v>0 else 'Bán ròng ')+flow_fmt(abs(v))+' trong kỳ chọn.';tone='green' if v>0 else 'red'
        if len(ds)==10 and ds[-1]==m['asof']:
            prev=total(series(m['hist'][k],ds[:5],'net_val'));now=total(series(m['hist'][k],ds[5:],'net_val'))
            if prev is not None and now is not None:
                title+=' · '+('Bán ròng 5 phiên' if now<0 else 'Mua ròng 5 phiên' if now>0 else 'Ròng bằng 0 trong 5 phiên')
                tone='red' if now<0 else 'green' if now>0 else 'muted'
                detail+=' Ròng 5 phiên gần nhất '+flow_fmt(now,True)+', so với 5 phiên trước '+flow_fmt(prev,True)+'.'
        if k=='proprietary':
            a,b=(m['totals'][i] for i in FILES)
            if a is None or b is None:detail+=' Chưa thể kết luận đồng thuận với khối ngoại.'
            elif a>0 and b>0:detail+=' Hai nhóm cùng mua ròng trong kỳ chọn.'
            elif a<0 and b<0:detail+=' Hai nhóm cùng bán ròng trong kỳ chọn.'
            elif a*b<0:detail+=' Hai nhóm trái chiều trong kỳ chọn.'
            else:detail+=' Có nhóm ròng bằng 0 trong kỳ chọn.'
        rows.append((title,detail,tone))
        if k=='foreign':
            r=m['ratio']
            label='Chưa đủ dữ liệu' if r is None else 'Dưới trung bình' if r<100 else 'Trên trung bình' if r>100 else 'Bằng trung bình'
            rows.append(('Thanh khoản · '+label,'Chưa đủ dữ liệu để so sánh TB20.' if r is None else 'GTGD bình quân ước tính kỳ chọn bằng '+fmt(r,'%')+' TB20 phiên.','muted' if r is None or r==100 else 'gold' if r<100 else 'green'))
    return rows

def trend_html(m,dark):
    p=palette(dark);rows=[]
    for title,detail,tone in trend_rows(m):
        rows.append(f'<div style="border-left:3px solid {p[tone]};padding:6px 10px;margin:3px 0"><b style="color:{p[tone]};font-size:14px">{escape(title)}</b><div style="font-size:13px;color:{p["text"]}">{escape(detail)}</div></div>')
    return f'<div class="min-f2b-trend" style="background:linear-gradient(130deg,{p["card"]},{p["panel"]});border:1px solid {p["line"]};border-radius:9px;padding:9px">'+''.join(rows)+'</div>'

def palette(dark):
    # Reuse exact F1B palette when available, no changes to financial module.
    from financial_premium_v3318f1b import COLORS
    return COLORS[bool(dark)]

def kpi_html(m,dark):
    p=palette(dark);cards=[];n=len(m['dates'])
    entries=[(LABEL[k]+' mua/bán ròng',flow_fmt(m['totals'][k],sign=True),f"{m['audit'][k]['covered']}/{n} phiên · {m['audit'][k]['latest'] or 'chưa có ngày nguồn'}",m['totals'][k]) for k in FILES]
    entries.extend([('GTGD bình quân ước tính',fmt(m['avg']),'Giá đóng cửa × KL khớp lệnh',None),('So với TB20 phiên',fmt(m['ratio'],'%'),'Bình quân kỳ / bình quân 20 phiên',None)])
    for title,value,sub,v in entries:
        color=p['green'] if v is not None and v>0 else p['red'] if v is not None and v<0 else p['text']
        if title=='So với TB20 phiên' and m['ratio'] is not None:
            color=p['gold'] if m['ratio']<100 else p['green'] if m['ratio']>100 else p['text']
        cards.append(f'<div style="background:linear-gradient(130deg,{p["card"]},{p["panel"]});border:1px solid {p["line"]};border-radius:9px;padding:11px;min-width:0"><div style="font-size:12px;color:{p["muted"]}">{escape(title)}</div><b style="font-size:23px;color:{color}">{escape(value)}</b><div style="font-size:12px;color:{p["muted"]}">{escape(sub)}</div></div>')
    return '<style>.min-f2-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}@media(max-width:950px){.min-f2-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}}</style><div class="min-f2-kpis">'+''.join(cards)+'</div>'

def figure(m,kind,dark):
    import plotly.graph_objects as go
    p=palette(dark);fig=go.Figure();ds=m['chart_dates'];xs=ds
    if kind=='cumulative':
        raw=[latest_run(series(m['hist'][k],ds,'net_val'))[0] for k in FILES]
    else:raw=[series(m['hist'][kind],ds,f) for f in FIELDS]
    magnitudes=[abs(v) for row in raw for v in row if v is not None and v!=0]
    scale,unit=(1e6,'Triệu đồng') if magnitudes and max(magnitudes)<1e8 else (1e9,'Tỷ đồng')
    def scaled(vals,sign=1):return [v/scale*sign if v is not None else None for v in vals]
    if kind=='cumulative':
        for (k,c),vals in zip([('foreign','green'),('proprietary','blue')],raw):
            fig.add_scatter(x=xs,y=scaled(vals),name=LABEL[k],mode='lines+markers',connectgaps=False,line=dict(color=p[c],width=2),hovertemplate='%{x}<br>%{y:,.4f} '+unit+'<extra>%{fullData.name}</extra>')
    else:
        for (field,name,color,sign),vals in zip([('buy_val','Mua','green',1),('sell_val','Bán (âm)','red',-1),('net_val','Ròng','gold',1)],raw):
            v=scaled(vals,sign)
            if field=='net_val':fig.add_scatter(x=xs,y=v,name=name,mode='lines+markers',connectgaps=False,line=dict(color=p[color],width=2))
            else:fig.add_bar(x=xs,y=v,name=name,marker_color=p[color])
    ticks=ds[::max(1,(len(ds)+11)//12)]
    if ds and ds[-1] not in ticks:ticks=ticks+[ds[-1]]
    fmt_date='%d/%m/%y' if len({d[:4] for d in ds})>1 else '%d/%m'
    fig.update_layout(template='plotly_dark' if dark else 'plotly_white',paper_bgcolor=p['panel'],plot_bgcolor=p['panel'],font=dict(color=p['text']),height=280,barmode='relative',margin=dict(l=6,r=6,t=12,b=10),hovermode='x unified',legend=dict(orientation='h',y=-.24),yaxis=dict(title=unit,gridcolor=p['line'],zerolinecolor=p['muted']),xaxis=dict(type='category',categoryorder='array',categoryarray=ds,tickmode='array',tickvals=ticks,ticktext=[date.fromisoformat(d).strftime(fmt_date) for d in ticks],showgrid=False))
    # Keep the full signed Y range visible; horizontal navigation still works.
    # Explicit range also avoids stale Plotly zoom hiding the sell/negative bars.
    values=[float(v) for trace in fig.data for v in trace.y if v is not None]
    lo=min([0.0]+values);hi=max([0.0]+values)
    span=hi-lo
    pad=span*.09 if span>0 else 1.0
    fig.update_yaxes(range=[lo-pad,hi+pad],autorange=False,fixedrange=True,zeroline=True)
    if not any(v is not None for t in fig.data for v in t.y):fig.add_annotation(text='Chưa có dữ liệu đủ điều kiện',xref='paper',yref='paper',x=.5,y=.5,showarrow=False,font=dict(color=p['muted']))
    return fig

def table(m):
    out=[]
    for dt in reversed(m['chart_dates']):
        r={'Ngày':dt,'Giá đóng cửa (nghìn)':m['prices'].get(dt),'GTGD ước tính (tỷ)':m['turnover'].get(dt)}
        for kind in FILES:
            h=m['hist'][kind].get(dt,{})
            for f,label in zip(FIELDS,('Mua','Bán','Ròng')):
                v=h.get(f);r[f'{LABEL[kind]} {label} (tỷ)']=v/1e9 if v is not None else None
            r[f'Nguồn {LABEL[kind]}']=h.get('source')
        out.append(r)
    return pd.DataFrame(out)

def render(st,code,daily,asof,dark=True,root='data',eod=True,*,shared=False):
    from stock_research_common_v3318f3e1c import enabled
    if code!='PHR' and not (shared and enabled(code)):return False
    prefix='min_phr_f2_' if code=='PHR' else 'min_shared_f2_'+code+'_'
    if not eod:st.info('Dòng tiền Premium cần phiên EOD đã xác nhận; không trộn giá realtime.');return True
    mode=st.radio('Kỳ dòng tiền',MODES,horizontal=True,key=prefix+'period')
    m=model(daily,code,asof,mode,root)
    if m is None or not m['dates']:
        st.warning('Chưa xác nhận lịch VN-Index cùng ngày EOD; không tính dòng tiền kỳ.');return True
    st.caption(f"{code} · {m['dates'][0]} → {m['asof']} · {len(m['dates'])} phiên theo lịch VN-Index · tuần/tháng/quý tính từ đầu kỳ đến EOD; Phiên có thêm biểu đồ 20 phiên gần nhất.")
    if code!='PHR' and m['asof'] not in m['prices']:
        st.caption('Chưa có giá của mã tại EOD thị trường đang chọn; chỉ hiển thị dữ liệu giao dịch có nguồn. Không lùi kỳ ngầm.')
    if not m['known']:st.warning('Lịch đầu kỳ chưa đủ bằng chứng; không tính tổng kỳ.')
    st.html(kpi_html(m,dark))
    st.html(summary_html(m,dark))
    st.caption('5/10/20 phiên luôn kết thúc tại EOD đang chọn, độc lập bộ lọc kỳ. Biến động giá từ đóng cửa ngay trước cửa sổ đến cuối cửa sổ; theo chuỗi EOD hiện có, không tính thêm cổ tức/quyền riêng. — = thiếu dữ liệu; chỉ cộng khi đủ phiên.')
    for col,k in zip(st.columns(2,gap='small'),FILES):
        with col:
            with st.container(border=True):
                st.markdown('**Giao dịch '+LABEL[k]+'**');st.plotly_chart(figure(m,k,dark),theme=None,use_container_width=True,key=prefix+k,config={'displaylogo':False})
    with st.container(border=True):
        st.markdown('**Lũy kế mua bán ròng · chuỗi liên tục gần nhất**');st.html(cumulative_cards(m,dark));st.plotly_chart(figure(m,'cumulative',dark),theme=None,use_container_width=True,key=prefix+'cumulative',config={'displaylogo':False})
        st.caption('Mỗi nhóm có mốc bắt đầu riêng, chỉ cộng trong chuỗi liên tục gần nhất; không so trực tiếp tổng lũy kế nếu khác kỳ, không nối qua phiên thiếu dữ liệu.')
    st.markdown('**Nhận định dòng tiền**');st.html(trend_html(m,dark))
    with st.expander('Nguồn và trạng thái dữ liệu',expanded=False):
        for k in FILES:
            a=m['audit'][k];covered=sum(v is not None for v in series(m['hist'][k],m['chart_dates'],'net_val'))
            st.caption(f"{LABEL[k]} · {a['status']} · kỳ chọn {a['covered']}/{len(m['dates'])} phiên · kỳ biểu đồ {covered}/{len(m['chart_dates'])} phiên · {a['rejected']} dòng bị loại · {a['fallback']} dòng HOSE bổ sung từ báo cáo chi tiết lưu trữ.")
            labels=sorted({r['source'] for d,r in m['hist'][k].items() if d in m['chart_dates']})
            if labels:st.caption(LABEL[k]+' · nguồn kỳ biểu đồ: '+', '.join(labels)+(' · nhiều nguồn, phạm vi có thể khác nhau' if len(labels)>1 else ''))
        st.caption('GTGD ước tính từ giá đóng cửa × KL khớp lệnh; không phải GTGD chính thức. Mua/bán có thể gồm thỏa thuận tùy nguồn; không cộng chồng hai nguồn, không suy ra mua/bán từ ròng. Tra cứu từng phiên ở mục Thống kê giao dịch riêng.')
    return True
