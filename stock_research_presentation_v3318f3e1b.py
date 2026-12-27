"""IDC presentation pilot. Read-only; no scores, signals, forecasts or writes."""
from html import escape
from ma_horizon_v3202 import HORIZONS, collect_ma_notes, note_html, positive
from stock_foundation_v310 import fmt_vn


def _cards(items):
    return '<div class="min-e1b-grid">'+''.join('<div class="min-e1b-card"><b>'+escape(t)+'</b><div>'+body+'</div></div>' for t,body in items)+'</div>'


def _wrap(body, dark):
    bg, border, fg, muted = ('#233242','#3b4b5b','#e6edf5','#b5c3d1') if dark else ('#f4f7fa','#d5dfe7','#223141','#475569')
    return f'''<style>.min-e1b{{color:{fg};font-size:.9rem;line-height:1.55}}.min-e1b-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,210px),1fr));gap:10px;margin:8px 0}}.min-e1b-card{{padding:12px 14px;border:1px solid {border};border-radius:9px;background:{bg};min-width:0;overflow-wrap:anywhere}}.min-e1b-card b{{display:block;margin-bottom:5px}}.min-e1b small{{color:{muted};display:block}}.min-e1b-pair{{display:grid;grid-template-columns:1fr 1.4fr;gap:10px}}.min-e1b table{{width:100%;border-collapse:collapse;font-size:.85rem}}.min-e1b td,.min-e1b th{{padding:7px;border-bottom:1px solid {border};text-align:left}}@media(max-width:700px){{.min-e1b-pair{{grid-template-columns:1fr}}}}</style><div class="min-e1b">{body}</div>'''


def historical_context(frames, code, daily, market_day):
    """Only use actual observed daily bar and matching MA snapshots; do not derive a trading signal."""
    import pandas as pd
    if daily is None or daily.empty: return None
    d=daily.copy()
    d=d.loc[d['Mã'].astype(str).str.upper().eq(code)]
    d['Ngày']=pd.to_datetime(d['Ngày'],errors='coerce')
    d=d.dropna(subset=['Ngày']).sort_values('Ngày')
    if d.empty or d['Ngày'].duplicated().any():return None
    day=d['Ngày'].iloc[-1].normalize(); market=pd.to_datetime(market_day,errors='coerce')
    if pd.notna(market) and day>market.normalize():return None
    price=positive(d['Giá đóng cửa'].iloc[-1])
    if price is None:return None
    selected={}
    for tf in ('D','W','M'):
        f=frames.get(tf)
        if f is None or f.empty or not {'Mã','Ngày'}.issubset(f.columns):continue
        f=f.loc[f['Mã'].astype(str).str.upper().eq(code)].copy()
        f['Ngày']=pd.to_datetime(f['Ngày'],errors='coerce')
        f=f.dropna(subset=['Ngày']).sort_values('Ngày')
        if f.empty or f['Ngày'].duplicated().any() or f['Ngày'].iloc[-1].normalize()!=day:continue
        selected[tf]=f
    notes=collect_ma_notes(selected,code,price)
    r=d.tail(20); low=high=None
    if len(r)==20 and {'Giá thấp nhất','Giá cao nhất'}.issubset(r.columns):
        lo=[positive(v) for v in r['Giá thấp nhất']];hi=[positive(v) for v in r['Giá cao nhất']]
        if all(v is not None for v in lo+hi) and all(a<=b for a,b in zip(lo,hi)):
            low,high=min(lo),max(hi)
    return dict(day=day.strftime('%d/%m/%Y'),price=price,notes=notes,low=low,high=high)


