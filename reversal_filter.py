"""First opposite EOD close after an exactly known consecutive price streak."""
import streak_filter as SF
OFF = SF.OFF
OPTIONS = SF.OPTIONS
SIDES = ('up', 'down')
LABELS = {'up': 'Số phiên tăng liên tục trước khi đảo chiều giảm', 'down': 'Số phiên giảm liên tục trước khi đảo chiều tăng'}
COLS = {'up': 'Tăng trước đó (phiên)', 'down': 'Giảm trước đó (phiên)'}
DEFAULTS = {f'fp_reverse_{s}_{k}':v for s in SIDES for k,v in [('mode',OFF),('n',3),('end',10)]}
PARAM_DEFAULTS = {k[3:]:v for k,v in DEFAULTS.items()}

def active(p):
    return any(p.get(f'reverse_{s}_mode',OFF)!=OFF for s in SIDES)

def valid(p):
    for s in SIDES:
        mode,n,end = (p.get(f'reverse_{s}_{k}',PARAM_DEFAULTS[f'reverse_{s}_{k}']) for k in ('mode','n','end'))
        if mode not in OPTIONS or type(n) is not int or type(end) is not int or not (1<=n<=10000 and 1<=end<=10000): return False
        if mode=='Khoảng' and n>end: return False
    return True

def labels(p):
    out=[]
    for s in SIDES:
        mode=p.get(f'reverse_{s}_mode',OFF)
        if mode==OFF: continue
        n=p[f'reverse_{s}_n']; end=p[f'reverse_{s}_end']
        desc={'Từ (≥)':f'≥ {n}', 'Tối đa (≤)':f'≤ {n}', 'Khoảng':f'{n}–{end}', 'Bằng (=)':f'= {n}', 'Trên (>)':f'> {n}', 'Dưới (<)':f'< {n}'}[mode]
        out.append(f'{LABELS[s]}: {desc} phiên')
    return ' hoặc '.join(out)

def evaluate(raw, latest):
    import pandas as pd
    import numpy as np
    d=raw[['Mã','Ngày','Giá đóng cửa']].copy()
    d['Ngày']=pd.to_datetime(d['Ngày'],errors='coerce',dayfirst=True,format='mixed').dt.normalize()
    latest=pd.Timestamp(latest).normalize()
    d=d[d['Ngày'].notna() & (d['Ngày']<=latest)]
    dates=pd.DatetimeIndex(d['Ngày'].unique()).sort_values()
    result={s:{} for s in SIDES}
    if len(dates)<3 or dates[-1]!=latest: return result
    d['_i']=d['Ngày'].map(pd.Series(np.arange(len(dates)),index=dates))
    d['Giá đóng cửa']=pd.to_numeric(d['Giá đóng cửa'],errors='coerce')
    for code,g in d.groupby('Mã',sort=False):
        g=g.sort_values('_i'); ix=g['_i'].to_numpy(); prices=g['Giá đóng cửa'].to_numpy(dtype=float)
        if len(ix)<3 or ix[-1]!=len(dates)-1: continue
        # A valid comparison needs two unique, adjacent market sessions.
        def step(j):
            if j<1 or ix[j]-ix[j-1]!=1 or (j>=2 and ix[j-2]==ix[j-1]): return None
            a,b=prices[j-1],prices[j]
            if not (np.isfinite(a) and np.isfinite(b) and a>0 and b>0): return None
            return 1 if b>a else -1 if b<a else 0
        move=step(len(ix)-1)
        if move not in (-1,1): continue
        side='up' if move==-1 else 'down'
        count=0
        for j in range(len(ix)-2,0,-1):
            prior=step(j)
            if prior is None: break
            if prior != -move:
                if count>0: result[side][code]=count
                break
            count+=1
        # If history ends or has a gap before the start of the streak, exact length is unknown.
    return result

def apply(data,result,p):
    import pandas as pd
    out=data.copy(); mask=pd.Series(False,index=out.index); enabled=False
    for s in SIDES:
        values=pd.to_numeric(out['Mã'].map(result[s]),errors='coerce'); out[COLS[s]]=values
        mode=p.get(f'reverse_{s}_mode',OFF)
        if mode==OFF: continue
        enabled=True; n=p[f'reverse_{s}_n']; end=p[f'reverse_{s}_end']
        cond={'Từ (≥)':values>=n,'Tối đa (≤)':values<=n,'Khoảng':values.between(n,end),'Bằng (=)':values==n,'Trên (>)':values>n,'Dưới (<)':values<n}[mode]
        mask |= values.notna() & (values>0) & cond
    return (out[mask] if enabled else out)
