"""V1G evidence-first candidate extraction. No unreviewed candidate is a published fact.
Uses the V1F bounded transport and private SQLite store; no new external dependency.
"""
from datetime import date, datetime
from hashlib import sha256
from pathlib import Path
import argparse, csv, json, re, unicodedata
import morning_note_research_v1e as e
import morning_note_research_v1f as f

VERSION='v1h'
REVISION='v1i4'
_PUBLIC_HTML=e.get_html
_PUBLIC_PDF=f.pdf_bytes
MAX_CANDIDATES=40
RESERVED={'GDP','CPI','PPI','VAT','USD','VND','FED','FDI','FII','EPS','EBIT','EBITDA','ROE','ROA','NIM','NPL','LNTT','LNST','TTM','YOY','QOQ','HOSE','HNX','TCBS','MBS','SSI','VNINDEX','VN30','VNI','CAGR','M&A','NAV','DXY','OPEC','WACC','DCF','BPS','IRR','NPV'}
# SSI/MBS can be ticker symbols, but bare broker names in report prose are ambiguous.
METRICS=[
 ('Lợi nhuận sau thuế trước lợi ích cổ đông thiểu số',r'\b(?:lợi nhuận sau thuế trước lợi ích (?:cổ đông thiểu số|CĐTS)|LNST trước lợi ích (?:CĐTS|cổ đông thiểu số)|NPAT-MI)\b'),
 ('Lợi nhuận sau thuế',r'\b(?:lợi nhuận sau thuế|LNST|NPAT)\b'),
 ('Lợi nhuận trước thuế',r'\b(?:lợi nhuận trước thuế|LNTT|PBT)\b'),
 ('Lợi nhuận',r'\b(?:lợi nhuận|net profit|earnings)\b'),
 ('Doanh thu',r'\b(?:doanh thu(?: thuần)?|revenue)\b'),
 ('Sản lượng',r'\b(?:sản lượng|production volume|sales volume)\b'),
 ('EPS',r'\b(?:EPS|lãi cơ bản trên cổ phiếu)\b'),
 ('Giá mục tiêu',r'\b(?:giá mục tiêu|target price)\b'),
 ('EV/EBITDA',r'\bEV\s*/\s*EBITDA\b'),('P/E',r'\bP\s*/\s*E\b'),('P/B',r'\bP\s*/\s*B\b'),
 ('ROE',r'\bROE\b'),('NIM',r'\bNIM\b'),('Nợ xấu',r'\b(?:tỷ lệ nợ xấu|NPL)\b'),
 ('Biên lợi nhuận',r'\b(?:biên lợi nhuận(?: gộp)?|gross margin)\b'),
 ('VAT',r'\b(?:thuế(?: suất)?\s+(?:giá trị gia tăng|VAT)|VAT)\b'),
 ('Lãi suất',r'\b(?:lãi suất(?: qua đêm| điều hành| liên ngân hàng)?|interest rate)\b'),
 ('Tỷ giá',r'\b(?:tỷ giá(?: trung tâm)?|exchange rate)\b'),
 ('Tỷ trọng cổ phiếu',r'\b(?:tỷ trọng cổ phiếu|phân bổ cổ phiếu|cổ phiếu chiếm|equity allocation)\b'),
 ('Tỷ trọng tiền mặt',r'\b(?:tỷ trọng tiền mặt|phân bổ tiền mặt|tiền mặt chiếm|cash allocation)\b'),
 ('Thanh khoản',r'\b(?:thanh khoản|giá trị giao dịch|giá trị khớp lệnh)\b'),
 ('Tín dụng',r'\b(?:tăng trưởng tín dụng|dư nợ tín dụng)\b'),
 ('Cổ tức',r'\b(?:cổ tức|dividend)\b'),
 ('Khối ngoại',r'\b(?:khối ngoại|nhà đầu tư nước ngoài)\b'),
 ('VN-Index',r'\bVN[- ]?Index\b'),('GDP',r'\bGDP\b'),('CPI',r'\bCPI\b'),
 ('Công suất',r'\b(?:công suất|capacity)\b'),('Vốn đầu tư',r'\b(?:vốn đầu tư|tổng mức đầu tư|capex)\b'),
 ('Giá trị thương vụ',r'\b(?:giá trị thương vụ|giá trị giao dịch M&A|deal value)\b'),
]
METRIC_RE=re.compile('|'.join(f'(?P<m{i}>{p})' for i,(_,p) in enumerate(METRICS)),re.I)
# Preserve source number format; do not infer numeric scaling or decimal locale.
NUMBER=r'[+\-−]?\d(?:[\d.,]*\d)?'
UNIT=r'(?:nghìn\s+tỷ(?:\s+đồng)?|triệu\s+tỷ(?:\s+đồng)?|tỷ\s+(?:đồng|USD|VND)|triệu\s+(?:đồng|USD|VND|tấn|cổ phiếu)|nghìn\s+(?:đồng|tấn|cổ phiếu)|đồng\s*/\s*(?:cp|cổ phiếu|USD)|VND\s*/\s*(?:cp|cổ phiếu|USD)|USD\s*/\s*(?:thùng|tấn|oz)|đồng|VND|USD|tỷ|triệu|nghìn|điểm phần trăm|điểm|bps|tấn|MW|GW|ha|%|lần|x)'
VALUE_RE=re.compile(rf'(?<![\w.,/])(?P<value>{NUMBER}(?:\s*(?:–|—|đến|tới|~|-)\s*{NUMBER})?)\s*(?P<unit>{UNIT})(?![\w/])',re.I)
# Longest, most conditional labels first. A report claim is never equivalent to verified actual.
ASSERTIONS=[('proposal',r'\b(?:đề xuất|dự thảo|proposal|proposed)\b'),
 ('forecast',r'\b(?:dự báo|dự kiến|kỳ vọng|ước tính|ước đạt|ước\s+(?:tăng|giảm)|có thể|giả định|forecast|projected|expected|estimate|202[6-9]F)\b'),
 ('plan',r'\b(?:kế hoạch|mục tiêu|đặt mục tiêu|target|plan)\b'),
 ('preliminary',r'\b(?:sơ bộ|chưa kiểm toán|preliminary|unaudited)\b'),
 ('reported',r'\b(?:đã công bố|công bố|ghi nhận|thực hiện|reported|actual|audited)\b')]
