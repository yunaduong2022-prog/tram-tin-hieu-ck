"""Display-only valuation analytics; does not modify trading, FA or data engines."""
from datetime import date, datetime
from pathlib import Path
from statistics import mean, median, pstdev
from html import escape
import json, math
import research_data_v301 as R

VERSION='V3.1.7.5'
METRICS=('pe','pb','roe','roa')
LABELS={'pe':'P/E','pb':'P/B','roe':'ROE','roa':'ROA'}

def numeric(v,positive=False):
    if isinstance(v,bool):return None
    try:x=float(v)
    except (TypeError,ValueError,OverflowError):return None
    return x if math.isfinite(x) and (not positive or x>0) else None

def valid(k,v):return numeric(v,k in ('pe','pb','market_cap'))
def stamp(v):
    for fmt in ('%Y-%m-%d','%d/%m/%Y'):
        try:return datetime.strptime(str(v)[:10],fmt).date()
        except (ValueError,TypeError):pass
    return None

def fmt(v,k='pe'):
    v=valid(k,v)
    if v is None:return '—'
    if k in ('roe','roa'):v*=100;unit='%'
    elif k=='market_cap':v/=1e9;unit=''
    else:unit='x'
    return f'{v:,.{0 if k=="market_cap" else 2}f}'.translate(str.maketrans(',.','.,'))+unit

def gap(cur,ref):
    a,b=numeric(cur,True),numeric(ref,True)
    return None if a is None or b is None else (a/b-1)*100

def gapfmt(v):return '—' if v is None else f'{v:+.1f}%'.replace('.',',')

def group_stats(rows,k):
    vals=[v for r in rows if (v:=valid(k,r.get(k))) is not None]
    return dict(n=len(vals),mean=mean(vals) if vals else None,median=median(vals) if vals else None)

def quantile(values,p):
    v=sorted(values);i=(len(v)-1)*p;j=int(i);return v[j]+(v[min(j+1,len(v)-1)]-v[j])*(i-j)

def distribution(values,current):
    v=[x for a in values if (x:=numeric(a,True)) is not None]
    if not v or numeric(current,True) is None:return None
    return dict(n=len(v),current=current,min=min(v),p10=quantile(v,.1),p25=quantile(v,.25),median=median(v),p75=quantile(v,.75),p90=quantile(v,.9),max=max(v),mean=mean(v),sd=pstdev(v),percentile=100*sum(x<=current for x in v)/len(v))

def load_snapshot(root,asof):
    p=Path(root)/'valuation_snapshot_v3175.json'
    if not p.is_file():return {}
    try:
        d=json.loads(p.read_text(encoding='utf-8'));day=stamp(d['asof'])
        if d.get('schema')!=1 or not day or day>asof or not isinstance(d.get('peers'),list):return {}
        if len({R.symbol(r['symbol']) for r in d['peers']})!=len(d['peers']):return {}
        return d
    except (OSError,ValueError,TypeError,KeyError):return {}

def archive_history(code,root,asof,years):
    from stock_financial_history_v3063 import source_rows,window
    rows=source_rows(code,root,'valuation.csv',asof,True)
    periods=set(window(asof,years*4));rows=[r for r in rows if r['period'] in periods]
    out=[]
    for src in ('vietcap','ssi'):
        for k in ('pe','pb'):
            rr=[r for r in rows if numeric(r.get(k+'_'+src),True) is not None]
            if not rr:continue
            vals=[r[k+'_'+src] for r in rr];s=distribution(vals,vals[-1]);s.update(metric=k,source=src.upper(),period=rr[-1]['period'],expected=years*4)
            out.append(s)
    return out

def archive_peers(code,groups,root,asof):
    label,universe=R.peer_group(code,groups);wanted=set(universe);records={};conflict=set()
    for r in R.rows(root,'fundamentals_history.csv'):
        c=R.clean(r.get('Mã')).upper();d=stamp(r.get('Ngày chụp'))
        if c not in wanted or not d or d>asof:continue
        item={'symbol':c,'pe':valid('pe',r.get('P/E')),'pb':valid('pb',r.get('P/B')),'roe':None,'roa':None,'market_cap':None}
        for k in ('roe','roa'):
            v=numeric(r.get(k.upper()));item[k]=None if v is None else v/100
        key=(d,c)
        if key in records and records[key]!=item:conflict.add(key)
        records[key]=item
    days=[d for d,c in records if c==code and (d,c) not in conflict]
    if not days:return label,None,[]
    d=max(days);return label,d.isoformat(),[r for (t,c),r in records.items() if t==d and (t,c) not in conflict]

