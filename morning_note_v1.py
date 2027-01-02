"""Read-only Morning Note. Historical local data and timestamped RSS, never synthetic quotes."""
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from html import escape, unescape
import base64
import json
import math
import re
import unicodedata
import pandas as pd

ROOT = Path(__file__).resolve().parent
VN = timezone(timedelta(hours=7))
LABELS = [('VNINDEX','VN-Index'),('VN30','VN30'),('^DJI','Dow Jones'),('^GSPC','S&P 500'),('^IXIC','Nasdaq Composite'),('DX-Y.NYB','Chỉ số USD (DXY)'),('GC=F','Vàng (USD/oz · futures)')]
WEEK = ['Thứ Hai','Thứ Ba','Thứ Tư','Thứ Năm','Thứ Sáu','Thứ Bảy','Chủ Nhật']

def num(v):
    try:
        f=float(v)
        return f if math.isfinite(f) else None
    except (ValueError,TypeError): return None

def fmt(v,d=2):
    return '—' if v is None else f'{v:,.{d}f}'.replace(',','_').replace('.',',').replace('_','.')

def signed_points(v): return '—' if v is None else ('+' if v>0 else '')+fmt(v)

def pct(v): return '—' if v is None else ('+' if v>0 else '')+fmt(v)+'%'
def e(v): return escape(str(v),quote=True)

def _index_rows(frame, source, canonical=False):
    """Normalize named indices; only the explicit VNINDEX chart can be unnamed."""
    columns=['Mã','Ngày','Giá đóng cửa','Nguồn']
    if not isinstance(frame,pd.DataFrame) or not {'Ngày','Giá đóng cửa'}.issubset(frame.columns):
        return pd.DataFrame(columns=columns)
    if 'Mã' in frame:
        aliases={'VN-INDEX':'VNINDEX','VNI':'VNINDEX','VN INDEX':'VNINDEX','^VNINDEX':'VNINDEX'}
        codes=frame['Mã'].astype(str).str.strip().str.upper().replace(aliases)
        keep=codes.isin(['VNINDEX'] if canonical else ['VNINDEX','VN30'])
        x=frame.loc[keep,['Ngày','Giá đóng cửa']].copy()
        x['Mã']=codes.loc[keep]
    elif canonical:
        x=frame[['Ngày','Giá đóng cửa']].copy()
        x['Mã']='VNINDEX'
    else:
        return pd.DataFrame(columns=columns)
    x['Ngày']=pd.to_datetime(x['Ngày'],format='mixed',dayfirst=True,errors='coerce').dt.date
    x['Giá đóng cửa']=pd.to_numeric(x['Giá đóng cửa'],errors='coerce')
    x=x.dropna(subset=['Ngày','Giá đóng cửa'])
    x=x[x['Giá đóng cửa'].map(lambda v:num(v) is not None and v>0)]
    x['Nguồn']=source
    return x[columns].drop_duplicates()


def load_index_frame(canonical, raw=None, root=ROOT/'data'):
    """Match the homepage: canonical chart VNINDEX, named CSV for VN30.

    Retain newer actual EOD rows, prefer the dedicated index file on overlaps,
    and prefer the canonical VNINDEX chart where it has real observations.
    Do not infer a VN30 quote from a chart without ticker identities.
    """
    root=Path(root)
    try:
        local=pd.read_csv(root/'index_prices.csv',encoding='utf-8-sig',usecols=['Mã','Ngày','Giá đóng cửa'])
    except (OSError,ValueError,UnicodeError):
        local=None
    # Low to high priority. Preserve conflicting rows within one source so
    # indices() can reject them rather than choose an arbitrary close.
    frames=[]
    for rank,(frame,source,is_chart) in enumerate([
        (raw,'Kho EOD MIN',False),
        (local,'Kho chỉ số MIN · index_prices.csv',False),
        (canonical,'Biểu đồ VN-Index MIN',True),
    ]):
        x=_index_rows(frame,source,is_chart)
        if not x.empty:frames.append(x.assign(_priority=rank))
    if not frames:return pd.DataFrame(columns=['Mã','Ngày','Giá đóng cửa','Nguồn'])
    x=pd.concat(frames,ignore_index=True)
    top=x.groupby(['Mã','Ngày'])['_priority'].transform('max')
    return x.loc[x['_priority']==top].drop(columns='_priority')


def indices(frame, note_day):
    """Previous completed Vietnamese session, aligned VN30 and VNINDEX."""
    if not isinstance(frame,pd.DataFrame) or frame.empty or not {'Mã','Ngày','Giá đóng cửa'}.issubset(frame.columns): return {},None
    x=frame[[c for c in ('Mã','Ngày','Giá đóng cửa','Nguồn') if c in frame.columns]].copy()
    x['Mã']=x['Mã'].astype(str).str.strip().str.upper()
    x['Ngày']=pd.to_datetime(x['Ngày'],format='mixed',dayfirst=True,errors='coerce').dt.date
    x['Giá đóng cửa']=pd.to_numeric(x['Giá đóng cửa'],errors='coerce')
    x=x[(x['Ngày']<note_day)&x['Mã'].isin(['VNINDEX','VN30'])].dropna(subset=['Ngày','Giá đóng cửa']).drop_duplicates()
    x=x[~x.duplicated(['Mã','Ngày'],keep=False)]
    if x.empty:return {},None
    x=x[x['Giá đóng cửa'].map(lambda v:num(v) is not None and v>0)]
    vi=x[x['Mã']=='VNINDEX'].sort_values('Ngày')
    if vi.empty:return {},None
    session=vi.iloc[-1]['Ngày']; prev=vi.iloc[-2]['Ngày'] if len(vi)>1 else None
    out={}
    for code in ['VNINDEX','VN30']:
        rows=x[x['Mã']==code].set_index('Ngày')
        vals=rows['Giá đóng cửa']; p=num(vals.get(session)); q=num(vals.get(prev))
        if p is not None:
            source=rows.at[session,'Nguồn'] if 'Nguồn' in rows else 'Kho chỉ số MIN'
            out[code]={'price':p,'change':100*(p/q-1) if q else None,'points':p-q if q else None,'day':str(session),'source':source}
    return out,session

def international(rows,note_day):
    out={}
    for r in rows or []:
        if not isinstance(r,dict) or not r.get('ok'):continue
        ds=r.get('days') or []; ps=r.get('points') or []
        if len(ds)!=len(ps):continue
        valid={}
        for d,v in zip(ds,ps):
            try: day=date.fromisoformat(str(d)); p=num(v)
            except ValueError:continue
            if day<note_day and p is not None and p>0: valid[day]=p
        vals=sorted(valid.items())
        if vals:
            d,p=vals[-1]; q=vals[-2][1] if len(vals)>1 else None
            out[r['symbol']]={'price':p,'change':100*(p/q-1) if q else None,'day':str(d),'source':'Yahoo Finance · giá ngày, tham khảo'}
    return out

def read_json(path):
    try:
        doc=json.loads(path.read_text(encoding='utf-8-sig'))
        return doc if isinstance(doc,dict) else {}
    except (OSError,ValueError):return {}