def history_html(ctx,dark=True):
    if ctx is None:return _wrap('<b>Góc nhìn đa khung thời gian</b><small>Chưa đủ dữ liệu lịch sử phù hợp.</small>',dark)
    from stock_research_common_v3318f3e1c import trend_html, range_html
    cards=_cards([(name,trend_html(ctx['notes'][name],dark)+note_html(ctx['notes'][name])) for name,_ in HORIZONS])
    rng='Chưa đủ 20 nến ngày hợp lệ.' if ctx['low'] is None else f"Khoảng giá 20 phiên quan sát: {fmt_vn(ctx['low'])} – {fmt_vn(ctx['high'])} nghìn đồng/CP. Không phải vùng hỗ trợ/kháng cự đã xác nhận."
    return _wrap('<b>Góc nhìn đa khung thời gian · tham chiếu lịch sử</b><small>EOD của mã '+escape(ctx['day'])+' · Giá đóng cửa '+fmt_vn(ctx['price'])+' nghìn đồng/CP · Không dùng làm tín hiệu hiện tại.</small>'+cards+'<div class="min-e1b-card"><b>Vị trí giá &amp; yếu tố theo dõi</b>'+escape(rng)+range_html(ctx['price'],ctx['low'],ctx['high'],dark)+'<small>Kịch bản chỉ đánh giá khi đủ dữ liệu phiên mới nhất. Không phát sinh điểm TA, khuyến nghị hoặc backtest.</small></div>',dark)


def business_html(profile,dark=True):
    # profile comes from the existing dated, exact-match IDICO source validator.
    if not profile:return ''
    share=profile['services']; other=100-share
    cards=_cards([('Danh mục KCN',str(profile['count'])),('Tổng diện tích','&gt; '+fmt_vn(profile['area'],0)+' ha'),('Quỹ đất mới dự kiến 2027–2030','~ '+fmt_vn(profile['planned'],0)+' ha')])
    donut=f'''<div class="min-e1b-card"><b>Cơ cấu doanh thu thuần · {escape(profile['period'])} (xấp xỉ)</b><div role="img" aria-label="Điện, nước, dịch vụ và BOT {share}%; doanh thu còn lại {other}%" style="margin:12px auto;width:142px;height:142px;border-radius:50%;background:conic-gradient(#51c9a8 0 {share}%,#88acf5 {share}% 100%);display:grid;place-items:center"><div style="width:102px;height:102px;border-radius:50%;display:grid;place-items:center;background:{'#233242' if dark else '#f4f7fa'};font-size:25px;font-weight:700">{share}%</div></div><div>● Điện, nước, dịch vụ và BOT: <b style="display:inline">{share}%</b></div><div>● Doanh thu còn lại: {other}%</div><small>{other}% là phần còn lại, chưa phân tách từng mảng.</small></div>'''
    drivers='<div class="min-e1b-card"><b>Động lực tăng trưởng · yếu tố theo dõi</b><p><strong>Khu công nghiệp</strong> — tiến độ cho thuê, bàn giao và ghi nhận doanh thu.</p><p><strong>Mở rộng quỹ đất</strong> — pháp lý, đầu tư hạ tầng và khả năng đưa vào khai thác.</p><p><strong>Điện, nước &amp; dịch vụ</strong> — nhu cầu sử dụng hạ tầng, sản lượng và hiệu quả hoạt động.</p><small>Đây là các yếu tố nghiên cứu, không phải dự báo chắc chắn.</small></div>'
    rows=[('Quỹ đất thương phẩm','Diện tích còn lại'),('Cho thuê đất','Diện tích ký hợp đồng / bàn giao'),('Dự án mới','Pháp lý và tiến độ'),('Doanh thu tương lai','Hợp đồng và thời điểm ghi nhận')]
    tracker='<details class="min-e1b-card" style="margin-top:10px"><summary><strong>Danh mục dự án &amp; tiến độ · cần xác minh</strong></summary><table><thead><tr><th>Chỉ tiêu</th><th>Thông tin cần theo dõi</th><th>Dữ liệu chi tiết</th></tr></thead><tbody>'+''.join('<tr><td>'+a+'</td><td>'+b+'</td><td>Chưa xác minh</td></tr>' for a,b in rows)+'</tbody></table></details>'
    return _wrap('<div>Phát triển và cho thuê hạ tầng khu công nghiệp, kết hợp điện, nước, dịch vụ và BOT.</div>'+cards+'<div class="min-e1b-pair">'+donut+drivers+'</div>'+tracker+'<small>Kế hoạch quỹ đất không phải diện tích đã khai thác. Nguồn: '+escape(profile['source'])+' · '+escape(profile['date'])+'</small>',dark)


def render_business(st,code,official,dark):
    if code!='IDC':return False
    from stock_company_research_v312 import idc_profile
    p=idc_profile(official)
    if not p:return False
    st.html(business_html(p,dark));return True