def esc(v):return escape(str(v),quote=True)

def table(headers,rows,selected=''):
    return '<div class="vi3175-scroll"><table><thead><tr>'+''.join('<th>'+esc(h)+'</th>' for h in headers)+'</tr></thead><tbody>'+''.join('<tr'+(' class="vi3175-selected"' if str(r[0])==selected else '')+'>'+''.join('<td>'+esc(v)+'</td>' for v in r)+'</tr>' for r in rows)+'</tbody></table></div>'

def band(k,s):
    lo,hi,cur=s['min'],s['max'],s['current'];span=hi-lo
    def pos(v):return max(0,min(100,100*(v-lo)/span)) if span>0 else 50
    a,b,m,c=map(pos,(s['p25'],s['p75'],s['median'],cur))
    return f'<div class="vi3175-band"><b>{LABELS[k]} · {fmt(cur,k)}</b><span class="vi3175-meta">Phân vị {s["percentile"]:.2f}% · {s["n"]} phiên</span><div class="vi3175-track"><i style="left:{a:.3f}%;width:{b-a:.3f}%"></i><em style="left:{m:.3f}%"></em><strong style="left:{c:.3f}%"></strong></div><div class="vi3175-range"><span>{fmt(lo,k)}</span><span>Trung vị {fmt(s["median"],k)}</span><span>{fmt(hi,k)}</span></div></div>'

