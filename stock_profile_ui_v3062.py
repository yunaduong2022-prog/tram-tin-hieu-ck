"""Presentation only: bounded headings, author-written sections, compact facts."""
import re
from html import escape

def heading(line):
    return re.sub(r'^\s*(?:#{1,6}\s+|\*\*|__|\[)?', '', line).strip().strip('*_[]: ').casefold()

def sections(raw):
    """Never generate new claims. Explicit script headings end legacy public text.
    Put public sections before the script; never resume inside the script.
    """
    out={k:[] for k in ('thesis','risks','sources','updated','profile')}; key='thesis'
    public={'tổng quan doanh nghiệp':'profile','doanh nghiệp & vị thế':'profile','luận điểm đầu tư':'thesis','luận điểm & động lực tăng trưởng':'thesis','rủi ro':'risks','rủi ro đầu tư':'risks','rủi ro cần theo dõi':'risks','nguồn tham khảo':'sources','cập nhật':'updated'}
    for line in raw.splitlines():
        h=heading(line)
        is_heading=bool(re.match(r'^\s*#{1,6}\s+',line)) or line.strip().startswith('**') or h in public
        if h.startswith(('kịch bản','script livestream','lời thoại','ghi chú cho người dẫn','mẹo điều phối','teleprompter')) and (is_heading or len(line)<180):
            break
        if is_heading and h in public:
            key=public[h];continue
        if is_heading and re.match(r'^(?:phần\s+\d+\s*[:.·-]\s*)?rủi r[ooơ]\b',h):
            key='risks';continue
        if key is None:continue
        if key=='thesis' and h.startswith(('điểm rủi ro','rủi ro cần theo dõi:', 'rủi ro chính:')):
            out['risks'].append(line);continue
        if re.match(r'^\s*#{1,6}\s+',line):
            title=re.sub(r'^\s*#{1,6}\s+','',line).strip()
            line='**'+title.strip('*')+'**'
        out[key].append(line)
    return {k:'\n'.join(v).strip() for k,v in out.items()}

def compact_markdown(text):
    return re.sub(r'^\s*#{1,6}[ \t]+(.+)$',lambda m:'**'+m[1].strip('* ')+'**',text,flags=re.M)

def facts_html(items):
    # Escape source data; native theme colors and responsive wrapping.
    cells=[]
    for item in items:
        label,value=map(str,item[:2])
        suffix=''
        if len(item)>2:
            from stock_foundation_v310 import number,fmt_vn
            delta=number(item[2])
            if delta is not None:
                tone=('#e07880' if delta<0 else '#49b99b' if delta>0 else 'inherit')
                suffix=f'<span style="font-size:.9rem;color:{tone};white-space:nowrap"> · {fmt_vn(delta,2,True)}% YoY</span>'
        color='inherit'
        if 'tăng trưởng' in label.casefold():
            if value.startswith('-'):color='#e07880'
            elif value not in ('—','0','0,0','0,00'):color='#49b99b'
        cells.append(f'<div style="min-width:0;padding:.5rem .65rem;border:1px solid rgba(128,145,160,.23);border-radius:7px;background:rgba(128,145,160,.06)"><div style="font-size:.75rem;opacity:.76;overflow-wrap:anywhere">{escape(label)}</div><div style="font-size:1.05rem;font-weight:650;color:{color};overflow-wrap:anywhere">{escape(value)}{suffix}</div></div>')
    return '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,125px),1fr));gap:.45rem;margin:.25rem 0">'+''.join(cells)+'</div>'
