"""Candidate-only quality controls. Never auto-approve. No external I/O."""
import re, hashlib, json, unicodedata
from datetime import date
from urllib.parse import urlsplit,urlunsplit,parse_qsl,urlencode
from collections import Counter
from research_quality_v3053 import paragraphs, kind, atomic_json, quarantine, other_symbols as old_symbols

NUM=r'(?:\d{1,3}(?:[.,]\d{3})+|\d{4,7})'
LABEL=r'(?:giá\s+(?:mục\s+tiêu|mt)|target\s+price)'
UNIT=r'(?:VND|VNĐ|đồng|đ)'
TARGET=re.compile(LABEL+r'(?:\s+(?:đến\s+năm\s+20\d{2}|năm\s+20\d{2}|1\s+năm|12\s+tháng))?\s*(?:\('+UNIT+r'\)\s*)?(?:là|đạt|lên|:|=)?\s*(?:('+UNIT+r')\s*)?('+NUM+r')(?![\d.,])\s*('+UNIT+r')?(?!\w)',re.I)
TABLE=re.compile(LABEL+r'\s*\('+UNIT+r'\)\s*('+NUM+r')(?![\d.,])',re.I)
PEER=re.compile(r'so sánh (?:định giá|ngành|cùng ngành|với|các)|các (?:ngân hàng|doanh nghiệp) cùng ngành|peer(?:s| comparison)?\b|comparables|bảng so sánh',re.I)
SUBJECT=re.compile(r'(?<!\w)([A-Z][A-Z0-9]{2,5})\s+(?:đã\s+|sẽ\s+)?(?:ghi nhận|công bố|đạt|tăng|giảm|có|dự kiến|đang|hoàn thành|tài trợ|góp|mở bán|triển khai|reported|recorded|announced)\b')

def target_hits(blocks):
    hits=[]
    for i,raw in enumerate(blocks):
        b=' '.join(raw.split())
        for m in TARGET.finditer(b):
            if not (m[1] or m[3] or re.search(r'\('+UNIT+r'\)',m[0],re.I)):continue
            # Only inspect the same clause, never an earlier completed sentence.
            before=re.split(r'[;!?]|\.\s+',b[:m.start()])[-1][-45:]
            after=b[m.end():m.end()+30]
            if re.search(r'(?:giá mục tiêu|target price|mức giá|kịch bản)\s*(?:cũ|trước đây|trước đó|previous|old)\s*[: ]*$',before,re.I) or re.search(r'(?:kịch bản|scenario)\s*(?:xấu|tốt|cơ sở)?\s*[: ]*$',before,re.I) or re.match(r'\s*(?:cũ|trước đây|trước đó)',after,re.I):continue
            # A label with an explicit old/new qualifier is not matched by regex.
            v=int(re.sub(r'\D','',m[2]))
            if 100<=v<=10_000_000:hits.append((v,i,m[0]))
    return hits

def target(blocks):
    h=target_hits(blocks);vals={v for v,_,_ in h}
    return (next(iter(vals)),sorted({i for _,i,_ in h})) if len(vals)==1 else (None,[])

def normalized_text(text):
    # Ignore ambiguous abbreviations only in explicit financial/commodity contexts.
    text=re.sub(r'(?i)\b(?:doanh thu thuần\s*\(DTT\)|DTT(?=\s*(?:\(tỷ|\(triệu|/|thuần|hợp nhất|q[1-4]|năm|\d{4}|\|)))','doanh thu thuần',text)
    text=re.sub(r'(?i)\b(?:thép cuộn cán nóng\s*\(HRC\)|HRC(?=\s*(?:\(hot|giá|xuất khẩu|nhập khẩu|sản lượng|cán nóng|\(USD|\(tấn|/tấn))|(?:giá|thép|sản lượng|nhập khẩu|xuất khẩu)\s+HRC)\b','thép cuộn cán nóng',text)
    return text

def other_symbols(text,code,codes,broker=None):
    return old_symbols(normalized_text(text),code,codes,broker)

def peer_block(text,code,codes,broker=None):
    other=other_symbols(text,code,codes,broker)
    if not other:return False
    # Explicit comparison marker, or clearly tabular peers with multiple codes and valuation columns.
    return bool(PEER.search(text) or (len(other)>=3 and re.search(r'P/E|P/B|ROE|EV/EBITDA|vốn hóa',text,re.I) and not SUBJECT.search(text)))

