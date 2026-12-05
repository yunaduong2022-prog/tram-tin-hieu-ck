"""Daily VNINDEX brief; pure calculations, no network, no inferred index weights."""
from pathlib import Path
import numpy as np
import pandas as pd
from vnindex_auto import technical_view, resample_period, INDEX_CODES, C, V, L, _pivots
from cafef_market_daily import load_summary, hose_liquidity_compare
from ssi_market_breadth import load_breadth
from hose_breadth_daily import load as load_published_breadth, SCOPE as PUBLISHED_SCOPE
from hose_report_daily import load_report
from security_master import sample_breadth, board_sample
import html
import math
from decimal import Decimal, ROUND_HALF_UP

WINDOWS = (1, 5, 20, 21, 63)
MIN_MEMBERS = 3
MIN_COVERAGE = .60


def _state(v):
    if v is None:
        return 'Chưa đủ dữ liệu'
    score = v['score']
    return ('Đà tăng mạnh' if score >= 6 else 'Xu hướng tăng' if score >= 4 else
            'Nhịp hồi phục' if score >= 1 else 'Đi ngang' if score >= -1 else
            'Xu hướng giảm' if score >= -5 else 'Đà giảm mạnh')


def snapshot(index, raw, groups):
    d = index.copy()
    d['Ngày'] = pd.to_datetime(d['Ngày'], format='mixed', dayfirst=True, errors='coerce').dt.normalize()
    d = d.dropna(subset=['Ngày']).sort_values('Ngày').drop_duplicates('Ngày', keep='last').reset_index(drop=True)
    close = float(d[C].iloc[-1]); day = d['Ngày'].iloc[-1]
    prior = float(d[C].iloc[-2]) if len(d) > 1 else None
    v = technical_view(d, 'D')
    prev = technical_view(d.iloc[:-1], 'D')
    year = d.loc[d['Ngày'] < pd.Timestamp(year=day.year, month=1, day=1)]
    base = float(year[C].iloc[-1]) if len(year) and year['Ngày'].iloc[-1].year == day.year-1 and year['Ngày'].iloc[-1].month == 12 else None
    result = dict(day=day, close=close, change=close-prior if prior else None,
                  pct=(close/prior-1)*100 if prior else None, ytd=(close/base-1)*100 if base else None,
                  state=_state(v), score=v['score'] if v else None, view=v, prev=prev,
                  volume=float(d[V].iloc[-1]), multi={tf:_state(technical_view(resample_period(d,tf),tf)) for tf in ('D','W','M','Q')}, levels=[], sectors=[], breadth=None, liquidity=None, ranks={}, excluded={}, streak=0)
    if len(d)>1:
        diffs=d[C].diff().iloc[1:].to_numpy()
        if diffs[-1]>0:
            for x in diffs[-2::-1]:
                if x>=0: break
                result['streak']+=1
    if v:
        result['levels'] = [('Hỗ trợ',v['support'],'Pivot/ATR engine'),('Kháng cự',v['resist'],'Pivot/ATR engine')]
        if v['ma'][0] is not None:
            result['levels'].append(('MA20', v['ma'][0], 'Trung bình 20 phiên'))
        lows=d[L].astype(float).tail(130).to_numpy()
        deeper=[float(lows[i]) for i in _pivots(lows,3,'low') if 0.88*close < lows[i] < v['support']*.997]
        if deeper: result['levels'].append(('Hỗ trợ sâu',max(deeper),'Pivot đã xác nhận'))
    if prev:
        if close < prev['support']:
            result['review'] = f'Đóng cửa dưới hỗ trợ phiên trước {prev["support"]:,.2f}; điều kiện rủi ro đã kích hoạt.'
        elif close > prev['resist']:
            result['review'] = f'Đóng cửa vượt kháng cự phiên trước {prev["resist"]:,.2f}; cần theo dõi xác nhận tiếp.'
        else:
            result['review'] = f'Chưa vượt kháng cự {prev["resist"]:,.2f} hoặc thủng hỗ trợ {prev["support"]:,.2f} của phiên trước.'
    if raw is None or raw.empty or len(d)<2:
        return result
    r = raw[['Mã','Ngày',C,V]].copy()
    r['Mã'] = r['Mã'].astype(str).str.upper().str.strip()
    r['Ngày'] = pd.to_datetime(r['Ngày'],format='mixed',dayfirst=True,errors='coerce').dt.normalize()
    r = r[r['Mã'].str.fullmatch(r'[A-Z0-9]{3}',na=False)]
    r = r[~r['Mã'].isin(INDEX_CODES | {'VN30','VN100','VNMIDCAP','VNSMALLCAP','HNXINDEX','UPCOMINDEX'}) & r['Ngày'].isin(d['Ngày'].tail(64))]
    r[C] = pd.to_numeric(r[C],errors='coerce').where(lambda s: np.isfinite(s)&(s>0))
    r[V] = pd.to_numeric(r[V],errors='coerce').where(lambda s: np.isfinite(s)&(s>=0))
    r = r.drop_duplicates(['Ngày','Mã'],keep='last')
    sessions = pd.DatetimeIndex(d['Ngày'].tail(64))
    c = r.pivot(index='Ngày',columns='Mã',values=C).reindex(sessions)
    vol = r.pivot(index='Ngày',columns='Mã',values=V).reindex(sessions)
    today = c.iloc[-1].dropna(); ret = (c.iloc[-1]/c.iloc[-2]-1).dropna()*100
    if not len(today):
        return result
    up, down = int((ret>1e-8).sum()), int((ret< -1e-8).sum())
    result['breadth'] = dict(up=up,down=down,flat=len(ret)-up-down,missing=len(today)-len(ret),total=len(today))
    result['breadth_observations'] = [(str(k),float(ret.get(k,float('nan'))),float(vol.iloc[-1].get(k,float('nan')))) for k in today.index]
    val = c*vol/1e6
    current = val.iloc[-1].dropna()
    # Same 21-session cohort prevents missing stocks from distorting comparison.
    val21 = val.tail(21)
    common = val21.columns[val21.notna().all()]
    compare = None
    if len(val21)==21 and len(common)>0:
        series=val21[common].sum(axis=1)
        if series.iloc[:-1].mean()>0:
            compare=(series.iloc[-1]/series.iloc[:-1].mean()-1)*100
    if len(current):
        result['liquidity']=dict(value=float(current.sum()),count=len(current),compare=compare,cohort=len(common))
    for n in WINDOWS:
        if len(c)<n+1: continue
        returns=(c.iloc[-1]/c.iloc[-1-n]-1).replace([np.inf,-np.inf],np.nan).dropna()*100
        benchmark=(close/float(d[C].iloc[-1-n])-1)*100
        rows=[]; excluded=0
        for name, members in groups.items():
            members={str(x).strip().upper() for x in members}
            perf=returns.reindex(sorted(members)).dropna()
            if len(perf)<MIN_MEMBERS or len(perf)<math.ceil(len(members)*MIN_COVERAGE):
                excluded+=1; continue
            # Match the existing sector dashboard's aggregation (median >=5, else mean).
            value=float(perf.median() if len(perf)>=5 else perf.mean())
            ordered=perf[perf>0].sort_values(ascending=False) if value>0 else perf[perf<0].sort_values()
            rows.append(dict(name=name,ret=value,n=len(perf),total=len(members),
                             codes=list(ordered.head(3).items()), all_codes=list(ordered.items()),
                             prices={k:float(today[k]) for k in perf.index},
                             positive=float((perf>0).mean()),benchmark=benchmark))
        rows.sort(key=lambda x:(-x['ret'],x['name']))
        for i,row in enumerate(rows):
            row['leader']=i<6 and row['positive']>=.5 and row['ret']>max(0,benchmark)
        result['ranks'][n]=rows
        result['excluded'][n]=excluded
    result['sectors']=result['ranks'].get(1,[])
    return result


