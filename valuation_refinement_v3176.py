"""V3.1.7.6 valuation display. No changes to engines or global theme."""
from valuation_intelligence_v3175 import (R, date, numeric, valid, fmt, gap, gapfmt, group_stats, esc, table, band, METRICS, LABELS, stamp, load_snapshot, archive_history, archive_peers)
from statistics import mean
import math

REFERENCE={'PHR','GVR','DPR','TRC','DRI','HRC'}
EXTRA_CSS="""<style>.vi3175-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:10px 0}.vi3175-kpi{background:var(--v-card);border:1px solid var(--v-line);padding:12px;border-radius:8px;min-width:0}.vi3175-kpi b{display:block;font-size:24px;margin:2px 0 8px}.vi3175-kpi small{color:var(--v-muted);display:block;font-size:12px}.vi3175-kpi .cmp{display:flex;justify-content:space-between;gap:6px;border-top:1px solid var(--v-line);padding:5px 0;font-size:12px}.vi3175-kpi .cmp span:last-child{font-weight:600}.vi3175-legend{display:flex;gap:15px;align-items:center;font-size:12px;color:var(--v-muted)}.vi3175-legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px}.vi3175-assess{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:10px 0}.vi3175-assess div{background:var(--v-card);padding:10px;border-radius:7px;font-size:13px}.vi3175-assess b{display:block;color:var(--v-accent);margin-bottom:4px}.vi3175-chart{width:100%;height:auto;display:block}.vi3175-chart text{font-family:Arial,sans-serif}@media(max-width:1100px){.vi3175-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:650px){.vi3175-assess{grid-template-columns:1fr}.vi3175-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}}</style>"""

def select_peers(code,rows,scope,has_snapshot):
    # The six names are a user-approved reference basket, not a claim of identical business models.
    if scope=='peer' and has_snapshot and code in REFERENCE:
        return [r for r in rows if r['symbol'] in REFERENCE]
    return rows

def financial_means(annual):
    rr=sorted(annual,key=lambda r:r['year'])[-3:]
    if len(rr)!=3 or len({r['year'] for r in rr})!=3 or rr[-1]['year']-rr[0]['year']!=2:return {}
    return {k:mean(vals) for k in ('roe','roa') if len(vals:=[v for r in rr if (v:=numeric(r.get(k))) is not None])==3}

def compare_text(k,a,b):
    if k in ('pe','pb'):return gapfmt(gap(a,b))
    a,b=numeric(a),numeric(b)
    return '—' if a is None or b is None else f'{(a-b)*100:+.2f}'.replace('.',',')+' đpt'

def kpis(cur,stats,annual,benchmarks,years,d,peer_day,scope):
    from stock_research_common_v3318f3e1c import enabled as shared_layout
    archived=not d and shared_layout(cur.get('symbol'))
    out='<div class="vi3175-meta">'+esc(('WiData · định giá phiên '+str(peer_day)+' · '+str(d.get('financial_period','')) if d else 'Nguồn lưu trữ MIN Trading · '+str(peer_day or 'chưa có ngày')))+' · đpt = điểm phần trăm</div><div class="vi3175-kpis">'
    def card(label,value,sub,comparisons=()):
        from research_refinement_v3185 import kpi_definition
        explanation=kpi_definition(label)
        if explanation:sub=explanation+' · '+sub
        return '<div class="vi3175-kpi"><small>'+esc(label)+'</small><b>'+esc(value)+'</b><small>'+esc(sub)+'</small>'+''.join('<div class="cmp"><span>'+esc(l)+'</span><span>'+esc(v)+'</span></div>' for l,v in comparisons)+'</div>'
    for k in METRICS:
        hist=stats.get(k,{}).get('mean') if k in ('pe','pb') else annual.get(k)
        # Never compare archived history and current peers across incompatible sources.
        val=cur.get(k); b=benchmarks[k]['mean'];med=benchmarks[k]['median']
        hlabel=f'TB {years} năm' if k in ('pe','pb') else 'TB 3 năm tài chính'
        slabel='TB nhóm tham chiếu' if scope=='peer' and d else ('TB ngành' if d else 'TB rổ lưu trữ')
        out+=card(LABELS[k]+(' TTM' if k!='pb' else ''),fmt(val,k),('Snapshot lưu trữ · '+str(peer_day or 'chưa rõ ngày') if archived else 'Theo phiên') if k in ('pe','pb') else (str(d.get('financial_period')) if d else 'Kỳ theo nguồn lưu trữ'),[(hlabel,fmt(hist,k)+' · '+compare_text(k,val,hist)),(slabel,fmt(b,k)+' · '+compare_text(k,val,b)),('Trung vị ngành' if d and scope=='all' else 'Trung vị nhóm',fmt(med,k))])
    def extra(k,div,unit,dec):
        v=numeric(cur.get(k));return '—' if v is None else f'{v/div:,.{dec}f}'.translate(str.maketrans(',.','.,'))+' '+unit
    for label,k,div,unit,dec in [('EPS TTM','eps',1,'đ',0),('BVPS','bvps',1,'đ',0),('Vốn hóa','market_cap',1e9,'tỷ',0),('CP lưu hành','shares',1e6,'triệu',1)]:
        out+=card(label,extra(k,div,unit,dec),('Snapshot lưu trữ' if archived else 'Theo phiên')+' · '+str(peer_day or '—'))
    return out+'</div>'

