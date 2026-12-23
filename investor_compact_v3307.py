"""Home-only display and source quality helpers; no signal calculations."""
import html
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
import json
import math
import pandas as pd
import investor_integration_v3306 as old
from cafef_market_daily import load_summary

VN = ZoneInfo('Asia/Ho_Chi_Minh')
ROOT = Path(__file__).resolve().parent
BLS_ICS = 'https://www.bls.gov/schedule/news_release/bls.ics'

def valid_flow(root, day, kind):
    v = old.flow_value(root, day, kind)
    if kind == 'foreign' and v == 0:
        r = load_summary(Path(root)/'data', pd.Timestamp(day).strftime('%Y-%m-%d')).get('foreign', {})
        # Equal nonzero turnover is a real zero net; zero gross both sides needs reconciliation.
        if r.get('buy') == 0 and r.get('sell') == 0 and r.get('detail_reconciled') is not True:
            return None
    return v

def flow_window(calendar, asof, kind, root=ROOT):
    f = old.flow_window(calendar, asof, kind, root)
    hist = [(d, valid_flow(root, d, kind) if v is not None else None) for d,v in f['history']]
    known = [(d,v) for d,v in hist if v is not None]
    latest = known[-1] if known else (None,None)
    return {**f, 'history':hist, 'coverage':len(known), 'today':hist[-1][1] if hist else None,
            'total':sum(v for _,v in known) if f['total'] is not None and len(known)==20 else None,
            'latest_date':latest[0], 'latest_value':latest[1]}

def bars_html(history, dark):
    """Fixed-height SVG with actual slots, no filling missing observations."""
    pos,neg,muted=('#63d2af','#ef7885','#607080') if dark else ('#087d52','#b52d43','#a5b0b2')
    vals=[abs(v) for _,v in history if v is not None and math.isfinite(v)]
    scale=max(vals,default=0) or 1
    n=max(len(history),1); w=200/n
    pieces=['<svg role="img" aria-label="Dòng tiền theo phiên; dấu chấm là thiếu dữ liệu" viewBox="0 0 200 38" width="100%" height="38" preserveAspectRatio="none">',f'<path d="M0 19H200" stroke="{muted}" opacity=".5"/>']
    for i,(day,v) in enumerate(history):
        x=i*w+w*.15
        if v is None or not math.isfinite(v):
            pieces.append(f'<circle cx="{x+w*.35:.2f}" cy="19" r="1.4" fill="{muted}"><title>{day:%d/%m}: thiếu</title></circle>');continue
        height=max(1,abs(v)/scale*16);y=19-height if v>=0 else 19
        pieces.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w*.7:.2f}" height="{height:.2f}" fill="{pos if v>0 else neg if v<0 else muted}"><title>{day:%d/%m}: {v:,.2f} tỷ</title></rect>')
    return ''.join(pieces)+'</svg>'

def global_groups(quotes):
    mapping={s:q for q in quotes for s in [q['symbol']]}
    return [(name,[mapping[s] for s in codes if s in mapping]) for name,codes in (
        ('Mỹ',('^DJI','^GSPC','^IXIC')),('Tiền tệ & rủi ro',('DX-Y.NYB','^TNX','^VIX')),('Hàng hóa',('BZ=F','CL=F','GC=F')))]

def calendar_groups(events, now):
    today=now.astimezone(VN).date()
    buckets=[('Hôm nay',[]),('7 ngày tới',[]),('Sắp tới',[])]
    for e in sorted(events):
        day=e[0].astimezone(VN).date(); delta=(day-today).days
        if e[0]>=now: buckets[0 if delta==0 else 1 if delta<=7 else 2][1].append(e)
    return buckets

def parse_bls_ics(raw):
    """Accept only known BLS events with explicit UTC or US Eastern timestamps."""
    import re
    lines=re.sub(r'\r?\n[ \t]', '', raw).splitlines()
    if not lines or lines[0].strip()!='BEGIN:VCALENDAR' or lines[-1].strip()!='END:VCALENDAR': raise ValueError('invalid ICS')
    out={}; block=None
    names=(('consumer price index','Mỹ · CPI'),('producer price index','Mỹ · PPI'),('employment situation','Mỹ · Việc làm'),('job openings and labor turnover','Mỹ · JOLTS'))
    for line in lines:
        if line=='BEGIN:VEVENT':block={};continue
        if block is None:continue
        if line=='END:VEVENT':
            summary=block.get('SUMMARY',('',''))[1]; key=next((v for k,v in names if k in summary.lower()),None)
            if key and block.get('STATUS',('',''))[1]!='CANCELLED' and 'RRULE' not in block:
                param,date=block.get('DTSTART',('',''))
                try:
                    if date.endswith('Z'):when=datetime.strptime(date,'%Y%m%dT%H%M%SZ').replace(tzinfo=ZoneInfo('UTC'))
                    elif param in ('DTSTART;TZID=America/New_York','DTSTART;TZID=US/Eastern'):when=datetime.strptime(date,'%Y%m%dT%H%M%S').replace(tzinfo=ZoneInfo('America/New_York'))
                    else:raise ValueError('unknown time zone')
                    when=when.astimezone(VN);out[(when,key)]=(when,key+' · '+summary,'BLS',BLS_ICS,'Theo lịch công bố')
                except ValueError:pass
            block=None;continue
        if ':' in line:
            k,v=line.split(':',1);block[k.split(';',1)[0]]=(k,v)
    return sorted(out.values())

def calendar_events(now=None, root=ROOT):
    now=now or datetime.now(VN)
    fallback=old.upcoming(now)
    try:
        obj=json.loads((Path(root)/'data'/'investor_bls_calendar.json').read_text(encoding='utf8'))
        fetched=datetime.fromisoformat(obj['fetched']);age=now-fetched
        if fetched.tzinfo is None or not timedelta(0)<=age<=timedelta(days=3):raise ValueError('stale')
        parsed=parse_bls_ics(obj['ics'])
        if not parsed:raise ValueError('empty')
        fresh=[e for e in parsed if now<=e[0]<=now+timedelta(days=90)]
        return sorted(fresh+[e for e in fallback if e[2]!='BLS']), 'BLS đồng bộ '+fetched.astimezone(VN).strftime('%d/%m %H:%M')+' · Fed lịch đã đối chiếu'
    except (OSError,ValueError,TypeError,KeyError,OverflowError):
        return fallback,'Lịch chọn lọc đối chiếu '+old.CALENDAR_CHECKED+' · chưa có bản đồng bộ BLS mới'
