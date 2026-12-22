"""PHR technical overview presentation; no market data or scoring logic."""
from html import escape

TITLE = 'Phân tích kỹ thuật – Góc nhìn đa khung thời gian'


def compact_css(dark):
    # Only the keyed stock summary container is affected, never the chart or global theme.
    green, red, gold = ('#77C8BA','#FF8995','#E9BE74') if dark else ('#00804B','#B91C28','#805700')
    return f'''<style>
.st-key-min3178_technical, .st-key-min3178_technical [data-testid="stVerticalBlock"]{{gap:8px!important}}
[data-testid="stLayoutWrapper"]:has(> .st-key-min3178_technical){{margin-top:-4px}}
.st-key-min3178_technical .min311-views{{gap:6px}}
.st-key-min3178_technical .min311-view{{padding:6px 8px;line-height:1.4}}
.st-key-min3178_technical .min3178-title{{font-size:1rem;font-weight:750;line-height:1.4;border-left:3px solid {green};padding-left:8px;margin:0}}
.st-key-min3178_technical .min3178-levels{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,125px),1fr));gap:6px;margin:0}}
.st-key-min3178_technical .min3178-level{{min-width:0;padding:6px 9px;border:1px solid var(--phr-line,var(--line,#8993a0));border-radius:7px;background:var(--phr-card,transparent)}}
.st-key-min3178_technical .min3178-level small{{display:block;color:var(--phr-muted,inherit);font-size:.75rem;line-height:1.35}}
.st-key-min3178_technical .min3178-level b{{display:block;font-size:1.05rem;font-variant-numeric:tabular-nums;line-height:1.35}}
.st-key-min3178_technical .min3178-resistance{{color:{red}}}
.st-key-min3178_technical .min3178-support{{color:{green}}}
.st-key-min3178_technical .min3178-low{{color:{gold}}}
</style>'''


def title_html(dark):
    from technical_visual_v3204 import css
    return css(dark) + compact_css(dark) + f'<h3 class="min3178-title">{escape(TITLE)}</h3>'


def levels_html(items, current=None):
    items=list(items)
    if len(items)!=3:raise ValueError('Expected three existing price levels')
    classes=('resistance','support','low')
    base = '<div class="min3178-levels">'+''.join(
        f'<div class="min3178-level"><small>{escape(str(label))}</small><b class="min3178-{kind}">{escape(str(value))}</b></div>'
        for kind,(label,value) in zip(classes,items))+'</div>'

    if current is None:
        return base
    # The current quote is display-only; all reference levels are unchanged.
    from stock_foundation_v310 import number, fmt_vn
    import re
    code, close, header_price, metric, dark = current
    value = number(close)
    header = number(header_price)
    same = value is not None and header is not None and abs(value-header) < 1e-8
    color = str(metric.get('px_color', '')) if same else ''
    if not re.fullmatch(r'#[0-9a-fA-F]{6}', color):
        color = 'inherit'
    label = 'Giá hiện tại' if same else 'Giá đóng cửa Ngày'
    change = str(metric.get('px_chg') or '') if same else ''
    val = fmt_vn(value,2) if value is not None and value > 0 else '—'
    card = (f'<div class="min3178-level min3191-current"><small>{label}</small>'
            f'<b style="color:{color}">{escape(str(code))} | {escape(val)}</b>'
            + (f'<small class="min3191-change" style="color:{color}">{escape(change)}</small>' if change and val != '—' else '') + '</div>')
    # Scope styles to the four-card grid; never touch other cards or chart CSS.
    green, red, gold = ('#77C8BA','#FF8995','#E9BE74') if dark else ('#00804B','#B91C28','#805700')
    css = f'''<style>
.min3191-price-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,140px),1fr));gap:6px;margin:0}}
.min3191-price-grid .min3178-level{{min-width:0;padding:6px 9px;border:1px solid var(--phr-line,var(--line,#8993a0));border-radius:7px;background:var(--phr-card,transparent)}}
.min3191-price-grid .min3178-level small{{display:block;color:var(--phr-muted,inherit);font-size:.75rem;line-height:1.35;overflow-wrap:anywhere}}
.min3191-price-grid .min3178-level b{{display:block;font-size:1.05rem;font-variant-numeric:tabular-nums;line-height:1.35;overflow-wrap:anywhere}}
.min3191-price-grid .min3178-resistance{{color:{red}}}.min3191-price-grid .min3178-support{{color:{green}}}.min3191-price-grid .min3178-low{{color:{gold}}}
</style>'''
    return css + base.replace('<div class="min3178-levels">','<div class="min3178-levels min3191-price-grid">'+card,1)