def annual_chart(rows,dark):
    # Signed axis; missing observations remain blank, not zero.
    rows=sorted(rows,key=lambda r:r['year']);vals=[v*100 for r in rows for k in ('roe','roa') if (v:=numeric(r.get(k))) is not None]
    lo=min(0,min(vals,default=0));hi=max(0,max(vals,default=0));step=max(5,math.ceil((hi-lo)/5/5)*5);lo=math.floor(lo/step)*step;hi=max(lo+step,math.ceil(hi/step)*step)
    W=680;H=240;L=48;Rr=12;T=22;B=34;w=W-L-Rr;h=H-T-B
    def y(v):return T+(hi-v)/(hi-lo)*h
    fg='#A7B5C9' if dark else '#65717D';grid='#344353' if dark else '#DCE4E1';colors=('#77C8BA','#7396C2') if dark else ('#00875A','#2458A5')
    svg=[f'<svg class="vi3175-chart" viewBox="0 0 {W} {H}" role="img" aria-label="ROE ROA theo năm">']
    for t in range(int(lo),int(hi)+1,int(step)):
        svg.append(f'<line x1="{L}" x2="{W-Rr}" y1="{y(t):.2f}" y2="{y(t):.2f}" stroke="{grid}"/><text x="{L-7}" y="{y(t)+4:.2f}" text-anchor="end" font-size="12" fill="{fg}">{t}%</text>')
    for i,r in enumerate(rows):
        cx=L+w*(i+.5)/len(rows);bw=min(25,w/len(rows)/3)
        for j,k in enumerate(('roe','roa')):
            v=numeric(r.get(k));x=cx+(j-.5)*bw*1.15
            if v is None:continue
            v*=100;yy=y(v);zero=y(0)
            svg.append(f'<rect x="{x-bw/2:.2f}" y="{min(yy,zero):.2f}" width="{bw:.2f}" height="{abs(yy-zero):.2f}" rx="2" fill="{colors[j]}"><title>{LABELS[k]} {v:.2f}%</title></rect><text x="{x:.2f}" y="{yy-5 if v>=0 else yy+13:.2f}" text-anchor="middle" font-size="10" fill="{fg}">{v:.1f}%</text>')
        svg.append(f'<text x="{cx:.2f}" y="{H-10}" text-anchor="middle" font-size="12" fill="{fg}">{int(r["year"])}</text>')
    return '<h4>ROE &amp; ROA theo năm</h4>'+''.join(svg)+'</svg><div class="vi3175-legend"><span><i style="background:'+colors[0]+'"></i>ROE</span><span><i style="background:'+colors[1]+'"></i>ROA</span></div><div class="vi3175-meta">WiData · ratio_common_year · năm tài chính, không phải TTM.</div>'