def market(session,index_price,root=ROOT/'data'):
    if session is None:return []
    key=str(session)+'.json'; out=[]
    b=read_json(root/'hose_breadth_daily'/key)
    if b.get('date')==str(session) and b.get('market')=='HOSE':
        close=num(b.get('index_close'))
        if close is not None and index_price is not None and abs(close-index_price)>.02:
            out.append(('Độ rộng','Lệch mức VN-Index giữa nguồn; chưa sử dụng',''))
        elif all(num(b.get(k)) is not None and num(b[k])>=0 for k in ('up','down','flat')):
            out.append(('Độ rộng HOSE',f"{int(b['up'])} tăng · {int(b['down'])} giảm · {int(b['flat'])} đứng giá",str(b.get('source','Kho HOSE'))))
            if all(type(b.get(k)) is int and 0<=b[k]<=b[parent] for k,parent in [('ceiling','up'),('floor','down')]):
                out.append(('Trần/sàn HOSE',f"{b['ceiling']} trần · {b['floor']} sàn",str(b.get('source','Kho HOSE'))))
    f=read_json(root/'cafef_market_daily'/key)
    if f.get('date')==str(session) and f.get('market')=='HOSE' and isinstance(f.get('foreign'),dict):
        v=f['foreign']; n=num(v.get('net')); tv=num(v.get('trade_value'))
        if n is not None:out.append(('Khối ngoại HOSE',('+' if n>0 else '')+fmt(n/1e9,1)+' tỷ',str(v.get('source','CafeF'))+(' · chi tiết chưa khớp tổng' if v.get('detail_reconciled') is False else '')))
        if tv is not None and tv>=0:out.append(('GT giao dịch HOSE',fmt(tv/1e9,1)+' tỷ','CafeF · tổng GT theo nguồn, không gán là khớp lệnh'))
    p=read_json(root/'hose_proprietary_daily'/key)
    n=num(p.get('net'))
    if p.get('date')==str(session) and p.get('market')=='HOSE' and n is not None:out.append(('Tự doanh HOSE',('+' if n>0 else '')+fmt(n/1e9,1)+' tỷ',str(p.get('source','HOSE'))))
    from min_hose_liquidity_v1h3 import facts_for
    liquidity=facts_for(session,index_price,root)
    if liquidity:
        old=next((f for f in out if f[0]=='GT giao dịch HOSE'),None)
        new=next(f for f in liquidity if f[0]=='GT giao dịch HOSE')
        out=[f for f in out if f[0]!='GT giao dịch HOSE']+liquidity
        if old and old[1]!=new[1]:out.append(('Đối chiếu tổng GTGD',old[1]+' (CafeF tổng cũ) / '+new[1]+' (nguồn cơ cấu); không ghép nguồn',old[2]))
    return out

def plain(v):return re.sub(r'\s+',' ',unescape(re.sub(r'<[^>]*>',' ',str(v or '')))).strip()
def fold(v):return ''.join(c for c in unicodedata.normalize('NFKD',v.lower().replace('đ','d')) if not unicodedata.combining(c))

def stories(items,cutoff,codes,*,limit=4):
    from morning_note_news_v1b import rank
    return rank(items,cutoff,codes,limit=limit)


def archived(note_day,cutoff,root=ROOT/'data'/'min_morning_note'):
    from stock_news_v3184 import canonical_url,date_value
    doc=read_json(root/(str(note_day)+'.json')); groups={k:[] for k in ('world','macro','company')}
    if doc.get('date')!=str(note_day):return groups,False
    for k in groups:
        rows=doc.get(k,[])
        if not isinstance(rows,list):continue
        for x in rows[:(7 if k=='company' and (note_day>=date(2027,1,1) or any(isinstance(r,dict) and r.get('mn_unified_company') for r in rows)) else 4)]:
            if not isinstance(x,dict):continue
            dt=date_value(x.get('published_at')); url=canonical_url(x.get('url'))
            if dt is None or dt>cutoff or not url or not x.get('title') or not x.get('source'):continue
            groups[k].append({**x,'url':url,'published_at':dt.isoformat()})
    from morning_note_watch_v1j8 import preserve
    try:groups=preserve(doc,groups,cutoff)
    except (ValueError,KeyError,TypeError):pass
    return groups,any(groups.values())