def supplied_contributions(path, day):
    try:
        t=pd.read_csv(path)
        t=t[pd.to_datetime(t['date'],errors='coerce').eq(pd.Timestamp(day))]
        t=t.dropna(subset=['symbol','points','source'])
        t=t[t['source'].astype(str).str.strip().ne('')]
        t['points']=pd.to_numeric(t['points'],errors='coerce')
        t=t[np.isfinite(t['points'])]
        if t['symbol'].duplicated().any(): return []
        return t.sort_values('points').to_dict('records')
    except (OSError, ValueError, KeyError): return []


def ranked(b, n):
    rows=b.get('ranks',{}).get(n,[])
    return [x for x in rows if x['leader']][:3], [x for x in reversed(rows) if x['ret']<0][:3]


def action_rows(b, n, data_dir):
    from vnindex_market_cap import load_shares, threshold_for_group, filtered_top_codes
    shares=load_shares(Path(data_dir)/'shares_outstanding.csv',as_of=b['day'].date())
    strong,_=ranked(b,n)
    return [dict(group=x['name'],codes=filtered_top_codes(
        [{'Mã':k,'Giá':x['prices'][k]} for k,_ in x['all_codes']],shares,
        threshold_for_group(x['name'],x['total']),top=5)) for x in strong]


def fmt(x, digits=2, signed=False):
    try:
        x=float(x)
        if np.isfinite(x):
            return (f'{x:+,.{digits}f}' if signed else f'{x:,.{digits}f}').translate(str.maketrans(',.','.,'))
    except (TypeError,ValueError): pass
    return '—'


