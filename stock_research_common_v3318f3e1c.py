"""Read-only presentation helpers; no changes to scores, data or signals."""
import re
from html import escape
from math import isfinite

PILOT=('IDC',)

def enabled(code):
    from stock_research_layout_v3318f3e1a import enabled as layout_enabled
    return layout_enabled(code)

def trend_state(note):
    # Use both displayed MA relations only. Missing/equality/rounded ambiguity are not trend signals.
    m=re.fullmatch(r'P ([<>=≈]) MA20\(([DWM])\) [0-9.]+(?: và MA50\(\2\) [0-9.]+|, P ([<>=≈]) MA50\(\2\) [0-9.]+)',str(note))
    if not m:return 'Chưa đủ MA','muted'
    a,b=m[1],m[3] or m[1]
    if a==b=='<':return 'Yếu','red'
    if a==b=='>':return 'Mạnh','green'
    return 'Trung tính','gold'

def trend_html(note,dark=True):
    state,tone=trend_state(note)
    palette={'red':'#ff8996','green':'#5bd4b0','gold':'#e9bd76','muted':'#b5c3d1'} if dark else {'red':'#ac2634','green':'#08785e','gold':'#875b06','muted':'#475569'}
    return f'<div class="min-e1c-trend" style="font-size:19px;font-weight:700;color:{palette[tone]}">{escape(state)}</div>'

def range_position(price,low,high):
    try:
        if any(isinstance(x,bool) for x in (price,low,high)):return None
        p,l,h=map(float,(price,low,high))
        if not all(isfinite(x) and x>0 for x in (p,l,h)) or not l<=p<=h or l==h:return None
        return (p-l)/(h-l)*100
    except (TypeError,ValueError,OverflowError):return None

def range_html(price,low,high,dark=True):
    from stock_foundation_v310 import fmt_vn
    pos=range_position(price,low,high)
    if pos is None:return ''
    text='Gần đáy khoảng quan sát' if pos<=25 else 'Gần đỉnh khoảng quan sát' if pos>=75 else 'Trong khoảng quan sát'
    gold='#e9bd76' if dark else '#875b06'; track='#405365' if dark else '#d5dfe7'
    return f'''<div class="min-e1c-range" role="img" aria-label="Giá {fmt_vn(price)}; vị trí {pos:.1f}% trong khoảng 20 phiên"><div style="position:relative;height:10px;border-radius:6px;background:{track};margin:30px 12px 8px"><span style="display:block;width:{pos:.3f}%;height:100%;border-radius:6px;background:{gold}"></span><span style="position:absolute;left:{pos:.3f}%;top:-24px;transform:translateX(-50%);color:{gold};font-weight:700;white-space:nowrap">{fmt_vn(price)}</span><span style="position:absolute;left:{pos:.3f}%;top:-3px;height:16px;border-left:2px solid {gold}"></span></div><div style="display:flex;justify-content:space-between"><small>{fmt_vn(low)}</small><small>{fmt_vn(high)}</small></div><div>{text} · {pos:.1f}% từ đáy đến đỉnh.</div></div>'''

RISK_PROFILES={'IDC':(
 ('Nhu cầu thuê KCN','FDI, thuế quan, diện tích hợp đồng mới và nhu cầu thuê.'),
 ('Pháp lý & quỹ đất','Phê duyệt, giải phóng mặt bằng, đầu tư hạ tầng và thời điểm khai thác.'),
 ('Chi phí vốn & nợ vay','Lãi suất, kỳ hạn nợ, khả năng trả nợ và chi phí triển khai.'),
 ('Ghi nhận & thu tiền','Tiến độ bàn giao, điều khoản thanh toán, khoản phải thu và CFO.'),
 ('Điện, nước & dịch vụ','Sản lượng, giá bán, chi phí vận hành và biên lợi nhuận.'))}

def risk_html(code,dark=True,groups=None):
    from stock_research_presentation_v3318f3e1b import _wrap,_cards
    rows=RISK_PROFILES.get(code)
    if not rows and groups is not None and enabled(code):
        from stock_research_hose_v3318f3e2 import sector_risks
        rows=sector_risks(code,groups)
    if not rows:return ''
    return _wrap('<b>Nhóm rủi ro cần theo dõi</b><small>Khung nghiên cứu định tính, không phải kết luận rủi ro đã xảy ra hay xếp hạng mức độ.</small>'+_cards([(t,escape(v)) for t,v in rows]),dark)
