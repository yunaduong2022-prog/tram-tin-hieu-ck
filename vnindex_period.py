"""V1.8: calendar-based analysis; exact observed session endpoints, no daily data masquerading as period totals."""
from collections import defaultdict
from pathlib import Path
import math
import re
import numpy as np
import pandas as pd
from vnindex_auto import C,V,L,INDEX_CODES,technical_view,resample_period,_pivots
from cafef_market_daily import load_summary
from hose_report_daily import load_report
from security_master import sample_breadth

UNITS={'D':'phiên','W':'tuần','M':'tháng','Q':'quý'}
FREQ={'W':'W-FRI','M':'M','Q':'Q'}
HORIZONS={'D':(1,5,20),'W':(1,4,12),'M':(1,3,6),'Q':(1,2,4)}
COMPARE={'W':10,'M':12,'Q':8}


def session_index(index):
    d=index.copy()
    d['Ngày']=pd.to_datetime(d['Ngày'],format='mixed',dayfirst=True,errors='coerce').dt.normalize()
    return d.dropna(subset=['Ngày']).sort_values('Ngày').drop_duplicates('Ngày',keep='last').reset_index(drop=True)


def period_snapshot(index,raw,groups,tf):
    from vnindex_brief import _state,MIN_MEMBERS,MIN_COVERAGE
    if tf=='D':
        from vnindex_brief import snapshot
        b=snapshot(index,raw,groups); b.update(tf='D',selected=1,horizons=HORIZONS['D']);return b
    d=session_index(index); g=resample_period(d,tf); day=d['Ngày'].iloc[-1]
    p=day.to_period(FREQ[tf]); dates=d.loc[d['Ngày'].dt.to_period(FREQ[tf])==p,'Ngày']
    # Conservative: a Friday / last weekday is the normal end. Holiday closures may remain marked provisional.
    end=p.end_time.normalize(); last_weekday=end if end.weekday()<5 else end-pd.offsets.BDay(1)
    complete=day>=last_weekday
    close=float(g[C].iloc[-1]); prior=float(g[C].iloc[-2]) if len(g)>1 else None
    v=technical_view(g,tf); prev=technical_view(g.iloc[:-1],tf)
    levels=[]
    if v:
        levels=[('Hỗ trợ',v['support'],'Pivot/ATR'),('Kháng cự',v['resist'],'Pivot/ATR')]
        levels.extend((f'MA{n}',price,f'{n} {UNITS[tf]}') for n,price in zip(v['ma_n'],v['ma']) if price is not None)
        lows=g[L].astype(float).tail(130).to_numpy()
        deeper=[float(lows[i]) for i in _pivots(lows,2,'low') if .88*close<lows[i]<v['support']*.997]
        if deeper: levels.append(('Hỗ trợ sâu',max(deeper),'Pivot xác nhận'))
    result=dict(tf=tf,selected=1,horizons=HORIZONS[tf],day=day,period_start=(end-pd.Timedelta(days=4) if tf=="W" else p.start_time.normalize()),
                sessions=list(dates),complete=complete,close=close,change=close-prior if prior else None,
                pct=(close/prior-1)*100 if prior else None,view=v,prev=prev,state=_state(v),levels=levels,
                volume=float(g[V].iloc[-1]),ranks={},excluded={},sectors=[],breadth_observations=[],
                period_count=len(dates),compare_count=COMPARE[tf])
    if raw is None or raw.empty or len(g)<2:return result
    r=raw[['Mã','Ngày',C,V]].copy();r['Mã']=r['Mã'].astype(str).str.upper().str.strip()
    r['Ngày']=pd.to_datetime(r['Ngày'],format='mixed',dayfirst=True,errors='coerce').dt.normalize()
    r=r[r['Mã'].str.fullmatch(r'[A-Z][A-Z0-9]{2}',na=False)&~r['Mã'].isin(INDEX_CODES)&r['Ngày'].isin(d['Ngày'])]
    r[C]=pd.to_numeric(r[C],errors='coerce').where(lambda x:np.isfinite(x)&(x>0))
    r[V]=pd.to_numeric(r[V],errors='coerce').where(lambda x:np.isfinite(x)&(x>=0))
    r=r.drop_duplicates(['Ngày','Mã'],keep='last')
    # Exact closing observation at each endpoint; never forward-fill a suspended or stale security.
    endpoints=g['Ngày'].tail(max(HORIZONS[tf])+1)
    c=r[r['Ngày'].isin(endpoints)].pivot(index='Ngày',columns='Mã',values=C).reindex(endpoints)
    current=c.iloc[-1].dropna()
    vol=r[r['Ngày'].isin(dates)].groupby('Mã')[V].sum(min_count=1)
    ret=(c.iloc[-1]/c.iloc[-2]-1)*100
    result['breadth_observations']=[(str(k),float(ret.get(k,np.nan)),float(vol.get(k,np.nan))) for k in current.index]
    for n in HORIZONS[tf]:
        if len(c)<n+1:continue
        returns=((c.iloc[-1]/c.iloc[-1-n]-1)*100).replace([np.inf,-np.inf],np.nan).dropna()
        benchmark=(close/float(g[C].iloc[-1-n])-1)*100
        rows=[];excluded=0
        for name,members in groups.items():
            members={str(x).strip().upper() for x in members}; perf=returns.reindex(sorted(members)).dropna()
            if len(perf)<MIN_MEMBERS or len(perf)<math.ceil(len(members)*MIN_COVERAGE):excluded+=1;continue
            value=float(perf.median() if len(perf)>=5 else perf.mean())
            ordered=perf[perf>0].sort_values(ascending=False) if value>0 else perf[perf<0].sort_values()
            rows.append(dict(name=name,ret=value,n=len(perf),total=len(members),codes=list(ordered.head(3).items()),all_codes=list(ordered.items()),prices={k:float(current[k]) for k in perf.index},positive=float((perf>0).mean()),benchmark=benchmark))
        rows.sort(key=lambda x:(-x['ret'],x['name']))
        for i,row in enumerate(rows):row['leader']=i<6 and row['positive']>=.5 and row['ret']>max(0,benchmark)
        result['ranks'][n]=rows;result['excluded'][n]=excluded
    result['sectors']=result['ranks'].get(1,[])
    return result