def esc(x): return html.escape(str(x))


def tone(x): return 'pos' if x is not None and x>0 else 'neg' if x is not None and x<0 else 'muted'


def review_text(b):
    v=b['prev']; close=b['close']
    if not v: return 'Chưa đủ dữ liệu phiên trước.'
    if close<v['support']: return f'Đã đóng cửa dưới hỗ trợ phiên trước {fmt(v["support"])}.'
    if close>v['resist']: return f'Đã vượt kháng cự phiên trước {fmt(v["resist"])}; cần xác nhận tiếp.'
    return f'Chưa vượt {fmt(v["resist"],0)} hoặc thủng {fmt(v["support"],0)} (mốc tái tính từ phiên trước).'


def sector_html(x):
    color=tone(x['ret'])
    chips=' '.join(f'<span class="mi-chip {tone(p)}">{esc(k)} {fmt(p,1,True)}%</span>' for k,p in x['codes'])
    return f'<div class="mi-sector"><div class="mi-line"><b>{esc(x["name"])}</b><strong class="{color}">{fmt(x["ret"],2,True)}%</strong></div><div>{chips} <small>{x["n"]}/{x["total"]} mã</small></div></div>'


def money_fmt(v, digits=2, signed=False):
    # Exact integer VND -> billion VND, conventional half-up decimal display.
    x=(Decimal(v)/Decimal(1000000000)).quantize(Decimal(1).scaleb(-digits),rounding=ROUND_HALF_UP)
    return (f'{x:+,.{digits}f}' if signed else f'{x:,.{digits}f}').translate(str.maketrans(',.','.,'))


def institutional_html(data, period_label=None):
    lines=[]
    for key,title in [('foreign','KHỐI NGOẠI · HOSE'),('proprietary','TỰ DOANH · HOSE')]:
        x=data.get(key)
        if not x: continue
        if period_label: title += " · " + period_label.upper()
        lines.append(f'<div class="mi-title" style="margin-top:12px">{title}</div><div class="mi-line"><span>Mua/bán ròng</span><b class="{tone(x["net"])}">{money_fmt(x["net"],2,True)} tỷ</b></div><small>Mua {money_fmt(x["buy"])} · Bán {money_fmt(x["sell"])} tỷ</small>')
        if x.get('detail_valid') is True and (x.get('top_buy') or x.get('top_sell')):
            if key=='foreign' and not x.get('detail_reconciled'):
                lines.append(f'<div><small>Xếp hạng trong {int(x["detail_count"])} mã CafeF; chưa đủ toàn HOSE.</small></div>')
            elif key=='proprietary':
                lines.append(f'<div><small>{int(x["detail_count"])} mã trong báo cáo HOSE · gồm khớp lệnh và thỏa thuận.</small></div>')
            cols=[]
            for label,k,color in [('Mua ròng','top_buy','pos'),('Bán ròng','top_sell','neg')]:
                rows=x.get(k,[])
                cells=''.join(f'<div class="mi-line"><b>{esc(r["symbol"])}</b><span class="{color}">{money_fmt(r["net"],2,True)}</span></div>' for r in rows[:3])
                cols.append(f'<div><b class="{color}">{label}</b>{cells or "<small>Không có mã đủ điều kiện.</small>"}</div>')
            lines.append('<div class="mi-flows">'+''.join(cols)+'</div><small>Đơn vị: tỷ đồng.</small>')
        elif period_label:
            lines.append('<div><small>Chưa đủ danh sách từng mã đã đối chiếu cho mọi phiên trong kỳ; không cộng Top 3 ngày.</small></div>')
        elif key=='foreign':
            lines.append('<div><small>Chưa có danh sách mã hợp lệ cùng phiên.</small></div>')
        if key=='proprietary' and x.get('detail_reconciled') and 'matched_buy' in x:
            lines.append(f'<div><small>Khớp lệnh ròng {money_fmt(x["matched_buy"]-x["matched_sell"],2,True)} tỷ · Thỏa thuận ròng {money_fmt(x["deal_buy"]-x["deal_sell"],2,True)} tỷ</small></div>')
        lines.append(f'<div><small>Nguồn: {esc(x["source"])}</small></div>')
    return ''.join(lines)


