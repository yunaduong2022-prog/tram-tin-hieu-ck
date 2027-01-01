"""Research review candidates, not published stories. No external AI or OCR.
Geometry is confined to a single PDF text block; never infer a table cell.
"""
from hashlib import sha256
import re
import unicodedata

VERSION='v1i3'
MAX_ITEMS=32
MAX_PAGES=60
MAX_PDF=15_000_000
# Specific subject, group, subject pattern, allowed units. Order matters.
RULES=[
 ('Lãi suất qua đêm','macro',r'lãi suất\s+(?:liên ngân hàng\s+)?qua đêm|overnight\s+(?:interbank\s+)?rate',{'%','bps','điểm phần trăm'}),
 ('Lãi suất liên ngân hàng','macro',r'lãi suất\s+liên ngân hàng',{'%','bps','điểm phần trăm'}),
 ('Tỷ giá trung tâm','macro',r'tỷ giá\s+trung tâm',{'đồng/usd','vnd/usd','đồng','vnd'}),
 ('Tỷ giá liên ngân hàng','macro',r'tỷ giá\s+liên ngân hàng',{'đồng/usd','vnd/usd','đồng','vnd'}),
 ('Tăng trưởng tín dụng','macro',r'tăng trưởng\s+tín dụng',{'%'}),
 ('CPI','macro',r'\bCPI\b|chỉ số giá tiêu dùng',{'%','điểm phần trăm'}),
 ('GDP','macro',r'\bGDP\b',{'%'}),
 ('Lãi suất Fed','world',r'lãi suất\s+(?:của\s+)?Fed|Fed funds rate',{'%','bps','điểm phần trăm'}),
 ('Dow Jones','world',r'\bDow Jones\b',{'%','điểm'}),
 ('S&P 500','world',r'\bS\s*&\s*P\s*500\b',{'%','điểm'}),
 ('Nasdaq','world',r'\bNasdaq(?: Composite)?\b',{'%','điểm'}),
 ('DXY','world',r'\bDXY\b|chỉ số USD',{'%','điểm'}),
 ('Giá vàng','world',r'giá vàng(?: thế giới| giao ngay)?|gold price',{'%','usd/oz','usd/ounce'}),
 ('Giá dầu','world',r'giá dầu(?: Brent| WTI)?|Brent|WTI',{'%','usd/thùng','usd/barrel'}),
 ('VN-Index','market',r'\bVN[- ]?Index\b',{'%','điểm'}),
 ('Khối ngoại','market',r'khối ngoại|nhà đầu tư nước ngoài',{'tỷ đồng','tỷ'}),
 ('Thanh khoản','market',r'giá trị khớp lệnh|thanh khoản|giá trị giao dịch',{'tỷ đồng','tỷ'}),
 ('Lợi nhuận trước thuế','company',r'lợi nhuận trước thuế|\bLNTT\b',{'%','tỷ đồng','tỷ','triệu đồng'}),
 ('Lợi nhuận sau thuế','company',r'lợi nhuận sau thuế|\bLNST\b',{'%','tỷ đồng','tỷ','triệu đồng'}),
 ('Doanh thu','company',r'doanh thu(?: thuần)?',{'%','tỷ đồng','tỷ','triệu đồng'}),
]
METRIC=re.compile('|'.join(f'(?P<m{i}>{r[2]})' for i,r in enumerate(RULES)),re.I)
VALUE=re.compile(r'(?P<value>[+−-]?\d+(?:[.,]\d+)*)\s*(?P<unit>điểm phần trăm|tỷ đồng|triệu đồng|USD\s*/\s*(?:oz|ounce|thùng|barrel)|(?:đồng|VND)\s*/\s*USD|đồng|VND|tỷ|bps|điểm|%)(?![\w/])',re.I)
# No arbitrary intervening words: explicit subject/relationship/value only.
REL=re.compile(r'^\s*(?:(?:của\s+Mỹ|năm\s+20\d{2}|quý\s+[1-4]|sơ bộ|ước tính|dự kiến|dự báo|ước|đã|tiếp tục|bất ngờ|mạnh|nhẹ)\s+){0,5}(?P<rel>mua ròng|bán ròng|giảm(?:\s+(?:mạnh|nhẹ))?(?:\s+(?:còn|về))?|tăng(?:\s+(?:mạnh|nhẹ))?(?:\s+(?:lên|đến))?|hạ xuống|nâng lên|đóng cửa(?:\s+ở)?|chốt phiên(?:\s+ở)?|đạt|ở mức|duy trì(?:\s+ở)?|là|:|rose|fell|at)\s*',re.I)
EVENTS=[
 ('world','Chính sách tiền tệ Mỹ',r'\bFed\b',r'kêu gọi (?:Fed\s+)?(?:cắt|giảm)\s+lãi suất|giữ nguyên lãi suất|tăng lãi suất|cắt giảm lãi suất'),
 ('world','Thương mại quốc tế',r'Mỹ|Trung Quốc|Hoa Kỳ',r'điều tra (?:các )?rào cản thương mại|hạn chế xuất khẩu|siết xuất khẩu|áp thuế quan'),
 ('macro','Chính sách thuế',r'\bVAT\b|thuế giá trị gia tăng',r'đề xuất|dự thảo|gia hạn|ban hành|có hiệu lực'),
 ('macro','Chính sách tín dụng',r'NHNN|Ngân hàng Nhà nước',r'điều chỉnh|nới hạn mức|tăng hạn mức|giảm lãi suất'),
 ('market','Nhóm ngành dẫn dắt',r'VN[- ]?Index|thị trường',r'ngân hàng dẫn dắt|dầu khí dẫn dắt|chứng khoán dẫn dắt|bất động sản dẫn dắt'),
]
BULLET=re.compile(r'^\s*(?:[•●▪◦‣]|[-–—]\s+|\d+[.)]\s+)')
END=re.compile(r'[.!?;](?:[”"\')\]]*)$')
NOISE=re.compile(r'khuyến cáo|miễn trừ trách nhiệm|disclaimer|bản quyền|copyright|nguồn:|source:|www\.|https?://|@',re.I)
TABLE=re.compile(r'\S(?: {3,}|\t+)\S')

