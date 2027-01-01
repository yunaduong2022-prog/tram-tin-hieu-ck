"""Shared, safe presentation of owner-entered text, not editorial rewriting."""
import re
from html import escape
from morning_note_editor_v1c import HIGHLIGHT
from morning_note_opinion_v1j6 import clean
HEAD=re.compile(r'^(Rủi ro thị trường|Tín hiệu cần theo dõi|Chiến lược hành động|Margin|Tiền mặt|Giải ngân mới)\s*:',re.I)
BOLD=re.compile(r'\*\*([^*\n]+)\*\*')
# Only presentation: explicit headings, not predefined market fields.
EXPLICIT_HEAD=re.compile(r'^\s*\*\*[^*\n]+\*\*(?:\s*:|\s*$)')
TITLE='QUAN ĐIỂM THỊ TRƯỜNG | MIN'

def is_heading(line):
    first=BOLD.match(line.lstrip())
    return bool(HEAD.match(line) or EXPLICIT_HEAD.match(line) or (first and first.group(1).endswith(':')))

def runs(line):
    # Recognize explicit emphasis, known subheadings, then numeric spans.
    out=[]
    def normal(s):
        start=0
        for m in HIGHLIGHT.finditer(s):
            if m.start()>start:out.append((s[start:m.start()],False))
            out.append((m.group(),True));start=m.end()
        if start<len(s):out.append((s[start:],False))
    h=HEAD.match(line)
    if h:out.append((h.group(),True));line=line[h.end():]
    start=0
    for m in BOLD.finditer(line):
        normal(line[start:m.start()]);out.append((m.group(1),True));start=m.end()
    normal(line[start:]);return out

def paragraphs(text):
    return [(is_heading(line),runs(line)) for line in clean(text).split('\n')]

def html(text):
    if not clean(text):return ''
    parts=[]
    for head,row in paragraphs(text):
        parts.append('<div class="mn-op-line'+(' mn-op-sub' if head else '')+'">'+(''.join('<strong>'+escape(s)+'</strong>' if b else escape(s) for s,b in row) or '&nbsp;')+'</div>')
    return '<section class="mn-opinion"><div class="mn-op-heading">'+TITLE+'</div><div class="mn-op-body">'+''.join(parts)+'</div></section>'

CSS='''<style>.min-mn .mn-opinion{margin:0 0 12px;border:1px solid var(--line);border-left:4px solid #d4af55;border-radius:10px;background:var(--panel);overflow:hidden}.min-mn .mn-op-heading{background:linear-gradient(110deg,#053037,#086b41);color:#f7d978;font-weight:800;font-size:18px;padding:10px 14px}.min-mn .mn-op-body{padding:16px 18px;color:var(--ink);font-size:15px;line-height:1.65}.min-mn .mn-op-line{white-space:pre-wrap;overflow-wrap:anywhere;min-height:1em;margin-bottom:4px}.min-mn .mn-op-line:last-child{margin-bottom:0}.min-mn .mn-op-line strong{font-weight:800;color:var(--headline)}.min-mn .mn-op-sub{margin-top:12px;padding-top:10px;border-top:1px solid var(--line)}.min-mn .mn-op-sub:first-child{margin-top:0;padding-top:0;border-top:0}.min-mn .mn-op-sub strong:first-child{color:#087652}.min-mn.dark .mn-op-sub strong:first-child{color:#8de0af}.min-mn .mn-companies[data-count="2"]{grid-template-columns:1fr}.min-mn .mn-companies[data-count="3"]{grid-template-columns:repeat(2,minmax(0,1fr))}@media(max-width:560px){.min-mn .mn-companies[data-count]{grid-template-columns:1fr}}</style>'''
