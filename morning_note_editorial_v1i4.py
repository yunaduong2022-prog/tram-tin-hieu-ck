"""VPBankS Morning Brief: recover full bullet geometry, extract review-only facts.
No source prose persisted, no automatic publication. Unsupported layouts fall back
 to the conservative V1I3 reader. All values are captured from source, not seeded.
"""
from hashlib import sha256
import re
import unicodedata

VERSION='v1i4'
NUM=r'[0-9]+(?:[.,][0-9]+)*'
DATE=r'\d{1,2}/\d{1,2}/20\d{2}'
YEAR=r'20\d{2}'
BULLET=re.compile(r'^\s*[➢➤•●▪►]\s*')

def clean(s):
    s=unicodedata.normalize('NFC',s)
    return ' '.join(re.sub(r'(?<=[.!?])(?=[A-ZÀ-ỸĐ])',' ',s).split())

def rows(page,width,min_width=.015):
    import pymupdf as pm
    data=page.get_text('dict',flags=(pm.TEXTFLAGS_DICT|pm.TEXT_INHIBIT_SPACES)&~pm.TEXT_PRESERVE_IMAGES)
    spans=[]
    for block in data.get('blocks',[]):
        for line in block.get('lines',[]):
            if line.get('dir',(1,0))[0]<.95:continue
            for s in line.get('spans',[]):
                if s['text'].strip() and s['bbox'][0]>=page.rect.width*min_width and s['bbox'][2]<=page.rect.width*width:
                    spans.append(s)
    if len(spans)>20000:raise ValueError('span limit')
    groups=[]
    for s in sorted(spans,key=lambda s:s['origin'][1]):
        if not groups or abs(s['origin'][1]-groups[-1][0]['origin'][1])>2:
            groups.append([])
        groups[-1].append(s)
    out=[]
    for g in groups:
        g.sort(key=lambda s:s['bbox'][0]);text=''.join(s['text'] for s in g)
        out.append((g[0]['origin'][1],clean(text)))
    return out

def bullets(lines,heading,stop):
    """Only a recognized section, only explicit bullet-led paragraphs."""
    started=False; current=[]; start=0;last=0;out=[]
    def flush():
        if current:
            t=clean(' '.join(current))
            if 35<=len(t)<=1600:out.append((start,last,t))
    for y,t in lines:
        if not started:
            if heading in t.upper():started=True
            continue
        if any(x in t.upper() for x in stop):break
        if BULLET.match(t):
            flush();current=[BULLET.sub('',t)];start=y;last=y
        elif current:
            if y-last>35:break
            current.append(t);last=y
    flush();return started,out

def match(pattern,text):
    m=re.search(pattern,text,re.I)
    return m.groups() if m else None