ASSERTION_LABELS={'proposal':'đề xuất','forecast':'dự báo/ước tính','plan':'kế hoạch/mục tiêu','preliminary':'sơ bộ','reported':'được nêu là thực hiện','opinion':'luận điểm/nhận định','unspecified':'chưa xác định tính chất'}
QUALITATIVE=[('Động lực tăng trưởng',r'\b(?:động lực tăng trưởng|động lực|mở rộng công suất|đưa vào vận hành|khởi công|bàn giao|phục hồi nhu cầu|hưởng lợi|growth driver|capacity expansion)\b'),
 ('Rủi ro',r'\b(?:rủi ro|thách thức|áp lực chi phí|chi phí đầu vào|suy giảm nhu cầu|bất lợi|risk|headwind)\b'),
 ('Chính sách',r'\b(?:đề xuất|dự thảo|nghị định|thuế VAT|hạn ngạch|chính sách thuế|regulation)\b'),
 ('Triển vọng',r'\b(?:triển vọng|kỳ vọng|dự báo|outlook|forecast)\b'),
 ('Chiến lược thị trường',r'\b(?:phân bổ (?:tài sản|tiền mặt|cổ phiếu)|tỷ trọng (?:tiền mặt|cổ phiếu)|asset allocation)\b'),
 ('M&A',r'\b(?:M&A|sáp nhập|thâu tóm|thương vụ)\b')]
