"""Read-only research presentation. Extractive excerpts, no generated recommendations."""
from datetime import date
from pathlib import Path
from html import escape
import re
from statistics import median
import research_data_v301 as R

FIELDS=('revenue_vnd','parent_profit_vnd','profit_vnd')
LABELS={'revenue_vnd':'Doanh thu thuần','parent_profit_vnd':'LNST công ty mẹ','profit_vnd':'LNST hợp nhất'}

def aggregate(rows,periods):
    by={r['period']:r for r in rows}
    return {k:sum(by[p][k] for p in periods) if all(by.get(p,{}).get(k) is not None for p in periods) else None for k in FIELDS}

def yoy(current,prior):
    return (current/prior-1)*100 if current is not None and prior is not None and prior>0 else None

def period_metrics(rows,periods):
    by={r['period']:r for r in rows}; last=periods[-1]
    previous=f'{int(last[:4])-1}{last[4:]}'
    ttm=aggregate(rows,periods[-4:]);prior=aggregate(rows,periods[-8:-4]) if len(periods)>=8 else dict.fromkeys(FIELDS)
    return last,ttm,{k:yoy(by.get(last,{}).get(k),by.get(previous,{}).get(k)) for k in FIELDS},{k:yoy(ttm[k],prior[k]) for k in FIELDS}

def annual_rows(rows,asof,years=5):
    return [{'period':str(y),**aggregate(rows,[f'{y}-Q{q}' for q in range(1,5)])} for y in range(asof.year-years,asof.year)]

def plain(text):
    return re.sub(r'(?m)^\s*#{1,6}\s+|\*\*|__','',str(text)).strip()

def excerpts(text):
    # Keep exact author wording and sentence boundaries; no new facts or labels.
    return [p.strip() for p in re.split(r'\n\s*\n|(?<=[.!?])\s+(?=[A-ZÀ-Ỹ])',plain(text)) if p.strip()]

NUMBER=re.compile(r'(?<![\w])(?:hơn\s+|trên\s+|khoảng\s+|gần\s+|[<>]=?\s*)?\d+(?:[.,]\d+)*(?:\s*(?:tỷ(?:\s+đồng)?|triệu(?:\s+đồng)?|%|ha|lần))',re.I)
TIME=re.compile(r'\b(?:Q[1-4]|quý\s+(?:IV|III|II|I|[1-4]))\s*[/ -]?\s*20\d{2}\b|\b(?:đầu|cuối)\s+năm\s+20\d{2}\b|\bnăm\s+20\d{2}\b',re.I)

def highlights(text):
    result=[];seen=set()
    for sentence in excerpts(text):
        for match in NUMBER.finditer(sentence):
            value=match.group().strip()
            if value not in seen:result.append((value,sentence));seen.add(value)
    return result[:4]

def milestones(text):
    return [(m.group(),s) for s in excerpts(text) if (m:=TIME.search(s))][:4]

def archive_notes(code,root,asof):
    folder=Path(root)/'stock_manual_history_v3064'/R.symbol(code)
    if not folder.is_dir():return []
    out=[]
    for p in sorted(folder.glob('*.md'),reverse=True)[:100]:
        try:
            stamp=date.fromisoformat(p.stem)
            if stamp>asof or p.stat().st_size>64000:continue
            from stock_profile_ui_v3062 import sections
            note=sections(p.read_text(encoding='utf-8-sig'))
            if note['thesis'] or note['risks']:out.append((stamp.isoformat(),note))
        except (OSError,ValueError,UnicodeError):continue
    return out

def format_bn(v):
    return '—' if v is None else f'{v/1e9:,.2f}'.translate(str.maketrans(',.','.,'))+' tỷ'

def format_pct(v):return '—' if v is None else f'{v:.2f}'.replace('.',',')+'%'

def note_review(text,metrics):
    if not text or not metrics:return ''
    # Ambiguous wording is only a prompt to verify scope, never an automated contradiction.
    if re.search(r'lợi nhuận|lnst',text,re.I) and re.search(r'giảm\s+nhẹ',text,re.I) and metrics.get('parent_profit_vnd') is not None and metrics['parent_profit_vnd']<=-20:
        return 'Cần xác định kỳ so sánh và phạm vi lợi nhuận trong nhận định “giảm nhẹ”; LNST mẹ quý gần nhất YoY theo tệp: '+format_pct(metrics['parent_profit_vnd'])+'. Không tự kết luận nhận định sai.'
    return ''