def valid_detail(x,key):
    """Only rank periods if every session has a full reconciled per-code ledger, not a daily top 3."""
    rows=x.get('detail_rows')
    if not x.get('detail_valid') or not x.get('detail_reconciled') or not isinstance(rows,list) or not rows or len(rows)!=x.get('detail_count'):return None
    seen=set(); buy=sell=0; out={}
    for r in rows:
        if not isinstance(r,dict):return None
        s=r.get('symbol');a=r.get('buy');z=r.get('sell')
        if not isinstance(s,str) or not re.fullmatch(r'[A-Z0-9]{2,12}',s) or s in seen or type(a)!=int or type(z)!=int or min(a,z)<0 or r.get('net')!=a-z:return None
        seen.add(s);buy+=a;sell+=z;out[s]=a-z
    tol=0 if key=='foreign' else 2000*len(rows)
    if abs(buy-x['buy'])>tol or abs(sell-x['sell'])>tol:return None
    return out


def period_flows(sessions,data_dir):
    expected=len(sessions); daily=[]
    for date in sessions:
        day=pd.Timestamp(date).date().isoformat(); x=load_summary(data_dir,day); report=load_report(data_dir,day)
        if report:x=dict(x,proprietary=report)
        daily.append(x)
    result={}; coverage={}
    for key in ('foreign','proprietary'):
        xs=[d[key] for d in daily if key in d];coverage[key]=len(xs)
        if not expected or len(xs)!=expected:continue
        # Do not mix proprietary reports and index API if their source/scope differs.
        if len({x['source'] for x in xs})!=1:
            # Use a consistent CafeF index aggregate for all days if available.
            if key!='proprietary':continue
            xs=[load_summary(data_dir,pd.Timestamp(t).date().isoformat()).get(key) for t in sessions]
            if any(x is None for x in xs) or len({x['source'] for x in xs})!=1:continue
        y=dict(source=xs[0]['source'],buy=sum(x['buy'] for x in xs),sell=sum(x['sell'] for x in xs),net=sum(x['net'] for x in xs),detail_valid=False,detail_reconciled=False)
        if key=='foreign':
            y.update(trade_value=sum(x['trade_value'] for x in xs),trade_volume=sum(x['trade_volume'] for x in xs))
        details=[valid_detail(x,key) for x in xs]
        if all(x is not None for x in details):
            sums=defaultdict(int)
            for row in details:
                for s,net in row.items():sums[s]+=net
            ranks=[dict(symbol=s,net=n) for s,n in sums.items()]
            y.update(detail_valid=True,detail_reconciled=True,detail_count=len(ranks),top_buy=sorted([r for r in ranks if r['net']>0],key=lambda r:(-r['net'],r['symbol']))[:3],top_sell=sorted([r for r in ranks if r['net']<0],key=lambda r:(r['net'],r['symbol']))[:3])
        for fields in [('matched_buy','matched_sell','deal_buy','deal_sell')]:
            if all(all(k in x for k in fields) for x in xs): y.update({k:sum(x[k] for x in xs) for k in fields})
        result[key]=y
    return result,coverage