PERIOD_RE=re.compile(r'\b(?:Q[1-4]\s*/?\s*20\d{2}|quý\s+[1-4]\s*(?:năm\s*)?20\d{2}|(?:FY\s*)?20\d{2}[FA]?|(?:[1-9]|1[0-2])\s*tháng\s*(?:năm\s*)?20\d{2})\b',re.I)
CUE_RE=re.compile(r'\b(?:đóng cửa|chốt phiên|kết phiên|đạt|là|tăng|giảm|ở mức|lên|xuống|chiếm|duy trì|ước|từ|đến|cao hơn|thấp hơn|gấp|at|rose|fell|declined|increased|reached|of)\b|[:=]',re.I)
CHANGE_RE=re.compile(r'\b(tăng|giảm|rose|fell|declined|increased)\b',re.I)
BULLET=re.compile(r'^\s*(?:[•●▪◦‣]|[-–—]\s+|\d+[.)]\s+)')
SENTENCE_END=re.compile(r'[.!?;](?:[”\"\')\]]*)$')
# A table row without explicit sentence structure is not joined to neighboring rows.
TABLEISH=re.compile(r'\S(?: {3,}|\t+)\S')

def norm(text):
    text=unicodedata.normalize('NFC',str(text)).replace('\u00ad','').replace('\u200b','').replace('\ufeff','')
    return ' '.join(text.split())

def load_codes(path=f.ROOT/'data'/'company_directory.csv'):
    try:
        with Path(path).open(encoding='utf-8-sig',newline='') as fp:
            return {r['symbol'].strip().upper() for r in csv.DictReader(fp) if re.fullmatch(r'[A-Z][A-Z0-9]{2,4}',r.get('symbol','').strip().upper())}
    except (OSError,KeyError,ValueError):return set()

# Narrow vocabulary repair for the observed pypdf spacing defect. No global removal of spaces.
_REPAIR_WORDS = ('xăng dầu cập nhật chính sách kinh tế tăng trưởng năm đóng cửa điểm giảm trước thuế lợi nhuận doanh thu tỷ trọng tiền mặt cổ phiếu đề xuất dự báo ước tính sơ bộ ngân hàng thị trường giao dịch sản lượng công suất giá trị thương vụ đầu tư rủi ro triển vọng chi phí nhu cầu kỳ vọng cùng kỳ ghi nhận đạt phân bổ áp dụng ảnh hưởng').split()
_REPAIR_PATTERNS = [(word,re.compile(r'(?<!\w)'+r' *'.join(re.escape(c) for c in word)+r'(?!\w)',re.I)) for word in sorted(set(_REPAIR_WORDS),key=len,reverse=True) if any(ord(c)>127 for c in word)]
def repair_pdf_line(line):
    text=unicodedata.normalize('NFC',str(line))
    # Respect table column boundaries and do not join across lines.
    parts=re.split(r'( {2,}|\t+)',text)
    for i in range(0,len(parts),2):
        for word,rx in _REPAIR_PATTERNS:
            parts[i]=rx.sub(lambda m:m.group().replace(' ','') if ' ' in m.group() else m.group(),parts[i])
    return ''.join(parts)

def segments(lines,*,pdf=False):
    """Conservative paragraph repair: never cross blank lines, bullets or table-like lines."""
    pending=''; pending_n=0
    def split(s):
        # Don't split decimal/thousands separators, only punctuation followed by whitespace and uppercase/bullet.
        return re.split(r'(?<=[!?;])\s+|(?<=[.])\s+(?=[A-ZÀ-ỸĐ])',s)
    for raw in lines:
        text=norm(repair_pdf_line(raw) if pdf else raw)
        table=bool(TABLEISH.search(str(raw))) or len(re.findall(r'(?<!\w)\d[\d.,]*\s*(?:%|x)?(?=\s|$)',text))>=5 and not CUE_RE.search(text)
        # Do not join a heading, new explicit company label or numeric-only table row.
        fresh=not text or BULLET.match(text) or table or re.match(r'^[A-Z][A-Z0-9]{2,4}\s*:',text) or re.match(r'^\d[\d.,%\s–-]*$',text)
        if pending and (not pdf or fresh or SENTENCE_END.search(pending) or pending_n>=4 or len(pending)+len(text)>1200):
            yield from (x for x in split(pending) if 10<=len(x)<=1200);pending='';pending_n=0
        if not text:continue
        if table:
            # Isolated table rows only. No year/column inference.
            yield text[:1200];continue
        if not pdf:
            yield from (x for x in split(text) if 10<=len(x)<=1200);continue
        pending=(pending+' '+text).strip();pending_n+=1
    if pending:yield from (x for x in split(pending) if 10<=len(x)<=1200)

