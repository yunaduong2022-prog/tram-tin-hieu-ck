"""Trạm Tín Hiệu: giao diện Sáng/Tối, mặc định tối cho mỗi phiên mới.

Giữ API cũ (PALETTE, toggle, mode, is_dark, inject, style_fig, style_df,
plotly_template) để các phần còn lại tiếp tục hoạt động.
"""
import streamlit as st

DARK = {
    "bg": "#131720", "bg2": "#181D28", "card": "#1D2432",
    "card2": "#252E3E", "line": "#303B4D", "line2": "#293344",
    "txt": "#E6EDF5", "txt2": "#F3F6FA", "muted": "#A7B5C9",
    "accent": "#2DD4A7", "red": "#FF6B81", "green": "#4ADE80",
    "amber": "#F5B942", "gold": "#E0B565", "cream": "#FCF8DF",
    "hero": "#1A3B32", "tag-red-bg": "#3A1A22",
    "tag-green-bg": "#0F2E26", "tag-amber-bg": "#3A2E12",
    "tag-gray-bg": "#262D38", "tag-green-fg": "#86EFAC",
    "tag-amber-fg": "#F5B942", "tag-gray-fg": "#B1BAC4",
    "bar": "#303B4D", "shadow": "rgba(0,0,0,.5)",
}
LIGHT = {'bg': '#F3F5F5',
 'bg2': '#F0F5F3',
 'card': '#FFFFFF',
 'card2': '#F0F5F3',
 'line': '#DCE4E1',
 'line2': '#E5EAE8',
 'txt': '#101820',
 'txt2': '#101820',
 'muted': '#65717D',
 'accent': '#00875A',
 'red': '#D71920',
 'green': '#00804B',
 'amber': '#805700',
 'gold': '#AC7900',
 'cream': '#FCF8DF',
 'hero': '#163D31',
 'tag-red-bg': '#F8E6E9',
 'tag-green-bg': '#D9EDE2',
 'tag-amber-bg': '#F6EACF',
 'tag-gray-bg': '#E4EBE6',
 'tag-green-fg': '#00804B',
 'tag-amber-fg': '#805700',
 'tag-gray-fg': '#65717D',
 'bar': '#DCE4E1',
 'shadow': 'rgba(17,47,35,.12)'}
# Tương thích các module chỉ đọc PALETTE ở thời điểm import.
PALETTE = DARK


