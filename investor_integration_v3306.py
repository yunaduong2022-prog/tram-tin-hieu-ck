"""Read-only adapters for Home. Reuse existing provider contracts, never infer market totals."""
from pathlib import Path
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import math
import pandas as pd
from cafef_market_daily import load_summary, number
from hose_report_daily import load_report

ROOT=Path(__file__).resolve().parent
FLOW_SOURCES={
    'foreign':('CafeF GDNuocNgoai','HOSE / VNINDEX · tổng theo nguồn, chưa tách phương thức'),
    'proprietary':('HOSE · báo cáo tự doanh cổ phiếu','HOSE cổ phiếu · khớp lệnh + thỏa thuận'),
}

def flow_value(root, date, kind):
    data=Path(root)/'data'; day=pd.Timestamp(date).strftime('%Y-%m-%d')
    if kind=='foreign':
        r=load_summary(data,day).get('foreign')
    elif kind=='proprietary':
        r=load_report(data,day)
    else: raise ValueError('unknown flow')
    if not r or r.get('source')!=FLOW_SOURCES[kind][0]:return None
    try:
        b,s=number(r['buy']),number(r['sell'])
        if type(r['net']) not in (int,float) or r['net']!=b-s:return None
        return (b-s)/1e9
    except (ValueError,KeyError,TypeError,OverflowError):return None

def flow_window(calendar,asof,kind,root=ROOT):
    end=pd.Timestamp(asof).normalize()
    dates=sorted(set(pd.Timestamp(d).normalize() for d in calendar if pd.notna(d) and pd.Timestamp(d).normalize()<=end))
    window=dates[-20:] if dates and dates[-1]==end else [d for d in dates[-19:] if d<end]+[end]
    hist=[(d,flow_value(root,d,kind)) for d in window]
    valid=[(d,v) for d,v in hist if v is not None]
    latest=valid[-1] if valid else (None,None)
    today=hist[-1][1] if hist and hist[-1][0]==end else None
    complete=len(window)==20 and len(valid)==20 and len(dates)>=20 and dates[-1]==end
    return dict(today=today,total=sum(v for _,v in valid) if complete else None,coverage=len(valid),history=hist,latest_date=latest[0],latest_value=latest[1],source=FLOW_SOURCES[kind][0],scope=FLOW_SOURCES[kind][1])

# Same instrument identifiers and cached quote payload used in Vĩ mô → Quốc tế.
GLOBAL=(('^DJI','Dow Jones','index'),('^GSPC','S&P 500','index'),('^IXIC','Nasdaq','index'),('DX-Y.NYB','DXY','index'),('^TNX','Lợi suất Mỹ 10N','yield'),('^VIX','VIX','index'),('BZ=F','Dầu Brent','oil'),('CL=F','Dầu WTI','oil'),('GC=F','Vàng thế giới','gold'))

def global_quotes(payload,asof):
    cut=pd.Timestamp(asof).normalize()
    if not isinstance(payload,(list,tuple)) or len(payload)!=2 or not isinstance(payload[0],(list,tuple)):return []
    raw,fetched=payload; out=[]
    for symbol,label,unit in GLOBAL:
        matches=[q for q in raw if isinstance(q,dict) and q.get('symbol')==symbol and q.get('ok') is True]
        if len(matches)!=1:continue
        q=matches[0]; days=q.get('days'); points=q.get('points')
        if not isinstance(days,list) or not isinstance(points,list) or len(days)!=len(points):continue
        series=[]; seen=set(); bad=False
        for day,price in zip(days,points):
            try:
                d=pd.Timestamp(datetime.strptime(day,'%Y-%m-%d')); v=float(price)
                if isinstance(price,bool) or not math.isfinite(v) or v<=0 or d in seen:raise ValueError()
                seen.add(d)
                if d<=cut:series.append((d,v))
            except (ValueError,TypeError,OverflowError):bad=True;break
        if bad or len(series)<2:continue
        series.sort(); d,v=series[-1]; prev=series[-2][1]
        out.append(dict(symbol=symbol,label=label,unit=unit,date=d,value=v,pct=100*(v/prev-1),history=series[-30:],fetched=str(fetched)))
    return out

# Manually verified publication schedule, not a live calendar or predictions.
BLS='https://www.bls.gov/schedule/2027/01_sched_list.htm'
FED='https://www.federalreserve.gov/newsevents/pressreleases/monetary20261112a.htm'
EVENTS=(('2027-01-05 10:00','Mỹ · JOLTS tháng 11/2026','BLS',BLS,'Theo lịch công bố'),('2027-01-08 08:30','Mỹ · Việc làm tháng 12/2026','BLS',BLS,'Theo lịch công bố'),('2027-01-13 08:30','Mỹ · CPI tháng 12/2026','BLS',BLS,'Theo lịch công bố'),('2027-01-14 08:30','Mỹ · PPI tháng 12/2026','BLS',BLS,'Theo lịch công bố'),('2027-01-27 14:00','Mỹ · Quyết định lãi suất FOMC','Fed',FED,'Dự kiến'),('2027-03-17 14:00','Mỹ · Quyết định lãi suất FOMC','Fed',FED,'Dự kiến'))
CALENDAR_CHECKED='23/12/2026'

def upcoming(now=None, horizon=90):
    vn=ZoneInfo('Asia/Ho_Chi_Minh'); us=ZoneInfo('America/New_York')
    now=now or datetime.now(vn)
    if now.tzinfo is None:raise ValueError('timezone required')
    out=[]
    for raw,title,source,url,status in EVENTS:
        time=datetime.strptime(raw,'%Y-%m-%d %H:%M').replace(tzinfo=us).astimezone(vn)
        if now<=time<=now+timedelta(days=horizon):out.append((time,title,source,url,status))
    return sorted(out)


def spark(history,dark,bars=False):
    import plotly.graph_objects as go
    pos,neg=('#63d2af','#ef7885') if dark else ('#087d52','#b52d43')
    dates=[d.strftime('%d/%m') for d,_ in history]; vals=[v for _,v in history]
    if bars:
        trace=go.Bar(x=dates,y=vals,marker_color=[pos if v is not None and v>=0 else neg for v in vals],hovertemplate='%{x}: %{y:,.2f} tỷ<extra></extra>')
    else:
        trace=go.Scatter(x=dates,y=vals,mode='lines',connectgaps=False,line=dict(color=pos if vals[-1]>=vals[0] else neg,width=1.6),hovertemplate='%{x}: %{y:,.2f}<extra></extra>')
    fig=go.Figure(trace);fig.update_layout(height=68,margin=dict(l=0,r=0,t=3,b=3),paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',showlegend=False,xaxis=dict(type='category',visible=False,fixedrange=True),yaxis=dict(visible=False,fixedrange=True,zeroline=bars),dragmode=False)
    return fig