def symbols(text,codes):
    text=re.sub(r'(?i)\b(?:TP\.?\s*|thành phố\s+)(?:H\.?C\.?M\.?|Hồ Chí Minh)\b',' ',text)
    return sorted({x for x in re.findall(r'(?<![\w])([A-Z][A-Z0-9]{2,4})(?![\w])',text) if x in codes and x not in RESERVED})

def assertion(text):
    # A preliminary result can be described as meeting expectations, without becoming a forecast.
    if re.search(r'(?i)\b(?:sơ bộ|chưa kiểm toán|preliminary|unaudited)\b',text) and not re.search(r'(?i)\b(?:dự báo|dự kiến|ước tính)\b',text):return 'preliminary'
    for label,p in ASSERTIONS:
        if re.search(p,text,re.I):return label
    return 'unspecified'

def extract(lines,source,*,page=None,codes=(),report_title='',diagnostics=None):
    codes=set(codes); title_symbols=symbols(report_title,codes); out=[];seen=set()
    diag=diagnostics if diagnostics is not None else {}
    diag.setdefault('segments',0);diag.setdefault('segments_with_numbers',0);diag.setdefault('metric_mentions',0);diag.setdefault('ambiguous_entity',0);diag.setdefault('no_value_near_metric',0);diag.setdefault('numeric_candidates',0);diag.setdefault('qualitative_candidates',0)
    for idx,segment in enumerate(segments(lines,pdf=page is not None),1):
        diag['segments']+=1
        if re.search(r'\d',segment):diag['segments_with_numbers']+=1
        mentions=symbols(segment,codes); symbol=mentions[0] if len(mentions)==1 else ''
        if len(mentions)>1:diag['ambiguous_entity']+=1
        # No assignment from title alone, nor from multi-company clauses.
        periods=list(dict.fromkeys(m.group() for m in PERIOD_RE.finditer(segment))); period=periods[0] if len(periods)==1 else ''
        label=assertion(segment); digest=sha256(segment.encode('utf-8')).hexdigest()
        base=dict(symbol=symbol,mentioned_symbols=mentions,report_symbols=title_symbols,period=period,assertion=label,page=page,segment=idx,evidence_sha256=digest,review_state='unreviewed')
        prefix=(symbol+': ') if symbol else ''
        matches=list(METRIC_RE.finditer(segment));diag['metric_mentions']+=len(matches)
        for j,m in enumerate(matches):
            metric=METRICS[int(m.lastgroup[1:])][0]
            # Restrict to one metric span and avoid crossing a clause/table boundary.
            tail=segment[m.end(): min(len(segment),m.end()+145,matches[j+1].start() if j+1<len(matches) else len(segment))]
            tail=re.split(r'[;!?]|\.(?=\s+[A-ZÀ-ỸĐ])',tail,maxsplit=1)[0]
            values=list(VALUE_RE.finditer(tail))
            if not values:diag['no_value_near_metric']+=1;continue
            # A value needs an explicit relationship cue, a colon or direct adjacency. No table column guessing.
            # Multiple figures in one metric clause are kept as separate candidates only with distinct explicit cues.
            prev=0
            for v in values[:3]:
                context=tail[prev:v.start()];prev=v.end()
                if len(context)>90 or (not CUE_RE.search(context) and not re.fullmatch(r'[\s():=~-]*',context)):
                    diag['no_value_near_metric']+=1;continue
                value=norm(v.group('value'));unit=norm(v.group('unit')); delta=CHANGE_RE.findall(context)
                direction=delta[-1].lower() if delta else ''
                if unit.lower() in {'x','lần'} and metric not in {'P/E','P/B','EV/EBITDA','Lợi nhuận','Doanh thu','Lợi nhuận sau thuế','Lợi nhuận trước thuế'}:continue
                # A date, period or comparison year is not itself a metric value.
                if unit.lower()=='điểm' and metric not in {'VN-Index','CPI'}:continue
                if metric=='Sản lượng' and e.fold(unit) in {'ty','trieu','nghin','ty dong','trieu dong','dong','usd','vnd','ty usd','trieu usd','ty vnd','trieu vnd','nghin dong','dong/cp','vnd/cp'}:continue
                if metric in {'VAT','Lãi suất','GDP','CPI','Tỷ giá'} and direction and re.search(r'(?i)\b(?:không|chưa)\s+(?:tăng|giảm)\b',context):continue
                local_label=label
                if metric=='VAT' and label=='unspecified' and assertion(report_title)=='proposal':
                    # Title context is not sufficient to classify every historical VAT figure.
                    local_label='proposal' if period and period in report_title and re.search(r'(?i)\b(?:áp lại|đề xuất|dự thảo)\b',segment) else 'unspecified'
                if metric=='VN-Index' and unit.lower()=='điểm':
                    if re.search(r'(?i)(?:đóng cửa|chốt phiên|kết phiên|dừng ở|đạt|ở mức|lên mức|xuống mức|tại)\b',context):
                        direction=''; index_relation='mức đóng cửa' if re.search(r'(?i)(?:đóng cửa|chốt phiên|kết phiên)',context) else 'mức chỉ số'
                    elif direction and len(value.replace('.','').replace(',','').lstrip('+-−'))<=5 and not re.search(r'\d[.,]\d{3}(?:[.,]\d+)?',value):index_relation=direction
                    else:continue
                else:index_relation=''
                if metric=='Giá mục tiêu':local_label='forecast'
                comparison=re.search(r'(?i)\b(YoY|QoQ|so với cùng kỳ|so cùng kỳ|so với quý trước|so với năm trước)\b',tail[v.end():v.end()+36])
                basis=comparison.group() if comparison else ''
                rel=CUE_RE.search(context);relationship=index_relation or (norm(rel.group()) if rel else 'adjacent')
                key=(symbol,metric,value,unit,direction,period,local_label,basis)
                if key in seen:continue
                seen.add(key)
                # Not a verified figure: mark even explicitly reported results as candidates.
                desc=f'{prefix}{metric} {(index_relation+": ") if index_relation and not direction else (direction+" " if direction else "")}{value}{"" if unit=="%" else " "}{unit}' + (f' · {period}' if period else '') + (f' · {basis}' if basis else '')
                out.append({**base,'assertion':local_label,'kind':'numeric','metric':metric,'value_text':value,'unit':unit,'direction':direction,'comparison_basis':basis,'relationship':relationship,'title':desc,'summary':desc+' ('+ASSERTION_LABELS[local_label]+').','evidence_anchor':norm(m.group())[:55]+' | '+norm(v.group())[:45]})
                diag['numeric_candidates']+=1
                if len(out)>=MAX_CANDIDATES:return out
        # Topic/qualitative candidates: retain a bounded anchor, never invent a causal conclusion.
        for topic,pattern in QUALITATIVE:
            q=re.search(pattern,segment,re.I)
            if not q:continue
            if topic=='Triển vọng' and re.search(r'(?i)\b(?:vượt|phù hợp với) kỳ vọng\b',segment) and not re.search(r'(?i)\b(?:dự báo|triển vọng|dự kiến)\b',segment):continue
            # At least a sentence-sized segment; ignore headings or a naked keyword.
            if len(segment.split())<9 or not re.search(r'(?i)\b(?:là|do|vì|nhờ|khiến|giúp|tăng|giảm|dự kiến|dự báo|có thể|kỳ vọng|hưởng lợi|đạt|thúc đẩy|gây|ảnh hưởng|cho thấy)\b',segment):continue
            key=(symbol,topic,e.fold(q.group()),digest)
            if key in seen:continue
            seen.add(key);qual_label=label if label!='unspecified' else 'opinion'
            cue=norm(q.group())[:90]
            # Give an evidence locator, not an invented paraphrase of an unseen clause.
            summary=f'{prefix}{topic} · cần đọc đoạn {idx} để xác minh lập luận.'
            out.append({**base,'assertion':qual_label,'kind':'qualitative','metric':topic,'title':prefix+topic,'summary':summary,'evidence_anchor':cue})
            diag['qualitative_candidates']+=1
            if len(out)>=MAX_CANDIDATES:return out
    return out