# MIN_GLOBAL_UI_281: native theme source
# MIN_GLOBAL_UI_283: native browser probe
_MIN283_JS = '\nexport default function({parentElement, data, setStateValue}) {\n    const probe = parentElement.querySelector(\'#min283-native-probe\');\n    if (!probe) return;\n    let last = data?.reported ?? null;\n    let candidate = null;\n    let count = 0;\n    function sample() {\n        // Only the native Streamlit theme token; never inspect the app\'s overridden background.\n        const raw = getComputedStyle(probe).backgroundColor;\n        const m = raw.match(/^rgba?\\(\\s*(\\d+(?:\\.\\d+)?)\\s*,\\s*(\\d+(?:\\.\\d+)?)\\s*,\\s*(\\d+(?:\\.\\d+)?)(?:\\s*,\\s*(\\d+(?:\\.\\d+)?))?\\s*\\)$/);\n        if (!m || (m[4] !== undefined && Number(m[4]) < 0.99)) { candidate = null; count = 0; return; }\n        const appearance = 0.2126 * Number(m[1]) + 0.7152 * Number(m[2]) + 0.0722 * Number(m[3]) >= 128 ? \'light\' : \'dark\';\n        if (appearance === candidate) count += 1;\n        else { candidate = appearance; count = 1; }\n        if (count >= 2 && appearance !== last) {\n            last = appearance;\n            setStateValue(\'appearance\', appearance);\n        }\n    }\n\n    // V3184: a single selected link, based on explicit navigation or manual scroll.\n    const doc = parentElement.ownerDocument;\n    const win = doc.defaultView;\n    const aliases = {\'phr-snapshot-top\':\'chart\',\'phr-snapshot-minbusiness\':\'overview\',\'phr-snapshot-minkq\':\'finance\',\'phr-snapshot-minprofit\':\'finance\',\'phr-snapshot-mincash\':\'finance\',\'phr-snapshot-minvalue\':\'valuation\',\'min3177-valuation-panel\':\'valuation\',\'phr-snapshot-minbroker\':\'broker\',\'phr-snapshot-minrisk\':\'thesis\'};\n    let lockedHash = win.location.hash;\n    let manual = !lockedHash;\n    let graceUntil = Date.now()+800;\n    function activeKey(hash) {\n        const id = hash.replace(/^#/, \'\');\n        return id.startsWith(\'min311-\') ? id.slice(7) : aliases[id];\n    }\n    function releaseNav(){ manual = true; }\n    function navKey(e){ if([\'ArrowDown\',\'ArrowUp\',\'PageDown\',\'PageUp\',\'Home\',\'End\',\' \'].includes(e.key) && !e.target?.closest?.(\'input,textarea,select,button,[contenteditable]\')) releaseNav(); }\n    function navClick(e){\n        const a = e.target.closest(\'a[href^="#"]\');\n        if (!a || !activeKey(a.hash) || !doc.getElementById(a.hash.slice(1))) return;\n        lockedHash = a.hash; manual = false; graceUntil=Date.now()+800;\n        const nav=doc.querySelector(\'nav.min311-nav\');\n        if(nav) doc.getElementById(a.hash.slice(1)).style.setProperty(\'scroll-margin-top\', Math.max(125,nav.getBoundingClientRect().height+80)+\'px\',\'important\');\n        syncResearchNav();\n    }\n    function navHash(){ lockedHash=win.location.hash; manual=!lockedHash;graceUntil=Date.now()+800;syncResearchNav(); }\n    doc.addEventListener(\'click\',navClick,true);\n    doc.addEventListener(\'wheel\',releaseNav,{passive:true,capture:true});\n    doc.addEventListener(\'touchmove\',releaseNav,{passive:true,capture:true});\n    doc.addEventListener(\'keydown\',navKey,true);\n    win.addEventListener(\'hashchange\',navHash);\n    function navScroll(){if(Date.now()>graceUntil)releaseNav();}\n    doc.addEventListener(\'scroll\',navScroll,true);\n    function syncResearchNav() {\n        const nav = doc.querySelector(\'nav.min311-nav\');\n        if (!nav) return;\n        const links = Array.from(nav.querySelectorAll(\'a[href^="#min311-"]\'));\n        const items = links.map(a => ({a, target: doc.getElementById(a.hash.slice(1))})).filter(x => x.target && x.target.getClientRects().length);\n        if (!items.length) return;\n        const navRect = nav.getBoundingClientRect();\n        // Match the actual anchor landing offset, including a wrapped sticky menu.\n        const threshold = Math.max(160, navRect.bottom + 40, navRect.height + 82);\n        const key = activeKey(lockedHash);\n        const explicit = items.find(x => activeKey(x.a.hash) === key);\n        let chosen = !manual && explicit ? explicit : items[0];\n        if (manual || !explicit) {\n            let best=-Infinity;\n            items.forEach(x=>{\n                const y=x.target.getBoundingClientRect().top;\n                const margin = parseFloat(win.getComputedStyle(x.target).scrollMarginTop) || 0;\n                const limit = Math.max(threshold, margin + 2);\n                if(y<=limit && (y>best+1 || (Math.abs(y-best)<=1 && x===explicit))) {chosen=x;best=y;}\n            });\n        }\n        nav.setAttribute(\'data-min3184-active\',\'1\');\n        nav.removeAttribute(\'data-min3174-active\');\n        links.forEach(a=>{\n            const active=a===chosen.a;\n            if(active)a.setAttribute(\'aria-current\',\'location\');else a.removeAttribute(\'aria-current\');\n            // Inline important wins against historical :target/focus rules in either theme.\n            a.style.setProperty(\'background\',active?\'var(--phr-card,var(--card2,#8994a022))\':\'transparent\',\'important\');\n            a.style.setProperty(\'color\',active?\'var(--phr-accent,var(--accent,#00875A))\':\'var(--phr-text,var(--txt,#65717D))\',\'important\');\n            a.style.setProperty(\'box-shadow\',active?\'inset 0 -2px var(--phr-accent,var(--accent,#00875A))\':\'none\',\'important\');\n        });\n    }\n    sample();\n    syncResearchNav();\n    const timer = setInterval(() => { sample(); syncResearchNav(); }, 250);\n    return () => {\n        clearInterval(timer);\n        doc.removeEventListener(\'click\',navClick,true);\n        doc.removeEventListener(\'wheel\',releaseNav,true);\n        doc.removeEventListener(\'touchmove\',releaseNav,true);\n        doc.removeEventListener(\'keydown\',navKey,true);\n        doc.removeEventListener(\'scroll\',navScroll,true);\n        win.removeEventListener(\'hashchange\',navHash);\n    };\n}\n'

_MIN283_RENDERER = None


def _min283_read_probe():
    result = st.session_state.get("min283_native_theme_probe")
    value = getattr(result, "appearance", None)
    return value if value in ("light", "dark") else None


def _min283_on_theme_change():
    value = _min283_read_probe()
    if value is not None:
        st.session_state["_min283_browser_mode"] = value
        st.session_state["_min_native_theme_last"] = value
        st.session_state["_min283_probe_seen"] = value


def sync_native_theme():
    """Mount once before page rendering, including Focus Mode; no periodic Python reruns."""
    global _MIN283_RENDERER
    try:
        if _MIN283_RENDERER is None:
            _MIN283_RENDERER = st.components.v2.component(
                "min_trading_native_theme_283",
                html='<span id="min283-native-probe" aria-hidden="true"></span>',
                css='#min283-native-probe { display:block; width:1px; height:1px; background-color:var(--st-background-color,transparent); }',
                js=_MIN283_JS,
            )
        with st.container(key="min283-probe-host"):
            result = _MIN283_RENDERER(key="min283_native_theme_probe", height=1,
                data={"reported": _min283_read_probe()},
                on_appearance_change=_min283_on_theme_change)
        value = getattr(result, "appearance", None)
        if value in ("light", "dark") and value != st.session_state.get("_min283_probe_seen"):
            st.session_state["_min283_probe_seen"] = value
            st.session_state["_min283_browser_mode"] = value
            st.session_state["_min_native_theme_last"] = value
    except Exception:
        # Old/unsupported component runtime: use the original native context + manual sync.
        st.session_state.pop("_min283_browser_mode", None)


