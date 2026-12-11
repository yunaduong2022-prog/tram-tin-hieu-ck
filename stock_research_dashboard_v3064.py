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
        return 'Lưu ý: LNST công ty mẹ quý gần nhất giảm '+format_pct(abs(metrics['parent_profit_vnd']))+' so với cùng kỳ. Cần đối chiếu kỳ so sánh của nhận định lợi nhuận.'
    return ''

def quote_card(st,label,text,accent='#d7b675'):
    st.html(f'<div style="border:1px solid rgba(140,153,170,.25);border-left:3px solid {accent};border-radius:8px;padding:.75rem 1rem;margin:.25rem 0 .55rem;background:rgba(130,145,160,.05)"><div style="font-size:.73rem;letter-spacing:.07em;color:{accent};font-weight:650">{escape(label)}</div><div style="font-size:.94rem;line-height:1.65;overflow-wrap:anywhere;white-space:pre-wrap">{escape(text)}</div></div>')

# Match named concepts close to a number, never label a number from its order.
HIGHLIGHT_RULES=(
    ('Tiền mặt ròng',r'tiền mặt ròng',('tỷ','triệu')),
    ('Thu nhập lãi tiền gửi',r'(?:thu nhập\s+(?:từ\s+)?lãi tiền gửi|lãi tiền gửi)',('%',)),
    ('Quỹ đất mới',r'quỹ đất mới',('ha',)),
    ('Quỹ đất',r'quỹ đất(?!\s+mới)',('ha',)),
    ('Tiền mặt',r'tiền mặt(?!\s+ròng)',('tỷ','triệu')),
    ('Tỷ lệ lấp đầy',r'tỷ lệ lấp đầy',('%',)),
    ('Doanh thu',r'doanh thu(?!\s+chưa thực hiện)',('tỷ','triệu','%')),
    ('LNST',r'lợi nhuận sau thuế|lnst',('tỷ','triệu','%')),
    ('Nợ vay',r'nợ vay',('tỷ','triệu')),
    ('Diện tích cho thuê',r'diện tích cho thuê',('ha',)),
    ('Biên lợi nhuận gộp',r'biên lợi nhuận gộp',('%',)),
    ('ROE',r'\bROE\b',('%',)),
    ('NIM',r'\bNIM\b',('%',)),
    ('CASA',r'\bCASA\b',('%',)),
    ('Nợ xấu',r'tỷ lệ nợ xấu|\bNPL\b',('%',)),
)

def named_highlights(text):
    out=[];seen=set()
    for sentence in excerpts(text):
        for n in NUMBER.finditer(sentence):
            value=n.group().strip();candidates=[]
            for label,pattern,units in HIGHLIGHT_RULES:
                if not any(u in value.casefold() for u in units):continue
                for m in re.finditer(pattern,sentence,re.I):
                    if m.end()<=n.start():gap=sentence[m.end():n.start()];dist=len(gap)
                    elif m.start()>=n.end():gap=sentence[n.end():m.start()];dist=len(gap)+4
                    else:continue
                    if len(gap)>85 or re.search(r'[;!?]|\b(?:tức là|trong khi|cao hơn|thấp hơn)\b',gap,re.I) or NUMBER.search(gap):continue
                    candidates.append((dist,label))
            if not candidates:continue
            candidates.sort();label=candidates[0][1]
            if len(candidates)>1 and candidates[0][0]==candidates[1][0] and label!=candidates[1][1]:continue
            if label=='Thu nhập lãi tiền gửi' and re.search(r'tăng|giảm',sentence,re.I):label='Tăng trưởng thu nhập lãi tiền gửi'
            if label in ('Doanh thu','LNST') and '%' in value:
                if not re.search(r'tăng|giảm',sentence,re.I):continue
                label='Tăng trưởng '+label
            if label in seen:continue
            seen.add(label);out.append((label,value,sentence))
    return out[:4]

def emphasized_note(text):
    from stock_profile_ui_v3062 import compact_markdown
    # Only add emphasis in simple prose; leave Markdown links/code/tables unchanged.
    values={v for _,v,_ in named_highlights(text)}
    lines=[]
    for line in compact_markdown(text).split('\n'):
        if any(x in line for x in ('`','[','<','|')):lines.append(line);continue
        parts=re.split(r'(\*\*.*?\*\*|__.*?__)',line)
        for i in range(0,len(parts),2):
            parts[i]=NUMBER.sub(lambda m:'**'+m.group()+'**' if m.group().strip() in values else m.group(),parts[i])
        lines.append(''.join(parts))
    return '\n'.join(lines)