def assessment(code,years,stats,cur,benchmarks,scope,has_snapshot):
    parts=[]
    for k in ('pe','pb'):
        s=stats.get(k)
        if s:parts.append(f'{LABELS[k]} phân vị {s["percentile"]:.2f}% ({years} năm), '+gapfmt(gap(s['current'],s['mean']))+' so TB')
    hist='; '.join(parts) if parts else 'Chưa đủ chuỗi định giá theo phiên cùng nguồn.'
    comp=[]
    for k in METRICS:
        b=benchmarks[k]['mean'];a=cur.get(k);v=compare_text(k,a,b)
        if v!='—':comp.append(LABELS[k]+' '+v)
    group=('Nhóm tham chiếu' if scope=='peer' and has_snapshot else 'Toàn ngành' if has_snapshot else 'Rổ lưu trữ')
    quality='Định giá thấp không tự chứng minh cổ phiếu rẻ.'
    if code=='PHR':quality+=' EPS TTM có thu nhập bất thường; chưa đủ dữ liệu chuẩn hóa để tính P/E điều chỉnh.'
    return '<div class="vi3175-assess">'+''.join('<div><b>'+esc(t)+'</b>'+esc(v)+'</div>' for t,v in [('So với lịch sử',hist),('So với '+group.lower(),'; '.join(comp) if comp else 'Chưa đủ dữ liệu cùng nguồn.'),('Chất lượng định giá',quality)])+'</div>'