def normalize(text):
    from morning_note_research_v1g import repair_pdf_line
    return ' '.join(repair_pdf_line(unicodedata.normalize('NFC',str(text))).split())

def paragraphs(lines):
    """Only adjacent, compatible lines inside one geometric block. No table joins."""
    pending=[]
    def flush():
        if not pending:return []
        s=' '.join(pending)
        pending.clear()
        return [x.strip() for x in re.split(r'(?<=[!?;])\s+|(?<=\.)\s+(?=[A-ZÀ-ỸĐ])',s) if 12<=len(x.strip())<=650]
    for raw in lines:
        s=normalize(raw)
        # A line with multiple numeric cells and no verbal relation is a table, not prose.
        table=TABLE.search(str(raw)) or (len(list(VALUE.finditer(s)))>=3 and not re.search(r'\b(?:tăng|giảm|đạt|mua|bán|rose|fell)\b',s,re.I))
        if not s or table or NOISE.search(s):
            yield from flush();continue
        fresh=BULLET.match(s) or re.match(r'^[A-Z][A-Z0-9]{2,4}\s*:',s)
        if pending and (fresh or END.search(pending[-1]) or len(pending)>=6 or sum(map(len,pending))+len(s)>650):yield from flush()
        pending.append(BULLET.sub('',s))
    yield from flush()

def _lines(block):
    """Use span x coordinates to refuse cross-column/table gaps; split large y gaps."""
    last=None
    for line in block.get('lines',[]):
        if line.get('dir',(1,0))[0]<0.9:
            yield '';last=None;continue
        spans=line.get('spans',[]);text='';prev=None;bad=False
        for sp in spans:
            t=sp.get('text','');bbox=sp['bbox'];size=max(1,float(sp.get('size',10)))
            if prev is not None:
                gap=bbox[0]-prev
                if gap>max(25,3*size):bad=True;break
                if gap>size*.24 and text and not text.endswith(' ') and not t.startswith(' '):text+=' '
            text+=t;prev=bbox[2]
        x0,y0,x1,y1=line['bbox'];height=max(1,y1-y0)
        if last and (y0-last[1]>max(9,1.1*height) or y0<last[0]-2 or abs(x0-last[2])>max(36,3*height)):
            yield ''
        if bad:yield '';last=None;continue
        yield text;last=(y0,y1,x0)

def page_blocks(raw):
    """PyMuPDF text-only layout; fail closed if unavailable, encrypted or too large."""
    if not raw.startswith(b'%PDF-') or len(raw)>MAX_PDF:raise ValueError('not bounded PDF')
    import pymupdf as fitz
    with fitz.open(stream=raw,filetype='pdf') as doc:
        if doc.needs_pass or not 1<=len(doc)<=MAX_PAGES:raise ValueError('unsupported PDF')
        for pno,page in enumerate(doc,1):
            data=page.get_text('dict',flags=fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES)
            blocks=data.get('blocks',[])
            if len(blocks)>2500:raise ValueError('block limit')
            for bno,block in enumerate(blocks,1):
                if block.get('type')!=0:continue
                yield pno,bno,list(_lines(block))