def classify(text,code,codes,broker=None):
    other=other_symbols(text,code,codes,broker)
    if not other:return 'issuer'
    if peer_block(text,code,codes,broker):return 'peer'
    foreign={m[1] for m in SUBJECT.finditer(normalized_text(text))}&set(other)
    return 'foreign' if foreign else 'ambiguous'

def gate(row,codes):
    if row.get('quality')=='metadata_only':return row
    docs=[row]+row.get('pdf_read',[])
    for doc in docs:
        if not doc.get('scoped'):continue
        kept=[];peers=list(doc.get('peer_evidence',[]));excluded=[]
        for e in doc.get('evidence',[]):
            s=e.get('excerpt','');k=classify(s,row['symbol'],codes,row.get('broker'))
            if k=='issuer':kept.append(dict(e,kind=kind(s)))
            elif k=='peer':peers.append(dict(e,kind='peer_comparison'))
            else:excluded.append(k)
        # Legacy HTML may have unnamed adjacent paragraphs belonging to the wrong issuer.
        if excluded and not doc.get('context_checked_v3054'):
            quarantine(doc,'legacy_unresolved_issuer_context');continue
        doc['evidence']=kept;doc['peer_evidence']=peers[:30]
        doc['quality']='candidate'
        if any(classify(t,row['symbol'],codes,row.get('broker'))!='issuer' for t in doc.get('target_evidence',[])):
            doc.update(target_vnd=None,target_evidence=[],target_blocks=[])
        if not doc.get('target_vnd') and (doc.get('report_date') or doc is not row):
            blocks=[e['excerpt'] for e in kept if not e.get('truncated')]
            v,refs=target(blocks)
            if v:doc.update(target_vnd=v,target_evidence=[blocks[i] for i in refs],target_blocks=refs,target_origin='retained_evidence')
    valid=[d for d in docs if d.get('scoped')]
    for field in ('report_date','target_vnd'):
        if len({d[field] for d in valid if d.get(field)})>1:
            for d in valid:quarantine(d,'html_pdf_'+field+'_disagreement')
            break
    # Same-document publication date may be corroborated by the scoped HTML listing.
    if row.get('scoped') and row.get('report_date'):
        for d in row.get('pdf_read',[]):
            if d.get('scoped') and not d.get('report_date'):
                d['linked_html_date']=row['report_date']
    return row

def review_rows(rows):
    from research_quality_v3053 import review_rows as old
    return old(rows)

BROKER_ALIAS={'VCI':'VIETCAP','VCSC':'VIETCAP','MAS':'MIRAE ASSET'}
def identity(r):
    p=urlsplit(r['url']);broker=str(r['broker']).upper().strip();broker=BROKER_ALIAS.get(broker,broker)
    q=urlencode(sorted((k,v) for k,v in parse_qsl(p.query,keep_blank_values=True) if not k.lower().startswith('utm_') and k.lower() not in {'fbclid','gclid'}))
    u=urlunsplit((p.scheme.lower(),p.netloc.lower(),p.path.rstrip('/') or '/',q,''))
    return (str(r['symbol']).upper(),broker,u)

def archive(old,new,max_rows=10000):
    result={}
    for r in [*old,*new]:
        if not isinstance(r,dict) or not all(r.get(k) for k in ('symbol','broker','url','sha256')):continue
        key=identity(r);prior=result.get(key,{});rev={x['sha256']:x for x in prior.get('revisions',[]) if isinstance(x,dict) and x.get('sha256')}
        for x in r.get('revisions',[]):
            if isinstance(x,dict) and x.get('sha256'):rev[x['sha256']]=x
        rev[r['sha256']]={k:r.get(k) for k in ('sha256','report_date','target_vnd','quality')}
        # Metadata-only aggregator must not replace a direct original report.
        chosen=prior if prior and r.get('quality')=='metadata_only' and prior.get('quality')!='metadata_only' else r
        result[key]=dict(chosen,report_id=hashlib.sha256(json.dumps(key).encode()).hexdigest(),revisions=list(rev.values()),reviewed=False,status='pending_review')
    if len(result)>max_rows:raise ValueError('Archive limit exceeded; export before expanding')
    return list(result.values())