def classify(text,section,codes):
    """Conservative event templates; values never taken from adjacent tables.
    Unrecognized bullets are counted, not automatically turned into news.
    """
    def item(group,title,summary,assertion,symbol='',facts=None):
        return dict(group=group,title=title,summary=summary,assertion=assertion,symbol=symbol,kind='editorial',metric=title,facts=facts or {})
    if section=='market':
        m=match(r'vùng\s+cân bằng[^.]{0,65}?('+NUM+r')\s*[–—-]\s*('+NUM+r')\s*điểm',text)
        if m and 'VN-Index' in text:
            a,b=m
            return item('market','Vùng cân bằng VN-Index',f'VPBankS kỳ vọng vùng cân bằng ngắn hạn {a}–{b} điểm. Đây là nhận định, không phải mức hỗ trợ đã xác nhận.','forecast',facts={'range_low':a,'range_high':b,'unit':'điểm'})
        return None
    if section=='update':
        m=match(r'quý\s+([1-4])/('+YEAR+r').*?DTT hợp nhất gần\s+('+NUM+r')\s+nghìn tỷ đồng, tăng\s+('+NUM+r')%.*?lãi ròng.*?đạt\s+('+NUM+r')\s+tỷ đồng',text)
        s=match(r'\b([A-Z]{3})\s+đạt doanh thu thuần',text)
        if m and s and (not codes or s[0] in codes):
            q,yr,rev,growth,profit=m; sym=s[0]
            return item('company',sym+' · Kết quả kinh doanh',f'Quý {q}/{yr}: doanh thu gần {rev} nghìn tỷ đồng (+{growth}% cùng kỳ); lãi ròng {profit} tỷ đồng theo phần thuyết minh báo cáo. Cần đối chiếu BCTC.', 'reported',sym,{'period':f'Q{q}/{yr}','revenue_trillion':rev,'revenue_yoy_pct':growth,'net_profit_billion':profit})
        return None
    # Page 2: one event per bullet, preserve all relevant context.
    if re.search(r'chứng khoán Mỹ|Phố Wall',text,re.I):
        vals={}
        for key,pattern in [('sp500',r'S&P 500\s+giảm\s+('+NUM+r')%'),('nasdaq',r'Nasdaq(?: Composite)?\s+giảm\s+('+NUM+r')%'),('dow',r'Dow Jones\s+giảm\s+'+NUM+r'\s+điểm,?\s*tương đương\s+('+NUM+r')%')]:
            v=match(pattern,text)
            if v:vals[key]=v[0]
        session=match(r'phiên giao dịch ngày\s+(\d{1,2}/\d{1,2})(?!/)',text)
        if len(vals)==3 and session and re.search(r'lợi suất trái phiếu',text,re.I):
            return item('world','Chứng khoán Mỹ giảm điểm',f'Phiên {session[0]}, Dow Jones giảm {vals["dow"]}%, S&P 500 giảm {vals["sp500"]}% và Nasdaq giảm {vals["nasdaq"]}%. VPBankS đề cập áp lực lợi suất trái phiếu.', 'reported',facts={**vals,'session':session[0],'unit':'%'})
    if 'giải ngân' in text.lower() and 'bộ tài chính' in text.lower():
        m=match(r'đến hết ngày\s+('+DATE+r')\s+là\s+('+NUM+r')\s+tỷ đồng,\s*đạt\s+('+NUM+r')%\s+kế hoạch',text)
        if m:
            day,amount,pct=m;delta=match(r'tăng thêm\s+('+NUM+r')\s+tỷ đồng',text)
            facts={'as_of':day,'amount_billion':amount,'plan_pct':pct}
            summary=f'Đến {day}, giải ngân đạt {amount} tỷ đồng, tương đương {pct}% kế hoạch Thủ tướng giao, theo số liệu Bộ Tài chính được VPBankS dẫn lại.'
            if delta:summary+=f' Tăng thêm {delta[0]} tỷ đồng so với mốc trước được nêu trong báo cáo.';facts['increase_billion']=delta[0]
            return item('macro','Tiến độ giải ngân đầu tư công',summary,'reported',facts=facts)
    s=re.match(r'^([A-Z][A-Z0-9]{2,4}):\s*',text)
    if not s:return None
    sym=s[1]
    if codes and sym not in codes:return None
    m=match(r'ngày\s+('+DATE+r')\s+sẽ chốt danh sách.*?cổ tức.*?tỷ lệ\s+('+NUM+r')%.*?nhận\s+('+NUM+r')\s+đồng.*?thanh toán dự kiến vào ngày\s+('+DATE+r')',text)
    if m:
        record,pct,amount,pay=m
        return item('company',sym+' · Cổ tức tiền mặt',f'Dự kiến thanh toán {amount} đồng/cp (tỷ lệ {pct}%). Ngày chốt danh sách {record}; ngày thanh toán dự kiến {pay}. Cần đối chiếu thông báo doanh nghiệp.','plan',sym,{'record_date':record,'rate_pct':pct,'vnd_per_share':amount,'payment_date':pay})
    m=match(r'ước tính doanh thu hợp nhất năm\s+('+YEAR+r')\s+đạt\s+('+NUM+r')\s+tỷ đồng,\s*lợi nhuận trước thuế hợp nhất ước đạt\s+('+NUM+r')\s+tỷ đồng,\s*hoàn thành\s+('+NUM+r')%\s+kế hoạch',text)
    if m:
        yr,rev,profit,pct=m;facts={'year':yr,'revenue_billion':rev,'pbt_billion':profit,'pbt_plan_pct':pct}
        summary=f'Ước tính {yr}: doanh thu hợp nhất {rev} tỷ đồng; LNTT {profit} tỷ đồng, hoàn thành {pct}% kế hoạch.'
        plan=match(r'Năm\s+('+YEAR+r'),.*?mục tiêu.*?('+NUM+r')\s+tỷ đồng doanh thu và thu nhập khác;\s*lợi nhuận trước thuế\s+('+NUM+r')\s+tỷ đồng',text)
        if plan:
            y,r,p=plan;summary+=f' Mục tiêu {y}: doanh thu và thu nhập khác {r} tỷ, LNTT {p} tỷ đồng.';facts['next_plan']={'year':y,'revenue_and_other_income_billion':r,'pbt_billion':p}
        return item('company',sym+' · Ước tính kết quả kinh doanh',summary,'forecast',sym,facts)
    m=match(r'kinh doanh năm\s+('+YEAR+r').*?Doanh thu cả năm ước đạt khoảng\s+('+NUM+r')\s+tỷ đồng.*?sản lượng.*?ước đạt gần\s+('+NUM+r')\s+triệu tấn,\s*cao hơn\s+('+NUM+r')%\s+so với kế hoạch',text)
    if m:
        yr,rev,vol,pct=m
        return item('company',sym+' · Ước tính doanh thu và sản lượng',f'Năm {yr}, doanh thu ước khoảng {rev} tỷ đồng; lượng phân bón kinh doanh gần {vol} triệu tấn, cao hơn {pct}% kế hoạch.','forecast',sym,{'year':yr,'revenue_billion':rev,'volume_million_tonnes':vol,'volume_above_plan_pct':pct})
    m=match(r'chiến lược phát triển đến năm\s+('+YEAR+r').*?mục tiêu doanh thu hợp nhất năm\s+('+YEAR+r')\s+tối thiểu\s+('+NUM+r')\s+tỷ đồng',text)
    if m and m[0]==m[1]:
        yr,_,rev=m
        return item('company',sym+' · Chiến lược dài hạn',f'Mục tiêu doanh thu hợp nhất tối thiểu {rev} tỷ đồng vào năm {yr}; đây là mục tiêu chiến lược, không phải kết quả đã thực hiện.','plan',sym,{'year':yr,'minimum_revenue_billion':rev})
    return None