def compact_milestones(text):
    out=[];seen=set()
    for t,s in milestones(text):
        year=re.search(r'20\d{2}',t).group()
        q=re.search(r'(?:q|quý\s*)(iv|iii|ii|i|[1-4])\b',t,re.I)
        quarter={'i':'1','ii':'2','iii':'3','iv':'4'}.get(q.group(1).lower(),q.group(1)) if q else ''
        key=(year,quarter or ('1' if t.casefold().startswith('đầu năm') else ''))
        if key in seen:continue
        seen.add(key)
        # Short verbatim phrase, with ellipsis if abbreviated, not a new event claim.
        tail=s[s.casefold().find(t.casefold())+len(t):].strip(' ,:–-')
        phrase=tail if len(tail)>=15 else s
        # Keep negation and conditions rather than extracting a misleading fragment.
        if re.search(r'\b(?:không|chưa|nếu|chỉ khi|trừ khi)\b',s[:s.casefold().find(t.casefold())],re.I):
            out.append((t,s));continue
        for pattern in (r'(?:đang ở )?nhịp chuyển giao',r'(?:đưa vào )?khai thác (?:loạt )?quỹ đất mới[^,.!?]*(?:[.,]\d+\s*ha)?'):
            m=re.search(pattern,phrase,re.I)
            if m and not re.search(r'\b(?:không|chưa|nếu|chỉ khi|trừ khi)\b',phrase[:m.start()],re.I):
                phrase=m.group().strip();break
        if len(phrase)>110:phrase=phrase[:107].rsplit(' ',1)[0]+'…'
        out.append((t,phrase))
    return out[:3]

def growth_excerpts(text):
    out=[]
    patterns=(r'tiền mặt ròng[^;.!?]*?'+NUMBER.pattern,r'thu nhập\s+(?:từ\s+)?lãi tiền gửi[^;!?]*?'+NUMBER.pattern,r'(?:đưa vào )?khai thác (?:loạt )?quỹ đất mới[^;!?]*?'+NUMBER.pattern)
    for sentence in excerpts(text)[1:]:
        if re.search(r'^(?:tóm lại|nhìn vào)',sentence,re.I):continue
        if not re.search(r'kỳ vọng|động lực|tăng trưởng|hưởng lợi|khai thác|bàn giao|nền tảng|sức khỏe tài chính|tiền mặt ròng|lãi tiền gửi',sentence,re.I):continue
        matched=next((m for pattern in patterns if (m:=re.search(pattern,sentence,re.I))),None)
        v=matched.group().strip() if matched and not re.search(r'\b(?:không|chưa|nếu|chỉ khi|trừ khi)\b',sentence[:matched.start()],re.I) else sentence
        if len(v)>155:v=v[:152].rsplit(' ',1)[0]+'…'
        if v not in out:out.append(v)
    return out[:3]

def render_thesis(st,code,manual,root,asof,latest_metrics=None):
    from stock_profile_ui_v3062 import compact_markdown, facts_html
    thesis=manual.get('thesis','');risks=manual.get('risks','')
    st.caption('MIN TRADING · '+code+(' · Cập nhật nhận định: '+manual['updated'] if manual.get('updated') else ''))
    if not thesis:st.caption('Chưa có nhận định được cập nhật.')
    items=excerpts(thesis)
    if items:
        quote_card(st,'LUẬN ĐIỂM TRỌNG TÂM',items[0])
        hi=named_highlights(thesis)
        if hi:
            st.markdown('**Số liệu nổi bật**')
            st.html(facts_html([(k,v) for k,v,_ in hi]))
            st.caption('Nguồn: Nhận định MIN Trading; số liệu chưa đối chiếu độc lập.')
            with st.expander('Chi tiết số liệu'):
                for k,v,s in hi:st.markdown('**'+k+' · '+v+'**');st.text(s)
        drivers=growth_excerpts(thesis)
        if drivers and risks:
            left,right=st.columns([1,1])
            with left:quote_card(st,'ĐỘNG LỰC TĂNG TRƯỞNG','\n\n'.join('• '+d for d in drivers),'#55b99b')
            with right:quote_card(st,'RỦI RO ĐẦU TƯ',plain(risks),'#e27d86')
        elif drivers:quote_card(st,'ĐỘNG LỰC TĂNG TRƯỞNG','\n\n'.join('• '+d for d in drivers),'#55b99b')
        elif risks:quote_card(st,'RỦI RO ĐẦU TƯ',plain(risks),'#e27d86')
        times=compact_milestones(thesis)
        if times:
            st.markdown('**Triển vọng & các mốc theo dõi**')
            for col,(t,s) in zip(st.columns(len(times)),times):
                with col:quote_card(st,t,s)
            st.caption('Mốc kỳ vọng trong nhận định, chưa phải lịch sự kiện đã xác nhận.')
        with st.container(border=True):
            st.markdown('**Phân tích chi tiết**')
            st.markdown(emphasized_note(thesis))
    elif risks:quote_card(st,'RỦI RO ĐẦU TƯ',plain(risks),'#e27d86')
    warning=note_review(thesis,latest_metrics)
    if warning:st.warning(warning)
    if manual.get('sources'):st.markdown('Nguồn tham khảo: '+manual['sources'])
    history=archive_notes(code,root,asof)
    with st.expander('Lịch sử luận điểm'):
        if not history:st.caption('Chưa có nhận định trước đây.')
        for stamp,note in history:
            st.markdown('**'+stamp+'**');st.markdown(compact_markdown(note['thesis']));st.markdown(compact_markdown(note['risks']))