def _min283_manual_sync():
    try:
        value = st.context.theme.type
    except (AttributeError, KeyError, TypeError):
        value = None
    if value in ("light", "dark"):
        st.session_state["_min283_browser_mode"] = value
        st.session_state["_min_native_theme_last"] = value


def mode() -> str:
    """Native Streamlit theme is authoritative; CSS is not a theme selector."""
    browser = st.session_state.get("_min283_browser_mode")
    if browser in ("dark", "light"):
        return browser
    try:
        reported = st.context.theme.type
    except (AttributeError, KeyError, TypeError):
        reported = None
    if reported in ("dark", "light"):
        st.session_state["_min_native_theme_last"] = reported
        return reported
    return st.session_state.get("_min_native_theme_last", "dark") if st.session_state.get("_min_native_theme_last") in ("dark", "light") else "dark"


def is_dark() -> bool:
    return mode() == "dark"


def palette() -> dict:
    return DARK if is_dark() else LIGHT


def toggle(container=None):
    """Native menu controls appearance; keep a manual fallback for unsupported clients."""
    target = container if container is not None else st
    target.button("◐", key="min281_theme_sync", help="Đổi Sáng/Tối trong menu ⋮. Giao diện tự đồng bộ; nhấn đây nếu trình duyệt chưa đồng bộ.", on_click=_min283_manual_sync, use_container_width=False)


def plotly_template() -> str:
    return "plotly_dark" if is_dark() else "plotly_white"


def style_fig(fig):
    """Nền trong suốt và màu chữ theo bảng màu đang chọn."""
    p = palette()
    fig.update_layout(
        template=plotly_template(),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=p["txt"]),
        hoverlabel=dict(bgcolor=p["card"], font=dict(color=p["txt"])),
    )
    if not is_dark():
        fig.update_layout(paper_bgcolor=p["card"], plot_bgcolor=p["card"])
        fig.update_xaxes(gridcolor=p["line"])
        fig.update_yaxes(gridcolor=p["line"])
        # V3174: style the existing indicator labels, not the chart engine.
        for annotation in getattr(getattr(fig, "layout", None), "annotations", ()) or ():
            if (annotation.xref != "paper" or annotation.yref != "paper"
                    or annotation.showarrow is not False or annotation.font.size != 11
                    or (annotation.x, annotation.yanchor, annotation.xanchor) not in
                    ((0.985, "top", "right"), (0.996, "bottom", "right"), (0.004, "top", "left"))):
                continue
            text = annotation.text or ""
            if not text.startswith(("VOL:", "<b style=\"color:#CBD2DC\">VNINDEX", "VNINDEX:", "RS =", "MACD(12,26,9)", "RSI(14):", "StochRSI  %K:")):
                continue
            for before, after in (("#CBD2DC", "#101820"), ("#F59E0B", "#805700"),
                                  ("#3B82F6", "#2859AD"), ("#8B5CF6", "#6335B0")):
                text = text.replace(before, after)
            annotation.text = text
            if annotation.bgcolor == "rgba(14,27,23,0.78)":
                annotation.bgcolor = "#FFFFFF"
    return fig


def style_df(df):
    p = palette()
    return df.style.set_properties(**{"background-color": p["card"], "color": p["txt"]})