def _dedupe(items):
    result=[];seen=set()
    for x in items:
        k=(x['kind'],x['symbol'],x['metric'],x.get('value_text'),x.get('unit'),x.get('direction'),x.get('comparison_basis'),x.get('period'),x['assertion'],x['evidence_sha256'] if x['kind']=='qualitative' else None)
        if k not in seen:seen.add(k);result.append(x)
    # Favor numerical candidates but reserve room for qualitative candidates.
    numeric=[x for x in result if x['kind']=='numeric']; qual=[x for x in result if x['kind']=='qualitative']
    return (numeric[:30]+qual[:10]+numeric[30:]+qual[10:])[:MAX_CANDIDATES]

def enrich(row,items,diag):
    result=dict(row);candidates=_dedupe(items);result.update(extractor_version=VERSION,extractor_revision=REVISION,research_candidates=candidates,extraction_diagnostics=diag)
    result['mentioned_symbols']=sorted({s for c in candidates for s in c['mentioned_symbols']})
    # Primary report tags derive from title; body mentions remain separate.
    result['primary_sectors']=f.tags(row['title'])['sectors'];result['primary_topics']=f.tags(row['title'])['topics']
    result['mentioned_sectors']=sorted(set(row.get('sectors',[]))-set(result['primary_sectors']))
    return result