# Pure presentation; no changes to accounting calculations or FA engine.
def financial_table(rows,period,ttm,quarter_yoy,ttm_yoy):
    by={r['period']:r for r in rows};current=by.get(period,{})
    def cell(value,percent=False):
        color=('#e07880' if value<0 else '#49b99b' if value>0 else 'inherit') if percent and value is not None else 'inherit'
        val=format_pct(value) if percent else format_bn(value)
        return f'<td style="text-align:right;color:{color};padding:.5rem">{escape(val)}</td>'
    head=['Chỉ tiêu','Quý gần nhất','YoY quý','4 quý gần nhất','YoY TTM']
    body=''
    for k in FIELDS:
        body+='<tr><td style="padding:.5rem;font-weight:600">'+escape(LABELS[k])+'</td>'+cell(current.get(k))+cell(quarter_yoy[k],True)+cell(ttm[k])+cell(ttm_yoy[k],True)+'</tr>'
    return '<div style="overflow-x:auto"><table style="width:100%;font-size:.9rem;white-space:nowrap"><thead><tr>'+''.join('<th style="padding:.5rem">'+escape(h)+'</th>' for h in head)+'</tr></thead><tbody>'+body+'</tbody></table></div>'

def separate_financial_facts(block,period,ttm,quarter_yoy,ttm_yoy):
    # Duplicate / ambiguous labels go to source detail only if the comparable field exists in the main table.
    p=block.get('period','').strip().upper()
    y,q=period.split('-Q')
    if p not in (period,f'Q{q}/{y}',f'{y}Q{q}',f'{y}-Q{q}',f'Q{q} {y}'):return list(block['values'].items()),[]
    comparable={
        'Doanh thu thuần TTM (tỷ)':ttm['revenue_vnd'],
        'LNST hợp nhất TTM (tỷ)':ttm['profit_vnd'],
        'LNST mẹ TTM (tỷ)':ttm['parent_profit_vnd'],
        'Tăng trưởng DT quý YoY (%)':quarter_yoy['revenue_vnd'],
        'Tăng trưởng LNST mẹ quý YoY (%)':quarter_yoy['parent_profit_vnd'],
    }
    main=[];detail=[]
    for k,v in block['values'].items():
        if (k in comparable and comparable[k] is not None) or (k in ('LNST TTM (tỷ)','Tăng trưởng LNST TTM YoY (%)','Tăng trưởng LNST TTM (%)') and ttm['parent_profit_vnd'] is not None and ttm['profit_vnd'] is not None):detail.append((k,v))
        else:main.append((k,v))
    return main,detail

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
    st.markdown('**Chỉ tiêu đặc thù ngành**')
    rows=sector_rows(code,root,asof,key)
    if rows:
        st.dataframe([{'Chỉ tiêu':r['metric'],'Giá trị':r['value'],'Kỳ':r['period'],'Ngày công bố':r['published'],'Nguồn':r['source']} for r in rows],hide_index=True,use_container_width=True)
        for r in rows:st.markdown(f"[{r['source']} · {r['metric']}]({r['url']})")
    missing=[k for k in SECTOR_FIELDS[key] if k not in {r['metric'] for r in rows}]
    if missing:st.caption('Chưa có dữ liệu: '+', '.join(missing)+'.')
    st.caption('Nguồn tham khảo bổ sung; chưa đối chiếu độc lập, không dùng để tính điểm FA.')