FINANCE_LIGHT_CSS = '''
/* MIN_FINANCE_LIGHT_V2 — broker/terminal light theme; dark theme untouched. */
:root{--min-finance-header:#173E32;--min-finance-selected:#D7E9DD;--min-finance-gold:#B48127}
.stApp [data-testid="stMain"]{background:linear-gradient(180deg,#EDF3EF 0%,#F2F6F2 75%)!important}
.stApp [data-testid="stSidebar"]{border-right:1px solid var(--line)!important}
.stApp .brand-hero{box-shadow:0 7px 24px rgba(20,57,44,.15);border:1px solid #426552}
/* The global Markdown text override had made the dark hero tagline unreadable. */
.stApp .brand-hero .brand-ttl p{color:#EDF5EB!important;opacity:.91!important}
.stApp .brand-hero .brand-pill{color:#F7F8E7!important}
/* Three-layer market navigation: distinguish active tab without large solid blocks. */
.stApp .st-key-mega-nav{background:#E3ECE6!important;border-bottom:1px solid #BFD2C6!important}
.stApp .st-key-nav-filter-groups{background:#EAF1EC!important;border-top:1px solid #CADACF!important}
.stApp .st-key-nav-sub{background:#F4F7F3!important;border-top:1px solid #D0DFD4!important}
.stApp .st-key-mega-nav button{color:#244B3C!important;font-weight:700!important}
.stApp .st-key-mega-nav button:hover{background:#D9E8DE!important;color:#0B5B44!important}
.stApp .st-key-mega-nav button[aria-checked="true"],
.stApp .st-key-mega-nav button[aria-pressed="true"]{color:#075D45!important;border-bottom-color:#08795A!important;background:#DDEDE2!important}
.stApp .st-key-nav-filter-groups button[aria-checked="true"],
.stApp .st-key-nav-filter-groups button[aria-pressed="true"]{background:#D7E9DD!important}
/* Streamlit's base config is still dark; pill buttons need explicit light surfaces.
   This avoids dark pills with dark text after selecting the light UI. */
.stApp [data-testid="stPills"] button,
.stApp [data-testid="stSegmentedControl"] button,
.stApp [data-testid="stButtonGroup"] button{
  color:#183E30!important;background:#F5FAF5!important;
  border:1px solid #BFD4C7!important;box-shadow:none!important;
}
.stApp [data-testid="stPills"] button *,
.stApp [data-testid="stSegmentedControl"] button *,
.stApp [data-testid="stButtonGroup"] button *{color:inherit!important}
.stApp [data-testid="stPills"] button[aria-checked="true"],
.stApp [data-testid="stPills"] button[aria-pressed="true"],
.stApp [data-testid="stSegmentedControl"] button[aria-checked="true"],
.stApp [data-testid="stSegmentedControl"] button[aria-pressed="true"],
.stApp [data-testid="stButtonGroup"] button[aria-checked="true"],
.stApp [data-testid="stButtonGroup"] button[aria-pressed="true"]{
  color:#075E43!important;background:#D6EEE0!important;
  border-color:#1E9975!important;font-weight:800!important;
}
/* Re-apply the nav's flat market tabs after generic widget buttons. */
.stApp .st-key-mega-nav [data-testid="stButtonGroup"] button,
.stApp .st-key-nav-filter-groups [data-testid="stButtonGroup"] button,
.stApp .st-key-nav-sub [data-testid="stButtonGroup"] button{
  border:0!important;border-bottom:2px solid transparent!important;
  border-radius:0!important;background:transparent!important;
}
.stApp .st-key-mega-nav [data-testid="stButtonGroup"] button[aria-checked="true"],
.stApp .st-key-mega-nav [data-testid="stButtonGroup"] button[aria-pressed="true"],
.stApp .st-key-nav-filter-groups [data-testid="stButtonGroup"] button[aria-checked="true"],
.stApp .st-key-nav-filter-groups [data-testid="stButtonGroup"] button[aria-pressed="true"],
.stApp .st-key-nav-sub [data-testid="stButtonGroup"] button[aria-checked="true"],
.stApp .st-key-nav-sub [data-testid="stButtonGroup"] button[aria-pressed="true"]{
  color:#08664C!important;border-bottom-color:#08795A!important;
  background:#DCECE1!important;
}
.stApp .stButton>button,.stApp .stDownloadButton>button{
  background:#EEF5F0!important;border:1px solid #BDD2C4!important;
  color:#17382B!important;font-weight:650!important;
}
.stApp .stButton>button:hover,.stApp .stDownloadButton>button:hover{
  background:#DCEDE1!important;border-color:#16815E!important;color:#075B43!important;
}
.stApp [data-baseweb="select"]>div,.stApp [data-baseweb="base-input"],
.stApp input,.stApp textarea{background:#F5F9F5!important;color:#183C2D!important;
  border-color:#BDD2C4!important}
.stApp input::placeholder,.stApp textarea::placeholder{color:#657E70!important}
.stApp [data-testid="stTabs"] button[aria-selected="true"]{
  color:#087657!important;border-bottom:3px solid #087657!important;font-weight:800!important}
.stApp [data-testid="stTabs"] button[aria-selected="false"]{color:#4E685A!important}
.stApp [data-testid="stMetric"]{background:#F7FAF7;border:1px solid #D5E1D9;border-radius:12px;padding:10px 13px}
.stApp [data-testid="stDataFrame"]{border:1px solid #90B0A0!important;border-radius:11px;overflow:hidden}
/* Native dataframes use the selected Streamlit theme. */
.stApp [data-testid="stExpander"]{background:#F4F8F4!important;border-color:#CCDBD0!important}
.stApp [data-testid="stAlert"]{background:#E7F0E9!important;border:1px solid #C6D9CB!important}
/* Brand title shown above the sector terminal uses static light text by default. */
.stApp .dd-topbar .dd-brand-name{color:#163B2C!important}
.stApp .dd-topbar .dd-brand-gold{color:#A47422!important}
.stApp .dd-chip.lead,.stApp .dd-tag{color:#8B631D;border-color:#D4B467;background:#F8EDD4}
/* Professional table surfaces retain row separation, muted header, and trading colors. */
.stApp .stock-card,.stApp .card,.stApp .kq-stat,.stApp .dd-card,
.stApp .bk-wrap,.stApp .nn-wrap{box-shadow:0 3px 12px rgba(13,58,34,.06)}
.stApp .tp-tb thead th{letter-spacing:.15px}
.stApp .st-key-min-theme-selector button{border-radius:8px!important}
'''

