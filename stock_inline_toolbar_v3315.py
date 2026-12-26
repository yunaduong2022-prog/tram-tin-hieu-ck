"""Presentation-only inline toolbar. All native widget and chart data paths stay intact."""
import re
from html.parser import HTMLParser
from chart_workspace_v3194 import overlay_safe

FLOW = 'min3194_flow_plot'
COMPACT = 'min3315_inline_1280'
WIDE = 'min3315_inline_1440'


class _LineWidth(HTMLParser):
    """Conservative width bound for the known Plotly identity markup."""
    def __init__(self, font):
        super().__init__(convert_charrefs=True)
        self.stack = [float(font)]
        self.width = 0.0

    def handle_starttag(self, tag, attrs):
        size = self.stack[-1]
        if tag == 'span':
            m = re.search(r'font-size\s*:\s*(\d+(?:\.\d+)?)px', dict(attrs).get('style', ''))
            if m:
                size = float(m.group(1))
        self.stack.append(size)

    def handle_endtag(self, tag):
        if len(self.stack) > 1:
            self.stack.pop()

    def handle_data(self, data):
        for c in data:
            # Accent marks in Vietnamese composed characters have the base glyph width.
            from unicodedata import combining, east_asian_width
            if combining(c):
                continue
            factor = .42 if c.isspace() else .42 if c in '.,:;|!iIl1' else .82 if c.isupper() else 1.12 if east_asian_width(c) in ('W','F') else .74
            self.width += self.stack[-1] * factor


def plot_key(fig, *, mobile=False):
    """Only use the chart's title row for known, sufficiently short inline identities.

    The actual workspace width is checked by CSS container queries. No figure mutation.
    Unknown or multi-line identities, insufficient margins and mobile remain native flow.
    """
    if not overlay_safe(fig, mobile=mobile):
        return FLOW
    headers = [a for a in fig.layout.annotations if a.xref == 'paper' and a.yref == 'paper' and a.y == 1 and (a.x or 0) <= .02 and ('MIN TRADING' in str(a.text or '') or 'MIN CHỨNG KHOÁN' in str(a.text or ''))]
    if len(headers) != 1:
        return FLOW
    a = headers[0]
    first = re.split(r'<br\s*/?>', str(a.text or ''), maxsplit=1, flags=re.I)[0]
    # V3192 inline identity: bold company name in a font-size span, not a separate line.
    if not re.search(r'<span style="font-size:\d+px"><b>[^<]+</b></span>', first):
        return FLOW
    if a.xanchor not in ('left', None) or (a.xshift or 0) < 0:
        return FLOW
    left = int(fig.layout.margin.l or 0) + int(a.xshift or 0)
    # Default Plotly margins when unspecified; account for room for the y axis and tools.
    left = max(80, left)
    parser = _LineWidth(a.font.size or 14)
    parser.feed(first)
    # 450px tools, 24px right inset, plus a safety gap of 30px.
    need = left + parser.width + 450 + 24 + 30
    if need <= 1280:
        return COMPACT
    if need <= 1440:
        return WIDE
    return FLOW


def inline_css():
    # Scoped to stock workspace, not Livestream or the other pages. The native row
    # remains in normal flow unless a compatible figure AND actual container width qualify.
    shared = '''
      position:absolute!important;inset:40px 24px auto auto!important;
      width:450px!important;max-width:450px!important;margin:0!important;padding:0!important;z-index:8!important;
    '''
    rules = []
    for width, key in ((1280, COMPACT), (1440, WIDE)):
        base = f'.st-key-min3313_chart_first .st-key-min3194_chart_workspace:has(.st-key-{key} [data-testid="stPlotlyChart"])'
        rules.append(f'''@container min3194chart (min-width: {width}px) {{
  {base} .st-key-min3193_chart_toolbar {{{shared}}}
  {base} [data-testid="stLayoutWrapper"]:has(> .st-key-min3193_chart_toolbar) {{display:contents!important;}}
}}''')
    return '<style>\n' + '\n'.join(rules) + '\n</style>'