def _sample(lines,page):
    # One short diagnostic fragment per report, prioritizing a number near a financial metric.
    candidates=[]
    for idx,text in enumerate(segments(lines,pdf=page is not None),1):
        m=METRIC_RE.search(text)
        if not m or not re.search(r'\d',text):continue
        v=VALUE_RE.search(text,m.end())
        score=(3 if v and v.start()-m.end()<100 else 0)+(1 if CUE_RE.search(text) else 0)
        words=text.split();start=max(0,len(text[:m.start()].split())-3)
        candidates.append((score,{'page':page,'segment':idx,'fragment':' '.join(words[start:start+16])[:140]}))
    return max(candidates,key=lambda x:x[0])[1] if candidates else None


def pdf_detail(raw,row,codes,*,sample_evidence=False):
    all_items=[];diag={};samples=[]
    def hook(text,page):
        lines=text.splitlines()
        all_items.extend(extract(lines,row['source'],page=page,codes=codes,report_title=row['title'],diagnostics=diag))
        if sample_evidence and not samples:
            sample=_sample(lines,page)
            if sample:samples.append(sample)
    result=f.pdf_detail(raw,row,page_hook=hook)
    result=enrich(result,all_items,diag)
    if row.get('source')==e.VPBANKS and result.get('content_state')=='read':
        from morning_note_editorial_v1i4 import enrich_pdf
        result=enrich_pdf(raw,result,codes)
    if sample_evidence and samples:result['local_diagnostic_sample']=samples[0]
    return result