# MIN_GLOBAL_UI_280: shared shell and widget palette
_GLOBAL_UI_280_COMMON = '\n/* MIN_GLOBAL_UI_280: shared shell, independent of route. */\n.stApp:not(:has(.st-key-min-screener27)) :is(.block-container,[data-testid="stMainBlockContainer"]){max-width:none!important;box-sizing:border-box!important;padding:3.4rem 20px 1.2rem!important;}\n.stApp [data-testid="stMainBlockContainer"] :is(.stElementContainer,[data-testid="stElementContainer"]):has([data-testid="stMarkdownContainer"] > style):not(:has([data-testid="stMarkdownContainer"] > :not(style))):not(:has([data-testid="stMarkdownContainer"] > style + *)){display:none!important;}\n.stApp:not(:has(.st-key-min-screener27)) [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"],\n.stApp:not(:has(.st-key-min-screener27)) [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"]{gap:.7rem!important;}\n.stApp:not(:has(.st-key-min-screener27)) .st-key-min272-brand-row{margin:0 0 8px!important;}\n.stApp:not(:has(.st-key-min-screener27)) .st-key-min272-brand-row [data-testid="stHorizontalBlock"]{align-items:center!important;gap:.6rem!important;}\n.stApp:not(:has(.st-key-min-screener27)) .st-key-min272-brand-row .brand-hero{min-height:64px!important;height:auto!important;padding:8px 12px!important;margin:0!important;gap:10px!important;box-sizing:border-box;overflow:visible!important;flex-wrap:wrap!important;}\n.stApp:not(:has(.st-key-min-screener27)) .brand-av{width:46px!important;height:46px!important;border-width:2px!important;box-sizing:border-box;}\n.stApp:not(:has(.st-key-min-screener27)) .brand-ttl{min-width:0!important;}\n.stApp:not(:has(.st-key-min-screener27)) .brand-ttl h1{font-size:17px!important;line-height:1.35!important;}\n.stApp:not(:has(.st-key-min-screener27)) .brand-ttl p{font-size:12px!important;line-height:1.45!important;}\n.stApp:not(:has(.st-key-min-screener27)) .st-key-min-theme-selector{margin:0!important;padding:0!important;}\n.stApp:not(:has(.st-key-min-screener27)) .st-key-mega-nav{margin:0 0 8px!important;padding:0 .4rem!important;top:3rem!important;}\n.stApp:not(:has(.st-key-min-screener27)) .st-key-mega-nav [data-testid="stVerticalBlock"]{gap:.2rem!important;}\n.stApp:not(:has(.st-key-min-screener27)) .st-key-mega-nav :is(.st-key-nav-filter-groups,.st-key-nav-sub){margin:0!important;padding:0!important;}\n.stApp:not(:has(.st-key-min-screener27)) .st-key-mega-nav [data-testid="stButtonGroup"] button{min-height:34px!important;padding:6px 10px!important;font-size:13px!important;line-height:1.3!important;}\n/* Native page titles only; leave charts, custom cards, HTML headings and metric typography alone. */\n.stApp:not(:has(.st-key-min-screener27)) [data-testid="stMainBlockContainer"] [data-testid="stHeading"] h1:not(.brand-ttl h1){font-size:24px!important;line-height:1.35!important;padding:0!important;margin:0!important;}\n.stApp:not(:has(.st-key-min-screener27)) [data-testid="stMainBlockContainer"] [data-testid="stHeading"] h2{font-size:20px!important;line-height:1.4!important;padding:.15rem 0!important;}\n.stApp [data-testid="stMainBlockContainer"] [data-testid="stCaptionContainer"] p{color:var(--min280-muted)!important;opacity:1!important;font-size:13px;line-height:1.5;}\n/* Only suppress redundant fresh-date caption if the brand already has a date; preserve stale warnings. */\n.stApp:has(.st-key-min272-brand-row .brand-pill) .st-key-min274-eod-fresh{display:none!important;}\n/* Do not hide the system toolbar, data warnings, or ordinary HTML blocks. */\n.stApp [data-testid="stMainBlockContainer"] [data-testid="stExpander"] summary:hover{background:var(--card2);border-radius:6px;}\n@media(max-width:800px){\n .stApp:not(:has(.st-key-min-screener27)) :is(.block-container,[data-testid="stMainBlockContainer"]){padding-left:12px!important;padding-right:12px!important;}\n .stApp:not(:has(.st-key-min-screener27)) .brand-ttl{min-width:0!important;}\n .stApp:not(:has(.st-key-min-screener27)) .brand-pill{max-width:100%;white-space:normal;}\n .stApp:not(:has(.st-key-min-screener27)) .st-key-mega-nav{position:relative!important;top:auto!important;}\n}\n'
_GLOBAL_UI_280_WIDGETS = '\nhtml body .stApp [data-baseweb="select"] > div{background:var(--min280-field)!important;border-color:var(--min280-border)!important;color:var(--min280-text)!important;}\nhtml body .stApp [data-baseweb="select"] > div > div:has(svg):not(:has(input)){background:transparent!important;color:var(--min280-text)!important;}\nhtml body .stApp [data-baseweb="select"] :is([role="button"],svg){background:transparent!important;color:var(--min280-text)!important;}\nhtml body .stApp [data-baseweb="select"] [role="button"] svg{color:inherit!important;}\nhtml body .stApp :is([data-testid="stTextInput"],[data-testid="stNumberInput"],[data-testid="stTextArea"]) :is([data-baseweb="input"],[data-baseweb="base-input"],[data-baseweb="textarea"],input,textarea){background:var(--min280-field)!important;border-color:var(--min280-border)!important;color:var(--min280-text)!important;}\nhtml body .stApp :is([data-testid="stRadio"],[data-testid="stCheckbox"],[data-testid="stToggle"]) label{color:var(--min280-text)!important;}\nhtml body .stApp :is([data-testid="stRadio"],[data-testid="stCheckbox"]) label:has(input:not(:checked)) > div:first-child,\nhtml body .stApp :is([data-baseweb="radio"],[data-baseweb="checkbox"]):has(input:not(:checked)) > div:first-child{background:var(--min280-field)!important;border:1px solid var(--min280-border-strong)!important;box-sizing:border-box;}\nhtml body .stApp :is([data-testid="stRadio"],[data-testid="stCheckbox"]) label:has(input:checked) > div:first-child,\nhtml body .stApp :is([data-baseweb="radio"],[data-baseweb="checkbox"]):has(input:checked) > div:first-child{background:var(--min280-selected)!important;border:1px solid var(--min280-selected)!important;box-sizing:border-box;}\nhtml body .stApp [data-testid="stRadio"] label:has(input:checked) > div:first-child > div{background:#fff!important;}\nhtml body .stApp [data-testid="stCheckbox"] label:has(input:checked) > div:first-child svg{color:#fff!important;fill:currentColor!important;}\nhtml body .stApp [data-testid="stToggle"] label:has(input:not(:checked)) > div:first-child{background:var(--min280-border-strong)!important;}\nhtml body .stApp [data-testid="stToggle"] label:has(input:checked) > div:first-child{background:var(--min280-selected)!important;}\nhtml body .stApp :is([data-testid="stPopoverButton"],[data-testid="stDownloadButton"] button,[data-testid="stPopover"] > button){background:var(--min280-field)!important;border:1px solid var(--min280-border)!important;color:var(--min280-text)!important;}\nhtml body .stApp :is([data-testid="stPopoverButton"],[data-testid="stDownloadButton"] button,[data-testid="stPopover"] > button) :is(p,span,svg){color:inherit!important;}\nhtml body .stApp :is([data-testid="stPopoverButton"],[data-testid="stDownloadButton"] button,[data-testid="stPopover"] > button):hover{border-color:var(--accent)!important;}\nhtml body :is([data-baseweb="popover"],[data-baseweb="menu"],[data-testid="stPopoverBody"],[role="listbox"]){background:var(--card)!important;color:var(--min280-text)!important;}\nhtml body :is([data-baseweb="popover"],[data-testid="stPopoverBody"]) :is(p,label,span),html body [role="option"]{color:var(--min280-text)!important;}\nhtml body [role="option"]{background:var(--card)!important;}\nhtml body [role="option"]:is(:hover,[aria-selected="true"]){background:var(--tag-green-bg)!important;color:var(--tag-green-fg)!important;}\nhtml body [data-testid="stPopoverBody"] [data-baseweb="select"] > div{background:var(--min280-field)!important;color:var(--min280-text)!important;border-color:var(--min280-border)!important;}\nhtml body [data-testid="stPopoverBody"] [data-baseweb="select"] :is(svg,[role="button"]){background:transparent!important;color:var(--min280-text)!important;}\nhtml body :is(.stApp,[data-testid="stPopoverBody"]) :is(button,input,[role="combobox"]):focus-visible{outline:2px solid var(--accent)!important;outline-offset:2px;}\n'
_GLOBAL_UI_280_LIGHT = ':root{--min280-field:#F5F9F6;--min280-border:#B6C9BF;--min280-border-strong:#6E897D;--min280-text:#19342C;--min280-muted:#52675E;--min280-selected:#08785E;}'
_GLOBAL_UI_280_DARK = ':root{--min280-field:#252E3E;--min280-border:#303B4D;--min280-border-strong:#8494A8;--min280-text:#E6EDF5;--min280-muted:#A7B5C9;--min280-selected:#08785E;}'