CSS='''<style>
.min-mn{--panel:#fff;--bg:#edf3f0;--ink:#15251f;--muted:#586b63;--line:#dbe8e1;color:var(--ink);background:var(--bg);border-radius:15px;overflow:hidden;font-family:inherit;line-height:1.45}.min-mn.dark{--panel:#182e28;--bg:#10231e;--ink:#edf7f1;--muted:#a6c3b5;--line:#315348}.min-mn *{box-sizing:border-box}.min-mn .mn-head{position:relative;overflow:hidden;display:flex;justify-content:space-between;align-items:center;gap:18px;padding:24px 30px 38px;background:radial-gradient(ellipse at 75% 15%,#13845c 0,transparent 55%),linear-gradient(115deg,#073149,#034b36 56%,#07804a);color:#fff}.min-mn .mn-head:after{content:'';position:absolute;pointer-events:none;width:100%;height:100%;left:-5%;top:48%;border-top:2px solid #e6c45d;border-radius:50%;transform:rotate(-9deg);box-shadow:0 -4px 22px #f6d76e55}.min-mn .mn-brand{font-weight:750;letter-spacing:.05em;font-size:clamp(11px,1.25vw,16px);color:#f4e1a6}.min-mn .mn-title{font-weight:850;font-size:clamp(29px,4vw,58px);line-height:1.12;margin:5px 0 12px;color:#fff}.min-mn .mn-date{display:inline-block;background:linear-gradient(110deg,#f7e7aa,#d6ac46);color:#123b2e;border-radius:24px;padding:6px 15px;font-weight:750;font-size:14px}.min-mn .mn-avatar{width:clamp(80px,14vw,160px);aspect-ratio:1;border-radius:50%;object-fit:cover;border:4px solid #edca63;box-shadow:0 0 0 3px #12683e,0 0 25px #f3d47188;z-index:1;flex-shrink:0}.min-mn .mn-body{padding:0 17px 17px;position:relative}.min-mn .mn-kpis{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:7px;padding:8px;background:var(--panel);border:1px solid var(--line);border-radius:13px;margin-top:-18px;position:relative;box-shadow:0 5px 18px #183a2420}.min-mn .mn-kpi{grid-column:span 3;background:var(--bg);padding:10px 12px;border-radius:8px;min-width:0}.min-mn .mn-kpi:nth-child(n+5){grid-column:span 4}.min-mn .mn-label{font-size:13px;font-weight:700;color:var(--muted)}.min-mn .mn-val{font-size:clamp(20px,2.15vw,30px);font-weight:850;color:var(--ink);line-height:1.25}.min-mn .mn-small{font-size:11px;color:var(--muted);overflow-wrap:anywhere}.min-mn .mn-pos{color:#13854c;font-weight:750}.min-mn .mn-neg{color:#cf3446;font-weight:750}.min-mn.dark .mn-pos{color:#7de5aa}.min-mn.dark .mn-neg{color:#ff929f}.min-mn .mn-cols{display:grid;grid-template-columns:1fr 1fr;gap:13px;margin:14px 0}.min-mn .mn-section{display:flex;flex-direction:column;gap:8px;min-width:0}.min-mn .mn-h{font-size:19px;font-weight:800;color:#fff;background:linear-gradient(100deg,#075139,#168351 72%,#9dbb85);border-radius:8px 8px 3px 3px;padding:7px 13px;border-bottom:2px solid #dbba63}.min-mn .mn-card{background:var(--panel);border:1px solid var(--line);border-left:4px solid #179356;border-radius:10px;padding:13px 14px;flex:1;min-width:0;overflow-wrap:anywhere}.min-mn .mn-card a{color:inherit;text-decoration:none}.min-mn .mn-card a:hover{text-decoration:underline}.min-mn .mn-story-title{font-size:16px;font-weight:800;color:var(--ink);margin-bottom:4px}.min-mn .mn-summary{font-size:14px;margin:0 0 6px}.min-mn .mn-band{margin:8px 0 12px;background:linear-gradient(115deg,#06374d,#075b40);color:white;border:1px solid #d8b55a;border-radius:12px;display:grid;grid-template-columns:1fr 2.3fr;gap:14px;padding:16px}.min-mn .mn-big{color:#f6dc81;font-size:35px;font-weight:850;line-height:1.15}.min-mn .mn-facts{display:grid;grid-template-columns:1fr 1fr;gap:9px;border-left:1px solid #ffffff40;padding-left:14px}.min-mn .mn-fact strong{color:#f6dc81;display:block;font-size:15px}.min-mn .mn-fact small{display:block;color:#d4e7dc;font-size:11px}.min-mn .mn-companies{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}.min-mn .mn-code{display:inline-block;background:#167b49;color:#fff;padding:2px 10px;border-radius:6px;font-weight:800;margin-bottom:4px}.min-mn .mn-foot{border-top:2px solid #d1af50;margin-top:14px;padding-top:10px;color:var(--muted);font-size:12px}.min-mn .mn-empty{color:var(--muted);font-size:14px}.min-mn .mn-band .mn-neg{color:#ff9ba4}.min-mn .mn-band .mn-pos{color:#9ce8ac}
@media(max-width:850px){.min-mn .mn-kpi,.min-mn .mn-kpi:nth-child(n+5){grid-column:span 6}.min-mn .mn-companies{grid-template-columns:1fr 1fr}.min-mn .mn-head{padding:20px 18px 35px}}@media(max-width:560px){.min-mn .mn-cols,.min-mn .mn-band{grid-template-columns:1fr}.min-mn .mn-facts{border-left:0;padding-left:0}.min-mn .mn-body{padding:0 9px 10px}.min-mn .mn-kpi{padding:8px}.min-mn .mn-companies{grid-template-columns:1fr}.min-mn .mn-title{font-size:30px}}
/* V1B premium editorial view: always legible inside the dark market band. */
.min-mn{max-width:1240px;margin:0 auto;font-family:Arial,system-ui,sans-serif;line-height:1.5;}
.min-mn .mn-head{min-height:215px;background:radial-gradient(ellipse at 79% 25%,#118457 0,transparent 48%),linear-gradient(115deg,#062f43,#064d37 58%,#087749);}
.min-mn .mn-head>div{position:relative;z-index:1}.min-mn .mn-title{color:#fff;font-size:clamp(34px,5vw,60px)}
.min-mn .mn-head svg{position:absolute;right:0;bottom:0;width:52%;height:100%;opacity:.28;pointer-events:none}
.min-mn .mn-kpi{padding:12px 14px}.min-mn .mn-val{font-size:clamp(24px,2.7vw,34px)}
.min-mn .mn-card{flex:0 0 auto;padding:15px 16px}.min-mn .mn-section .mn-card{flex:1 0 auto}
.min-mn .mn-story-title{font-size:17px;color:var(--ink)}.min-mn .mn-summary{font-size:15px}
.min-mn .mn-band .mn-fact small{color:#e1f2e9!important;font-size:12px!important;opacity:1!important}.min-mn .mn-band .mn-fact strong{color:#ffe18a!important;font-size:18px!important}.min-mn .mn-band{color:white!important}.min-mn .mn-big{font-size:42px}
.min-mn .mn-h{background:linear-gradient(105deg,#07533b,#168052 72%,#8eae76);font-size:20px}.min-mn .mn-section:first-child .mn-card{border-left-color:#226b8b}
@media(max-width:560px){.min-mn .mn-head{min-height:150px}.min-mn .mn-title{font-size:30px}.min-mn .mn-val{font-size:22px}}
/* V1C compact editorial view */
.min-mn{--headline:#16364e;max-width:1120px;line-height:1.43}.min-mn.dark{--headline:#e5f4ee}
.min-mn .mn-head{min-height:190px;padding:22px 28px 34px}.min-mn .mn-title{font-size:clamp(32px,4.8vw,54px)}
.min-mn .mn-head:after{z-index:0;top:76%}.min-mn .mn-head svg{width:60%;opacity:.38;z-index:0}.min-mn .mn-avatar{width:clamp(86px,13vw,148px)}
.min-mn .mn-kpi{padding:9px 11px}.min-mn .mn-val{font-size:clamp(21px,2.5vw,30px);margin-right:4px}.min-mn .mn-small{font-size:11px}
.min-mn .mn-h{background:none;color:var(--headline);padding:2px 0 2px 10px;border:0;border-left:5px solid #168253;border-radius:3px;font-size:20px;line-height:1.2;margin-bottom:5px}.min-mn .mn-section:first-child .mn-h{border-left-color:#226b8b}
.min-mn .mn-section .mn-card{flex:1 0 auto;padding:12px 14px}.min-mn .mn-story-title{font-size:16px;color:var(--headline);font-weight:750}.min-mn .mn-summary{font-size:14px;line-height:1.45;margin-bottom:5px}.min-mn .mn-summary strong{font-weight:750;color:var(--headline)}
.min-mn .mn-companies{grid-template-columns:repeat(3,minmax(0,1fr));gap:9px}.min-mn .mn-companies .mn-card:first-child:not(.mn-empty){grid-column:1/-1;background:linear-gradient(105deg,#074e39,#0c6b4d);color:#f7fbf7;border:1px solid #c6aa55;display:grid;grid-template-columns:1fr 2fr;gap:5px 16px;align-items:start}.min-mn .mn-companies .mn-card:first-child .mn-code{justify-self:start;background:#f2d781;color:#123f2e;grid-column:1}.min-mn .mn-companies .mn-card:first-child .mn-story-title{grid-column:1;grid-row:2/4;color:#fff}.min-mn .mn-companies .mn-card:first-child .mn-summary{grid-column:2;grid-row:1/3}.min-mn .mn-companies .mn-card:first-child .mn-small{grid-column:2;grid-row:3;color:#d5eadf}.min-mn .mn-companies .mn-card:first-child strong{color:#ffe18a}.min-mn .mn-foot{font-size:11px}.min-mn .mn-tagline{font-size:13px;font-weight:650;color:var(--headline);margin:3px 0}
@media(max-width:850px){.min-mn .mn-companies{grid-template-columns:repeat(3,minmax(0,1fr))}}@media(max-width:560px){.min-mn .mn-head{min-height:145px;padding:18px 13px 30px}.min-mn .mn-avatar{width:76px}.min-mn .mn-title{font-size:30px}.min-mn .mn-val{font-size:21px}.min-mn .mn-companies{grid-template-columns:1fr}.min-mn .mn-companies .mn-card:first-child:not(.mn-empty){display:block}}
/* V1D: explicit readable colors, including Streamlit global paragraph rules. */
.min-mn .mn-companies .mn-card:first-child .mn-summary{color:#fff!important}.min-mn .mn-market-copy{grid-column:1/-1;color:#fff!important;margin:0;font-size:15px;line-height:1.5}.min-mn .mn-market-copy strong{color:#ffe18a!important}
/* V1H shared compact editorial presentation */
.min-mn .mn-lead-kpi{font-size:clamp(24px,2.4vw,36px);font-weight:850;color:#ffe18a;line-height:1.2}.min-mn .mn-lead-period{font-size:12px;color:#e0f1e8}.min-mn .mn-companies .mn-lead .mn-summary{grid-row:auto}.min-mn .mn-section .mn-card{flex:0 0 auto}.min-mn .mn-market-copy{grid-column:auto;border-left:1px solid #ffffff40;padding-left:14px;align-self:center}.min-mn .mn-summary{margin-bottom:0}.min-mn .mn-companies .mn-card:first-child .mn-story-title{grid-row:auto}.min-mn .mn-companies .mn-card:first-child .mn-summary{grid-row:1/3}.min-mn .mn-kpi{padding:9px 11px}.min-mn .mn-foot{overflow-wrap:anywhere}
@media(max-width:560px){.min-mn .mn-market-copy{border-left:0;padding-left:0}}
/* V1H4: keep the KPI link gold; remove the repeated headline. */
.min-mn .mn-lead-kpi a{color:#ffe18a!important;text-decoration:none}.min-mn .mn-lead-kpi a:hover{text-decoration:underline}
/* Independent note palette: do not inherit the surrounding app's paragraph color. */
.min-mn .mn-card .mn-summary{color:var(--ink)!important;opacity:1!important}
.min-mn .mn-card .mn-summary strong{color:var(--headline)!important}
.min-mn .mn-companies .mn-card:first-child:not(.mn-empty) .mn-summary{color:#fff!important}
.min-mn .mn-companies .mn-card:first-child:not(.mn-empty) .mn-summary strong{color:#ffe18a!important}
</style>'''