def render_html(code,years,d,archives,peer_label,peer_day,peers,dark,scope="all"):
    from statistics import mean
    # Use the existing site palette, never alter global CSS. Local variables only.
    p={'panel':'#1A242F','card':'#243141','line':'#344353','txt':'#E6EDF5','muted':'#A7B5C9','accent':'#77C8BA','red':'#FF8290'} if dark else {'panel':'#FFFFFF','card':'#F0F5F3','line':'#DCE4E1','txt':'#101820','muted':'#65717D','accent':'#00804B','red':'#D71920'}
    style='<style>.vi3175{'+''.join('--v-'+k+':'+v+';' for k,v in p.items())+'''color:var(--v-txt);font-size:14px;line-height:1.5}.vi3175 *{box-sizing:border-box}.vi3175 h3,.vi3175 h4{margin:0 0 8px;color:var(--v-txt)}.vi3175-grid{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);gap:12px}.vi3175-panel{background:var(--v-panel);border:1px solid var(--v-line);border-radius:10px;padding:14px;min-width:0}.vi3175-meta{color:var(--v-muted);font-size:12px}.vi3175-band{background:var(--v-card);border-radius:7px;padding:12px;margin:8px 0}.vi3175-band .vi3175-meta{display:block}.vi3175-track{position:relative;background:var(--v-line);height:8px;border-radius:6px;margin:18px 4px 10px}.vi3175-track i,.vi3175-track em,.vi3175-track strong{position:absolute;display:block}.vi3175-track i{height:8px;background:var(--v-accent);opacity:.65}.vi3175-track em{height:22px;top:-7px;border-left:2px solid var(--v-txt)}.vi3175-track strong{height:26px;top:-9px;border-left:3px solid var(--v-red)}.vi3175-range{display:flex;justify-content:space-between;font-size:12px;color:var(--v-muted)}.vi3175-scroll{overflow-x:auto}.vi3175 table{width:100%;border-collapse:collapse;font-size:12px;font-variant-numeric:tabular-nums;margin:8px 0}.vi3175 th,.vi3175 td{padding:7px 6px;text-align:right;border-bottom:1px solid var(--v-line);white-space:nowrap}.vi3175 th:first-child,.vi3175 td:first-child{text-align:left}.vi3175 th{background:var(--v-card);color:var(--v-muted)}.vi3175-selected td{background:var(--v-card);color:var(--v-accent);font-weight:700}.vi3175-note{border-left:3px solid var(--v-accent);padding:8px 12px;margin:10px 0;background:var(--v-card)}.vi3175-annual{display:flex;gap:8px;align-items:end;height:154px;margin:10px 0}.vi3175-year{flex:1;min-width:0;text-align:center;font-size:10px}.vi3175-bars{height:115px;display:flex;gap:2px;align-items:end;justify-content:center}.vi3175-bars i{display:block;width:40%;max-width:22px;background:var(--v-accent);border-radius:3px 3px 0 0}.vi3175-bars i+ i{background:#7396c2}@media(max-width:850px){.vi3175-grid{grid-template-columns:1fr}} </style>'''
    cur=next((r for r in peers if r['symbol']==code),{})
    stats=d.get('stats',{}).get(code,{}).get(str(years),{})
    full=peers
    peers=select_peers(code,full,scope, bool(d))
    annual=sorted(d.get('annual',{}).get(code,[]),key=lambda r:r['year'])[-7:]
    benchmarks={k:group_stats(peers,k) for k in METRICS}
    annual_means=financial_means(annual)
    top=kpis(cur,stats,annual_means,{k:group_stats(full,k) for k in METRICS},years,d,peer_day,"all")
    from compact_research_v3177 import VALUATION_CSS, annual_chart_html
    style+=EXTRA_CSS+VALUATION_CSS
    left='<h4>Định giá lịch sử · '+str(years)+' năm</h4>'
    if stats:
        left+='<div class="vi3175-meta">WiData · theo phiên đến '+esc(d['asof'])+' · bội số dương</div>'
        for k in ('pe','pb'):
            s=stats.get(k)
            if not s:continue
            left+=band(k,s)
        left+=table(['Chỉ số','Hiện tại','TB','Trung vị','So TB','±1 SD'],[[LABELS[k],fmt(s['current'],k),fmt(s['mean'],k),fmt(s['median'],k),gapfmt(gap(s['current'],s['mean'])),f'{s["mean"]-s["sd"]:.2f} – {s["mean"]+s["sd"]:.2f}'] for k,s in stats.items()])
        from research_ui_v3197 import valuation_details
        left+=valuation_details(table(['Chỉ số','Min','P10','P25','P50','P75','P90','Max'],[[LABELS[k]]+[fmt(s[q],k) for q in ('min','p10','p25','median','p75','p90','max')] for k,s in stats.items()])) if code=="PHR" else table(['Chỉ số','Min','P10','P25','P50','P75','P90','Max'],[[LABELS[k]]+[fmt(s[q],k) for q in ('min','p10','p25','median','p75','p90','max')] for k,s in stats.items()])
    else:
        left+='<div class="vi3175-meta">Chưa có chuỗi WiData theo phiên cho mã này. Dữ liệu lưu trữ theo quý, tách riêng nguồn, không so chéo với thị giá hôm nay.</div>'
        if archives:
            left+=table(['Chỉ số','Nguồn','Kỳ cuối','Số kỳ','TB','Trung vị'],[[LABELS[s['metric']],s['source'],s['period'],f'{s["n"]}/{s["expected"]}',fmt(s['mean'],s['metric']) if s['n']==s['expected'] else '—',fmt(s['median'],s['metric']) if s['n']==s['expected'] else '—'] for s in archives])
        else:left+='<p>Chưa đủ dữ liệu lịch sử. Không nội suy giá trị.</p>'
    annual_panel=""; annual_row=""; annual_table_start=None
    if annual:
        if code=="PHR":
            annual_panel='<div class="min3180-annual">' + annual_chart_html(annual,dark) + '</div>' if scope=='peer' and len(peers)<=6 else annual_chart_html(annual,dark)
            annual_table_start=len(left)
            left+='<h4>ROE &amp; ROA · 3 năm tài chính gần nhất</h4>'
        else:
            left+=annual_chart_html(annual,dark)
        left+=table(['Năm','ROE','ROA'],[[r['year'],fmt(r.get('roe'),'roe'),fmt(r.get('roa'),'roa')] for r in annual[-3:]])
        if annual_means:
            left+='<div class="vi3175-meta">TB 3 năm tài chính '+str(annual[-3]['year'])+'–'+str(annual[-1]['year'])+': ROE '+fmt(annual_means.get('roe'),'roe')+' · ROA '+fmt(annual_means.get('roa'),'roa')+'</div>'
    if annual_table_start is not None:
        annual_row='<div class="vi3175-grid v3188-annual-grid"><div class="vi3175-panel">'+left[annual_table_start:]+'</div><div class="vi3175-panel">'+annual_panel+'</div></div>'
        left=left[:annual_table_start];annual_panel=""
    right='<h4>'+('So sánh định giá · Nhóm tham chiếu' if scope=='peer' and d else 'So sánh định giá cùng ngành')+'</h4><div class="vi3175-meta">'+esc(peer_label)+' · '+esc(peer_day or 'chưa có ngày')+'</div>'
    if peers:
        ordered=sorted(peers,key=lambda r:(r['symbol']!=code,-(r.get('market_cap') or 0),r['symbol']))
        right+=table(['Mã','Vốn hóa (tỷ)','P/E','P/B','ROE','ROA'],[[r['symbol'],fmt(r.get('market_cap'),'market_cap')]+[fmt(r.get(k),k) for k in METRICS] for r in ordered],code)
        benchmarks={k:group_stats(peers,k) for k in METRICS}
        right+=table(['Chỉ số','TB nhóm','Trung vị','Mẫu hợp lệ','So TB'],[[LABELS[k],fmt(b['mean'],k),fmt(b['median'],k),f'{b["n"]}/{len(peers)}',compare_text(k,cur.get(k),b['mean'])] for k,b in benchmarks.items()])
        right+='<div class="vi3175-meta">KPI phía trên luôn so với toàn ngành (nếu có WiData); bảng này theo phạm vi được chọn. TB số học, mỗi mã trọng số bằng nhau, gồm mã đang xem; loại P/E, P/B ≤ 0 và thiếu khỏi mẫu từng chỉ số. ROE/ROA theo kỳ tài chính, không phải định giá theo phiên.</div>'
    else:right+='<p>Chưa có nhóm so sánh cùng ngày.</p>'
    if d and peers and peer_day==d.get('asof'):
        right+='<div class="vi3175-meta">WiData · '+esc(d['financial_period'])+' · Phạm vi toàn ngành: '+str(len(full))+' mã theo phân ngành tại ngày truy xuất; GVR đa ngành; RBC thiếu chỉ số.</div>'
    right+=annual_panel
    note=assessment(code,years,stats,cur,{k:group_stats(full,k) for k in METRICS},"all",bool(d))
    html=style+'<div class="vi3175"><h3 id="min3177-valuation-panel" style="scroll-margin-top:120px">03 · Định giá &amp; hiệu quả sinh lời · '+esc(code)+' · V3.1.7.7</h3>'+top+note+'<div class="vi3175-grid"><div class="vi3175-panel">'+left+'</div><div class="vi3175-panel">'+right+'</div></div>'+annual_row+'<div class="vi3175-meta">'+(esc(d['source'])+' · truy xuất '+esc(d['retrieved'])+' · snapshot, không tự cập nhật. ' if d else '')+'Không thay đổi FA/TA hoặc dữ liệu giá trực tiếp. Nền định giá V3.1.7.6.</div></div>'

    from stock_research_common_v3318f3e1c import enabled
    if enabled(code) and not stats:
        # Stack short archived history above the peer table; no large empty half-column.
        html=html.replace('<div class="vi3175">','<div class="vi3175 min-e1c-archive">',1)
        html+='<style>.min-e1c-archive .vi3175-grid{grid-template-columns:minmax(0,1fr)}</style>'
    if code=='PHR':
        from emerald_research_v3179 import valuation_html
        from research_final_v3188 import CSS as refine_css
        from research_design_v3180 import CSS as final_css
        html=valuation_html(html.replace(" · V3.1.7.7</h3>","</h3>",1),dark)+final_css+refine_css
    if code=="PHR":
        from research_ui_v3197 import VALUATION_CSS
        html += VALUATION_CSS
    return html

