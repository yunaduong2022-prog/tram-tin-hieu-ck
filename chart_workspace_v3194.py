"""Native Streamlit chart workspace. No changes to candle or indicator calculations."""
from html import unescape
import re

WORKSPACE_KEY = 'min3194_chart_workspace'
TOOLBAR_KEY = 'min3193_chart_toolbar'
PLOT_KEY = 'min3194_plot'
OVERLAY_KEY = 'min3194_overlay_plot'
FALLBACK_KEY = 'min3194_quote_fallback'


def workspace_css():
    return '''<style>
.st-key-min3194_chart_workspace {
  position: relative; container: min3194chart / inline-size;
  min-width: 0; overflow: visible;
}
.st-key-min3194_chart_workspace .st-key-min3193_chart_toolbar {
  width: min(100%, 224px); max-width: 100%; margin-left: auto;
}
.st-key-min3194_chart_workspace .st-key-min3193_chart_toolbar [data-testid="stHorizontalBlock"] {gap: 6px;}
.st-key-min3194_chart_workspace .st-key-min3193_chart_toolbar [data-testid="stColumn"] {min-width: 0;}
.st-key-min3194_chart_workspace .st-key-min3193_chart_toolbar button {white-space: nowrap;}
/* The Plotly identity remains visible and is retained in camera PNG exports.
   The fallback quote is used only if there is no rendered chart. */
.st-key-min3194_chart_workspace:has(.st-key-min3194_plot [data-testid="stPlotlyChart"]) .st-key-min3194_quote_fallback {display:none!important;}
/* Hide the empty quote wrapper too, on versions where the key is on its inner block. */
.st-key-min3194_chart_workspace:has(.st-key-min3194_plot [data-testid="stPlotlyChart"]) [data-testid="stLayoutWrapper"]:has(> .st-key-min3194_quote_fallback) {display:none!important;}
@container min3194chart (min-width: 1140px) {
  .st-key-min3194_chart_workspace:has(.st-key-min3194_overlay_plot [data-testid="stPlotlyChart"]) .st-key-min3193_chart_toolbar {
    position: absolute; top: 40px; right: 24px; z-index: 8;
    width: 224px; margin: 0; padding: 0;
  }
  /* The native modebar remains in the uppermost right-hand row, above the controls. */
  .st-key-min3194_chart_workspace:has(.st-key-min3194_overlay_plot [data-testid="stPlotlyChart"]) [data-testid="stLayoutWrapper"]:has(> .st-key-min3193_chart_toolbar) {display: contents;}
}
/* On a narrow viewport or a dense/short header, retain a normal compact native row
   in the same workspace instead of covering an annotation or a candlestick. */
</style>'''


def _plain(s):
    return unescape(re.sub(r'<[^>]+>', '', str(s or ''))).replace('\xa0', ' ')


def overlay_safe(fig, *, mobile=False):
    """Conservative layout gate; never change a figure merely to fit controls."""
    if mobile:
        return False
    top = int(fig.layout.margin.t or 0)
    if top < 95:
        return False
    headers = [a for a in fig.layout.annotations if a.xref == 'paper' and a.yref == 'paper' and a.y == 1]
    identity = [a for a in headers if ('MIN TRADING' in str(a.text or '') or 'MIN CHỨNG KHOÁN' in str(a.text or '')) and (a.x or 0) <= .02]
    if len(identity) != 1:
        return False
    # Long company names / MA labels use the normal flow fallback, not an overlapping toolbar.
    lines = re.split(r'<br\s*/?>', str(identity[0].text or ''), flags=re.I)
    if max(map(lambda t: len(_plain(t)), lines), default=0) > 135:
        return False
    for a in headers:
        if a is identity[0]:
            continue
        if a.name == 'min3201-company' and a.x == .5 and a.xanchor == 'center' and len(_plain(a.text)) <= 32:
            continue
        if (a.x or 0) < .23:
            continue
        height = (int(a.font.size or 14) + 5) * max(1, len(re.split(r'<br\s*/?>', str(a.text or ''), flags=re.I)))
        y = top - int(a.yshift or 0)
        low, high = (y-height, y) if a.yanchor == 'bottom' else (y, y+height) if a.yanchor == 'top' else (y-height, y+height)
        if low < 86 and high > 30:
            return False
    return True


def plot_key(fig, *, mobile=False):
    return OVERLAY_KEY if overlay_safe(fig, mobile=mobile) else 'min3194_flow_plot'