def parse_pdf(raw,codes=()):
    import pymupdf as pm
    if not raw.startswith(b'%PDF-') or len(raw)>15_000_000:raise ValueError('not bounded PDF')
    found=[]; d=dict(state='unsupported',sections=0,paragraphs=0,matched=0,selected=0,unmatched=0,duplicates=0,blocks=0)
    config=[(0,.56,'NHẬN ĐỊNH XU HƯỚNG VN-INDEX',['ĐỒ THỊ KỸ THUẬT'],'market'),(1,.575,'ĐIỂM TIN CHÍNH',['VPBANKS RESEARCH','VPBANKS |'],'news'),(2,.60,'THÔNG TIN CẬP NHẬT DOANH NGHIỆP',['PHÂN TÍCH KỸ THUẬT'],'update')]
    with pm.open(stream=raw,filetype='pdf') as doc:
        if doc.needs_pass or not 1<=len(doc)<=60:raise ValueError('unsupported PDF')
        for idx,width,heading,stop,section in config:
            if idx>=len(doc):continue
            lines=rows(doc[idx],width); d['blocks']+=len(lines)
            recognized,parts=bullets(lines,heading,stop);d['sections']+=int(recognized)
            for n,(y0,y1,t) in enumerate(parts,1):
                d['paragraphs']+=1;c=classify(t,section,set(codes))
                if not c:d['unmatched']+=1;continue
                if section=='update':
                    right=rows(doc[idx],.99,.60)
                    label=next(((y,t) for y,t in right if re.match(r'^LNST\s*\(',t,re.I)),None)
                    table=label[1] if label else ''
                    if label and not re.findall(NUM,table):
                        near=[t for y,t in right if 0<label[0]-y<=4 and re.fullmatch(r'(?:'+NUM+r'\s+){2}'+NUM,t)]
                        if len(near)==1:table=near[0]
                    # A three-column financial table has FY2024, FY2025, current quarter.
                    # Do not compare unless the header explicitly matches the prose quarter.
                    period=c['facts'].get('period','')
                    qtag=period.replace('/','').upper()
                    header_ok=any('FY' in t.upper() and qtag in re.sub(r'\s+','',t).upper() for _,t in right)
                    vals=re.findall(NUM,table)
                    if header_ok and len(vals)==3 and vals[-1]!=c['facts']['net_profit_billion']:
                        c['facts']['table_net_profit_billion']=vals[-1]
                        c['conflict']=True
                        c['summary']+=f' Bảng tài chính cùng trang ghi LNST {vals[-1]} tỷ; chưa xác định nguyên nhân chênh lệch, không sử dụng số lợi nhuận trước khi đối chiếu.'
                c.update(page=idx+1,block=n,segment=n,section=section,source_y=[round(y0,1),round(y1,1)],evidence_anchor=c['title'],evidence_sha256=sha256(t.encode()).hexdigest(),review_state='unreviewed',reference_only=True)
                found.append(c)
    d['conflicts']=sum(bool(x.get('conflict')) for x in found);d['matched']=len(found);d['selected']=len(found);d['state']='ok' if found else ('empty' if d['sections'] else 'unsupported')
    return found,d