def render(st,code,groups,root=R.ROOT,day=None,dark=True,interactive=True):
    code=R.symbol(code);asof=stamp(day) or date.today();d=load_snapshot(root,asof)
    peers=d.get('peers',[])
    if not any(r['symbol']==code for r in peers):
        d={};label,peer_day,peers=archive_peers(code,groups,root,asof)
        label+=' · lưu trữ MIN Trading (rổ tham khảo)'
    else:label=d['sector'];peer_day=d['asof']
    # Native Streamlit controls on one row; fallback for noninteractive test adapters.
    has_scope=bool(d and code in REFERENCE)
    year_ui=scope_ui=st
    if interactive and has_scope and hasattr(st,'columns'):
        year_ui,scope_ui=st.columns(2)
    years=year_ui.radio('Khung định giá lịch sử',(1,3,5),index=1,format_func=lambda n:f'{n} năm',horizontal=True,key='valuation3175_years_'+code) if interactive else 3
    scope='all'
    if has_scope:
        scope=scope_ui.radio('Phạm vi so sánh',('peer','all'),index=0,format_func=lambda v:'Nhóm tham chiếu (6)' if v=='peer' else f'Toàn ngành ({len(peers)})',horizontal=True,key='valuation3176_scope_'+code) if interactive else 'peer'

    archives=[] if d.get('stats',{}).get(code,{}).get(str(years)) else archive_history(code,root,asof,years)
    st.html(render_html(code,years,d,archives,label,peer_day,peers,dark,scope))
    from research_glossary_v3181 import show_glossary
    show_glossary(st,'valuation')
    if d and peer_day!=str(asof):st.caption('Lưu ý: định giá WiData là snapshot '+peer_day+', khác ngày giá EOD '+str(asof)+'. Không dùng giá ngày mới để tính chênh lệch với snapshot cũ.')
