"""Exact-session HOSE ceiling/floor closes. Never infer limits from return percentages."""
import csv
from pathlib import Path
from html import escape
from functools import lru_cache
from price_colors import valid_row, number, day_key, COLORS, tick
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
                out[s]=p
    except (OSError,ValueError,TypeError):return {}
    return {s:p for s,p in out.items() if s not in bad}

def collect(data_dir, day):
    root=Path(data_dir); day=day_key(day)
    if not day:return {},0
    exact=load_exact(root,day); rows={}; bad=set(); checked=set()
    def accept(s,p,ref,hi,lo,source):
        if None in (p,ref,hi,lo) or not 0<lo<=ref<=hi or not lo<=p<=hi or lo==hi:return
        if not valid_row(dict(trading_date=day,symbol=s,exchange='HOSE',reference_price=ref,ceiling_price=hi,floor_price=lo)):return
        if abs(p/float(tick(p,'HOSE'))-round(p/float(tick(p,'HOSE'))))>1e-6:return
        checked.add(s)
        state='ceiling' if p>ref and abs(p-hi)<1e-7 else 'floor' if p<ref and abs(p-lo)<1e-7 else ''
        if state:rows[s]=dict(symbol=s,price=p,pct=100*(p/ref-1),state=state,source=source)
    for s,r in exact.items():
        if r['exchange']!='HOSE' or r['security_type']!='stock':continue
        p,ref,hi,lo,v=(number(r.get(k)) for k in ('matched_price','reference_price','ceiling_price','floor_price','matched_volume'))
        if v is None or v<=0 or None in (p,ref,hi,lo):continue
        accept(s,p/1000,ref/1000,hi/1000,lo/1000,'SSI bảng giá')
    # The limit collector stores only quotes whose raw SSI close matched same-day EOD.
    # Never use a different date or overwrite direct board observations.
    eligible={}
    try:
        with (root/'price_limits_daily.csv').open(encoding='utf-8-sig',newline='') as f:
            for r in csv.DictReader(f):
                q=valid_row(r)
                if not q or q[0]!=day or q[2]!='HOSE' or not code_of(q[1]) or r.get('source') not in ('SSI_IBOARD_PUBLIC','SSI_FASTCONNECT_DIRECT'):continue
                _,s,_,ref,hi,lo=q
                if s in checked or (s in exact and (exact[s]['exchange']!='HOSE' or exact[s]['security_type']=='other')):continue
                val=(ref,hi,lo)
                if s in eligible and eligible[s]!=val:bad.add(s)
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
        for s,(ref,hi,lo) in eligible.items():
            if s in bad or s in failed:continue
            accept(s,prices.get(s),ref,hi,lo,'SSI giới hạn giá + EOD')
    return rows,len(checked)

def render_limits(data_dir, day, breadth=None):
    from vnindex_brief import fmt
    day=day_key(day); rows,checked=collect(data_dir,day)
    # Totals from a partial board must not be described as exchange-wide totals.
    official=bool(breadth and breadth.get('scope') in ('SSI_DAILY_INDEX','HOSE_PUBLISHED_ARCHIVE'))
    title=f'<div class="mi-title" style="margin-top:12px">MÃ TRẦN / SÀN HOSE · {day[8:10]}/{day[5:7]}/{day[:4]}</div>'
    cols=[]
    for state,label in [('ceiling','Tăng trần'),('floor','Giảm sàn')]:
        found=sorted((r for r in rows.values() if r['state']==state),key=lambda r:r['symbol'])
        total=breadth.get(state) if official else None
        count=f'{len(found)}/{total} mã' if total is not None else f'{len(found)} mã xác minh'
        if total is not None and len(found)>total:count=f'{len(found)} mã · không khớp tổng {total}'
        cells=''.join(f'<div class="mi-line" style="color:{COLORS[state]}"><b>{escape(r["symbol"])}</b><span>{fmt(r["price"],2)} <small style="color:inherit">({fmt(r["pct"],2,True)}%)</small></span></div>' for r in found)
        if not cells:cells='<small>Chưa có danh sách xác minh.</small>' if total!=0 else '<small>Không có mã theo số chốt toàn sàn.</small>'
        cols.append(f'<div><b style="color:{COLORS[state]}">{label} · {count}</b>{cells}</div>')
    return title+'<div class="mi-flows">'+''.join(cols)+'</div>'+f'<small>Giá đóng cửa: nghìn đồng/CP · {checked} mã kiểm tra được cùng phiên. '+('Mẫu chưa đầy đủ; tổng số theo nguồn độ rộng toàn HOSE. ' if official and any(sum(r['state']==k for r in rows.values())!=breadth.get(k) for k in ('ceiling','floor')) else '')+'Nguồn: SSI cùng ngày / EOD đã đối chiếu; không suy ra từ % tăng giảm. Chỉ xét phiên EOD gần nhất.</small>'