def quality_html(b):
    labels={'D':'Ngày','W':'Tuần','M':'Tháng','Q':'Quý'}
    cells=[]
    for tf,state in b.get('multi',{}).items():
        color='neg' if 'giảm' in state.lower() else 'pos' if 'tăng' in state.lower() else 'warn'
        cells.append(f'<span class="mi-chip"><small>{labels[tf]}</small> <b class="{color}">{esc(state)}</b></span>')
    if not cells: return ''
    br=b.get('breadth'); liq=b.get('liquidity'); v=b.get('view')
    breadth=('Chưa xác nhận toàn HOSE' if br and br.get('scope') in ('HOSE_EOD_SAMPLE','HOSE_BOARD_SAMPLE','SSI_BOARD_MATCHED') else ('Nghiêng tăng' if br['up']>br['down'] else 'Nghiêng giảm' if br['up']<br['down'] else 'Cân bằng') if br else 'Chưa đủ dữ liệu')
    comp=b.get('hose_compare') if b.get('hose_compare') is not None else liq.get('compare') if liq else None
    volume=('Trên TB20' if comp>0 else 'Dưới TB20' if comp<0 else 'Ngang TB20') if comp is not None else 'Chưa đủ dữ liệu'
    trend=('Đang trong xu hướng giảm' if v['state']=='giảm' else 'Đang trong xu hướng tăng' if v['state']=='tăng' else 'Chưa rõ xu hướng') if v else 'Chưa đủ dữ liệu'
    return '<div class="mi-title" style="margin-top:12px">XU HƯỚNG ĐA KHUNG</div>'+''.join(cells)+ '<div><small>Nến tuần/tháng/quý cuối có thể đang hình thành.</small></div><div class="mi-title" style="margin-top:10px">CHẤT LƯỢNG PHIÊN</div>'+f'<div class="mi-line"><small>Độ rộng {esc(b.get("breadth_label", "rổ app"))}</small><span>{breadth}</span></div><div class="mi-line"><small>GTGD {"HOSE · CafeF" if b.get("hose_compare") is not None else "rổ cố định"}</small><span>{volume}</span></div><div class="mi-line"><small>Xu hướng ngày</small><span>{trend}</span></div>'


def select_breadth(b,data_dir):
    day=b['day'].date().isoformat()
    ssi=load_breadth(data_dir,day)
    if ssi and ssi['scope']=='SSI_DAILY_INDEX':
        return ssi,'HOSE · SSI DailyIndex',None,ssi
    published=load_published_breadth(data_dir,day,b['close'])
    if published:
        return published,'HOSE · Tin24h (số chốt phiên)',None,None
    # Partial snapshots must never be described as all-market statistics.
    if ssi and ssi['scope']=='SSI_BOARD_MATCHED':
        return ssi,'mẫu HOSE · SSI theo tham chiếu',ssi,None
    direct=board_sample(data_dir,day)
    sample=sample_breadth(data_dir,day,b.get('breadth_observations',[]))
    if direct['total'] and direct['total']>=sample['total']:
        return direct,'mẫu HOSE · SSI theo tham chiếu',direct,None
    if sample['total']:
        return sample,'mẫu HOSE (phân sàn gần nhất)',sample,None
    # A stale Streamlit snapshot or missing universe must not silently become a multi-exchange count.
    return None,'HOSE',None,None


