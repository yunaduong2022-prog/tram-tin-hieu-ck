"""Read-only compact presentation, scoped to research HTML; no engine imports."""
from html import escape
import math,re

CSS='''<style>
.phr-research .grid,.phr-research .two{gap:7px}
.phr-research section:not(.min322-head){padding:9px;margin:5px 0}
.phr-research .tile,.phr-research .sub{padding:8px 10px!important}
.phr-research .sectiontitle{margin-bottom:7px}.phr-research h3{margin-bottom:4px}
.phr-research p{margin:4px 0;line-height:1.45}.phr-research .fact{padding:4px 0}
.phr-research td,.phr-research th{padding:5px 7px;line-height:1.4}
.phr-research .note{padding:6px 9px;margin-top:7px}
.phr-research .big,.phr-research .metric{line-height:1.25}
#phr-snapshot-top{padding:9px!important}
body:has(#min3177-valuation-panel:target) nav.min311-nav a[href="#min311-valuation"]{background:var(--phr-card);color:var(--phr-accent)!important;box-shadow:inset 0 -2px var(--phr-accent)}
#phr-snapshot-top .min322-head{padding:8px 10px!important;margin:0 0 7px!important}
#phr-snapshot-top .min322-brand{margin-bottom:2px}
#phr-snapshot-top .min322-metrics{margin:3px 0}
#phr-snapshot-top .tile .desc{display:block;line-height:1.35;margin-top:2px}
#phr-snapshot-minbusiness>.g3>.sub:nth-child(1) .eyebrow{color:var(--phr-green);font-weight:700}
#phr-snapshot-minbusiness>.g3>.sub:nth-child(2) .eyebrow{color:var(--phr-blue);font-weight:700}
#phr-snapshot-minbusiness>.g3>.sub:nth-child(3) .eyebrow{color:var(--phr-gold);font-weight:700}
#phr-snapshot-minbusiness>.g3 h3{margin-top:3px!important}
#phr-snapshot-minbusiness .biz-positive{color:var(--phr-green);font-weight:700}
#phr-snapshot-minbusiness .biz-watch{color:var(--phr-gold);font-weight:700}
#phr-snapshot-minbusiness .biz-blue{color:var(--phr-blue);font-weight:700}
#phr-snapshot-minbusiness .biz-risk{color:var(--phr-red);font-weight:650}
#phr-snapshot-minbusiness td:first-child{font-weight:650}
#phr-snapshot-minbusiness tbody tr:nth-child(even){background:color-mix(in srgb,var(--phr-card) 50%,transparent)}
#phr-snapshot-minbusiness>.tbl td:nth-child(2){text-align:left}
#phr-snapshot-minbusiness>.tbl th:nth-child(2){text-align:left}
#phr-snapshot-minbusiness>.sub>.g3>.sub{background:transparent;border:0;padding:3px 5px!important}
#phr-snapshot-minbusiness .land-split{height:8px;display:flex;overflow:hidden;border-radius:4px;margin:5px 0}
#phr-snapshot-minbusiness .land-split span:first-child{background:var(--phr-green);width:33.333%}
#phr-snapshot-minbusiness .land-split span:last-child{background:var(--phr-blue);width:66.667%}
@media(min-width:900px){#phr-snapshot-top .min322-head{display:grid;grid-template-columns:minmax(0,1fr) minmax(120px,24%);column-gap:12px;align-items:center}#phr-snapshot-top .min322-brand,#phr-snapshot-top .min322-id,#phr-snapshot-top .min322-head>.min322-note{grid-column:1}#phr-snapshot-top .min322-metrics{grid-column:2;grid-row:1 / span 3;align-self:center}#phr-snapshot-top .min322-ma{grid-column:1/-1}}
</style>'''

