"""Stock statistics only: global percentile profiles, explicit liquidity and universe audit."""
from stock_strength_v3152 import build_metrics as legacy_metrics, number, positive, percentile

PROFILES = {
    'strength': {'rs20':25,'r5':10,'r21':20,'r63':20,'r126':15,'value20':10},
    'breakout': {'rs20':20,'r5':40,'r21':25,'x20':15},
    'leader': {'rs20':20,'r21':15,'r63':30,'r126':35},
}
LABELS = {'strength':'Sức mạnh tổng hợp','breakout':'Bứt phá ngắn hạn','leader':'Dẫn dắt trung hạn',
          'toHi':'Gần đỉnh 52 tuần nhất','x20':'KL/MA20 cao nhất'}
INDEX = {'VNINDEX','VN-INDEX','VNI','VN INDEX','^VNINDEX','VN30','HNXINDEX','UPCOMINDEX'}

def scores(metrics, weights):
    eligible = {c:{k:number(v.get(k)) for k in weights} for c,v in metrics.items()}
    eligible = {c:v for c,v in eligible.items() if all(x is not None for x in v.values())}
    ranks = {k:percentile({c:v[k] for c,v in eligible.items()}) for k in weights}
    return {c:round(sum(w*ranks[k][c] for k,w in weights.items())/sum(weights.values()),1) for c in eligible}

def extra_metrics(bars, market_dates, asof):
    # bars date, close (thousand VND), matched volume (shares)
    if not bars or bars[-1][0]!=asof or len({b[0] for b in bars})!=len(bars):return {}
    out={}
    for n in (20,127):
        window=bars[-n:]
        if len(window)!=n or [b[0] for b in window]!=market_dates[-n:] or not all(positive(b[1]) for b in window):continue
        if n==20:
            vols=[number(b[2]) for b in window]
            if all(v is not None and v>=0 for v in vols):
                out['value20']=sum(float(b[1])*v for b,v in zip(window,vols))/20/1e6
        else:out['r126']=(float(window[-1][1])/float(window[0][1])-1)*100
    return out

def build_metrics(df, universe, index_path='data/index_prices.csv'):
    metrics, benchmark_ok = legacy_metrics(df,universe,index_path)
    needed={'Mã','Ngày','Giá đóng cửa','Khối lượng khớp lệnh'}
    if df.empty or not needed.issubset(df.columns):return metrics,benchmark_ok
    d=df.loc[df['Mã'].isin(universe),['Mã','Ngày','Giá đóng cửa','Khối lượng khớp lệnh']]
    if d.empty:return metrics,benchmark_ok
    market_dates=sorted(d['Ngày'].dropna().drop_duplicates().tolist())[-127:]
    asof=market_dates[-1]
    for code,group in d.groupby('Mã',sort=False):
        row=metrics.setdefault(code,{})
        row.pop('strength',None)
        row.update(extra_metrics(list(group.sort_values('Ngày').tail(127).iloc[:,1:].itertuples(index=False,name=None)),market_dates,asof))
    for key,weights in PROFILES.items():
        for c,value in scores(metrics,weights).items():metrics[c][key]=value
    return metrics,benchmark_ok

def liquid_codes(codes, metrics, minimum):
    if not minimum:return list(codes)
    return [c for c in codes if number(metrics.get(c,{}).get('value20')) is not None and metrics[c]['value20']>=minimum]

def universe_audit(all_codes, loaded_last, research_codes, asof):
    norm=lambda c:str(c).strip().upper()
    valid=lambda c:c and c not in INDEX and len(c)==3 and c.isalnum()
    all_codes={norm(c) for c in all_codes}|{norm(c) for c in loaded_last}|{norm(c) for c in research_codes}
    all_codes={c for c in all_codes if valid(c)}
    last={norm(c):d for c,d in loaded_last.items()}
    research={norm(c) for c in research_codes if valid(norm(c))}
    groups={'research':[], 'stale':[], 'excluded':[], 'unloaded':[]}
    for c in sorted(all_codes):
        k='research' if c in research else 'unloaded' if c not in last else 'stale' if last[c]!=asof else 'excluded'
        groups[k].append(c)
    return groups