def html_detail(html,row,codes,*,sample_evidence=False):
    all_items=[];diag={};samples=[]
    def hook(lines):
        all_items.extend(extract(lines,row['source'],codes=codes,report_title=row['title'],diagnostics=diag))
        if sample_evidence:
            sample=_sample(lines,None)
            if sample:samples.append(sample)
    result=e.detail(html,row,body_hook=hook)
    result.update(document_type='html',document_sha256=sha256(html.encode()).hexdigest(),**f.tags(row['title']))
    result=enrich(result,all_items,diag)
    if sample_evidence and samples:result['local_diagnostic_sample']=samples[0]
    return result

def collect(day,fetcher=e.get_html,pdf_fetcher=f.pdf_bytes,warehouse=None,codes=None,*,sample_evidence=False):
    codes=load_codes() if codes is None else set(codes)
    rows,health=f.collect(day,fetcher,pdf_fetcher,warehouse=None,
                         pdf_reader=lambda raw,row:pdf_detail(raw,row,codes,sample_evidence=sample_evidence),html_reader=lambda html,row:html_detail(html,row,codes,sample_evidence=sample_evidence),direct_pdf=(fetcher is _PUBLIC_HTML and pdf_fetcher is _PUBLIC_PDF))
    for h in health:
        relevant=[r for r in rows if r['source']==h['source']]
        h['candidates_found']=sum(len(r.get('research_candidates',[])) for r in relevant)
        h['numeric_candidates']=sum(x['kind']=='numeric' for r in relevant for x in r.get('research_candidates',[]))
        h['qualitative_candidates']=h['candidates_found']-h['numeric_candidates']
        h['segments_examined']=sum(r.get('extraction_diagnostics',{}).get('segments',0) for r in relevant)
        h['editorial_candidates']=sum(len(r.get('editorial_candidates',[])) for r in relevant)
        h['unreviewed_only']=True
        for d in h.get('detail_status',[]):
            r=next((r for r in relevant if r['url']==d['url']),{})
            d['candidate_count']=len(r.get('research_candidates',[]));d['diagnostics']=r.get('extraction_diagnostics',{})
            if 'editorial_diagnostics' in r:
                d['editorial_candidate_count']=len(r.get('editorial_candidates',[]));d['editorial_diagnostics']=r['editorial_diagnostics']
    if warehouse is not None:f.store(warehouse,[{k:v for k,v in r.items() if k!='local_diagnostic_sample'} for r in rows])
    return rows,health

def query(path=f.WAREHOUSE,**kwargs):
    """Same read API, plus candidate evidence. Date filter is report-date only."""
    return f.query(path,**kwargs)

def main():
    p=argparse.ArgumentParser();p.add_argument('--day',type=date.fromisoformat,default=datetime.now(e.VN).date());p.add_argument('--out',type=Path,required=True);p.add_argument('--warehouse',type=Path,default=f.WAREHOUSE);p.add_argument('--sample-evidence',action='store_true',help='Opt-in short local diagnostic sample; not persisted to the warehouse');a=p.parse_args()
    rows,health=collect(a.day,warehouse=a.warehouse,sample_evidence=a.sample_evidence)
    doc={'note_day':str(a.day),'extractor_version':VERSION,'extractor_revision':REVISION,'health':health,'reports':rows,'warehouse':str(a.warehouse),'reference_only':e.REFERENCE_ONLY,'candidate_policy':'Unreviewed. Not a verified fact or an automatic morning-note item. PDF vocabulary repair is heuristic; compare source page before approval.'}
    a.out.write_text(json.dumps(doc,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    for h in health:print(h['source'],h['state'],'reports=',h['count'],'read=',h['detail_read'],'pdf=',h['pdf_read'],'legacy_facts=',h['facts_found'],'numeric=',h['numeric_candidates'],'qualitative=',h['qualitative_candidates'],'segments=',h['segments_examined'],'editorial=',h['editorial_candidates'])
    print('REPORT SAVED:',a.out)
if __name__=='__main__':main()