def supplement_bullets(raw,codes):
    """Recover material issuer-prefixed news bullets when exact templates miss.
    Short review-only evidence, not a verified/public financial statement.
    """
    import pymupdf as pm
    from morning_note_research_v1g import assertion
    from morning_note_v1 import fold
    from morning_note_news_v1j10 import lead
    out=[]
    with pm.open(stream=raw,filetype='pdf') as doc:
        if doc.needs_pass or not 2<=len(doc)<=60:return out
        _,parts=bullets(rows(doc[1],.575),'ĐIỂM TIN CHÍNH',['VPBANKS RESEARCH','VPBANKS |'])
        for n,(y0,y1,text) in enumerate(parts,1):
            m=re.match(r'^([A-Z][A-Z0-9]{2,4})\s*:',text)
            if not m or m[1] not in codes or classify(text,'news',codes):continue
            code=m[1];t=fold(text)
            if not re.search(r'\b(?:doanh thu|loi nhuan|co tuc|du an|hop dong|san luong|tang von|dau tu)\b',t) or not re.search(r'\d',t):continue
            summary=lead(code+' · Điểm tin doanh nghiệp','',[text],code)
            if not summary:continue
            state=assertion(summary)
            out.append(dict(group='company',symbol=code,title=code+' · Điểm tin nghiên cứu',summary=summary,kind='editorial',metric='Điểm tin doanh nghiệp',assertion=state,page=2,block=n,segment=n,section='news',source_y=[round(y0,1),round(y1,1)],evidence_anchor=code,evidence_sha256=sha256(text.encode()).hexdigest(),review_state='unreviewed',reference_only=True))
    return out


def enrich_pdf(raw,row,codes):
    from morning_note_editorial_v1i3 import enrich_pdf as fallback
    try:items,d=parse_pdf(raw,codes)
    except (ImportError,ValueError,RuntimeError,TypeError,KeyError) as exc:
        r=fallback(raw,row,codes);r['editorial_v1i4_diagnostics']={'state':'error','error':type(exc).__name__};return r
    if not d['sections']:
        r=fallback(raw,row,codes);r['editorial_v1i4_diagnostics']=d;return r
    # A recognized layout with few template matches is not proof of no other news.
    # Keep layout-specific matches first, supplement with the independent paragraph reader.
    # Both are reference-only, and ambiguous/table conflicts remain visible.
    if len(items)<12:
        extra=fallback(raw,row,codes); candidates=extra.get('editorial_candidates',[])
        try:candidates=supplement_bullets(raw,set(codes))+candidates
        except (ImportError,ValueError,RuntimeError,TypeError,KeyError):pass
        seen={(x.get('page'),x.get('evidence_sha256')) for x in items}
        for x in candidates:
            key=(x.get('page'),x.get('evidence_sha256'))
            if key in seen or not x.get('evidence_sha256') or len(items)>=20:continue
            if any(y.get('page')==x.get('page') and y.get('symbol')==x.get('symbol') and y.get('group')==x.get('group') and y.get('kind')=='editorial' for y in items):continue
            items.append({**x,'reference_only':True,'review_state':'unreviewed'});seen.add(key)
        d['fallback_candidates']=len(candidates);d['selected']=len(items)
        if items:d['state']='ok'
    return dict(row,editorial_candidates=items,editorial_diagnostics=d,editorial_revision='v1j10')
