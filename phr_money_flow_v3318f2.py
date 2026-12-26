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
    turn,px=price_maps(daily,[code],sorted(set(chart_dates+all_dates[-20:]))) if daily is not None else ({},{})
    turnover=turn.get(code,{});prices=px.get(code,{})
    totals={};hist={};audit={}
    for kind in FILES:
        hist[kind],audit[kind]=read_history(root,kind,code,asof)
        vals=series(hist[kind],dates,'net_val');totals[kind]=total(vals,known)
        audit[kind]['covered']=sum(v is not None for v in vals)
    tv=total([turnover.get(d) for d in dates],known);avg=tv/len(dates) if tv is not None else None
    base=all_dates[-20:];b=total([turnover.get(d) for d in base],len(base)==20 and bool(dates));baseavg=b/20 if b is not None else None
    ratio=avg/baseavg*100 if avg is not None and baseavg and baseavg>0 else None
    return dict(asof=asof,dates=dates,chart_dates=chart_dates,known=known,hist=hist,audit=audit,totals=totals,avg=avg,ratio=ratio,turnover=turnover,prices=prices,mode=mode)

def fmt(v,unit=' tỷ',sign=False):
    if v is None:return '—'
    digits=4 if 0<abs(v)<.01 else 2
    return (f'{v:+,.{digits}f}' if sign else f'{v:,.{digits}f}').replace(',','_').replace('.',',').replace('_','.')+unit

def palette(dark):
    # Reuse exact F1B palette when available, no changes to financial module.
    from financial_premium_v3318f1b import COLORS
    return COLORS[bool(dark)]

def kpi_html(m,dark):
    p=palette(dark);cards=[];n=len(m['dates'])
    entries=[(LABEL[k]+' mua/bán ròng',fmt(m['totals'][k]/1e9 if m['totals'][k] is not None else None,sign=True),f"{m['audit'][k]['covered']}/{n} phiên · {m['audit'][k]['latest'] or 'chưa có ngày nguồn'}",m['totals'][k]) for k in FILES]
    entries.extend([('GTGD bình quân ước tính',fmt(m['avg']),'Giá đóng cửa × KL khớp lệnh',None),('So với TB20 phiên',fmt(m['ratio'],'%'),'Bình quân kỳ / bình quân 20 phiên',None)])
    for title,value,sub,v in entries:
        color=p['green'] if v is not None and v>0 else p['red'] if v is not None and v<0 else p['text']
        cards.append(f'<div style="background:linear-gradient(130deg,{p["card"]},{p["panel"]});border:1px solid {p["line"]};border-radius:9px;padding:11px;min-width:0"><div style="font-size:12px;color:{p["muted"]}">{escape(title)}</div><b style="font-size:23px;color:{color}">{escape(value)}</b><div style="font-size:12px;color:{p["muted"]}">{escape(sub)}</div></div>')
    return '<style>.min-f2-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}@media(max-width:950px){.min-f2-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}}</style><div class="min-f2-kpis">'+''.join(cards)+'</div>'

def figure(m,kind,dark):
    import plotly.graph_objects as go
    p=palette(dark);fig=go.Figure();ds=m['chart_dates'];xs=[date.fromisoformat(d).strftime('%d/%m') for d in ds]
    if kind=='cumulative':
        for k,c in [('foreign','green'),('proprietary','blue')]:
            values=cumulative(series(m['hist'][k],ds,'net_val'),m['known'])
            fig.add_scatter(x=xs,y=[v/1e9 if v is not None else None for v in values],name=LABEL[k],mode='lines+markers',connectgaps=False,line=dict(color=p[c],width=2))
    else:
        h=m['hist'][kind]
        for field,name,color,sign in [('buy_val','Mua','green',1),('sell_val','Bán (âm)','red',-1),('net_val','Ròng','gold',1)]:
            v=[x/1e9*sign if x is not None else None for x in series(h,ds,field)]
            if field=='net_val':fig.add_scatter(x=xs,y=v,name=name,mode='lines+markers',connectgaps=False,line=dict(color=p[color],width=2))
            else:fig.add_bar(x=xs,y=v,name=name,marker_color=p[color])
    fig.update_layout(template='plotly_dark' if dark else 'plotly_white',paper_bgcolor=p['panel'],plot_bgcolor=p['panel'],font=dict(color=p['text']),height=300,barmode='relative',margin=dict(l=6,r=6,t=12,b=10),hovermode='x unified',legend=dict(orientation='h',y=-.24),yaxis=dict(title='Tỷ đồng',gridcolor=p['line'],zerolinecolor=p['muted']),xaxis=dict(type='category',nticks=12,showgrid=False))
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

