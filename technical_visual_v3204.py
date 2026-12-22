"""Scoped PHR technical presentation. No price or scoring calculations."""
from html import escape


def css(dark):
    palette = (dict(red='#ff8997', green='#63dfb1', amber='#f2c777', gray='#aab9ca', panel='#1b2633', text='#edf4fc', muted='#b5c4d3', border='#394b5e', redbg='#342331', greenbg='#12332f', amberbg='#342d23', graybg='#232e3a') if dark else dict(red='#b91c35', green='#00785b', amber='#805400', gray='#516175', panel='#ffffff', text='#162334', muted='#516175', border='#cbd7df', redbg='#fff0f2', greenbg='#e8f8f0', amberbg='#fff6e3', graybg='#f1f5f8'))
    root='.st-key-min3178_technical'
    tokens=';'.join('--v3204-'+k+':'+v for k,v in palette.items())
    rules = [root+'{'+tokens+'}']
    for tone in ('red','green','amber','gray'):
        rules.append(root+' .min311-view[data-tone="'+tone+'"]{--v3204-accent:var(--v3204-'+tone+');--v3204-tint:var(--v3204-'+tone+'bg)}')
    body = """
ROOT .min311-views{gap:10px!important;grid-template-columns:repeat(auto-fit,minmax(min(100%,215px),1fr));align-items:stretch}
ROOT .min311-views .min311-view{--v3204-accent:var(--v3204-gray);--v3204-tint:var(--v3204-graybg);border:1px solid var(--v3204-border)!important;border-radius:10px;padding:12px!important;min-width:0;background:linear-gradient(145deg,var(--v3204-tint),var(--v3204-panel) 95%)!important;box-shadow:inset 0 3px var(--v3204-accent);color:var(--v3204-text);line-height:1.5!important;font-size:13px}
ROOT .min311-views .min311-view[data-tone]{border-color:var(--v3204-accent)!important}
ROOT .min311-view .min311-muted{font-size:13px!important;font-weight:800!important;color:var(--v3204-text)!important;line-height:1.45!important;margin-bottom:9px}
ROOT .min311-view .min3202-ma-note{display:inline-block;max-width:100%;border:1px solid var(--v3204-border);border-radius:6px;padding:2px 5px;margin-top:3px;color:var(--v3204-muted)!important;font-size:11px!important;font-weight:600!important;overflow-wrap:anywhere;box-sizing:border-box}
ROOT .min311-view .min311-status{display:block;font-size:17px!important;font-weight:800;line-height:1.3;color:var(--v3204-accent)!important;margin-bottom:5px;overflow-wrap:anywhere}
ROOT .min311-view .min311-detail{font-size:13px;color:var(--v3204-text);line-height:1.5}
ROOT .min3191-price-grid{gap:10px!important;grid-template-columns:repeat(auto-fit,minmax(min(100%,140px),1fr));margin:4px 0 8px}
ROOT .min3191-price-grid .min3178-level{border:1px solid var(--v3204-border)!important;border-radius:10px;padding:10px 12px!important;min-width:0;background:var(--v3204-panel)!important;box-shadow:inset 0 3px var(--v3204-gray)}
ROOT .min3191-price-grid .min3178-level:has(.min3178-resistance){box-shadow:inset 0 3px var(--v3204-red);background:var(--v3204-redbg)!important}
ROOT .min3191-price-grid .min3178-level:has(.min3178-support){box-shadow:inset 0 3px var(--v3204-green);background:var(--v3204-greenbg)!important}
ROOT .min3191-price-grid .min3178-level:has(.min3178-low){box-shadow:inset 0 3px var(--v3204-amber);background:var(--v3204-amberbg)!important}
ROOT .min3191-price-grid .min3178-level b{font-size:22px!important;font-weight:800;line-height:1.35}
ROOT .min3191-price-grid .min3178-level small{font-size:12px!important;color:var(--v3204-muted);line-height:1.45}
ROOT .min3191-price-grid .min3178-level .min3191-change{font-weight:700}
ROOT .min3191-price-grid .min3178-resistance{color:var(--v3204-red)!important}
ROOT .min3191-price-grid .min3178-support{color:var(--v3204-green)!important}
ROOT .min3191-price-grid .min3178-low{color:var(--v3204-amber)!important}
ROOT .v3204-scenarios{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:10px;margin:4px 0}
ROOT .v3204-scenario{min-width:0;padding:12px;border-radius:10px;border:1px solid var(--v3204-border);border-left:3px solid var(--v3204-accent);background:var(--v3204-tint);color:var(--v3204-text);font-size:13px;line-height:1.55;overflow-wrap:anywhere}
ROOT .v3204-scenario[data-tone="green"]{--v3204-accent:var(--v3204-green);--v3204-tint:var(--v3204-greenbg)}
ROOT .v3204-scenario[data-tone="red"]{--v3204-accent:var(--v3204-red);--v3204-tint:var(--v3204-redbg)}
ROOT .v3204-scenario strong{display:block;color:var(--v3204-accent);font-size:15px;line-height:1.35;margin-bottom:5px}
ROOT .mvs-side{border-radius:12px!important;padding:10px!important;background:var(--v3204-panel)!important;border-color:var(--v3204-border)!important}
ROOT .mvs-side .mvs-grid{gap:6px!important}
ROOT .mvs-side .mvs-item{border:1px solid var(--v3204-border)!important;border-radius:8px;padding:8px 3px!important;background:var(--v3204-graybg)}
ROOT .mvs-side .mvs-label{min-height:26px!important;font-size:11px!important}
ROOT .mvs-side .mvs-score{font-size:26px!important;font-weight:800;line-height:1.25}
ROOT .mvs-side .mvs-badge{font-size:11px!important;padding:2px 4px!important;border-radius:5px}
ROOT .mvs-side .mvs-bar{height:5px!important;margin:6px auto 3px!important}
ROOT .mvs-side details{border:1px solid var(--v3204-border)!important;border-radius:7px;margin:7px 0 0!important;padding:8px!important}
ROOT .mvs-side .v3204-score-note{margin-top:8px;color:var(--v3204-text);font-size:12px;line-height:1.5}
ROOT .mvs-side .v3204-score-contrast{margin:7px 0;padding:7px 9px;background:var(--v3204-amberbg);border-left:3px solid var(--v3204-amber);border-radius:5px;color:var(--v3204-amber);font-weight:700;font-size:12px}
@container (max-width:340px){ROOT .mvs-side .mvs-grid{grid-template-columns:1fr!important}ROOT .mvs-side .mvs-item{padding:7px!important}}
"""
    # Accent rules must win over the base default variables.
    return '<style>'+rules[0]+body.replace('ROOT',root)+''.join(r.replace(' .min311-view[',' .min311-views .min311-view[') for r in rules[1:])+'</style>'


def scenarios_html(scenarios):
    items=[]
    for tone,(title,detail) in zip(('green','red'),scenarios):
        items.append(f'<div class="v3204-scenario" data-tone="{tone}"><strong>{escape(str(title))}</strong><div>{escape(str(detail))}</div></div>')
    return '<div class="v3204-scenarios">'+''.join(items)+'</div>'