VALUATION_CSS='''<style>
.vi3175 .vi3175-grid{align-items:start;gap:8px}
.vi3175 .vi3175-panel{padding:10px;align-self:start}
.vi3175 .vi3175-kpis{gap:7px;margin:6px 0;grid-template-columns:repeat(4,minmax(0,1fr))}
.vi3175 .vi3175-kpi{padding:7px 9px}.vi3175 .vi3175-kpi b{font-size:21px;margin:1px 0 3px;line-height:1.25}
.vi3175 .vi3175-kpi .cmp{padding:3px 0;font-size:12px;flex-wrap:wrap}
.vi3175 .vi3175-kpi:nth-child(n+5) b{font-size:18px}
.vi3175 .vi3175-assess{gap:7px;margin:6px 0}.vi3175 .vi3175-assess div{padding:7px 9px;line-height:1.4}
.vi3175 .vi3175-band{padding:8px;margin:5px 0}.vi3175 .vi3175-track{margin:14px 4px 8px}
.vi3175 table{margin:5px 0}.vi3175 th,.vi3175 td{padding:5px 5px}.vi3175 h3,.vi3175 h4{margin-bottom:5px}
.vi3175 .v77-chart-scroll{overflow-x:auto;padding:2px 0 0}
.vi3175 .v77-chart{position:relative;min-width:430px;height:192px;margin:5px 5px 0 39px}
.vi3175 .v77-plot{position:absolute;inset:15px 0 26px 0}
.vi3175 .v77-gridline{position:absolute;left:0;right:0;border-top:1px solid var(--v-line)}
.vi3175 .v77-gridline span{position:absolute;right:100%;padding-right:5px;top:-8px;font-size:11px;color:var(--v-muted)}
.vi3175 .v77-groups{position:absolute;inset:0;display:flex}
.vi3175 .v77-group{flex:1;position:relative;min-width:0}
.vi3175 .v77-bar{position:absolute;width:27%;max-width:25px;transform:translateX(-50%);border-radius:2px;min-height:1px}
.vi3175 .v77-label{position:absolute;transform:translateX(-50%);font-size:10px;white-space:nowrap;color:var(--v-txt)}
.vi3175 .v77-year{position:absolute;top:100%;width:100%;text-align:center;font-size:11px;padding-top:5px;color:var(--v-muted)}
@media(max-width:1100px){.vi3175 .vi3175-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:650px){.vi3175 .vi3175-assess{grid-template-columns:1fr}}
</style>'''

def replace_once(s,a,b):
    if s.count(a)!=1:raise ValueError('Compact source anchor mismatch: '+a[:90])
    return s.replace(a,b,1)

def business_html(s):
    # Highlight exact existing text only; retain every fact, caveat and source link.
    for a,c in [('Tiền thuê đất tăng','biz-watch'),('32,85%','biz-positive'),('3.550 tỷ','biz-watch'),('không phải số dư chắc chắn còn phải thu','biz-risk'),('~15.000 ha','biz-blue'),('~5.000 ha','biz-positive'),('~10.000 ha','biz-blue'),('Thỏa thuận điều chỉnh bồi thường','biz-watch'),('Bàn giao đất theo tiến độ','biz-positive'),('Phát triển dự án mới','biz-blue'),('Kỳ vọng doanh thu từ 2027 (FPTS)','biz-watch')]:
        # The same numbers may occur in later source notes; highlight only the first occurrence.
        if a not in s:raise ValueError('Business source anchor mismatch: '+a)
        s=s.replace(a,f'<span class="{c}">{a}</span>',1)
    a='</div></div><p class="mini">Kế hoạch nhiều mục đích'
    s=replace_once(s,a,'</div></div><div class="land-split" role="img" aria-label="Duy trì khoảng một phần ba, dự kiến chuyển đổi khoảng hai phần ba"><span></span><span></span></div><p class="mini">Kế hoạch nhiều mục đích')
    return s

