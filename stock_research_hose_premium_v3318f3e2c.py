"""Shared HOSE presentation. Reads existing approved data only; no engine writes."""
from datetime import date
from decimal import Decimal, InvalidOperation
from html import escape


def num(v):
    if isinstance(v,bool):return None
    try:
        n=Decimal(str(v))
        return n if n.is_finite() else None
    except (InvalidOperation,ValueError,TypeError):return None


def fmt(v,dec=1):
    n=num(v)
    return '—' if n is None else f'{n:,.{dec}f}'.translate(str.maketrans(',.','.,'))


def dated(v,asof):
    try:return date.fromisoformat(str(v))<=asof
    except (ValueError,TypeError):return False


def build_cards(code,finance,profile,sector,broker,risks,asof):
    # Data is the same accepted in-memory R2 result used by the full dashboard.
    # A single latest quarter is used; do not backfill an omitted metric from a different quarter.
    d={};q=None;stamp='';release=''
    if finance is not None:
        series,m=finance
        if m.get('symbol')==code and dated(m.get('latest_public_date'),asof):
            d=series;qs=sorted(set(d.get('revenue',{})) & set(d.get('parent_profit',{})))
            q=qs[-1] if qs else None;stamp=str(m['latest_public_date']);release=str(m.get('release',''))[:12]
    period=f'Q{q[1]}/{q[0]}' if q else 'Chưa có kỳ R2 đủ điều kiện'
    def v(k):return num(d.get(k,{}).get(q)) if q else None
    def ratio(k,base):
        a,b=v(k),v(base)
        return a/b*100 if a is not None and b is not None and b>0 else None
    def bn(k):return fmt(v(k))+' tỷ' if v(k) is not None else '—'
    def pc(n):return fmt(n)+'%' if n is not None else '—'
    prior=num(d.get('parent_profit',{}).get((q[0]-1,q[1]))) if q else None
    profit=v('parent_profit');yoy=(profit/prior-1)*100 if profit is not None and prior is not None and prior>0 else None
    detail=period+' · LNST cổ đông mẹ'+(' · YoY '+('+' if yoy>0 else '')+pc(yoy) if yoy is not None else '')
    cards=[('Kết quả kinh doanh',bn('parent_profit'),detail,'finance'),
           ('Chất lượng lợi nhuận',pc(ratio('gross_profit','revenue')),period+' · biên gộp'+(' · LN khác/LNTT '+pc(ratio('other_profit','pretax_profit')) if ratio('other_profit','pretax_profit') is not None else '')+' · không đồng nghĩa lãi cốt lõi','finance')]
    s=next((r for r in sector if dated(r.get('published'),asof) and num(r.get('value')) is not None),None)
    cards.append(('Động lực kinh doanh',fmt(s['value'],2) if s else '—',f"{s['metric']} · {s['period']} · {s['source']} · {s['published']}" if s else 'Chưa có chỉ tiêu doanh nghiệp đủ nguồn','overview'))
    cards.append(('Dòng tiền & tài sản',bn('cfo'),period+' · tiền thuần từ HĐKD','finance'))
    valuation=profile.get('valuation',{}) or {};vd=profile.get('valuation_date','')
    pe=num(valuation.get('P/E')) if dated(vd,asof) else None
    pb=num(valuation.get('P/B')) if dated(vd,asof) else None
    cards.append(('Định giá',fmt(pe,2)+'x' if pe is not None and pe>0 else '—',('P/B '+fmt(pb,2)+'x · ' if pb is not None and pb>0 else '')+('Hồ sơ lưu trữ · '+vd if dated(vd,asof) else 'Chưa có snapshot định giá có ngày'),'valuation'))
    rows=broker.get('rows',[]) if broker else [];targets=[num(r.get('target_vnd')) for r in rows];targets=[t for t in targets if t is not None and t>0]
    target='—' if not targets else fmt(min(targets),0)+(('–'+fmt(max(targets),0)) if len(targets)>1 else '')+' đ'
    cards.append(('Góc nhìn CTCK',target,f'{len(targets)} báo cáo có mục tiêu · '+('mẫu đã đối chiếu, không đồng thuận toàn thị trường' if targets else 'chưa có mẫu đã đối chiếu'),'broker'))
    cards.append(('Rủi ro theo dõi',str(len(risks))+' nhóm' if risks else '—','Khung định tính theo ngành · không xếp mức độ','thesis'))
    cards.append(('Quy mô & hiệu quả',bn('assets'),period+' · tổng tài sản cuối kỳ · VCSH '+bn('equity'),'finance'))
    return cards,period,stamp,release