def render_html(note_day,quotes,session,facts,groups,dark=False,status='',opinion=''):
    from morning_note_contact import CONTACT_CSS,contact_html,PUBLIC_SOURCE_LINE
    from stock_news_v3184 import canonical_url
    from morning_note_editor_v1c import bold_numbers
    from morning_note_editor_v1d import market_narrative
    from morning_note_editor_v1h import display_groups,public_cautions,draft_notice
    from morning_note_unified_v1j10j import public_for_export
    groups=public_for_export(groups,note_day)
    av=ROOT/'morning_note_assets'/'avatar.webp'
    img=('data:image/webp;base64,'+base64.b64encode(av.read_bytes()).decode()) if av.is_file() else ''
    def tone(v):return 'mn-pos' if v is not None and v>0 else 'mn-neg' if v is not None and v<0 else ''
    from morning_note_editor_v1h import lead_kpi,lead_heading
    def card(x,lead=False):
        from morning_note_editor_v1h import title_without_ticker
        link=canonical_url(x.get('url')); title=e(title_without_ticker(x)); code=x.get('symbol')
        if x.get('missing'):return f'<article class="mn-card mn-watch-empty"><span class="mn-code">{e(code)}</span><div class="mn-story-title">{title}</div><p class="mn-summary">{e(x.get("summary",""))}</p></article>'
        # V1J10J3: source and publication time are internal; public credit is in the footer.
        meta='<div class="mn-small">Đã cập nhật trước đó</div>' if x.get('watch_reused') else ''
        metric=lead_kpi(x) if lead else None
        if metric:
            heading=lead_heading(x)
            extra=f'<div class="mn-story-title">{e(heading)}</div>' if heading else ''
            return f'<article class="mn-card mn-lead"><div><span class="mn-code">{e(code or "Doanh nghiệp")}</span><div class="mn-lead-kpi"><a href="{e(link)}" title="{title}" target="_blank" rel="noopener noreferrer">{e(metric[0])}</a></div><div class="mn-lead-period">{e(metric[1])}</div></div><div>{extra}<p class="mn-summary">{bold_numbers(x.get("summary",""))}</p>{meta}</div></article>'
        return '<article class="mn-card">'+(f'<span class="mn-code">{e(code)}</span>' if code else '')+f'<div class="mn-story-title"><a href="{e(link)}" target="_blank" rel="noopener noreferrer">{title}</a></div><p class="mn-summary">{bold_numbers(x.get("summary",""))}</p>{meta}</article>'
    def cards(k):return ''.join(card(x,k=='company' and i==0) for i,x in enumerate(groups.get(k,[]))) or '<div class="mn-card mn-empty">Chưa thu thập được tin cho ngày này.</div>'
    kpis=''
    for code,label in LABELS:
        q=quotes.get(code,{})
        missing_label='<div class="mn-small">Chưa có dữ liệu</div>' if q.get("price") is None else ""
        kpis+=f'<div class="mn-kpi"><div class="mn-label">{e(label)}</div><span class="mn-val">{fmt(q.get("price"))}</span> <span class="{tone(q.get("change"))}">{pct(q.get("change"))}</span>{missing_label}</div>'
    bars=''.join(f'<rect x="{i*42+10}" y="{120-i*8}" width="18" height="{25+i*8}" rx="2" fill="#89d4a8"/><path d="M{i*42+19} {110-i*8}v{45+i*8}" stroke="#f3dd8b" stroke-width="2"/>' for i in range(12))
    decor=f'<svg viewBox="0 0 540 160" aria-hidden="true" preserveAspectRatio="xMidYMax slice">{bars}</svg>'
    from morning_note_editions_v1j7 import state_of,public_label
    edition_state=state_of(status)
    label=public_label(status)
    draft_label=' · '+label if label else ''
    v=quotes.get('VNINDEX',{}); warning='' if edition_state else public_cautions(note_day,quotes,session,facts)
    from morning_note_opinion_format_v1j7 import html as format_opinion,CSS as OPINION_CSS
    opinion_html=format_opinion(opinion)
    from morning_note_watch_v1j8 import card_rows
    watch=[{**r,'watch_card':True} for r in card_rows(groups)]
    company_html=cards('company')
    if 'watch' in groups and groups.get('company'):
        company_html=card(groups['company'][0],True)
        if len(groups['company'])>1:company_html+='<div class="mn-auto-heading">Tin doanh nghiệp đáng chú ý</div>'+''.join(card(x) for x in groups['company'][1:])
    watch_html=('<div class="mn-watch-heading">Cổ phiếu theo dõi</div><div class="mn-watch-grid">'+''.join(card(x) for x in watch)+'</div>') if watch else ''
    watch_css='''<style>.min-mn .mn-auto-heading{grid-column:1/-1;font-weight:800;color:var(--ink);font-size:17px;margin-top:4px}.min-mn .mn-watch-heading{font-weight:800;font-size:17px;color:var(--ink);margin:14px 0 8px}.min-mn .mn-watch-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:9px}.min-mn .mn-watch-grid .mn-card{border-left-color:#d1ae54}.min-mn .mn-watch-grid .mn-code{background:#e9cb77;color:#123b2e}.min-mn .mn-watch-empty .mn-summary{color:var(--muted)}@media(max-width:560px){.min-mn .mn-watch-grid{grid-template-columns:1fr}}@container (max-width:560px){.min-mn .mn-watch-grid{grid-template-columns:1fr}}</style>'''
    return CSS+CONTACT_CSS+OPINION_CSS+watch_css+f'''<section class="min-mn{' dark' if dark else ''}"><header class="mn-head">{decor}<div><div class="mn-brand">TRẠM TÍN HIỆU | MIN CHỨNG KHOÁN · MORNING NOTE</div><div class="mn-title">Bản tin sáng</div><div class="mn-date">{note_day:%d.%m.%Y} | {WEEK[note_day.weekday()]}{draft_label}</div></div>{f'<img class="mn-avatar" src="{img}" alt="Avatar MIN">' if img else ''}</header><div class="mn-body"><div class="mn-kpis">{kpis}</div><div class="mn-cols"><div class="mn-section"><div class="mn-h">Thế giới</div>{cards('world')}</div><div class="mn-section"><div class="mn-h">Vĩ mô trong nước</div>{cards('macro')}</div></div><div class="mn-h">Thị trường &amp; doanh nghiệp</div><div class="mn-band"><div><div>VN-Index · phiên {e(session.strftime("%d/%m/%Y") if hasattr(session,"strftime") else session or "chưa có")}</div><div class="mn-big">{fmt(v.get('price'))}</div><div class="{tone(v.get('change'))}">{signed_points(v.get('points'))} điểm ({pct(v.get('change'))})</div></div><div class="mn-market-copy">{bold_numbers(market_narrative(facts))}</div></div>{opinion_html}<div class="mn-companies" data-count="{len(groups.get('company',[]))}">{company_html}</div>{watch_html}<div class="mn-foot">{contact_html(" ".join(x for x in (PUBLIC_SOURCE_LINE,draft_notice(status),warning) if x))}</div></div></section>'''