def _css(p):
    css=f"""<style>.mi12{{--fg:{p['txt']};--muted:{p['muted']};--line:{p['line']};--card:{p['card']};--bg:{p['bg']};--pos:{p['green']};--neg:{p['red']};--warn:{p['amber']};color:var(--fg);border:1px solid var(--line);border-radius:12px;padding:12px;background:var(--bg);font-size:14px;line-height:1.4}}.mi12 *{{box-sizing:border-box}}.mi12 .pos{{color:var(--pos)}}.mi12 .neg{{color:var(--neg)}}.mi12 .warn{{color:var(--warn)}}.mi12 .muted,.mi12 small{{color:var(--muted)}}.mi12 .mi-line{{display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap}}.mi12 .mi-state{{border:1px solid currentColor;border-radius:6px;padding:3px 8px;font-size:12px;font-weight:700}}.mi12 .mi-grid{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:7px 0 6px}}.mi12 .mi-kpi{{border:1px solid var(--line);border-radius:8px;background:var(--card);padding:8px 10px;min-width:0}}.mi12 .mi-value{{font-size:clamp(19px,2.1vw,29px);font-weight:750;line-height:1.3;font-variant-numeric:tabular-nums}}.mi12 .mi-cols{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;align-items:start}}.mi12 .mi-section{{min-width:0;border-top:1px solid var(--line);padding-top:7px}}.mi12 .mi-section>.mi-title:first-child{{margin-top:0!important}}.mi12 .mi-limit-strip{{margin:3px 0 8px}}.mi12 .mi-limit-strip>.mi-title:first-child{{margin-top:4px!important}}.mi12 .mi-flow-row{{margin-top:8px}}.mi12 .mi-level,.mi12 .mi-sector{{padding:5px 0;border-bottom:1px solid var(--line)}}.mi12 .mi-chip{{display:inline-block;font-size:12px;padding:1px 5px;margin:2px 2px 0 0;background:var(--card);border:1px solid var(--line);border-radius:4px}}.mi12 .mi-bar{{display:flex;height:6px;border-radius:4px;overflow:hidden;margin:6px 0}}.mi12 .mi-flows{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin:6px 0;padding:7px 9px;border:1px solid var(--line);border-radius:6px;background:var(--card);font-size:12px}}.mi12 .mi-flows .mi-line{{gap:3px;padding:2px 0}}.mi12 .mi-opinion{{padding:9px 12px;border-left:3px solid var(--warn);background:var(--card);margin-top:8px;border-radius:0 6px 6px 0}}.mi12 .mi-opinion-title{{color:{p.get('gold',p['amber'])}}}.mi12 .mi-title{{font-size:13px;font-weight:750;letter-spacing:.02em;margin:0 0 5px}}@media(max-width:760px){{.mi12 .mi-grid,.mi12 .mi-cols{{grid-template-columns:1fr;gap:8px}}}}</style>"""
    css += """<style>.mi12 .mi-index-kpi{display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px}.mi12 .mi-index-price{flex:1 1 132px;min-width:0}.mi12 .mi-quick-levels{flex:1 1 150px;min-width:0;border-left:1px solid var(--line);padding-left:10px;font-variant-numeric:tabular-nums}.mi12 .mi-quick-row{display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:13px;line-height:1.65;white-space:nowrap}.mi12 .mi-quick-row b{font-size:14px}</style>"""
    return css


def _quick_levels_html(b):
    """Read existing selected-period pivot levels without changing the EOD card."""
    tf = {'D':'Phiên','W':'Tuần','M':'Tháng','Q':'Quý'}.get(b.get('tf'), '—')
    levels = {label: price for label, price, _ in b.get('levels', [])}
    rows = []
    for label, short, color in (('Kháng cự','Kháng cự','neg'), ('Hỗ trợ','Hỗ trợ gần','pos'), ('Hỗ trợ sâu','Hỗ trợ xa','pos')):
        value = fmt(levels.get(label), 0)
        rows.append(f'<div class="mi-quick-row"><span class="{color}">{short}</span><b class="{color if value != "—" else "muted"}">{value}</b></div>')
    return f'<div class="mi-quick-levels"><small>Mốc · {esc(tf)}</small>{"".join(rows)}</div>'


