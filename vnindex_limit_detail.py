"""Verified HOSE limits plus separately labeled latest EOD ordinary-band candidates."""
import csv
from pathlib import Path
from html import escape
from functools import lru_cache
from price_colors import valid_row, number, day_key, COLORS, tick, VERIFIED_LIMIT_SOURCES
from security_master import load_exact, code_of

@lru_cache(maxsize=4)
def _eod(path, stamp, day):
    out={}; bad=set()
    try:
        with open(path,encoding='utf-8-sig',newline='') as f:
            for r in csv.DictReader(f):
                if day_key(r.get('Ngày'))!=day:continue
                s=code_of(r.get('Mã'));p=number(r.get('Giá đóng cửa'));v=number(r.get('Khối lượng khớp lệnh'))
                if not s or p is None or v is None or p<=0 or v<=0:continue
                if s in out:bad.add(s)
                out[s]=(p,v)
    except (OSError,ValueError,TypeError):return {}
    return {s:p for s,p in out.items() if s not in bad}

def collect(data_dir, day):
    root=Path(data_dir); day=day_key(day)
    if not day:return {},0
    exact=load_exact(root,day); rows={}; bad=set(); checked=set()
    def accept(s,p,ref,hi,lo,source,volume):
        if None in (p,ref,hi,lo) or not 0<lo<=ref<=hi or not lo<=p<=hi or lo==hi:return
        if not valid_row(dict(trading_date=day,symbol=s,exchange='HOSE',reference_price=ref,ceiling_price=hi,floor_price=lo)):return
        if abs(p/float(tick(p,'HOSE'))-round(p/float(tick(p,'HOSE'))))>1e-6:return
        checked.add(s)
        state='ceiling' if p>ref and abs(p-hi)<1e-7 else 'floor' if p<ref and abs(p-lo)<1e-7 else ''
        if state:rows[s]=dict(symbol=s,price=p,pct=100*(p/ref-1),state=state,source=source,reference=ref,volume=volume)
    for s,r in exact.items():
        if r['exchange']!='HOSE' or r['security_type']!='stock':continue
        p,ref,hi,lo,v=(number(r.get(k)) for k in ('matched_price','reference_price','ceiling_price','floor_price','matched_volume'))
        if v is None or v<=0 or None in (p,ref,hi,lo):continue
        accept(s,p/1000,ref/1000,hi/1000,lo/1000,'SSI bảng giá',v)
    # The limit collector stores only quotes whose raw SSI close matched same-day EOD.
    # Never use a different date or overwrite direct board observations.
    eligible={}
    try:
        with (root/'price_limits_daily.csv').open(encoding='utf-8-sig',newline='') as f:
            for r in csv.DictReader(f):
                q=valid_row(r)
                if not q or q[0]!=day or q[2]!='HOSE' or not code_of(q[1]) or r.get('source') not in VERIFIED_LIMIT_SOURCES:continue
                _,s,_,ref,hi,lo=q
                if s in checked or (s in exact and (exact[s]['exchange']!='HOSE' or exact[s]['security_type']=='other')):continue
                val=(ref,hi,lo,r["source"])
                if s in eligible and eligible[s][:3]!=val[:3]:bad.add(s)
                eligible[s]=val
    except (OSError,ValueError,TypeError):pass
    path=root/'eod_prices.csv'
    if eligible:
        # Only apply this fallback to the current EOD session; historical EOD may have been adjusted.
        import json
        try:
            meta=json.loads((root/'eod_meta.json').read_text(encoding='utf-8-sig'));latest=day_key(meta.get('latest_date'));failed={str(x).split(':',1)[0].strip().upper() for x in meta.get('failed',[])}
        except (OSError,ValueError,TypeError,AttributeError):latest='';failed=set()
        if latest!=day:return rows,len(checked)
        try: prices=_eod(str(path),path.stat().st_mtime_ns,day)
        except OSError:prices={}
        for s,(ref,hi,lo,source) in eligible.items():
            if s in bad or s in failed:continue
            p,v=prices.get(s,(None,None))
            accept(s,p,ref,hi,lo,('SSI v3 masterdata + EOD' if source=='SSI_V3_MASTERDATA' else 'SSI giới hạn giá + EOD'),v)
    return rows,len(checked)

def render_limits(data_dir, day, breadth=None):
    """Compact display; retain provenance and coverage without repeated warnings."""
    from vnindex_brief import fmt
    from price_limit_fallback import candidates
    day=day_key(day)
    rows,checked=collect(data_dir,day)
    estimates={s:r for s,r in candidates(data_dir,day).items() if r['exchange']=='HOSE' and s not in rows}
    official=bool(breadth and breadth.get('scope') in ('SSI_DAILY_INDEX','HOSE_PUBLISHED_ARCHIVE'))
    title=f'<div class="mi-title" style="margin-top:8px">MÃ TRẦN / SÀN HOSE · {day[8:10]}/{day[5:7]}/{day[:4]}</div>'
    merged={**estimates,**rows}
    lines=[]; notes=[]; counts={}
    for state,label in [('ceiling','Trần'),('floor','Sàn')]:
        items=sorted((r for r in merged.values() if r['state']==state),key=lambda r:r['symbol'])
        total=breadth.get(state) if official else None
        counts[state]=(len(items),total)
        entries=[f'<span style="display:inline-block;white-space:nowrap"><b>{escape(r["symbol"])}</b> {fmt(r["price"],2)} ({fmt(r["pct"],2,True)}%)</span>' for r in items]
        body=', '.join(entries) if entries else ('Không có mã' if total==0 else 'Chưa có dữ liệu')
        lines.append(f'<div style="color:{COLORS[state]};line-height:1.7;padding:2px 0"><b>{label}:</b> {body}</div>')
    if estimates:
        if not rows:notes.append('Danh sách ước tính EOD')
        else:notes.append(f'Gồm {len(estimates)} mã ước tính EOD')
    if any(total is not None and n>total for n,total in counts.values()):
        notes.append('Số mã không khớp tổng HOSE')
    elif not official or any(total is None or n<total for n,total in counts.values()):
        notes.append('chưa đủ toàn HOSE' if estimates else 'Danh sách chưa đủ toàn HOSE')
    note='<small>'+escape(', '.join(notes))+'.</small>' if notes else ''
    return title+'<div class="mi-flows" style="display:block">'+''.join(lines)+note+'</div>'