def period_liquidity_compare(index,sessions,data_dir,tf,complete):
    """Total GTGD against prior N full calendar periods, only if every required day is available."""
    if not complete or not sessions:return None
    d=session_index(index); periods=d['Ngày'].dt.to_period(FREQ[tf]); unique=periods.drop_duplicates(); n=COMPARE[tf]
    if len(unique)<n+2:return None  # discard potentially truncated first period
    wanted=unique.iloc[-n-1:]; sums=[]
    for p in wanted:
        days=d.loc[periods==p,'Ngày']; amounts=[]
        for day in days:
            f=load_summary(data_dir,day.date().isoformat()).get('foreign')
            if not f:return None
            amounts.append(f['trade_value'])
        sums.append(sum(amounts))
    base=sum(sums[:-1])/n
    return (sums[-1]/base-1)*100 if base>0 else None


def period_html(b,index,data_dir,palette,part='all'):
    from vnindex_brief import _css,fmt,esc,tone,money_fmt,ranked,sector_html,institutional_html
    tf=b['tf'];unit=UNITS[tf];v=b['view'];pct=b['pct'];days=b['period_count']; date=b['day']
    flows,coverage=period_flows(b['sessions'],data_dir);f=flows.get('foreign');prop=flows.get('proprietary')
    br=sample_breadth(data_dir,date.date().isoformat(),b['breadth_observations']);total=br['total']
    comp=period_liquidity_compare(index,b['sessions'],data_dir,tf,b['complete']) if f else None
    state_color='neg' if v and v['state']=='giảm' else 'pos' if v and v['state']=='tăng' else 'warn'
    status='Đã hết kỳ theo lịch thường' if b['complete'] else 'Nến đang hình thành / đến ngày chốt EOD'
    scope=f'{b["period_start"]:%d/%m/%Y} – {date:%d/%m/%Y} · {days} phiên · {status}'
    header=f'<div class="mi-line"><div class="mi-title">TỔNG QUAN {unit.upper()} · {esc(scope)}</div><span class="mi-state {state_color}">{esc(b["state"].upper())}</span></div>'
    kpi=f'<div class="mi-kpi"><small>VNINDEX · {unit}</small><div class="mi-value">{fmt(b["close"])}</div><b class="{tone(pct)}">{fmt(b["change"],2,True)} điểm ({fmt(pct,2,True)}%)</b><br><small>So với đóng cửa kỳ trước</small></div>'
    kpi+=f'<div class="mi-kpi"><small>GTGD HOSE lũy kế · CafeF</small><div class="mi-value">{money_fmt(f["trade_value"],0)+" tỷ" if f else "—"}</div><small>{coverage["foreign"]}/{days} phiên có dữ liệu</small><br><small>KL nến chỉ số: {fmt(b["volume"]/1e6,2)} triệu CP</small>'
    kpi+=f'<br><b class="{tone(comp)}">{fmt(comp,2,True)}% so với TB{b["compare_count"]} {unit}</b>' if comp is not None else '<br><small>Chưa đủ lịch sử so sánh kỳ tương đương hoặc kỳ chưa kết thúc.</small>'
    kpi+='</div><div class="mi-kpi"><small>Tăng / Giảm / Đứng giá · mẫu HOSE</small>'
    if total:
        kpi+=f'<div class="mi-value"><span class="pos">{br["up"]}</span> / <span class="neg">{br["down"]}</span> / <span class="warn">{br["flat"]}</span></div><div class="mi-bar">'+''.join(f'<span style="width:{br[k]/total*100:.5f}%;background:var(--{color})"></span>' for k,color in [('up','pos'),('down','neg'),('flat','warn')])+'</div>'
        kpi+=f'<small>{total} mã · so giá đóng cửa hai kỳ; phân sàn gần nhất. Không phải toàn HOSE, không cộng số mã từng ngày.</small>'
    else:kpi+='<div class="mi-value">—</div><small>Chưa đủ giá hai kỳ và thông tin phân sàn.</small>'
    kpi+='</div>'
    levels=''.join(f'<div class="mi-level mi-line"><span>{esc(label)} <small>· {esc(origin)}</small></span><span><b>{fmt(price,0)}</b> <small>{fmt((price/b["close"]-1)*100,2,True)}%</small></span></div>' for label,price,origin in sorted(b['levels'],key=lambda x:x[1],reverse=True)) or '<small>Chưa đủ nến để xác định các mốc.</small>'
    strong,weak=ranked(b,1);rows=b['sectors']
    sectors=f'<small>{sum(x["ret"]>0 for x in rows)}/{len(rows)} nhóm tăng; bỏ {b["excluded"].get(1,0)} nhóm thiếu mẫu. Hiệu suất cả kỳ, không phải mua ròng.</small>' if rows else '<small>Chưa đủ dữ liệu nhóm ngành ở hai đầu kỳ.</small>'
    sectors+='<div class="pos mi-title" style="margin-top:8px">▲ NHÓM DẪN SÓNG</div>'+(''.join(map(sector_html,strong)) or '<small>Chưa có nhóm đạt tiêu chí.</small>')
    sectors+='<div class="neg mi-title" style="margin-top:8px">▼ NHÓM SUY YẾU</div>'+(''.join(map(sector_html,weak)) or '<small>Không có nhóm giảm đủ mẫu.</small>')
    inst=''
    for key,label in [('foreign','KHỐI NGOẠI'),('proprietary','TỰ DOANH')]:
        if key in flows:
            inst+=institutional_html({key:flows[key]},period_label=unit)
        else:inst+=f'<div class="mi-title" style="margin-top:12px">{label} · {unit.upper()}</div><small>{coverage[key]}/{days} phiên có dữ liệu. Chưa đủ dữ liệu cùng phạm vi để tính lũy kế.</small>'
    opinion=f'VNINDEX {"tăng" if pct>0 else "giảm" if pct<0 else "không đổi"} {fmt(abs(pct))}% so với kỳ trước. ' if pct is not None else 'Chưa đủ dữ liệu so sánh kỳ trước. '
    opinion+=f'Xu hướng {unit}: {b["state"].lower()}. '
    if comp is not None:opinion+=f'Thanh khoản HOSE {fmt(comp,2,True)}% so với TB{b["compare_count"]} {unit}. '
    else:opinion+='Chưa đủ căn cứ so sánh thanh khoản cùng kỳ. '
    if strong:opinion+='Nhóm dẫn sóng theo giá: '+', '.join(x['name'] for x in strong)+'. '
    if f and prop:opinion+='Khối ngoại và tự doanh '+('cùng mua ròng' if f['net']>0 and prop['net']>0 else 'cùng bán ròng' if f['net']<0 and prop['net']<0 else 'không đồng thuận rõ')+' trong kỳ; không phải tín hiệu đảo chiều độc lập. '
    elif not f or not prop:opinion+='Lịch sử dòng vốn chưa đủ để kết luận đồng thuận cả kỳ. '
    op=esc(opinion)
    if v:
        target=max(v['resist'],v['ma'][0] or v['resist']);support=v['support']
        op+=f'<br><span class="pos">Tích cực:</span> Đóng nến {unit} vượt {fmt(target,0)}, thanh khoản cải thiện.<br><span class="warn">Trung tính:</span> Trong vùng {fmt(support,0)}–{fmt(target,0)}; chưa xác nhận phá vỡ.<br><span class="neg">Tiêu cực:</span> Đóng nến {unit} dưới {fmt(support,0)}.'
    # Preserve period statistics below the chart without duplicating the daily KPI cards.
    period_metrics=f'<div style="margin:8px 0"><b>Biến động {unit}: <span class="{tone(pct)}">{fmt(b["change"],2,True)} điểm ({fmt(pct,2,True)}%)</span></b> · <small>{esc(b["state"])}</small><br><small>GTGD HOSE lũy kế: {money_fmt(f["trade_value"],0)+" tỷ" if f else "chưa đủ dữ liệu"} ({coverage["foreign"]}/{days} phiên) · KL nến: {fmt(b["volume"]/1e6,2)} triệu CP.</small>'
    if comp is not None:period_metrics+=f'<br><small>So với TB{b["compare_count"]} {unit}: {fmt(comp,2,True)}%</small>'
    else:period_metrics+='<br><small>Chưa đủ lịch sử so sánh kỳ tương đương hoặc kỳ chưa kết thúc.</small>'
    if total:period_metrics+=f'<br><small>Độ rộng mẫu HOSE: <span class="pos">{br["up"]}</span> tăng / <span class="neg">{br["down"]}</span> giảm / <span class="warn">{br["flat"]}</span> đứng giá · {total} mã, không phải toàn HOSE.</small>'
    else:period_metrics+='<br><small>Chưa đủ dữ liệu độ rộng mẫu HOSE.</small>'
    period_metrics+='</div>'
    detail=f'<div class="mi-title">NHẬN ĐỊNH {unit.upper()} · {esc(scope)}</div>{period_metrics}<div class="mi-cols"><div><div class="mi-title">KỊCH BẢN VÀ CÁC MỐC · {unit.upper()}</div>{levels}<div class="mi-title" style="margin-top:12px">CHẤT LƯỢNG KỲ</div><div class="mi-line"><small>Xu hướng {unit}</small><span>{esc(b["state"])}</span></div><div><small>Độ rộng chỉ là mẫu HOSE; không kết luận toàn sàn.</small></div>{inst}</div><div><div class="mi-title">SỨC MẠNH NHÓM NGÀNH · {unit.upper()}</div>{sectors}</div></div><div class="mi-opinion"><div class="mi-title {state_color}">GÓC NHÌN MIN TRADING · {unit.upper()}</div>{op}</div><small>Chỉ tổng hợp các phiên đã có EOD; nến đang hình thành chưa xác nhận. Không cộng Top 3 từng ngày để xếp hạng kỳ. Đóng góp điểm chưa có nguồn đầy đủ.</small>'
    body=(header+'<div class="mi-grid">'+kpi+'</div>' if part in ('all','header') else '')+(detail if part in ('all','detail') else '')
    return _css(palette)+'<div class="mi12">'+body+'</div>'