def summary_html(code,name,cards,period,stamp,release,thesis,dark=True):
    from financial_premium_v3318f1b import COLORS
    p=COLORS[bool(dark)]
    tiles=[]
    tones=("green","gold","blue","green","text","blue","gold","text")
    for i,(label,value,note,anchor) in enumerate(cards):
        # Navigation uses existing anchors; no duplicate IDs or widget keys.
        tone=p[tones[i%len(tones)]] if value != "—" else p["muted"]
        tiles.append(f"<a class='min-e2c-card' href='#min311-{escape(anchor,quote=True)}'><small>{escape(label)}</small><b style='color:{tone}'>{escape(value)}</b><span>{escape(note)}</span></a>")
    src=('Vietcap · R2 · '+period+' · ngày công bố gần nhất '+stamp+' · release '+release+' · kiểm tra nội bộ, chưa đối chiếu toàn bộ BCTC; không dùng tính FA/định giá/backtest.') if stamp else 'Chưa có bộ R2 đủ điều kiện; ô tài chính để trống. Xem dữ liệu nguồn cũ ở mục Tài chính nếu có.'
    css=f'''<style>.min-e2c-summary{{border:1px solid {p['line']};background:{p['panel']};border-radius:10px;padding:12px;color:{p['text']}}}.min-e2c-summary .min-e2c-head{{background:{p['gradient']};border-left:3px solid {p['accent']};border-radius:7px;padding:10px 12px;font-weight:750;color:{p['gold']}}}.min-e2c-summary .min-e2c-grid{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin:10px 0}}.min-e2c-summary .min-e2c-card{{display:flex;flex-direction:column;gap:5px;padding:10px 12px;min-width:0;background:{'linear-gradient(120deg,#23403F,#243141)' if dark else 'linear-gradient(120deg,#E1F0E8,#F0F5F3)'};border:1px solid {p['line']};border-radius:8px;color:{p['text']}!important;text-decoration:none!important;overflow-wrap:anywhere}}.min-e2c-summary .min-e2c-card:hover{{border-color:{p['accent']}}}.min-e2c-summary .min-e2c-card small,.min-e2c-summary .min-e2c-card span,.min-e2c-summary .min-e2c-source{{font-size:12px;color:{p['muted']};line-height:1.45}}.min-e2c-summary .min-e2c-card b{{font-size:22px;font-variant-numeric:tabular-nums;line-height:1.3}}.min-e2c-summary .min-e2c-thesis{{border-left:3px solid {p['accent']};background:{p['card']};border-radius:6px;padding:10px 12px;line-height:1.55;overflow-wrap:anywhere}}@media(max-width:1000px){{.min-e2c-summary .min-e2c-grid{{grid-template-columns:repeat(2,minmax(0,1fr))}}}}@media(max-width:480px){{.min-e2c-summary .min-e2c-grid{{grid-template-columns:1fr}}}}</style>'''
    return css+f'<section class="min-e2c-summary"><div class="min-e2c-head">{escape(code)} · {escape(name)} · Tổng quan doanh nghiệp</div><div class="min-e2c-source">{escape(src)}</div><div class="min-e2c-grid">'+''.join(tiles)+'</div><div class="min-e2c-thesis"><b>Luận điểm nhanh · nguồn nghiên cứu</b><div>'+escape(thesis)+'</div></div></section>'


def render(st,code,finance,profile,groups,root,asof,price,day,dark=True):
    from research_publish_v3055 import saved_notes
    from research_broker_v305 import snapshot
    from stock_research_dashboard_v3064 import sector_rows,sector_key
    from stock_research_hose_v3318f3e2 import sector_risks
    notes={};sector=[];risks=();broker={}
    try:notes,_=saved_notes(code,root,asof)
    except (OSError,ValueError,TypeError,KeyError):pass
    try:sector=sector_rows(code,root,asof,sector_key(code,groups))
    except (OSError,ValueError,TypeError,KeyError):pass
    try:risks=sector_risks(code,groups)
    except (OSError,ValueError,TypeError,KeyError):pass
    try:broker=snapshot(notes.get('targets',[]),price,day,asof)
    except (OSError,ValueError,TypeError,KeyError):pass
    approved=[r for r in notes.get('thesis',[]) if dated(r.get('date'),asof) and r.get('text')]
    if approved:
        r=max(approved,key=lambda r:r['date']);thesis=str(r['text'])+' · '+str(r['source'])+' · '+str(r['date'])
    else:thesis=None
    cards,period,stamp,release=build_cards(code,finance,profile,sector,broker,risks,asof)
    if thesis is None:
        facts=[]
        if cards[0][1]!='—':facts.append('LNST cổ đông mẹ '+cards[0][1]+' ('+cards[0][2]+')')
        if cards[1][1]!='—':facts.append('biên gộp '+cards[1][1])
        if cards[3][1]!='—':facts.append('CFO '+cards[3][1])
        if cards[2][1]!='—':facts.append(cards[2][2]+' = '+cards[2][1])
        thesis=('Dữ kiện '+code+': '+'; '.join(facts)+'. ' if facts else '')+('Theo dõi '+', '.join(x[0] for x in risks[:2])+'. ' if risks else '')+'Chưa có luận điểm riêng đã duyệt; đây là tổng hợp dữ kiện, không phải dự báo.'
    st.html(summary_html(code,profile.get('name') or code,cards,period,stamp,release,thesis,dark))