def summary_html(s,d):
    # Snapshot date is explicitly shown; no substitution into live price or FA inputs.
    s=s.replace('href="#phr-snapshot-minvalue"','href="#min3177-valuation-panel"')
    if not d:return s
    r=next((r for r in d.get('peers',[]) if r.get('symbol')=='PHR'),None)
    if not r or any(r.get(k) is None for k in ('pe','pb','market_cap','roe')):return s
    from valuation_intelligence_v3175 import fmt
    day=str(d['asof']);display=day[8:10]+'/'+day[5:7]+'/'+day[:4]
    s=replace_once(s,'<span class="big">6,11x</span>','<span class="big">'+fmt(r['pe'],'pe')+'</span>')
    s=replace_once(s,'P/E TTM · P/B 1,38x','P/E TTM · P/B '+fmt(r['pb'],'pb')+' · '+display)
    s=replace_once(s,'<span class="big">6.732 tỷ</span>','<span class="big">'+f'{r["market_cap"]/1e9:,.0f}'.replace(',','.')+' tỷ</span>')
    # Source summary is passed before premium_summary's legacy text substitution.
    s=replace_once(s,'Vốn hóa · ROE TTM 24,15%','Vốn hóa '+display+' · ROE TTM '+fmt(r['roe'],'roe'))
    s=s.replace('Định giá tham khảo, chưa đối chiếu đầy đủ với nguồn FA.','Định giá WiData '+display+'; BCTC/nghiên cứu lưu trữ 16/12. Không ghi đè FA.')
    # valuation cards must jump to the new visible valuation block, not hidden audit markup.
    return s

def annual_chart_html(rows,dark):
    # HTML div chart rather than inline SVG, which did not survive the deployed st.html rendering.
    from valuation_intelligence_v3175 import numeric
    rows=sorted(rows,key=lambda r:r['year']);vals=[v*100 for r in rows for k in ('roe','roa') if (v:=numeric(r.get(k))) is not None]
    if not vals:return '<h4>ROE &amp; ROA theo năm</h4><p>Chưa có dữ liệu.</p>'
    lo=min(0,min(vals));hi=max(0,max(vals));step=max(5,math.ceil((hi-lo)/25)*5);lo=math.floor(lo/step)*step;hi=max(lo+step,math.ceil(hi/step)*step)
    if hi==max(vals):hi+=step
    pos=lambda v:(v-lo)/(hi-lo)*100
    colors=('#77C8BA','#7396C2') if dark else ('#00875A','#2458A5')
    out=['<h4>ROE &amp; ROA theo năm</h4><div class="v77-chart-scroll"><div class="v77-chart" role="img" aria-label="ROE ROA theo năm, đơn vị phần trăm"><div class="v77-plot">']
    for t in range(int(lo),int(hi)+1,int(step)):
        out.append(f'<div class="v77-gridline" style="bottom:{pos(t):.4f}%"><span>{t}%</span></div>')
    out.append('<div class="v77-groups">')
    for r in rows:
        out.append('<div class="v77-group">')
        for j,k in enumerate(('roe','roa')):
            v=numeric(r.get(k))
            if v is None:continue
            v*=100;x=32+36*j; bottom=min(pos(v),pos(0));height=abs(pos(v)-pos(0));label=f'{v:.1f}%'.replace('.',',')
            out.append(f'<div class="v77-bar" title="{k.upper()} {label}" style="left:{x}%;bottom:{bottom:.4f}%;height:{height:.4f}%;background:{colors[j]}"></div><span class="v77-label" style="left:{x}%;bottom:{pos(v):.4f}%;'+('margin-bottom:3px' if v>=0 else 'transform:translate(-50%,110%)')+f'">{label}</span>')
        out.append(f'<span class="v77-year">{int(r["year"])}</span></div>')
    out.append('</div></div></div></div><div class="vi3175-legend"><span><i style="background:'+colors[0]+'"></i>ROE</span><span><i style="background:'+colors[1]+'"></i>ROA</span></div><div class="vi3175-meta">WiData · ratio_common_year · năm tài chính, không phải TTM.</div>')
    return ''.join(out)
