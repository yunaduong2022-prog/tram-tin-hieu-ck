"""EOD-based navigation, not an archive of invented news issues."""
from datetime import datetime, time, timedelta
import re


def _brief(facts):
    f={k:v for k,v,_ in facts}; bits=[]
    breadth=re.fullmatch(r'(\d+) tăng · (\d+) giảm · (\d+) đứng giá',f.get('Độ rộng HOSE',''))
    if breadth:
        up,down,flat=breadth.groups();bits.append(f'{up} mã tăng, {down} mã giảm')
    for key,label in [('Khối ngoại HOSE','Ngoại'),('Tự doanh HOSE','Tự doanh'),('GT giao dịch HOSE','GTGD')]:
        val=f.get(key,'')
        if re.fullmatch(r'[+-]?\d[\d.,]* tỷ',val):
            if key in ('Khối ngoại HOSE','Tự doanh HOSE'):
                label='Khối ngoại' if key.startswith('Khối') else 'Tự doanh';bits.append(f'{label} '+('bán ròng ' if val.startswith('-') else 'mua ròng ' if val.startswith('+') else 'ròng ')+val.lstrip('+-')+' đồng')
            else:bits.append(f'{label} {val} đồng')
        if len(bits)>=2:break
    return ' · '.join(bits)+'.' if bits else ''


def entries_from_eod(frame, now, roots=(), data_root=None):
    """Map actual index sessions to the next observed trading date.

    The last session can supply a provisional entry for the next weekday only,
    not a fabricated sequence of dates through an outage. Archive takes priority.
    A navigation date inferred from the EOD calendar is not proof of publication.
    """
    import pandas as pd
    from morning_note_v1 import ROOT,VN,num,fmt,pct,market
    from morning_note_history_v1h1 import history
    root=ROOT/'data' if data_root is None else data_root
    today=now.astimezone(VN).date(); out={}
    if isinstance(frame,pd.DataFrame) and {'Mã','Ngày','Giá đóng cửa'}<=set(frame.columns):
        x=frame.loc[frame['Mã'].astype(str).str.strip().str.upper().eq('VNINDEX'),['Ngày','Giá đóng cửa']].copy()
        x['Ngày']=pd.to_datetime(x['Ngày'],format='mixed',dayfirst=True,errors='coerce').dt.date
        x['Giá đóng cửa']=pd.to_numeric(x['Giá đóng cửa'],errors='coerce')
        x=x.dropna().drop_duplicates()
        x=x[(x['Ngày']<=today)&x['Giá đóng cửa'].map(lambda v:num(v) is not None and v>0)]
        # Reject conflicting closes; do not invent a return across a known conflict.
        by_day={d:(float(g.iloc[0]['Giá đóng cửa']) if len(g)==1 else None) for d,g in x.groupby('Ngày',sort=True)}
        dates=sorted(by_day)
        for i,session in enumerate(dates):
            p=by_day[session]
            if p is None:continue
            provisional=i+1==len(dates)
            if provisional:
                day=session+timedelta(days=1)
                while day.weekday()>=5:day+=timedelta(days=1)
            else:day=dates[i+1]
            from morning_note_twostage_v1j2 import cutoff as scheduled_cutoff
            if day.weekday()>=5 or day>today or scheduled_cutoff(day)>now:continue
            prev=by_day[dates[i-1]] if i else None
            change=100*(p/prev-1) if prev else None; points=p-prev if prev else None
            title='VN-Index đóng cửa tại '+fmt(p)+' điểm'
            if points is not None and round(points,2)!=0:
                title=f'VN-Index {"tăng" if points>0 else "giảm"} {fmt(abs(points))} điểm'
            brief=f'Phiên {session:%d/%m}: {fmt(p)} điểm'+(' · '+pct(change) if change is not None else '')+'.'
            # Read only local same-session facts. No network calls or news backfill for the list.
            facts=market(session,p,root=root)
            summary=_brief(facts)
            if summary:brief+=' '+summary
            out[day]=dict(title=title,market_title=title,brief=brief,price=fmt(p),change=pct(change),summary=summary,status='Chưa lưu bản tin · dữ liệu EOD',session=session,provisional=provisional)
    # Saved dates can include days not represented in the current EOD dataset.
    out.update(history(roots,now))
    return dict(sorted(out.items(),reverse=True))