def quote_card(st,label,text,accent='#d7b675'):
    st.html(f'<div style="border:1px solid rgba(140,153,170,.25);border-left:3px solid {accent};border-radius:8px;padding:.75rem 1rem;margin:.25rem 0 .55rem;background:rgba(130,145,160,.05)"><div style="font-size:.73rem;letter-spacing:.07em;color:{accent};font-weight:650">{escape(label)}</div><div style="font-size:.94rem;line-height:1.65;overflow-wrap:anywhere;white-space:pre-wrap">{escape(text)}</div></div>')

def render_thesis(st,code,manual,root,asof,latest_metrics=None):
    from stock_profile_ui_v3062 import compact_markdown, facts_html
    thesis=manual.get('thesis','');risks=manual.get('risks','')
    st.caption('MIN TRADING  /  RESEARCH NOTE  ·  '+code+'  ·  '+('Cập nhật nhận định: '+manual['updated'] if manual.get('updated') else 'Chưa ghi ngày cập nhật nhận định'))
    if not thesis:st.caption('Chưa có nhận định được cập nhật.')
    items=excerpts(thesis)
    if items:
        quote_card(st,'LUẬN ĐIỂM TRỌNG TÂM · TRÍCH NGUYÊN VĂN',items[0])
        hi=highlights(thesis)
        if hi:
            st.markdown('**Số liệu nổi bật trong nhận định**')
            st.html(facts_html([('Theo tác giả · '+str(i+1),v) for i,(v,_) in enumerate(hi)]))
            with st.expander('Ngữ cảnh các số liệu · chưa xác minh độc lập'):
                for v,s in hi:st.markdown('**'+v+'**');st.text(s)
        left,right=st.columns([1.5,1])
        with left:
            st.markdown('**Các ý phân tích · trích nguyên văn**')
            for i,s in enumerate(items[1:5],1):quote_card(st,f'{i:02d} · Ý PHÂN TÍCH',s,'#54bf99')
            if len(items)==1:st.caption('Chưa có ý bổ sung trong nhận định.')
        with right:
            st.markdown('**Rủi ro cần theo dõi**')
            if risks:quote_card(st,'RỦI RO · THEO TÁC GIẢ',plain(risks),'#e27d86')
            else:st.caption('Chưa có mục rủi ro riêng được cập nhật.')
            times=milestones(thesis)
            if times:
                st.markdown('**Mốc thời gian trong nhận định**')
                for t,s in times:quote_card(st,t,s)
                st.caption('Trích từ nhận định; không phải lịch sự kiện đã xác nhận.')
    elif risks:quote_card(st,'RỦI RO · THEO TÁC GIẢ',plain(risks),'#e27d86')
    if latest_metrics:
        st.markdown('**Dữ liệu kiểm chứng · tăng trưởng quý YoY**')
        st.html(facts_html([(LABELS[k],format_pct(v)) for k,v in latest_metrics.items()]))
        st.caption('Theo tệp Vietcap, chưa đối chiếu BCTC gốc; không dùng thay lời nhận định.')
        warning=note_review(thesis,latest_metrics)
        if warning:st.warning(warning)
    if thesis or risks:
        with st.expander('Đọc toàn bộ luận điểm đầu tư & rủi ro'):
            if thesis:st.markdown(compact_markdown(thesis))
            if risks:st.markdown('**Rủi ro**');st.markdown(compact_markdown(risks))
    if manual.get('sources'):st.markdown('Nguồn tham khảo: '+manual['sources'])
    history=archive_notes(code,root,asof)
    with st.expander('Lịch sử luận điểm'):
        if not history:st.caption('Chưa có bản lưu nhận định trước đây. Không tự tạo lịch sử.')
        for stamp,note in history:
            st.markdown('**'+stamp+'**');st.markdown(compact_markdown(note['thesis']));st.markdown(compact_markdown(note['risks']))

