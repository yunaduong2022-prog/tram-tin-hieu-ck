"""Chart-first native toolbar; presentation only. No price or strategy changes."""


def technical_first(items):
    """Stable ordering; keep every existing destination and label."""
    return sorted(items, key=lambda item: item[0] != 'technical')


def compact_css():
    # All selectors are gated by the stock chart workspace. Do not affect other pages.
    return '''<style>
.stApp:has(.st-key-min3314_nav_slot) :is(.block-container,[data-testid="stMainBlockContainer"]){padding-top:2rem!important;}
.stApp:has(.st-key-min3314_nav_slot) [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"],
.stApp:has(.st-key-min3314_nav_slot) [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"]{gap:.4rem!important;}
.stApp:has(.st-key-min3314_nav_slot) .st-key-min272-brand-row .brand-hero{min-height:48px!important;height:auto!important;padding:5px 10px!important;}
.stApp:has(.st-key-min3314_nav_slot) .st-key-min272-brand-row .brand-av{width:36px!important;height:36px!important;}
.stApp:has(.st-key-min3314_nav_slot) .st-key-min272-brand-row .brand-ttl h1{font-size:16px!important;line-height:1.25!important;}
.stApp:has(.st-key-min3314_nav_slot) .st-key-min272-brand-row .brand-ttl p{font-size:11px!important;line-height:1.25!important;margin:1px 0!important;}
.stApp:has(.st-key-min3314_nav_slot) .st-key-min272-eod-caption{display:none!important;}
.stApp:has(.st-key-min3314_nav_slot) .st-key-mega-nav [data-testid="stVerticalBlock"]{gap:.15rem!important;}
.stApp:has(.st-key-min3314_nav_slot) .st-key-mega-nav button{min-height:30px!important;padding:3px 8px!important;}
.st-key-min3313_chart_first .st-key-min3194_chart_workspace .st-key-min3193_chart_toolbar{position:static!important;inset:auto!important;width:min(100%,530px)!important;max-width:100%!important;margin:0 0 0 auto!important;padding:0!important;z-index:auto!important;}
.st-key-min3313_chart_first .st-key-min3193_chart_toolbar [data-testid="stHorizontalBlock"]{align-items:center!important;justify-content:flex-end!important;gap:5px!important;flex-wrap:wrap!important;}
.st-key-min3313_chart_first .st-key-min3193_chart_toolbar [data-testid="stColumn"]{min-width:0!important;}
.st-key-min3313_chart_first .st-key-min3193_chart_toolbar [data-testid="stColumn"]:nth-child(1){flex:1 1 125px!important;width:auto!important;min-width:110px!important;}
.st-key-min3313_chart_first .st-key-min3193_chart_toolbar [data-testid="stColumn"]:nth-child(2){flex:0 0 44px!important;width:44px!important;}
.st-key-min3313_chart_first .st-key-min3193_chart_toolbar [data-testid="stColumn"]:nth-child(3){flex:0 0 72px!important;width:72px!important;}
.st-key-min3313_chart_first .st-key-min3193_chart_toolbar [data-testid="stColumn"]:nth-child(4){flex:0 0 126px!important;width:126px!important;}
.st-key-min3313_chart_first .st-key-min3193_chart_toolbar [data-testid="stColumn"]:nth-child(5){flex:0 0 62px!important;width:62px!important;}
.st-key-min3313_chart_first .st-key-min3193_chart_toolbar button{min-height:34px!important;padding:3px 7px!important;white-space:nowrap!important;}
.st-key-min3313_chart_first .st-key-min3193_chart_toolbar .st-key-wl_star button{width:100%!important;}
@media(max-width:600px){
 .st-key-min3313_chart_first .st-key-min3194_chart_workspace .st-key-min3193_chart_toolbar{width:100%!important;margin:0!important;}
 .st-key-min3313_chart_first .st-key-min3193_chart_toolbar [data-testid="stColumn"]:nth-child(1){flex:1 1 100px!important;min-width:100px!important;}
 .st-key-min3313_chart_first .st-key-min3193_chart_toolbar [data-testid="stColumn"]:nth-child(4){flex:1 1 106px!important;min-width:106px!important;}
}
</style>'''
