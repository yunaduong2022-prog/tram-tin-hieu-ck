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
    return compact_css(dark) + f'<h3 class="min3178-title">{escape(TITLE)}</h3>'


def levels_html(items):
    items=list(items)
    if len(items)!=3:raise ValueError('Expected three existing price levels')
    classes=('resistance','support','low')
    return '<div class="min3178-levels">'+''.join(
        f'<div class="min3178-level"><small>{escape(str(label))}</small><b class="min3178-{kind}">{escape(str(value))}</b></div>'
        for kind,(label,value) in zip(classes,items))+'</div>'
