"""Candidate quality gates; never approve or write application research."""
import re, json, hashlib, unicodedata
from datetime import date
from pathlib import Path
from collections import Counter
from urllib.parse import urlsplit

# Explicit year horizon, no implicit thousands or bare financial numbers.
TARGET=re.compile(r'(?:giá\s+(?:mục\s+tiêu|mt)|target\s+price)(?:\s+(?:đến\s+năm\s+20\d{2}|năm\s+20\d{2}|1\s+năm|12\s+tháng))?\s*(?:là|đạt|lên|:|=)?\s*(?:VND\s*)?((?:\d{1,3}(?:[.,]\d{3})+|\d{4,7}))(?![\d.,])\s*(?:VND|VNĐ|đồng|đ)(?!\w)',re.I)
def target(blocks):
    hits=[]
    for i,b in enumerate(blocks):
        for m in TARGET.finditer(b):
            before=b[max(0,m.start()-35):m.start()]
            after=b[m.end():m.end()+30]
            if re.search(r'cũ|trước đây|trước đó|kịch bản|previous|old',before,re.I) or re.match(r'\s*(?:cũ|trước đây|trước đó)',after,re.I):continue
            n=int(re.sub(r'\D','',m[1]));
            if 100<=n<=10_000_000:hits.append((n,i))
    vals={n for n,_ in hits}
    return (next(iter(vals)),sorted({i for _,i in hits})) if len(vals)==1 else (None,[])

# Only unambiguous ticker-like tokens. Ambiguity quarantines a document, not a company.
AMBIG={'EPS','CFO','CEO','CPI','GDP','NAV','NOI','NIM','CASA','ROE','ROA','VND','USD','LNT','KQKD','BOT','BCTC','TP','FA','TA','RSI','MACD','VN','HOSE','HNX','UPCOM','MUA','BAN','VCS','VCSH','TTM','PBT','EBIT','FCF','DPS','DCF','PE','PB','EV','BV','AR','ST','SC','SOS','VIC'}
def other_symbols(text,code,codes,broker=None):
    # VIC is a genuine ticker: don't exempt it if it is a sentence subject.
    text=re.sub(r'(?i)\b(?:TP\.?\s*HCM|TP\.?\s*Hồ Chí Minh)\b','',text)
    tokens=set(re.findall(r'(?<![\w])(?:[A-Z][A-Z0-9]{2,5})(?![\w])',text))
    return sorted((tokens & set(codes))-{code,str(broker or '').upper()}- (AMBIG-{'VIC'}))

def paragraphs(text):
    # Join soft PDF line breaks; retain blank-line and bullet boundaries. No OCR.
    chunks=re.split(r'\n\s*\n|\n(?=\s*(?:[•●▪]|\d+[.)]\s))',text)
    out=[]
    for chunk in chunks:
        s=' '.join(chunk.split())
        for b in re.split(r'(?<=[.!?])\s+(?=[A-ZÀ-ỸĐ])',s):
            if b:out.append(b)
    return out

def kind(text):
    if re.search(r'dự phóng|dự kiến|kỳ vọng|ước tính|forecast|expect',text,re.I):return 'forecast_or_mixed'
    if re.search(r'kế hoạch|mục tiêu kinh doanh',text,re.I):return 'plan_or_mixed'
    if re.search(r'rủi ro|thách thức|risk',text,re.I):return 'risk_or_mixed'
    if re.search(r'ghi nhận|công bố|đạt|tăng|giảm',text,re.I):return 'reported_candidate'
    return 'unclassified'

def quarantine(doc,reason):
    doc.update(scoped=False,reason=reason,target_vnd=None,target_blocks=[],target_evidence=[],evidence=[],quality='quarantined')
    return doc

def gate(row,codes):
    # Check all retained excerpts including historical v3052 artifacts; quarantine whole HTML
    # if competing tickers appear, as preceding unnamed paragraphs may also belong to them.
    if row.get('quality')=='metadata_only':return row
    code=row['symbol']; docs=[row]+row.get('pdf_read',[])
    for doc in docs:
        text=' '.join(e.get('excerpt','') for e in doc.get('evidence',[]))+' '+' '.join(doc.get('target_evidence',[]))
        other=other_symbols(text,code,codes,row.get('broker'))
        if other:quarantine(doc,'competing_symbols:'+','.join(other))
        for e in doc.get('evidence',[]): e['kind']=kind(e.get('excerpt',''))
        doc.setdefault('quality','candidate' if doc.get('scoped') else 'quarantined')
    if not row.get('scoped'):return row
    for p in row.get('pdf_read',[]):
        if not p.get('scoped'):continue
        for field in ('report_date','target_vnd'):
            if row.get(field) and p.get(field) and row[field]!=p[field]:
                for doc in docs:quarantine(doc,'html_pdf_'+field+'_disagreement')
                return row
    return row

def review_rows(rows):
    # Quarantined HTML must not suppress independently scoped PDFs; keep source separate.
    out=[]
    for r in rows:
        for doc in [r]+r.get('pdf_read',[]):
            if not doc.get('scoped') or doc.get('quality')=='quarantined':continue
            out.append(dict(doc,symbol=r['symbol'],broker=r['broker'],reviewed=False,status='pending_review',pdf_read=[]))
    return out

def archive(old,new,max_rows=10000):
    result={}
    for r in [*old,*new]:
        if not isinstance(r,dict) or not r.get('symbol') or not r.get('broker') or not r.get('url') or not r.get('sha256'):continue
        key=(r['symbol'],r['broker'],r['url'],r['sha256'])
        result[key]=dict(r,reviewed=False,status='pending_review')
    if len(result)>max_rows:raise ValueError('Archive limit exceeded; export history before expanding limit')
    return list(result.values())

def atomic_json(p,value):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(p)