def render(st,index_loader,international_loader,codes,dark=False,goto=None,open_symbol=None,raw=None):
    from morning_note_history_v1h1 import local_root,select_day
    from morning_note_history_v1h2 import entries_from_eod
    from morning_note_twostage_v1j2 import cutoff as scheduled_cutoff
    now=datetime.now(VN); archive_root=ROOT/'data'/'min_morning_note'; local=local_root()
    roots=(archive_root,local)
    import os
    catchup_root=os.environ.get('MIN_MN_LOCAL_CATCHUP','').strip()
    if catchup_root and local is not None:
        from morning_note_catchup_v1j3 import local_run,target
        from morning_note_editions_v1j7 import owner_enabled
        from morning_note_twostage_v1j2 import morning_time
        manual=owner_enabled(local) and morning_time(now.date())<=now.time()<time(21) and st.button('Cập nhật bản tin sáng ngay',key='min_mn_retry_morning')
        # Only the explicitly enabled local owner process can write. Public UI stays read-only.
        if not (archive_root/f'{target(now)}.json').exists():
            try:
                with st.spinner('Kiểm tra bản tin còn thiếu (V1J3)...'):
                    outcome=local_run(catchup_root,local,manual_retry=manual)
                st.caption('V1J10 · '+outcome['status'])
                if outcome.get('market_errors'):st.warning('EOD chưa đủ điều kiện: '+ '; '.join(outcome['market_errors']))
                if outcome.get('sync'):st.caption(outcome['sync'])
            except Exception as exc:
                if now.hour>=21 and 'Trading calendar year not verified' in str(exc):
                    st.warning('Lịch tự động của bản tin kế tiếp chưa xác minh. Bản nháp đã lưu vẫn có thể cập nhật riêng phần tin.')
                else:st.warning('V1J3 chưa hoàn tất; kiểm tra nội bộ: '+str(exc)[:240])
        now=datetime.now(VN)
    try:canonical=index_loader()
    except Exception:canonical=None
    try:index_frame=load_index_frame(canonical,raw=raw)
    except Exception:index_frame=pd.DataFrame()
    from morning_note_archive_sync_v1j10k import public_history
    entries=public_history(archive_root,now) if local is None else entries_from_eod(index_frame,now,roots)
    if catchup_root and local is not None:
        from morning_note_catchup_v1j3 import preview
        from morning_note_history_v1h2 import _brief
        # V1J10E: include historical private drafts
        draft_dates={now.date()}
        for folder in (Path(catchup_root)/'morning-note'/'v1j2').glob('????-??-??'):
            try:
                d=date.fromisoformat(folder.name)
                if folder.is_dir() and d<=now.date():draft_dates.add(d)
            except ValueError:pass
        for d in sorted(draft_dates,reverse=True):
            if entries.get(d,{}).get('saved'):continue
            try:
                draft=preview(catchup_root,d,now)
                if draft and not entries.get(d,{}).get('saved'):
                    payload,_,_=draft; q=payload.get('quotes',{}).get('VNINDEX',{})
                    entries[d]=dict(title='Bản tin nháp',market_title='Bản tin nháp',price=fmt(q.get('price')),change=pct(q.get('change')),summary=_brief(payload.get('facts',[])),status='Bản nháp riêng',draft=True)
            except (ValueError,OSError):continue
        entries=dict(sorted(entries.items(),reverse=True))
    # Keep history separate from the printable article, and allow native stacking on mobile.
    st.html("""<style>
.st-key-min_mn_history_list [role="radiogroup"]{gap:10px}
.st-key-min_mn_history_list :is([data-baseweb="radio"], [role="radiogroup"] > label, [data-testid="stRadio"] label:has(input[type="radio"])){display:flex;align-items:flex-start;border:1px solid #829b8b65;border-radius:12px;padding:12px;width:100%;margin:0;cursor:pointer;background:#859b8d09}
.st-key-min_mn_history_list :is([data-baseweb="radio"], [role="radiogroup"] > label, [data-testid="stRadio"] label:has(input[type="radio"])):has(input:checked){border:2px solid #15986b!important;background:#15986b16!important}
.st-key-min_mn_history_list :is([data-baseweb="radio"], [role="radiogroup"] > label, [data-testid="stRadio"] label:has(input[type="radio"])):hover{border-color:#15986b}
.st-key-min_mn_history_list :is([data-baseweb="radio"], [role="radiogroup"] > label, [data-testid="stRadio"] label:has(input[type="radio"])) [data-testid="stMarkdownContainer"] p{font-size:13px;line-height:1.45;margin:0 0 5px;white-space:normal}
.st-key-min_mn_history_list :is([data-baseweb="radio"], [role="radiogroup"] > label, [data-testid="stRadio"] label:has(input[type="radio"])) [data-testid="stMarkdownContainer"] strong{font-size:15px;line-height:1.35}

.st-key-min_mn_history_layout .min-mn{container-type:inline-size}
@container (max-width:850px){.min-mn .mn-kpi,.min-mn .mn-kpi:nth-child(n+5){grid-column:span 6}.min-mn .mn-val{font-size:23px}.min-mn .mn-avatar{width:100px}}
@container (max-width:560px){.min-mn .mn-cols,.min-mn .mn-band,.min-mn .mn-companies{grid-template-columns:1fr}.min-mn .mn-companies .mn-card:first-child:not(.mn-empty){display:block}.min-mn .mn-market-copy{border-left:0;padding-left:0}.min-mn .mn-title{font-size:30px}.min-mn .mn-avatar{width:76px}}
@media(max-width:760px){.st-key-min_mn_history_layout [data-testid="stHorizontalBlock"]{flex-wrap:wrap}.st-key-min_mn_history_layout [data-testid="stColumn"]{min-width: min(100%, 230px)}}
</style>""")
    with st.container(key='min_mn_history_layout'):
        left,right=st.columns([1,3],gap='medium')
        with left:
            day=select_day(st,entries,now)
            if catchup_root and local is not None and now.hour>=21:
                from morning_note_catchup_v1j3 import target
                if st.checkbox('Xem bản nháp tối cho ngày mai',key='mn_v1j3_tomorrow'):
                    day=target(now)
        with right:
            if local is None and day not in entries:
                st.info('Ngày này chưa có bản tin chính thức đã phát hành. Chọn một ngày đã lưu trong lịch sử.')
            else:
                _render_day(st,index_loader,international_loader,codes,dark,goto,open_symbol,raw,day,now,archive_root,local,index_frame=index_frame)


def _render_downloads(st,day,quotes,session,facts,groups,dark_note,status_text,opinion,html,draft=False):
    """Keep export actions visible above the article, independent of research panels."""
    from morning_note_export_v1b import export
    st.markdown('**Tải bản tin**')
    from morning_note_editions_v1j7 import state_of,SUFFIX,OFFICIAL,DRAFT
    state=state_of(status_text) or (DRAFT if draft else OFFICIAL)
    if state!=OFFICIAL:st.caption('File xuất: '+state+'; chưa phải bản chính thức.')
    suffix=SUFFIX[state]
    cols=st.columns(3)
    cols[2].download_button('Tải HTML',data='<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Bản tin sáng MIN</title>'+html+'</html>',file_name=f'MIN_Morning_Note_{day}{suffix}.html',mime='text/html',key='min_mn_download')
    try:
        png,pdf=export(day,quotes,session,facts,groups,status_text,dark=dark_note,opinion=opinion)
        cols[0].download_button('Tải PNG',data=png,file_name=f'MIN_Morning_Note_{day}{suffix}.png',mime='image/png',key='min_mn_png')
        cols[1].download_button('Tải PDF',data=pdf,file_name=f'MIN_Morning_Note_{day}{suffix}.pdf',mime='application/pdf',key='min_mn_pdf')
    except Exception as exc:
        st.warning('Chưa tạo được PNG/PDF: '+type(exc).__name__+'. Bạn vẫn có thể tải HTML.')