def inject():
    """CSS theo phiên Streamlit; config.toml cung cấp theme Sáng/Tối gốc."""
    p = palette()
    vars_ = ";".join(f"--{k}:{v}" for k, v in p.items())
    scheme = "dark" if is_dark() else "light"
    css = f":root{{{vars_};color-scheme:{scheme}}}" + """
.stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"]{background:var(--bg)!important;color:var(--txt)!important}
[data-testid="stHeader"]{background:var(--bg)!important}
[data-testid="stSidebar"],[data-testid="stSidebar"]>div{background:var(--bg2)!important;color:var(--txt)!important}
.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp h5,.stApp h6,.stApp p,.stApp li,.stApp label,
.stApp [data-testid="stMarkdownContainer"],.stApp [data-testid="stWidgetLabel"] *,
.stApp [data-testid="stMetricValue"],.stApp [data-testid="stMetricLabel"] *{color:var(--txt)!important}
.stApp [data-testid="stCaptionContainer"],.stApp small{color:var(--muted)!important}
.stApp [data-baseweb="select"]>div,.stApp [data-baseweb="input"],.stApp [data-baseweb="base-input"],
.stApp input,.stApp textarea,.stApp [data-baseweb="textarea"]{background:var(--card2)!important;color:var(--txt)!important;border-color:var(--line)!important}
.stApp input::placeholder,.stApp textarea::placeholder{color:var(--muted)!important}
.stApp [data-baseweb="popover"] *,.stApp [role="listbox"],.stApp [role="option"]{background:var(--card)!important;color:var(--txt)!important}
.stApp [data-baseweb="tag"]{background:var(--line)!important}
.stApp .stButton>button,.stApp .stDownloadButton>button{background:var(--card2);color:var(--txt);border:1px solid var(--line)}
.stApp .stButton>button:hover{border-color:var(--accent);color:var(--accent)}
.stApp [data-testid="stExpander"],.stApp [data-testid="stVerticalBlockBorderWrapper"]{border-color:var(--line)!important}
.stApp [data-testid="stAlert"]{background:var(--card2)!important;color:var(--txt)!important}
.stApp hr{border-color:var(--line)!important}
.stApp [data-testid="stDataFrame"]{background:var(--card)!important}
.stApp [data-testid="stDataFrame"] canvas{color-scheme:normal}
.stApp [data-testid="stTabs"] button{color:var(--muted)!important}
.stApp [data-testid="stTabs"] button[aria-selected="true"]{color:var(--accent)!important}
.stApp [data-testid="stMetricDelta"]{color:var(--txt)}
.st-key-min-theme-selector{display:flex;justify-content:flex-end;margin:-4px 0 8px}
.st-key-min-theme-selector button{border-color:var(--line)!important;color:var(--txt)!important;background:var(--card)!important}
.st-key-min-theme-selector button[aria-checked="true"],.st-key-min-theme-selector button[aria-pressed="true"]{border-color:var(--accent)!important;color:var(--accent)!important;background:var(--card2)!important}
"""
    if is_dark():
        css += '\n/* MIN_DARK_FINANCE_V3: surface colors only. */\n.stApp .live-shell{background:var(--bg2)!important;border-color:var(--line)!important}\n.stApp .live-card{background:var(--card)!important;border-color:var(--line)!important}\n.stApp .live-kpi{background:var(--card2)!important;border-color:var(--line)!important}\n.stApp .st-key-mega-nav,.stApp .st-key-nav-filter-groups,.stApp .st-key-nav-sub{background:var(--bg2)!important;border-color:var(--line)!important}\n.stApp .mvs-vip{background:var(--card)!important;border-color:var(--line)!important;color:var(--txt)!important}\n.stApp .mvs-vip .mvs-item,.stApp .mvs-vip details{border-color:var(--line)!important}\n.stApp .mvs-vip .mvs-bar{background:var(--bar)!important}\n.stApp .mvs-vip .mvs-label{color:var(--muted)!important}\n.stApp [data-testid="stExpander"]{background:var(--bg2)!important}\n'
        css += '\n/* MIN_DARK_FINANCE_V4: dark-only visual refinements */\n.stApp .brand-hero{background:linear-gradient(135deg,#1D2432,#252E3E)!important;border:1px solid #303B4D!important}\n.stApp .brand-hero .brand-ttl p{color:#A7B5C9!important}\n.stApp .live-muted,.stApp .live-sub{color:#A7B5C9!important}\n.stApp [data-testid="stCaptionContainer"] p{color:#A7B5C9!important}\n.stApp [data-baseweb="tag"]{background:#3B556B!important;color:#EAF2F7!important}\n.vnd-bar,.vnd-tab{background:rgba(29,36,50,.96)!important;border-color:#303B4D!important}\n.vnd-tab:hover{background:#303B4D!important}\n.vnd-tip,.vnd-hint{background:#181D28!important;color:#E6EDF5!important;border-color:#303B4D!important}\n'
        css += '\n/* MIN_DARK_FINANCE_CHIP_V6: dark-only selected tags. */\n:root[color-scheme="dark"] [data-baseweb="tag"],\n.stApp [data-baseweb="tag"],\n.stApp [data-baseweb="select"] [data-baseweb="tag"],\n.stApp [data-testid="stMultiSelect"] [data-testid="stMultiSelectTag"],\n.stApp [data-testid="stMultiselect"] [data-testid="stMultiSelectTag"],\n.stApp .stMultiSelect [data-baseweb="tag"],\n.stApp [data-testid="stMultiSelect"] span[data-baseweb="tag"] {\n background: #3B556B !important; background-color: #3B556B !important;\n color: #EAF2F7 !important; border: 1px solid #4E6A82 !important;\n}\n.stApp [data-baseweb="tag"]:hover,\n.stApp [data-testid="stMultiSelectTag"]:hover {background:#466279!important;}\n.stApp [data-baseweb="tag"] span,\n.stApp [data-baseweb="tag"] svg,\n.stApp [data-testid="stMultiSelectTag"] span,\n.stApp [data-testid="stMultiSelectTag"] svg {color:#EAF2F7!important;}\n.stApp [data-baseweb="tag"] [role="button"]:hover {background:rgba(255,255,255,.08)!important;}\n'
    else:
        css += FINANCE_LIGHT_CSS
    css += (_GLOBAL_UI_280_DARK if is_dark() else _GLOBAL_UI_280_LIGHT) + _GLOBAL_UI_280_COMMON
    css += '\n/* MIN_GLOBAL_UI_281: native controls own their fill and checked states. */\n.stApp:not(:has(.st-key-min-screener27)) :is(.block-container,[data-testid="stMainBlockContainer"]){padding-top:3rem!important;}\nhtml body .stApp [data-testid="stCaptionContainer"],html body .stApp [data-testid="stCaptionContainer"] p{color:var(--muted)!important;opacity:1!important;}\nhtml body .stApp [data-testid="stCaptionContainer"] p{font-size:13px;line-height:1.45;}\nhtml body .stApp [data-testid="stSelectbox"] [data-baseweb="select"] > div{border-color:var(--line)!important;}\nhtml body .stApp [data-testid="stPopover"] > button,html body .stApp [data-testid="stDownloadButton"] button{color:var(--txt)!important;background:var(--card2)!important;border:1px solid var(--line)!important;}\nhtml body .stApp [data-testid="stPopover"] > button :is(p,span,svg),html body .stApp [data-testid="stDownloadButton"] button :is(p,span,svg){color:inherit!important;}\nhtml body .stApp [data-testid="stPopover"] > button:hover,html body .stApp [data-testid="stDownloadButton"] button:hover{border-color:var(--accent)!important;}\n'
    # MIN_GLOBAL_UI_282: shared polish
    css += '\n/* MIN_GLOBAL_UI_282: normal flow; native theme owns widget colors. */\n.stApp:not(:has(.st-key-min-screener27)) :is(.block-container,[data-testid="stMainBlockContainer"]){padding-top:2.65rem!important;}\n.stApp:has(.st-key-min-screener27) :is(.block-container,[data-testid="stMainBlockContainer"]){padding-top:2.65rem!important;}\n.stApp:has(.st-key-min-screener27 .min273-focus-marker) :is(.block-container,[data-testid="stMainBlockContainer"]){padding-top:2.65rem!important;}\n.stApp .st-key-min272-brand-row{margin-bottom:8px!important;}\n.stApp .st-key-min272-brand-row [data-testid="stHorizontalBlock"]{align-items:center!important;}\n.stApp .st-key-min-theme-selector button{width:auto!important;min-width:42px!important;min-height:38px!important;}\n.stApp [data-testid="stMainBlockContainer"] [data-testid="stHeading"] h1{line-height:1.4!important;margin-bottom:4px!important;}\n.stApp [data-testid="stMainBlockContainer"] [data-testid="stCaptionContainer"] p{line-height:1.45!important;opacity:1!important;}\n.stApp .st-key-min-screener27 .st-key-min282-page-meta{padding:3px 0 8px!important;min-height:23px;}\n.stApp .st-key-min-screener27 .st-key-min282-page-meta p{font-size:12px!important;line-height:1.4!important;margin:0!important;}\n.stApp .st-key-min-screener27 .st-key-min282-coverage p{font-size:12px!important;line-height:1.45!important;}\n.stApp [data-testid="stMainBlockContainer"] [data-testid="stExpander"] summary:hover{background:var(--card2)!important;}\n'
    css += '\n/* MIN_GLOBAL_UI_283: keep probe mounted outside Focus Mode and out of normal layout. */\n.stApp .st-key-min283-probe-host{position:absolute!important;width:1px!important;height:1px!important;min-height:0!important;padding:0!important;margin:0!important;overflow:hidden!important;pointer-events:none!important;opacity:0!important;}\n.stApp :is(.stElementContainer,[data-testid="stElementContainer"]):has(> .st-key-min283-probe-host){position:absolute!important;height:1px!important;width:1px!important;margin:0!important;padding:0!important;overflow:hidden!important;}\n.stApp:not(:has(.st-key-min-screener27)) :is(.block-container,[data-testid="stMainBlockContainer"]){padding-top:2.3rem!important;}\n.stApp:has(.st-key-min-screener27) :is(.block-container,[data-testid="stMainBlockContainer"]){padding-top:2.3rem!important;}\n.stApp:has(.st-key-min-screener27 .min273-focus-marker) :is(.block-container,[data-testid="stMainBlockContainer"]){padding-top:2.3rem!important;}\n.stApp .st-key-min283-data-legend [data-testid="stExpander"] summary{min-height:30px!important;padding:4px 8px!important;}\n'
    if not is_dark():
        from min_light_design_v3174 import LIGHT_CSS
        css += LIGHT_CSS
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

# MIN_GLOBAL_UI_284: semantic market colors