def brief_html(b, data_dir, palette, part="all", levels_context=None):
    css=_css(palette)
    br=b['breadth']; liq=b['liquidity']; v=b['view']; pct=b['pct']
    flow=load_summary(data_dir,b['day'].date().isoformat())
    report=load_report(data_dir,b['day'].date().isoformat())
    if report:
        flow=dict(flow,proprietary=report)
    foreign=flow.get('foreign')
    br, breadth_label, sample, official = select_breadth(b,data_dir)
    b=dict(b,breadth=br,breadth_label=breadth_label)
    full_comp=hose_liquidity_compare(data_dir,b['day'].date().isoformat())
    b['hose_compare']=full_comp
    state_tone='neg' if v and v['state']=='giảm' else 'pos' if v and v['state']=='tăng' else 'warn'
    from vnindex_market_opinion import comparison_text
    summary=comparison_text(b,'D')
    if b['streak']: summary+=f'. Nhịp tăng sau {b["streak"]} phiên giảm liên tiếp'
    summary+=f'. Xu hướng chính: {b["state"].lower()}.'
    if br and sample is None:
        summary+=' Độ rộng '+breadth_label+' '+('nghiêng về sắc xanh.' if br['up']>br['down'] else 'nghiêng về sắc đỏ.' if br['up']<br['down'] else 'cân bằng.')
    if full_comp is not None:
        summary+=f' GTGD HOSE (CafeF) {fmt(full_comp,2,True)}% so với TB20.'
    elif liq and liq['compare'] is not None:
        summary+=f' GTGD rổ cố định {fmt(liq["compare"],2,True)}% so với TB20.'
    quick = _quick_levels_html(b if levels_context is None else levels_context)
    index_card=f'<div class="mi-kpi mi-index-kpi"><div class="mi-index-price"><small>VNINDEX</small><div class="mi-value">{fmt(b["close"])}</div><b class="{tone(pct)}">{fmt(b["change"],2,True)} điểm ({fmt(pct,2,True)}%)</b><br><small>YTD: {fmt(b["ytd"],2,True)}%</small></div>{quick}</div>'
    comp=liq['compare'] if liq else None
    liq_card=f'<div class="mi-kpi"><small>GTGD ước tính · rổ app</small><div class="mi-value">{fmt(liq["value"],0) if liq else "—"} tỷ</div>'
    if comp is not None: liq_card+=f'<b class="{tone(comp)}">{fmt(comp,2,True)}% so với TB20</b><br><small>{liq["cohort"]} mã cố định · GTGD phiên: {liq["count"]} mã</small>'
    if foreign:
        liq_card=f'<div class="mi-kpi"><small>GTGD HOSE · CafeF</small><div class="mi-value">{money_fmt(foreign["trade_value"],0)} tỷ</div><small>KL: {fmt(foreign["trade_volume"]/1e6,2)} triệu CP</small>'
        if official and official['scope']=='SSI_DAILY_INDEX' and 'matched_value' in official and 'deal_value' in official:
            liq_card+=f'<br><small>SSI: Khớp lệnh {money_fmt(official["matched_value"],0)} tỷ · Thỏa thuận {money_fmt(official["deal_value"],0)} tỷ</small>'
        if full_comp is not None:
            liq_card+=f'<br><b class="{tone(full_comp)}">{fmt(full_comp,2,True)}% so với TB20 HOSE (CafeF)</b>'
        if liq:
            liq_card+=f'<br><small>GTGD ước tính rổ app: {fmt(liq["value"],0)} tỷ</small>'
            if comp is not None: liq_card+=f'<br><b class="{tone(comp)}">{fmt(comp,2,True)}% so với TB20</b> <small>(rổ {liq["cohort"]} mã cố định, không phải toàn HOSE)</small>'
        liq_card+='</div>'
    else:
        liq_card+=f'<br><small>KL chỉ số: {fmt(b["volume"]/1e6,1)} triệu CP</small></div>' 
    breadth_card=f'<div class="mi-kpi"><small>Tăng / Giảm / Đứng giá · {esc(breadth_label)}</small>'
    if br:
        total=br['up']+br['down']+br['flat']
        breadth_card+=f'<div class="mi-value"><span class="pos">{br["up"]}</span> / <span class="neg">{br["down"]}</span> / <span class="warn">{br["flat"]}</span></div>'
        if total: breadth_card+='<div class="mi-bar">'+''.join(f'<span style="width:{br[k]/total*100:.5f}%;background:var(--{color})"></span>' for k,color in [('up','pos'),('down','neg'),('flat','warn')])+'</div>'
        if br.get('scope')==PUBLISHED_SCOPE:
            breadth_card+=f'<small>{total} mã · {br["ceiling"]} trần · {br["floor"]} sàn (đã gồm trong tăng/giảm).</small><br><small>Nguồn: <a href="{esc(br["source_url"])}" target="_blank" rel="noopener noreferrer">Tin24h · bản lưu VTC News</a> · số chốt phiên, đối chiếu điểm đóng cửa.</small>'
        elif br.get('scope')=='SSI_BOARD_MATCHED':
            breadth_card+=f'<small>{total} mã có khớp lệnh · {br["ceiling"]} trần · {br["floor"]} sàn. Chưa xác nhận toàn HOSE.</small>'
        elif official:
            breadth_card+=f'<small>{total} mã · {br["ceiling"]} trần · {br["floor"]} sàn (đã gồm trong tăng/giảm).</small>'
            if br['scope']=='SSI_BOARD_MATCHED': breadth_card+='<br><small>Thống kê từ bảng giá; chưa đối chiếu tổng hợp chính thức.</small>'
        elif sample is not None and sample['scope']=='HOSE_BOARD_SAMPLE':
            breadth_card+=f'<small>{total}/{sample["eligible"]} cổ phiếu HOSE nhận diện có khớp lệnh · {sample["ceiling"]} trần · {sample["floor"]} sàn. Theo giá tham chiếu SSI; chưa xác nhận toàn HOSE.</small>'
        elif sample is not None:
            breadth_card+=f'<small>{total}/{sample["all_observed"]} mã có giá · loại {sample.get("other_exchange",0)} mã ngoài HOSE, {sample.get("unknown",0)} chưa rõ sàn. So giá đóng cửa hai phiên, không phải toàn HOSE.</small><br><small>{sample.get("older",0)} mã dùng phân sàn trước phiên; {sample.get("type_unknown",0)} chưa xác minh loại chứng khoán.</small>'
        else:
            breadth_card+=f'<small>{br["total"]} mã có giá · {br["missing"]} thiếu giá đối chiếu. Chưa có độ rộng toàn HOSE.</small>'
    else: breadth_card+='<div class="mi-value">—</div><small>Chưa có độ rộng HOSE đủ căn cứ. Không dùng rổ đa sàn thay thế.</small>'
    breadth_card+='</div>'
    levels=''
    for label,price,origin in sorted(b['levels'],key=lambda x:x[1],reverse=True):
        distance=(price/b['close']-1)*100
        levels+=f'<div class="mi-level mi-line"><span><span class="{tone(-distance)}">●</span> {esc(label)} <small>· {esc(origin)}</small></span><span><b>{fmt(price,0)}</b> <small>{fmt(distance,2,True)}%</small></span></div>'
    sectors=""
    contributions=supplied_contributions(Path(data_dir)/'vnindex_contribution_daily.csv',b['day'])
    if contributions:
        sectors+='<div class="mi-title" style="margin-top:12px">ĐÓNG GÓP ĐIỂM VNINDEX</div>'
        sectors+=' · '.join(f'<span class="{tone(x["points"])}">{esc(x["symbol"])} {fmt(x["points"],2,True)}</span>' for x in [x for x in contributions if x['points']<0][:3]+[x for x in contributions[::-1] if x['points']>0][:3])
        sectors+='<br><small>Nguồn: '+esc(', '.join(sorted({str(x['source']) for x in contributions})))+'</small>'
    if not sectors: sectors='<small>Chưa có dữ liệu đóng góp điểm cùng phiên.</small>'
    from vnindex_limit_detail import render_limits
    limits=render_limits(data_dir,b['day'],br)
    from vnindex_market_opinion import context_html
    opinion=context_html(b,br,full_comp,liq,flow,'D')
    if foreign:
        opinion+=f'<br>Khối ngoại HOSE mua/bán ròng <b class="{tone(foreign["net"])}">{money_fmt(foreign["net"],2,True)} tỷ</b>. Đây là số liệu giao dịch, không phải tín hiệu đảo chiều độc lập.'
    if flow.get('proprietary'):
        x=flow['proprietary']; opinion+=f'<br>Tự doanh mua/bán ròng <b class="{tone(x["net"])}">{money_fmt(x["net"],2,True)} tỷ</b>.'
    if foreign and flow.get('proprietary'):
        pnet=flow['proprietary']['net']; fnet=foreign['net']
        if pnet>0 and fnet>0: opinion+='<br>Hai nhóm cùng mua ròng, nhưng cần đối chiếu với xu hướng và thanh khoản.'
        elif pnet<0 and fnet<0: opinion+='<br>Hai nhóm cùng bán ròng; theo dõi áp lực cung.'
        elif pnet*fnet<0: opinion+='<br>Giao dịch ròng của hai nhóm trái chiều.'
    if v:
        opinion+='<div class="mi-title" style="margin-top:9px">KỊCH BẢN THEO DÕI</div>'
        target=max(v['resist'],v['ma'][0] or v['resist'])
        deeper=next((price for label,price,_ in b['levels'] if label=='Hỗ trợ sâu'),None)
        opinion+=f'<br><span class="pos">Tích cực:</span> Đóng cửa vượt {fmt(target,0)}, thanh khoản và độ rộng cải thiện.'
        opinion+=f'<br><span class="warn">Trung tính:</span> Chỉ số còn trong vùng {fmt(v["support"],0)}–{fmt(target,0)}; chưa xác nhận phá vỡ.'
        opinion+=f'<br><span class="neg">Tiêu cực:</span> Đóng cửa dưới {fmt(v["support"],0)}'+(f', lưu ý vùng {fmt(deeper,0)}.' if deeper else ', rủi ro tiếp diễn xu hướng giảm.')
    header=f'<div class="mi-line"><div class="mi-title">TỔNG QUAN PHIÊN GẦN NHẤT · {b["day"]:%d/%m/%Y}</div><span class="mi-state {state_tone}">NGÀY · {esc(b["state"].upper())}</span></div><div class="mi-grid">{index_card}{liq_card}{breadth_card}</div><small>Điểm, GTGD, độ rộng: EOD gần nhất · Kháng cự/Hỗ trợ: theo khung đang chọn.</small>'
    flow_cells=[]
    for fk,label in [('foreign','KHỐI NGOẠI · HOSE'),('proprietary','TỰ DOANH · HOSE')]:
        content=institutional_html({fk:flow[fk]}) if flow.get(fk) else f'<div class="mi-title">{label}</div><small>Chưa đủ dữ liệu cùng phiên.</small>'
        flow_cells.append(f'<div class="mi-section">{content}</div>')
    flow_grid='<div class="mi-cols mi-flow-row">'+''.join(flow_cells)+'</div>'
    detail=f'<div class="mi-title">NHẬN ĐỊNH CHI TIẾT · {b["day"]:%d/%m/%Y}</div><div style="margin:6px 0"><b>{esc(summary)}</b></div><div class="mi-limit-strip">{limits}</div><div class="mi-cols"><div class="mi-section"><div class="mi-title">KỊCH BẢN VÀ CÁC MỐC</div>{levels}<div style="margin-top:8px"><small>{esc(review_text(b))}</small></div></div><div class="mi-section">{quality_html(b)}{sectors}</div></div>{flow_grid}<div class="mi-opinion"><div class="mi-title mi-opinion-title">GÓC NHÌN MIN TRADING</div>{opinion}</div><small>Khung ngày · Ngưỡng xu hướng chưa kiểm định dự báo. Xếp hạng theo giá, không phải dòng tiền mua ròng.</small>'
    body=(header if part in ("all","header") else "")+(detail if part in ("all","detail") else "")
    return css+'<div class="mi12">'+body+'</div>'


def render(b, data_dir, index=None, part="all", levels_context=None):
    import streamlit as st
    import theme
    if b.get("tf","D")=="D":
        output=brief_html(b,data_dir,theme.palette(),part,levels_context=levels_context)
    else:
        from vnindex_period import period_html
        output=period_html(b,index,data_dir,theme.palette(),part)
    st.markdown(output,unsafe_allow_html=True)


def render_rotation(b, tf):
    from vnindex_rotation import render
    render(b, tf)