def valuation_stats(rows,ratio,asof):
    # Each provider separate, positive multiples only, actual observations.
    out=[]
    for src in ('vietcap','ssi'):
        for years in (3,5):
            vals=[r[ratio+'_'+src] for r in rows if int(r['period'][:4])*4+int(r['period'][-1])>asof.year*4+((asof.month-1)//3+1)-years*4-1 and r.get(ratio+'_'+src) is not None and r[ratio+'_'+src]>0]
            out.append({'Nguồn':src.upper(),'Khoảng':str(years)+' năm','Trung vị':median(vals) if len(vals)>=4 else None,'Số kỳ':len(vals)})
    return out

# Supplemental analyst-entered facts are separate from existing FA scoring.
SECTOR_FIELDS={
 'kcn':('Quỹ đất thương phẩm (ha)','Tỷ lệ lấp đầy (%)','Diện tích cho thuê (ha)','Doanh thu chưa thực hiện (tỷ)'),
 'bank':('NIM (%)','CASA (%)','NPL (%)','CIR (%)','Bao phủ nợ xấu (%)'),
 'broker':('Dư nợ margin (tỷ)','Doanh thu môi giới (tỷ)','Doanh thu tự doanh (tỷ)'),
 'housing':('Tồn kho (tỷ)','Người mua trả trước (tỷ)','Nợ vay (tỷ)','Presales (tỷ)'),
 'manufacturing':('Biên LN gộp (%)','Vòng quay tồn kho (lần)','Công suất (%)'),
 'retail':('Tăng trưởng doanh thu (%)','Vòng quay tồn kho (lần)','Doanh thu/cửa hàng (tỷ)'),
 'technology':('Tăng trưởng doanh thu (%)','Biên LN gộp (%)','Doanh thu mảng kinh doanh (tỷ)'),
}
def sector_key(code,groups):
    from stock_peer_ui_v3063 import KCN
    if code in KCN:return 'kcn'
    labels=' '.join(k.casefold() for k,v in groups.items() if code in v)
    for terms,key in [(('ngân hàng',),'bank'),(('chứng khoán',),'broker'),(('bất động sản',),'housing'),(('bán lẻ',),'retail'),(('công nghệ',),'technology'),(('thép','sản xuất','phân bón'),'manufacturing')]:
        if any(t in labels for t in terms):return key
    return ''

def sector_rows(code,root,asof,key):
    allowed=SECTOR_FIELDS.get(key,());out={};bad=set()
    for r in R.rows(root,'stock_sector_facts_v3064/'+R.symbol(code)+'.csv'):
        label=R.clean(r.get('metric'));value=R.number(r.get('value'));url=R.source_url(r.get('url'));source=R.clean(r.get('source'));period=R.clean(r.get('period'))
        try:stamp=date.fromisoformat(R.clean(r.get('published')))
        except ValueError:continue
        if stamp>asof or label not in allowed or value is None or not url or not source or not period:continue
        item=dict(metric=label,value=value,period=period,published=stamp.isoformat(),source=source,url=url)
        if label not in out or item['published']>out[label]['published']:out[label]=item;bad.discard(label)
        elif item['published']==out[label]['published'] and item!=out[label]:bad.add(label)
    return [v for k,v in out.items() if k not in bad]

def render_sector_facts(st,code,groups,root,asof):
    key=sector_key(code,groups)
    if not key:return
    st.markdown('**Chỉ tiêu vận hành đặc thù · nguồn bổ sung**')
    rows=sector_rows(code,root,asof,key)
    if rows:
        st.dataframe([{'Chỉ tiêu':r['metric'],'Giá trị':r['value'],'Kỳ':r['period'],'Ngày công bố':r['published'],'Nguồn':r['source']} for r in rows],hide_index=True,use_container_width=True)
        for r in rows:st.markdown(f"[{r['source']} · {r['metric']}]({r['url']})")
    missing=[k for k in SECTOR_FIELDS[key] if k not in {r['metric'] for r in rows}]
    if missing:st.caption('Chưa có bộ nguồn bổ sung cho: '+', '.join(missing)+'. Các giá trị đã có trong FA ngành vẫn nằm ở bảng so sánh bên dưới.')
    st.caption('Dữ liệu bổ sung do tác giả nhập, chưa đối chiếu độc lập; không đưa vào tính điểm FA.')