def render_html(code,years,d,archives,peer_label,peer_day,peers,dark):
    from statistics import mean
    # Use the existing site palette, never alter global CSS. Local variables only.
    p={'panel':'#1A242F','card':'#243141','line':'#344353','txt':'#E6EDF5','muted':'#A7B5C9','accent':'#77C8BA','red':'#FF8290'} if dark else {'panel':'#FFFFFF','card':'#F0F5F3','line':'#DCE4E1','txt':'#101820','muted':'#65717D','accent':'#00804B','red':'#D71920'}
    style='<style>.vi3175{'+''.join('--v-'+k+':'+v+';' for k,v in p.items())+'''color:var(--v-txt);font-size:14px;line-height:1.5}.vi3175 *{box-sizing:border-box}.vi3175 h3,.vi3175 h4{margin:0 0 8px;color:var(--v-txt)}.vi3175-grid{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);gap:12px}.vi3175-panel{background:var(--v-panel);border:1px solid var(--v-line);border-radius:10px;padding:14px;min-width:0}.vi3175-meta{color:var(--v-muted);font-size:12px}.vi3175-band{background:var(--v-card);border-radius:7px;padding:12px;margin:8px 0}.vi3175-band .vi3175-meta{display:block}.vi3175-track{position:relative;background:var(--v-line);height:8px;border-radius:6px;margin:18px 4px 10px}.vi3175-track i,.vi3175-track em,.vi3175-track strong{position:absolute;display:block}.vi3175-track i{height:8px;background:var(--v-accent);opacity:.65}.vi3175-track em{height:22px;top:-7px;border-left:2px solid var(--v-txt)}.vi3175-track strong{height:26px;top:-9px;border-left:3px solid var(--v-red)}.vi3175-range{display:flex;justify-content:space-between;font-size:12px;color:var(--v-muted)}.vi3175-scroll{overflow-x:auto}.vi3175 table{width:100%;border-collapse:collapse;font-size:12px;font-variant-numeric:tabular-nums;margin:8px 0}.vi3175 th,.vi3175 td{padding:7px 6px;text-align:right;border-bottom:1px solid var(--v-line);white-space:nowrap}.vi3175 th:first-child,.vi3175 td:first-child{text-align:left}.vi3175 th{background:var(--v-card);color:var(--v-muted)}.vi3175-selected td{background:var(--v-card);color:var(--v-accent);font-weight:700}.vi3175-note{border-left:3px solid var(--v-accent);padding:8px 12px;margin:10px 0;background:var(--v-card)}.vi3175-annual{display:flex;gap:8px;align-items:end;height:154px;margin:10px 0}.vi3175-year{flex:1;min-width:0;text-align:center;font-size:10px}.vi3175-bars{height:115px;display:flex;gap:2px;align-items:end;justify-content:center}.vi3175-bars i{display:block;width:40%;max-width:22px;background:var(--v-accent);border-radius:3px 3px 0 0}.vi3175-bars i+ i{background:#7396c2}@media(max-width:850px){.vi3175-grid{grid-template-columns:1fr}} </style>'''
    cur=next((r for r in peers if r['symbol']==code),{})
    stats=d.get('stats',{}).get(code,{}).get(str(years),{})
    left='<h4>Định giá lịch sử · '+str(years)+' năm</h4>'
    if stats:
        left+='<div class="vi3175-meta">WiData · theo phiên đến '+esc(d['asof'])+' · bội số dương</div>'
        for k in ('pe','pb'):
            s=stats.get(k)
            if not s:continue
            left+=band(k,s)
        left+=table(['Chỉ số','Hiện tại','TB','Trung vị','So TB','±1 SD'],[[LABELS[k],fmt(s['current'],k),fmt(s['mean'],k),fmt(s['median'],k),gapfmt(gap(s['current'],s['mean'])),f'{s["mean"]-s["sd"]:.2f} – {s["mean"]+s["sd"]:.2f}'] for k,s in stats.items()])
        left+=table(['Chỉ số','Min','P10','P25','P50','P75','P90','Max'],[[LABELS[k]]+[fmt(s[q],k) for q in ('min','p10','p25','median','p75','p90','max')] for k,s in stats.items()])
    else:
        left+='<div class="vi3175-meta">Chưa có chuỗi WiData theo phiên cho mã này. Dữ liệu lưu trữ theo quý, tách riêng nguồn, không so chéo với thị giá hôm nay.</div>'
        if archives:
            left+=table(['Chỉ số','Nguồn','Kỳ cuối','Số kỳ','TB','Trung vị'],[[LABELS[s['metric']],s['source'],s['period'],f'{s["n"]}/{s["expected"]}',fmt(s['mean'],s['metric']) if s['n']==s['expected'] else '—',fmt(s['median'],s['metric']) if s['n']==s['expected'] else '—'] for s in archives])
        else:left+='<p>Chưa đủ dữ liệu lịch sử. Không nội suy giá trị.</p>'
    annual=d.get('annual',{}).get(code,[])
    if annual:
        annual=sorted(annual,key=lambda r:r['year'])[-7:]
        # Signed values are retained in table; charts use only nonnegative heights.
        scale=max([.01]+[v for r in annual for k in ('roe','roa') if (v:=numeric(r.get(k))) is not None])
        left+='<h4>ROE & ROA theo năm</h4><div class="vi3175-meta">ROE xanh ngọc · ROA xanh lam · WiData ratio_common_year</div><div class="vi3175-annual">'
        for r in annual:
            left+='<div class="vi3175-year"><div class="vi3175-bars">'+''.join(f'<i title="{LABELS[k]} {fmt(r.get(k),k)}" style="height:{100*max(0,numeric(r.get(k)) or 0)/scale:.2f}%"></i>' for k in ('roe','roa'))+'</div>'+str(r['year'])+'</div>'
        left+='</div>'+table(['Năm','ROE','ROA'],[[r['year'],fmt(r.get('roe'),'roe'),fmt(r.get('roa'),'roa')] for r in annual[-3:]])
        if len(annual)>=3 and all(numeric(r.get(k)) is not None for r in annual[-3:] for k in ('roe','roa')) and annual[-1]['year']-annual[-3]['year']==2:
            left+='<div class="vi3175-meta">TB 3 năm tài chính '+str(annual[-3]['year'])+'–'+str(annual[-1]['year'])+': ROE '+fmt(mean(r['roe'] for r in annual[-3:]),'roe')+' · ROA '+fmt(mean(r['roa'] for r in annual[-3:]),'roa')+'</div>'
    right='<h4>So sánh cùng ngành</h4><div class="vi3175-meta">'+esc(peer_label)+' · '+esc(peer_day or 'chưa có ngày')+'</div>'
    if peers:
        ordered=sorted(peers,key=lambda r:(r['symbol']!=code,-(r.get('market_cap') or 0),r['symbol']))
        right+=table(['Mã','Vốn hóa (tỷ)','P/E','P/B','ROE','ROA'],[[r['symbol'],fmt(r.get('market_cap'),'market_cap')]+[fmt(r.get(k),k) for k in METRICS] for r in ordered],code)
        benchmarks={k:group_stats(peers,k) for k in METRICS}
        right+=table(['Chỉ số','TB nhóm','Trung vị','Mẫu hợp lệ','So TB'],[[LABELS[k],fmt(b['mean'],k),fmt(b['median'],k),f'{b["n"]}/{len(peers)}',gapfmt(gap(cur.get(k),b['mean'])) if k in ('pe','pb') else '—'] for k,b in benchmarks.items()])
        right+='<div class="vi3175-meta">TB số học, mỗi mã trọng số bằng nhau, gồm mã đang xem; loại P/E, P/B ≤ 0 và thiếu khỏi mẫu từng chỉ số. ROE/ROA theo kỳ tài chính, không phải định giá theo phiên.</div>'
    else:right+='<p>Chưa có nhóm so sánh cùng ngày.</p>'
    if d and peers and peer_day==d.get('asof'):
        right+='<div class="vi3175-meta">WiData · '+esc(d['financial_period'])+' · 17 mã phân ngành tại ngày truy xuất, GVR đa ngành; RBC thiếu chỉ số.</div>'
    note='Định giá thấp hơn lịch sử hoặc nhóm ngành không tự chứng minh cổ phiếu rẻ.'
    if stats:
        note='P/E '+fmt(stats['pe']['current'])+' và P/B '+fmt(stats['pb']['current'],'pb')+'; chênh lệch so TB '+str(years)+' năm lần lượt '+gapfmt(gap(stats['pe']['current'],stats['pe']['mean']))+' và '+gapfmt(gap(stats['pb']['current'],stats['pb']['mean']))+'. '+note
    if code=='PHR':note+=' EPS TTM có thu nhập bất thường; chưa đủ dữ liệu chuẩn hóa lợi nhuận để tính P/E điều chỉnh.'
    return style+'<div class="vi3175"><h3>Valuation Intelligence · '+esc(code)+' · '+VERSION+'</h3><div class="vi3175-note">'+esc(note)+'</div><div class="vi3175-grid"><div class="vi3175-panel">'+left+'</div><div class="vi3175-panel">'+right+'</div></div><div class="vi3175-meta">'+(esc(d['source'])+' · truy xuất '+esc(d['retrieved'])+' · snapshot, không tự cập nhật. ' if d else '')+'Không thay đổi FA/TA hoặc dữ liệu giá trực tiếp.</div></div>'

def render(st,code,groups,root=R.ROOT,day=None,dark=True,interactive=True):
    code=R.symbol(code);asof=stamp(day) or date.today();d=load_snapshot(root,asof)
    years=st.radio('Khung định giá lịch sử',(1,3,5),index=1,format_func=lambda n:f'{n} năm',horizontal=True,key='valuation3175_years_'+code) if interactive else 3
    peers=d.get('peers',[])
    if not any(r['symbol']==code for r in peers):
        d={};label,peer_day,peers=archive_peers(code,groups,root,asof)
        label+=' · lưu trữ MIN Trading (rổ tham khảo)'
    else:label=d['sector'];peer_day=d['asof']
    archives=[] if d.get('stats',{}).get(code,{}).get(str(years)) else archive_history(code,root,asof,years)
    st.html(render_html(code,years,d,archives,label,peer_day,peers,dark))
    if d and peer_day!=str(asof):st.caption('Lưu ý: định giá WiData là snapshot '+peer_day+', khác ngày giá EOD '+str(asof)+'. Không dùng giá ngày mới để tính chênh lệch với snapshot cũ.')