def _render_day(st,index_loader,international_loader,codes,dark,goto,open_symbol,raw,day,now,archive_root,local,index_frame=None):
    from morning_note_twostage_v1j2 import cutoff as scheduled_cutoff  # V1J10J4: public and local paths
    from morning_note_archive_v1b import snapshot
    from morning_note_history_v1h1 import cutoff_for,load_day,can_save,persist
    from morning_note_export_v1b import share_text
    today=now.date()
    a,b,c=st.columns([2,1,1],gap='small',vertical_alignment='bottom')
    a.markdown(f'**Bản tin ngày {day:%d/%m/%Y}**')
    refresh=b.button('Làm mới',key='min_mn_refresh')
    dark_note=c.toggle('Nền tối bản tin',value=False,key='min_mn_dark')
    cutoff=cutoff_for(day,now)
    from morning_note_editions_v1j7 import load_editions,owner_enabled,manual_errors,approve,classify,marker,OFFICIAL,REBUILT,DRAFT
    roots=(archive_root,local)
    original=load_day(roots,day,now,include_manual=False)
    from morning_note_archive_sync_v1j10k import editions_for_render
    editions=editions_for_render(archive_root,local,day,now)  # V1J10K approved archive
    saved=editions[0] if editions else original
    showing_original=False
    if editions and owner_enabled(local):
        options=list(range(len(editions)))+([-1] if original else [])
        choice=st.selectbox('Phiên bản bản tin',options,format_func=lambda i: 'Bản lưu gốc' if i==-1 else 'Chính thức · phiên bản '+str(editions[i]['edition']['version']),key=f'mn_j7_edition_{day}_{len(editions)}')
        showing_original=choice==-1 or choice>0
        saved=original if choice==-1 else editions[choice]
    status=[];ready=False;research=[];research_health=[]
    historic=day<today
    import os
    private_preview=None
    catchup_root=os.environ.get('MIN_MN_LOCAL_CATCHUP','').strip()
    if catchup_root and local is not None and not saved:
        from morning_note_catchup_v1j3 import preview
        try:private_preview=preview(catchup_root,day,now)
        except Exception as exc:st.warning('Không đọc được bản nháp V1J3: '+type(exc).__name__)
    if private_preview and private_preview[2]=='morning' and owner_enabled(local) and day>=date(2026,12,31):
        if st.button('Cập nhật riêng tin của bản nháp này',key=f'mn_v1j10a_news_{day}'):
            try:
                from morning_note_draft_v1j10a import refresh_existing
                with st.spinner('Tìm và đối chiếu tin trước mốc quan sát đã lưu...'):
                    outcome=refresh_existing(catchup_root,local,day,root=archive_root.parent)
                if outcome['ok']:
                    private_preview=preview(catchup_root,day,datetime.now(VN))
                    st.success('Đã cập nhật tin riêng; giữ nguyên mốc dữ liệu và EOD.')
                else:st.warning(outcome['status']+' · giữ nguyên bản nháp.')
            except Exception as exc:st.warning('Không cập nhật được tin: '+type(exc).__name__+' · giữ nguyên bản nháp.')
    if catchup_root and local is not None and not saved and not historic and private_preview is None:
        st.warning('Chưa có bản nháp V1J3 hợp lệ. Xem trạng thái kiểm tra ở trên; Làm mới để kiểm tra lại, không tải ngoài lịch.')
        from morning_note_opinion_v1j6 import owner_editor
        try:owner_editor(st,local,day,now,'')
        except Exception as exc:st.error('Không đọc/lưu được quan điểm: '+type(exc).__name__)
        from morning_note_watch_v1j8 import owner_editor as watch_editor
        try:watch_editor(st,local,day,now,cutoff,codes,{},(),rss_cached,config_only=True)
        except Exception as exc:st.error('Không lưu được danh sách theo dõi: '+str(exc)[:180])
        return
    from morning_note_v1i import previous_stories,fresh_rows,filter_groups,with_foreign,with_liquidity
    previous=previous_stories((archive_root,local),day,cutoff)
    rebuild_preview=False
    if local is not None and saved and historic and not showing_original and st.checkbox('Xem bản phục dựng mới (không ghi đè bản lưu)',value=False,key=f'mn_h3_rebuild_{day}') is True:
        saved=None;rebuild_preview=True;status.append('Xem lại dữ liệu; không ghi đè bản lưu cũ')
    if saved:
        quotes,session,facts,groups=(saved[k] for k in ('quotes','session','facts','groups'))
        cutoff=saved['cutoff'];status=['Bản lưu cố định · '+saved['status']]; research=saved.get('research',[]); research_health=saved.get('research_health',[])
        # Freeze archive facts; later data corrections must not change a saved issue.
    elif private_preview:
        payload,cutoff,stage=private_preview
        quotes=payload['quotes'];session=date.fromisoformat(payload['session']) if payload.get('session') not in (None,'None','') else None
        facts=payload['facts'];groups=payload['groups'];research=payload.get('research',[]);research_health=payload.get('research_health',[])
        from morning_note_twostage_v1j2 import expected_vn,market_errors
        problems=market_errors(payload,day)
        if session==expected_vn(day):st.caption(f'Dữ liệu EOD riêng của bản tin: {session:%d/%m/%Y}')
        if session!=expected_vn(day):
            quotes={k:q for k,q in quotes.items() if k not in ('VNINDEX','VN30')};session=None;facts=[]
        status=['Bản nháp V1J4 · '+stage+' · ghi nhận '+cutoff.strftime('%d/%m %H:%M')+' GMT+7']
        if problems:status.extend(problems)
        if stage=='evening':
            from morning_note_twostage_v1j2 import morning_time
            st.caption(f'Chỉ số quốc tế tạm tính; cập nhật lại sau {morning_time(day):%H:%M}.')
        else:
            st.caption('Cập nhật sáng thành công lúc '+cutoff.strftime('%H:%M %d/%m/%Y')+' GMT+7')
            missing=[k for k in ('^DJI','^GSPC','^IXIC','DX-Y.NYB','GC=F') if k not in payload.get('morning_intl',[])]
            if missing:st.warning('Chưa xác minh chỉ số quốc tế: '+', '.join(missing))
        if info:=payload.get('news_refresh'):
            from morning_note_twostage_v1j2 import at
            st.caption('Tìm lại tin lúc '+at(info['refreshed_at']).strftime('%H:%M %d/%m/%Y')+' GMT+7 · mốc quan sát gốc không đổi.')
            st.caption('Số tin trước → sau: '+' · '.join(f'{label} {info["before"][k]}→{info["after"][k]}' for k,label in (('world','Thế giới'),('macro','Vĩ mô'),('company','Doanh nghiệp'),('watch','Theo dõi'))))
        st.info('Bản nháp riêng, chưa đủ điều kiện xuất bản tự động.')
    else:
        if index_frame is None:
            try:canonical=index_loader()
            except Exception:canonical=None;status.append('Không đọc được biểu đồ VN-Index')
        try:quotes,session=indices(index_frame if index_frame is not None else load_index_frame(canonical,raw=raw),day)
        except Exception:quotes,session={},None;status.append('Không đọc được kho chỉ số VN')
        prev=day-timedelta(days=1)
        while prev.weekday()>=5:prev-=timedelta(days=1)
        if session!=prev:status.append('Phiên VN có thể cũ/thiếu hoặc nghỉ lễ; cần đối chiếu lịch')
        groups,has_archive=archived(day,cutoff)
        ok=total=0
        # Historical notes use the same loaders, strictly filtered by note day/cutoff.
        # Current RSS coverage is not a complete historical archive; never infer no news.
        if historic:status.append('Bản phục dựng · có thể thiếu tin lịch sử hoặc bài đã cập nhật sau giờ chốt')
        if refresh:
            for loader in (rss_cached,research_cached,international_loader):
                if hasattr(loader,'clear'):loader.clear()
        try:
            rows,_=international_loader();quotes.update(international(rows,day))
        except Exception:status.append('Chưa tải được chỉ số quốc tế')
        try:
            research,research_health=research_cached(day)
        except Exception:research_health=[{'source':'Research','state':'error'}]
        # Legacy archives preserve their original news. Do not replace with live RSS.
        if not has_archive:
            try:
                rows,errors,ok,total=rss_cached()
                # Explicit refresh of a current live preview only; archived and historical notes remain unchanged.
                if refresh and not historic and day>=date(2026,12,31):
                    from morning_note_news_v1j10 import discover
                    rows,more_errors,news_audit=discover(rows,[],cutoff);errors+=more_errors;research_health=[news_audit]+research_health
                from morning_note_v1i import news_hours
                groups=stories(fresh_rows(rows,cutoff,previous,raw=True,hours=news_hours('company',cutoff)),cutoff,set(codes),limit=16);status.append(f'RSS {ok}/{total} nguồn · biên tập theo quy tắc · chưa duyệt')
                if errors:status.append('Một số nguồn RSS thiếu')
            except Exception:status.append('Chưa tải được RSS')
            from morning_note_research_v1e import merge_verified,manual_notes
            groups=merge_verified(groups,research,cutoff,set(codes),manual_notes(archive_root/'research_editorial.json',cutoff,set(codes)),editorial_v1j=True,previous=previous)
            if any(x.get('source') in {r.get('source') for r in research} for k in ('world','macro','company') for x in groups.get(k,[])):status.append('Có điểm tin nghiên cứu · chưa duyệt bản tin')
        else:status.append('Tin từ kho lưu V1')
        missing=[label for code,label in LABELS if code not in quotes]
        if missing:status.append('Thiếu: '+', '.join(missing))
        facts=market(session,quotes.get('VNINDEX',{}).get('price'))
        from morning_note_editor_v1h import display_groups
        # Validate exact-session aggregate; live network only on explicit refresh.
        facts=with_liquidity(facts,session,quotes.get('VNINDEX',{}).get('price'),allow_fetch=bool(refresh and not historic))
        facts=with_foreign(facts,session,ROOT/'data',allow_fetch=bool(refresh and not historic),close=quotes.get('VNINDEX',{}).get('price'))
        groups=filter_groups(groups,cutoff,previous) if not has_archive else display_groups(groups)
    from morning_note_editor_v1h import public_backfill
    if not saved and not private_preview:
        groups,backfilled=public_backfill(groups,day,cutoff,archive_root)
        groups=filter_groups(groups,cutoff,previous)
        if backfilled:status.append('Bổ sung tin công khai trước giờ chốt; chưa duyệt')
        if historic or now>scheduled_cutoff(day):
            status.append('Bản xem chưa chốt · giá ngày theo lần truy xuất hiện tại')
        from morning_note_v1i import gate
        gate_errors=gate(day,cutoff,quotes,session,facts,groups,ok,total,now)
        ready=not gate_errors
        if gate_errors:status.extend(gate_errors)
        if ready and local is not None and not historic and not catchup_root:
            try:
                persist(local,day,cutoff,quotes,session,facts,groups,'Bản nháp tự động chưa duyệt · giá ngày lấy lúc '+now.strftime('%H:%M')+' GMT+7',now,research,research_health)
                st.rerun()
            except FileExistsError:status.append('Đã tồn tại bản lưu; không ghi đè')
            except (OSError,ValueError) as exc:status.append('Không lưu được bản nháp: '+type(exc).__name__)
    from morning_note_revision_v1j1 import applicable,revise
    revised=False
    if not showing_original and not (saved and classify(day,today,saved)==OFFICIAL) and applicable(day,session,quotes,cutoff) and st.checkbox('Xem bản hiệu chỉnh 30/12 (không ghi đè bản lưu)',value=True,key='mn_v1j1_revision') is True:
        quotes,facts,groups,revised=revise(day,session,quotes,facts,groups,cutoff)
        if revised:status.append('Bản hiệu chỉnh V1J1 · đối chiếu HOSE/CafeF, AP và Reuters · chưa duyệt xuất bản')
    status_text=' · '.join(status)
    from morning_note_opinion_v1j6 import owner_editor
    opinion=saved.get('opinion','') if saved else ''
    opinion_revision=False
    if local is not None:
        try:
            opinion,opinion_revision=owner_editor(st,local,day,now,opinion)
        except Exception as exc:st.error('Không đọc/lưu được quan điểm: '+type(exc).__name__)
    watch_revision=False
    if local is not None and not showing_original:
        from morning_note_watch_v1j8 import owner_editor as watch_editor
        try:
            refreshed_at=payload.get('news_refresh',{}).get('refreshed_at') if private_preview else None
            groups,watch_revision=watch_editor(st,local,day,now,cutoff,codes,groups,previous,rss_cached,news_refreshed_at=refreshed_at)
        except Exception as exc:st.error('Không đọc/lưu được danh sách theo dõi: '+str(exc)[:180])
    if (opinion_revision or watch_revision) and saved and not editions and not revised and owner_enabled(local) and st.checkbox('Xem bản lưu gốc (không kèm nội dung mới)',key=f'mn_j7_original_{day}') is True:
        showing_original=True
    if showing_original and saved:
        # A selected original/older edition is a frozen snapshot, not a live overlay.
        opinion=saved.get('opinion','');groups=saved['groups'];opinion_revision=False;watch_revision=False
    if (opinion_revision or watch_revision) and not private_preview:
        st.info('Đang xem bản hiệu chỉnh riêng; bản lưu gốc không đổi.')
    state=classify(day,today,saved,private=bool(private_preview),revision=bool(opinion_revision or revised or watch_revision))
    # Strip an inherited marker before adding the actual display state.
    import re
    status_text=re.sub(r'V1J7 STATUS=[^·]+','',status_text).strip(' ·')
    status_text=marker(state)+' · '+status_text
    if state==DRAFT and 'Bản nháp V1J4' not in status_text:status_text+=' · Bản nháp V1J4'
    st.caption('Trạng thái: '+state)
    if saved and saved.get('edition'):
        st.caption('Chốt thủ công: '+saved['edition']['approved_at']+(' · phục dựng lịch sử' if saved['edition'].get('reconstructed') else ''))
    if owner_enabled(local) and state!=OFFICIAL and not showing_original:
        with st.expander('Chốt bản tin thủ công (quản trị local)',expanded=False):
            st.caption('Chốt thành phiên bản chính thức riêng trên máy này; không ghi đè bản lưu gốc, không đẩy lên web công khai.')
            from morning_note_twostage_v1j2 import cutoff as scheduled_cutoff
            approval_cutoff=max(cutoff,scheduled_cutoff(day)) if private_preview and stage=='morning' else cutoff
            morning_payload=payload if private_preview and stage=='morning' else None
            problems=manual_errors(day,approval_cutoff,quotes,session,facts,groups,now,morning_payload=morning_payload,approved_base=saved)
            if problems:st.warning('Chưa thể chốt: '+'; '.join(problems))
            confirm=st.checkbox('Tôi đã đối chiếu nguồn, giá đóng cửa và nội dung; xác nhận quyền phát hành bản tin này.',key=f'mn_j7_confirm_{day}_{len(editions)}')
            if st.button('Chốt bản tin chính thức',disabled=bool(problems) or not confirm,key=f'mn_j7_approve_{day}_{len(editions)}'):
                try:
                    approve(local,day,approval_cutoff,quotes,session,facts,groups,datetime.now(VN),opinion,research,research_health,confirmed=confirm,morning_payload=morning_payload,reconstructed=historic and not private_preview and (not saved or 'phục dựng' in status_text.casefold()),approved_base=saved)
                    st.rerun()
                except (ValueError,OSError,PermissionError) as exc:st.error('Không chốt được: '+str(exc))
    from morning_note_unified_v1j10j import project, public_for_export
    # Only the private 31/12 review is re-laid out; historical stored records are untouched.
    view_groups=project(groups,day,cutoff) if day==date(2026,12,31) and private_preview else public_for_export(groups,day)
    html=render_html(day,quotes,session,facts,view_groups,dark_note,status_text,opinion=opinion)
    _render_downloads(st,day,quotes,session,facts,view_groups,dark_note,status_text,opinion,html,state!=OFFICIAL)
    st.html(html)
    with st.expander('Kiểm tra dữ liệu và nguồn chi tiết',expanded=False):
        st.caption(status_text or 'Bản nháp chưa duyệt')
        from morning_note_editor_v1h import cautions
        if detail:=cautions(day,quotes,session,facts):st.caption(detail)
        for code,label in LABELS:
            q=quotes.get(code,{})
            st.text(f'{label}: {q.get("day","chưa có")} · {q.get("source","")}')
        for k,val,src in facts:st.text(f'{k}: {val} · {src}')
        for health in research_health:
            if health.get('source') in ('News Intelligence V1J10','News Intelligence V1J10B'):
                st.caption(health.get('detail',''))
                st.json(health.get('diagnostics',{}))
                if health.get('url_diagnostics'):st.json(health['url_diagnostics'])
        from morning_note_watch_v1j8 import watch_rows
        for rows in [groups.get(k,[]) for k in ('world','macro','company')]+[watch_rows(groups)]:
            for row in rows:st.text(f'{row.get("title","")} · {row.get("source","")} · {row.get("published_at","")}')
    st.caption(('Mốc dữ liệu: ' if private_preview else 'Mốc dữ liệu bản tin: ')+cutoff.strftime('%d/%m/%Y %H:%M')+' GMT+7 · '+('Đã xác nhận bản tin.' if state==OFFICIAL else 'Chưa chốt phiên bản đang xem.'))
    if revised:st.caption('Đang xem bản hiệu chỉnh; bản lưu gốc không thay đổi. Kiểm tra dữ liệu trước khi chia sẻ.')
    elif saved:st.caption('Bản lưu không bị thay đổi khi làm mới.')
    elif private_preview:st.caption('Bản nháp V1J3 · chưa xuất bản.')
    elif historic:
        st.warning('Ngày này chưa có bản lưu. Đang xem bản phục dựng; RSS có thể không còn tin cũ. Không phải chưa tới giờ chốt.')
    elif now<scheduled_cutoff(day):st.caption(f'Chưa tới {scheduled_cutoff(day):%H:%M}; bản xem trước chưa chốt.')
    elif ready:st.caption('Đủ điều kiện lưu bản nháp theo ngày. Dữ liệu chưa được biên tập thủ công.')
    else:st.caption('Đã qua giờ chốt nhưng chưa đủ dữ liệu để lưu tự động. Kiểm tra nguồn và phiên giao dịch.')
    if historic and not private_preview and not saved and not revised and not rebuild_preview and local is not None and can_save(day,cutoff,quotes,session,groups,ok,total,now):
        if st.button('Lưu bản phục dựng',key='mn_h1_save_recovered'):
            try:
                persist(local,day,cutoff,quotes,session,facts,groups,status_text,now,research,research_health)
                st.rerun()
            except FileExistsError:st.warning('Bản lưu đã tồn tại, không ghi đè.')
            except (OSError,ValueError) as exc:st.error('Không lưu được bản phục dựng: '+type(exc).__name__)
    from morning_note_research_v1e import REFERENCE_ONLY,stamp
    from morning_note_research_v1f import SOURCES
    with st.expander('Nguồn nghiên cứu · VPBankS / TCBS / Vietcap / SSI / MBS',expanded=False):
        review_rows,review_health=research,research_health
        if (saved or private_preview) and st.button('Kiểm tra nguồn nghiên cứu mới (không sửa bản lưu)',key=f'mn_v1i3_review_{day}') is True:
            try:
                if hasattr(research_cached,'clear'):research_cached.clear()
                review_rows,review_health=research_cached(day)
                st.caption('Kết quả kiểm tra hiện tại · chỉ tham khảo, không thay đổi nội dung hoặc file xuất của bản lưu.')
            except Exception:
                st.warning('Chưa kiểm tra được nguồn nghiên cứu mới. Giữ nguyên bản lưu.')
        st.caption('Báo cáo để đối chiếu; chỉ thông tin có thời điểm công bố xác minh trước giờ chốt và đáp ứng điều kiện biên tập mới được xét đưa vào bản tin. Ứng viên PDF chưa duyệt không tự động xuất bản. Ghi chú đã xác minh có thể nhập qua data/min_morning_note/research_editorial.json (mẫu và quy tắc trong README).')
        from morning_note_editorial_v1j import review_queue,FLAG_LABELS
        review=review_queue(review_rows,cutoff)
        st.markdown('**V1J10 · Hàng đợi biên tập (chỉ tham khảo)**')
        st.caption(f"{review['candidate_count']} ứng viên · {review['event_count']} nhóm bằng chứng · 0 tự động xuất bản")
        for event in review['events'][:12]:
            st.text(f"{event['score']}/100 · {event['title']} · {', '.join(event['sources'])} · {len(event['claims'])} bằng chứng")
            for claim in event['claims'][:3]:
                st.caption(str(claim.get('summary',''))+' · '+', '.join(FLAG_LABELS.get(f,f) for f in claim['flags']))
        st.caption('Điểm chỉ dùng ưu tiên kiểm tra; không phải độ tin cậy. Nguồn trùng được gom để đối chiếu, không tự ghép số liệu. Chỉ ghi chú được chủ sở hữu xác minh và duyệt quyền sử dụng mới được xét vào bản tin.')
        for x in review_health:
            if x.get('source') in ('News Intelligence V1J10','News Intelligence V1J10B'):
                st.caption(x.get('detail',''));st.caption('Kiểm chứng: '+str(x.get('diagnostics',{}))+' · Mã đọc được bài: '+', '.join(x.get('watch_verified',[])));continue
            st.caption(str(x.get('source',''))+' · '+{'ok':'Đọc được danh mục','empty':'Không nhận diện được báo cáo','error':'Chưa truy cập được','blocked':'Nguồn từ chối truy cập'}.get(x.get('state'),'Chưa kiểm tra')+' · '+str(x.get('detail',''))+f" · {x.get('detail_read',0)} nội dung / {x.get('candidates_found',0)} ứng viên nghiên cứu chưa duyệt")
        for x in review_rows:
            st.link_button(x['source']+' · '+x['report_date']+' · '+x['title'],x['url'])
            if x.get('content_state')=='read':
                at=stamp(x.get('published_at'))
                st.caption('Đọc được nội dung · '+('giờ phát hành '+at.strftime('%d/%m %H:%M GMT+7') if at else 'chưa xác minh giờ phát hành; chỉ tham khảo'))
                if x.get('document_type')=='pdf':st.caption(f"PDF: {x.get('text_pages',0)}/{x.get('page_count',0)} trang có văn bản · chỉ tham khảo")
                editorial=x.get('editorial_candidates',[])
                ed=x.get('editorial_diagnostics',{})
                if ed:
                    st.caption(f"Biên tập {str(x.get('editorial_revision','')).upper()} · {ed.get('paragraphs',0)} đoạn văn · {len(editorial)} ứng viên tham khảo · chưa duyệt")
                    if ed.get('state')=='error':st.caption('Bộ đọc bố cục PDF chưa hoạt động: '+str(ed.get('error','')))
                    for fact in editorial:
                        group={'world':'Thế giới','macro':'Vĩ mô trong nước','market':'Thị trường','company':'Doanh nghiệp'}.get(fact.get('group'),'Nghiên cứu')
                        st.text(f"{group} · {fact['title']} — {fact['summary']} · trang {fact['page']}, {'mục' if fact.get('section') else 'khối'} {fact['block']} · chưa duyệt")
                candidates=x.get('research_candidates',[])
                if candidates:
                    st.caption(f'{len(candidates)} ứng viên nghiên cứu · chưa xác minh/duyệt; không phải dữ liệu tài chính đã công bố')
                    for fact in candidates[:8]:
                        loc=f"trang {fact['page']}" if fact.get('page') else 'HTML'
                        st.text(str(fact.get('summary',''))+f" · {loc} · đoạn {fact.get('segment','—')} · chưa duyệt")
                else:
                    for fact in x.get('observations',[]):
                        st.text(str(fact.get('summary',''))+ (f" · trang {fact['page']} · chưa duyệt" if fact.get('page') else ''))
                    d=x.get('extraction_diagnostics',{})
                    if d and not editorial:st.caption(f"Đã kiểm tra {d.get('segments',0)} đoạn; chưa có ứng viên đạt quy tắc.")
            elif x.get('content_state'):st.caption('Nội dung: '+str(x['content_state'])+' '+str(x.get('detail','')))
        if not review_rows:st.caption('Chưa có danh mục báo cáo phù hợp trong lần tải hoặc bản lưu này.')
        for name,url in {**SOURCES,**REFERENCE_ONLY}.items():st.link_button(name+' · Trang nguồn',url)
    if goto:
        cols=st.columns(2)
        if cols[0].button('Xem nhận định VNINDEX',key='min_mn_vni'):goto('Thị trường','Nhận định VNINDEX')
        if cols[1].button('Xem toàn bộ tin tức',key='min_mn_news'):goto('Tin tức','Điểm tin')
    from morning_note_watch_v1j8 import watched
    hits=sorted({x.get('symbol') for x in groups.get('company',[]) if isinstance(x.get('symbol'),str) and x.get('symbol') in set(codes)}| (set(watched(groups)) & set(codes)))
    if hits and open_symbol:
        code=st.selectbox('Mã doanh nghiệp trong bản tin',hits,key='min_mn_stock')
        if st.button('Mở phân tích cổ phiếu',key='min_mn_open'):open_symbol(code)
    with st.expander('Nội dung chia sẻ / lưu theo ngày',expanded=False):
        st.code(share_text(day,quotes,session,facts,view_groups,status_text,opinion=opinion),language=None)
        if ready and not saved and not revised and not opinion_revision and not rebuild_preview:
            st.download_button('Tải bản lưu JSON',data=json.dumps({**snapshot(day,cutoff,quotes,session,facts,groups,status_text,now,research,research_health),'opinion':opinion},ensure_ascii=False,indent=2,allow_nan=False),file_name=f'{day}.json',mime='application/json',key='min_mn_json')
            st.caption('JSON có thể lưu vào kho lịch sử. Web công khai không tự ghi file; workflow GitHub lưu riêng.')

def _rss():
    from morning_note_news_v1b import fetch
    return fetch()
try:
    import streamlit as _st
    rss_cached=_st.cache_data(ttl=600,show_spinner=False)(_rss)
except ImportError:
    rss_cached=_rss


def _research(day):
    from morning_note_research_v1g import collect
    return collect(day)
try:
    research_cached=_st.cache_data(ttl=1800,show_spinner=False)(_research)
except NameError:
    research_cached=_research