def render(st,code,daily,asof,dark=True,root='data',eod=True):
    if code!='PHR':return False
    if not eod:st.info('Dòng tiền Premium cần phiên EOD đã xác nhận; không trộn giá realtime.');return True
    mode=st.radio('Kỳ dòng tiền',MODES,horizontal=True,key='min_phr_f2_period')
    m=model(daily,code,asof,mode,root)
    if m is None or not m['dates']:
        st.warning('Chưa xác nhận lịch VN-Index cùng ngày EOD; không tính dòng tiền kỳ.');return True
    st.caption(f"PHR · {m['dates'][0]} → {m['asof']} · {len(m['dates'])} phiên theo lịch VN-Index · tuần/tháng/quý tính từ đầu kỳ đến EOD; Phiên có thêm biểu đồ 20 phiên gần nhất.")
    if not m['known']:st.warning('Lịch đầu kỳ chưa đủ bằng chứng; không tính tổng kỳ.')
    st.html(kpi_html(m,dark))
    for k in FILES:
        a=m['audit'][k];st.caption(f"{LABEL[k]} · {a['status']} · {a['covered']}/{len(m['dates'])} phiên · {a['rejected']} dòng bị loại · {a['fallback']} dòng HOSE bổ sung từ báo cáo chi tiết lưu trữ.")
    for k in FILES:
        labels=sorted({r['source'] for d,r in m['hist'][k].items() if d in m['chart_dates']})
        if labels:st.caption(LABEL[k]+' · nguồn kỳ biểu đồ: '+', '.join(labels)+(' · nhiều nguồn, cần lưu ý phạm vi có thể khác nhau' if len(labels)>1 else ''))
    if any(m['totals'][k] is None for k in FILES):st.info('Chưa đủ dữ liệu cùng kỳ để kết luận hai nhóm mua/bán ròng. Khoảng trống không phải số 0.')
    else:
        a,b=(m['totals'][k] for k in FILES);st.caption('Hai nhóm cùng mua ròng.' if a>0 and b>0 else 'Hai nhóm cùng bán ròng.' if a<0 and b<0 else 'Hai nhóm trái chiều.' if a*b<0 else 'Có nhóm ròng bằng 0.')
    for col,k in zip(st.columns(2,gap='small'),FILES):
        with col:
            with st.container(border=True):
                st.markdown('**Giao dịch '+LABEL[k]+'**');st.plotly_chart(figure(m,k,dark),theme=None,use_container_width=True,key='min_phr_f2_'+k,config={'displaylogo':False})
    with st.container(border=True):
        st.markdown('**Lũy kế mua bán ròng · kỳ biểu đồ**');st.plotly_chart(figure(m,'cumulative',dark),theme=None,use_container_width=True,key='min_phr_f2_cumulative',config={'displaylogo':False});st.caption('Lũy kế dừng ở phiên thiếu dữ liệu; không nối qua khoảng trống.')
    st.markdown('**Thống kê giao dịch chi tiết**');st.dataframe(table(m),hide_index=True,use_container_width=True)
    st.caption('GTGD ước tính từ giá đóng cửa × KL khớp lệnh; không phải GTGD chính thức. Mua/bán có thể gồm thỏa thuận tùy nguồn; không cộng chồng hai nguồn, không suy ra mua/bán từ ròng. Nguồn từng dòng trong bảng.')
    return True