def candidates(blocks,codes=()):
    from morning_note_research_v1g import symbols, assertion, ASSERTION_LABELS
    out=[];seen=set();d=dict(blocks=0,paragraphs=0,matched=0,ambiguous=0,duplicates=0)
    def add(c,text,page,block,segment):
        key=(c['group'],c.get('symbol',''),c['title'],c['summary'])
        if key in seen:d['duplicates']+=1;return
        seen.add(key);d['matched']+=1
        out.append(dict(c,page=page,block=block,segment=segment,evidence_sha256=sha256(text.encode()).hexdigest(),review_state='unreviewed',reference_only=True))
    for page,block,lines in blocks:
        d['blocks']+=1
        for n,text in enumerate(paragraphs(lines),1):
            d['paragraphs']+=1
            status=assertion(text)
            # Conditional and proposal wording must not be silently converted to fact.
            if re.search(r'\b(?:nếu|giả sử|giả định|kịch bản|có thể|dự kiến|dự báo|ước tính|ước đạt|kỳ vọng)\b',text,re.I) and status not in ('proposal','forecast','plan'):
                status='forecast'
            label=ASSERTION_LABELS[status]
            matches=list(METRIC.finditer(text));made=False
            for j,m in enumerate(matches):
                name,group,_,units=RULES[int(m.lastgroup[1:])]
                tail=text[m.end():matches[j+1].start() if j+1<len(matches) else len(text)]
                rel=REL.match(tail)
                if not rel:continue
                val=VALUE.match(tail[rel.end():])
                if not val:continue
                unit=re.sub(r'\s*/\s*','/',val['unit'].lower())
                if unit not in units:continue
                # Reject a following range/second value or sign-direction contradiction.
                remainder=tail[rel.end()+val.end():]
                if re.match(r'\s*(?:[-–—~]|đến|tới)\s*\d',remainder,re.I):continue
                direction=rel['rel'].lower();v=val['value']
                if v.startswith(('-', '−')) and direction.startswith(('tăng','mua ròng','rose')):continue
                if v.startswith('+') and direction.startswith(('giảm','bán ròng','fell')):continue
                syms=symbols(text,set(codes));symbol=''
                if group=='company':
                    if len(syms)!=1 or re.search(r'trước lợi ích|sau lợi ích|CĐTS|cổ đông thiểu số',text,re.I):d['ambiguous']+=1;continue
                    symbol=syms[0]
                # Preserve observed words/units and period; no interpretation of locale or level vs change.
                periods=list(dict.fromkeys(re.findall(r'\b(?:năm\s+20\d{2}|quý\s+[1-4](?:/20\d{2})?)\b',text,re.I)))
                period=periods[0] if len(periods)==1 else ''
                subject=(symbol+' · ' if symbol else '')+name
                relation='ở mức' if direction==':' else direction
                value=v+('' if unit=='%' else ' ')+val['unit']
                statement=f'{name} {relation} {value}'+(f' ({period})' if period else '')
                summary=f'{statement}. Tính chất: {label}.'
                add(dict(group=group,symbol=symbol,kind='numeric',metric=name,title=subject,summary=summary,value_text=v,unit=val['unit'],relationship=direction,period=period,assertion=status,evidence_anchor=f'{m.group()} | {val.group()}'),text,page,block,n);made=True
            if not made:
                for group,title,subject,action in EVENTS:
                    a=re.search(action,text,re.I);s=re.search(subject,text,re.I)
                    if not a or not s or abs(a.start()-s.start())>100:continue
                    add(dict(group=group,symbol='',kind='qualitative',metric=title,title=title,summary=f'{s.group()}: {a.group()}. Tính chất: {label}.',assertion=status,evidence_anchor=f'{s.group()} | {a.group()}'),text,page,block,n)
                    break
    # Reserve space for different groups rather than let a table-heavy section dominate.
    result=[]
    for group in ('world','macro','market','company'):
        result.extend([x for x in out if x['group']==group][:MAX_ITEMS//4])
    d['selected']=len(result)
    return result,d

def enrich_pdf(raw,row,codes):
    try:
        items,d=candidates(page_blocks(raw),codes)
        d['state']='ok' if items else 'empty'
    except (ImportError,ValueError,RuntimeError,TypeError,KeyError) as exc:
        items=[];d=dict(state='error',error=type(exc).__name__,selected=0)
    return dict(row,editorial_candidates=items,editorial_diagnostics=d,editorial_revision=VERSION)
