"""Consecutive EOD close changes ending at latest market session; no network."""
OFF = 'Không lọc'
OPTIONS = [OFF, 'Từ (≥)', 'Tối đa (≤)', 'Khoảng', 'Bằng (=)', 'Trên (>)', 'Dưới (<)']
SIDES = ('up', 'down')
LABELS = {'up':'Số phiên tăng giá liên tục','down':'Số phiên giảm giá liên tục'}
COLS = {'up':'Chuỗi tăng (phiên)','down':'Chuỗi giảm (phiên)'}
DEFAULTS = {f'fp_streak_{s}_{k}':v for s in SIDES for k,v in [('mode',OFF),('n',4),('end',10)]}
PARAM_DEFAULTS = {k[3:]:v for k,v in DEFAULTS.items()}

def active(p):
    return any(p.get(f'streak_{s}_mode', OFF)!=OFF for s in SIDES)

def valid(p):
    for s in SIDES:
        mode,n,end = (p.get(f'streak_{s}_{k}', PARAM_DEFAULTS[f'streak_{s}_{k}']) for k in ('mode','n','end'))
        if mode not in OPTIONS or type(n) is not int or type(end) is not int or not (0<=n<=10000 and 0<=end<=10000): return False
        if mode=='Khoảng' and n>end: return False
    return True

def labels(p):
    out=[]
    for s in SIDES:
        mode=p.get(f'streak_{s}_mode',OFF)
        if mode==OFF: continue
        n=p[f'streak_{s}_n']; end=p[f'streak_{s}_end']
        desc={'Từ (≥)':f'≥ {n}', 'Tối đa (≤)':f'≤ {n}', 'Khoảng':f'{n}–{end}', 'Bằng (=)':f'= {n}', 'Trên (>)':f'> {n}', 'Dưới (<)':f'< {n}'}[mode]
        out.append(f'{LABELS[s]}: {desc} phiên')
    return ' hoặc '.join(out)

def signature(raw):
    import hashlib
    import pandas as pd
    return hashlib.sha256(pd.util.hash_pandas_object(raw[['Mã','Ngày','Giá đóng cửa']], index=False).values.tobytes()).hexdigest()

def evaluate(raw, latest):
    import pandas as pd
    import numpy as np
    d=raw[['Mã','Ngày','Giá đóng cửa']].copy()
    d['Ngày']=pd.to_datetime(d['Ngày'], errors='coerce', dayfirst=True, format='mixed').dt.normalize()
    latest=pd.Timestamp(latest).normalize()
    d=d[d['Ngày'].notna() & (d['Ngày']<=latest)]
    dates=pd.DatetimeIndex(d['Ngày'].unique()).sort_values()
    result={s:{} for s in SIDES}
    if len(dates)<2 or dates[-1]!=latest: return result
    order=pd.Series(np.arange(len(dates)),index=dates)
    d['_i']=d['Ngày'].map(order)
    d['Giá đóng cửa']=pd.to_numeric(d['Giá đóng cửa'],errors='coerce')
    for code,g in d.groupby('Mã',sort=False):
        g=g.sort_values('_i')
        ix=g['_i'].to_numpy(); prices=g['Giá đóng cửa'].to_numpy(dtype=float)
        if len(ix)<2 or ix[-1]!=len(dates)-1 or ix[-2]!=ix[-1]-1: continue
        # Duplicate/invalid bars or missed sessions cannot establish an exact streak.
        if not np.isfinite(prices[-1]) or prices[-1]<=0: continue
        for side in SIDES:
            count=0
            for j in range(len(ix)-1,0,-1):
                if ix[j]-ix[j-1]!=1 or (j>=2 and ix[j-2]==ix[j-1]) or not np.isfinite(prices[j-1]) or prices[j-1]<=0: break
                move=prices[j]-prices[j-1]
                if not (move>0 if side=='up' else move<0):
                    result[side][code]=count
                    break
                count+=1
            # If the streak reaches the start or a gap, its exact length is unknown.
    return result

def apply(data,result,p):
    import pandas as pd
    out=data.copy(); mask=pd.Series(False,index=out.index); enabled=False; notes=[]
    for s in SIDES:
        values=out['Mã'].map(result[s]); out[COLS[s]]=values
        mode=p.get(f'streak_{s}_mode',OFF)
        if mode==OFF: continue
        enabled=True; n=p[f'streak_{s}_n']; end=p[f'streak_{s}_end']
        cond={'Từ (≥)':values>=n,'Tối đa (≤)':values<=n,'Khoảng':values.between(n,end),'Bằng (=)':values==n,'Trên (>)':values>n,'Dưới (<)':values<n}[mode]
        mask |= values.notna() & cond
        missing=int(values.isna().sum())
        if missing: notes.append(f'{LABELS[s]}: {missing}/{len(out)} mã chưa xác định được chuỗi chính xác; không đạt điều kiện này.')
    return (out[mask] if enabled else out),notes
