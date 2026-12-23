"""Scoped PHR technical presentation. No price or scoring calculations."""
from html import escape


def css(dark):
    # Same restrained emerald/slate visual language as the PHR overview.
    palette = (dict(red='#F08089', green='#78D5B9', amber='#E5BA68', gray='#A7B5C9', panel='#1B2530', text='#EAF5F4', muted='#A7B5C9', border='#344350', head='linear-gradient(105deg,#20594E 0%,#19383D 55%,#1A242F 100%)', card='linear-gradient(120deg,#23403F 0%,#243141 72%)', soft='linear-gradient(120deg,#203338 0%,#1B2530 78%)', headtext='#EAF5F4', accent='#78D5B9') if dark else dict(red='#B91C28', green='#00784B', amber='#805700', gray='#526375', panel='#FFFFFF', text='#14243D', muted='#526375', border='#D9E4E1', head='linear-gradient(105deg,#16376F 0%,#0A6870 52%,#00804B 100%)', card='linear-gradient(120deg,#F2F8F5 0%,#FFFFFF 80%)', soft='linear-gradient(120deg,#EEF6F2 0%,#FFFFFF 85%)', headtext='#FFFFFF', accent='#00804B'))
    root='.st-key-min3178_technical'
    tokens=';'.join('--v3205-'+k+':'+v for k,v in palette.items())
    rules=[root+'{'+tokens+'}']
    for tone in ('red','green','amber','gray'):
        rules.append(root+' .min311-views .min311-view[data-tone="'+tone+'"]{--v3205-status:var(--v3205-'+tone+')}')
    body = """
ROOT h3.min3178-title{background:var(--v3205-head)!important;color:var(--v3205-headtext)!important;border-left:3px solid var(--v3205-accent)!important;border-radius:7px;padding:10px 12px!important;font-size:17px!important;line-height:1.35}
ROOT .min311-views{gap:9px!important;grid-template-columns:repeat(auto-fit,minmax(min(100%,215px),1fr));align-items:stretch}
ROOT .min311-views .min311-view{--v3205-status:var(--v3205-gray);border:1px solid var(--v3205-border)!important;border-radius:8px;padding:11px 12px!important;min-width:0;background:var(--v3205-card)!important;box-shadow:none!important;color:var(--v3205-text);line-height:1.45!important;font-size:13px;box-sizing:border-box}
ROOT .min311-view .min311-muted{font-size:12px!important;font-weight:750!important;color:var(--v3205-text)!important;line-height:1.45!important;margin-bottom:6px;overflow-wrap:anywhere}
ROOT .min311-view .min3202-ma-note{display:inline;max-width:100%;border:0!important;border-radius:0;padding:0!important;margin:0!important;color:var(--v3205-muted)!important;font-size:11px!important;font-weight:500!important;overflow-wrap:anywhere;background:none!important;box-shadow:none!important}
ROOT .min311-view .min311-status{display:block;font-size:17px!important;font-weight:800;line-height:1.3;color:var(--v3205-status)!important;margin-bottom:5px;overflow-wrap:anywhere}
ROOT .min311-view .min311-detail{font-size:13px;color:var(--v3205-text);line-height:1.5}
ROOT .min3191-price-grid{gap:9px!important;grid-template-columns:repeat(auto-fit,minmax(min(100%,140px),1fr));margin:4px 0 8px}
ROOT .min3191-price-grid .min3178-level{border:1px solid var(--v3205-border)!important;border-radius:8px;padding:10px 12px!important;min-width:0;background:var(--v3205-card)!important;box-shadow:none!important;box-sizing:border-box}
ROOT .min3191-price-grid .min3178-level b{font-size:22px!important;font-weight:800;line-height:1.35}
ROOT .min3191-price-grid .min3178-level small{font-size:12px!important;color:var(--v3205-muted);line-height:1.45}
ROOT .min3191-price-grid .min3178-level .min3191-change{font-weight:600}
ROOT .min3191-price-grid .min3178-resistance{color:var(--v3205-red)!important}
ROOT .min3191-price-grid .min3178-support{color:var(--v3205-green)!important}
ROOT .min3191-price-grid .min3178-low{color:var(--v3205-amber)!important}
ROOT .v3204-scenarios{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:9px;margin:4px 0}
ROOT .v3204-scenario{min-width:0;padding:10px 12px;border-radius:8px;border:1px solid var(--v3205-border);background:var(--v3205-soft);color:var(--v3205-text);font-size:13px;line-height:1.55;overflow-wrap:anywhere;box-sizing:border-box}
ROOT .v3204-scenario[data-tone="green"]{--v3205-scenario:var(--v3205-green)}
ROOT .v3204-scenario[data-tone="red"]{--v3205-scenario:var(--v3205-red)}
ROOT .v3204-scenario strong{display:block;color:var(--v3205-scenario);font-size:14px;line-height:1.35;margin-bottom:5px}
ROOT .mvs-side{border-radius:8px!important;padding:11px!important;background:var(--v3205-soft)!important;border:1px solid var(--v3205-border)!important;container-type:inline-size}
ROOT .mvs-side .mvs-grid{gap:6px!important}
ROOT .mvs-side .mvs-item{border:0!important;border-radius:0;padding:6px 3px!important;background:transparent!important;box-shadow:none!important;min-width:0}
ROOT .mvs-side .mvs-label{min-height:26px!important;font-size:11px!important;color:var(--v3205-muted)!important;overflow-wrap:anywhere}
ROOT .mvs-side .mvs-score{font-size:26px!important;font-weight:800;line-height:1.25;font-variant-numeric:tabular-nums}
ROOT .mvs-side .mvs-badge{font-size:11px!important;padding:2px 4px!important;border-radius:5px}
ROOT .mvs-side .mvs-bar{height:4px!important;margin:6px auto 3px!important}
ROOT .mvs-side details{border:0!important;border-top:1px solid var(--v3205-border)!important;border-radius:0;margin:6px 0 0!important;padding:7px 0!important;background:transparent!important}
ROOT .mvs-side .v3204-score-note{margin-top:6px;color:var(--v3205-text);font-size:12px;line-height:1.5}
ROOT .mvs-side .v3204-score-contrast{margin:6px 0;padding:4px 0;background:transparent!important;border:0!important;color:var(--v3205-amber);font-weight:700;font-size:12px}
@container (max-width:310px){ROOT .mvs-side .mvs-grid{grid-template-columns:1fr!important}ROOT .mvs-side .mvs-item{padding:6px!important}}
"""
    return '<style>'+rules[0]+body.replace('ROOT',root)+''.join(rules[1:])+'</style>'


def scenarios_html(scenarios):
    items=[]
    for tone,(title,detail) in zip(('green','red'),scenarios):
        items.append(f'<div class="v3204-scenario" data-tone="{tone}"><strong>{escape(str(title))}</strong><div>{escape(str(detail))}</div></div>')
    return '<div class="v3204-scenarios">'+''.join(items)+'</div>'
