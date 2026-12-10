"""Single-symbol, scrollable company profile. No AI narrative or automatic publishing."""
from pathlib import Path
from datetime import date, datetime, timedelta, timezone
import re
import research_data_v301 as R

HEADINGS={'luận điểm đầu tư':'thesis','rủi ro':'risks','nguồn tham khảo':'sources','cập nhật':'updated'}

def manual_notes(code,root=R.ROOT):
    code=R.symbol(code)
    path=Path(root)/'stock_manual_notes'/f'{code}.md'
    out=dict(thesis='',risks='',sources='',updated='')
    if not path.is_file(): return out
    if path.stat().st_size>64000: raise ValueError('manual note too large')
    chunks={k:[] for k in out}; key='thesis'
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        match=re.fullmatch(r'##\s+(.+?)\s*',line)
        if match and match[1].casefold() in HEADINGS:
            key=HEADINGS[match[1].casefold()];continue
        chunks[key].append(line)
    out={k:'\n'.join(v).strip() for k,v in chunks.items()}
    if out['updated']:
        stamp=date.fromisoformat(out['updated'])
        if stamp>datetime.now(timezone(timedelta(hours=7))).date():raise ValueError('future manual note date')
    return out


def livestream_note(code,root=R.ROOT):
    """Same Markdown source as stock_drivers.commentary_card in Livestream."""
    path=Path(root)/'nhan_dinh_ma'/f'{R.symbol(code)}.md'
    if not path.is_file():return ''
    if path.stat().st_size>128000:raise ValueError('livestream note too large')
    out=[]; internal=False
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        low=re.sub(r'^#{1,6}\s*','',line.strip()).casefold()
        if low.startswith(('mẹo điều phối','ghi chú cho người dẫn')):internal=True;continue
        if internal and (re.match(r'^#{1,6}\s',line.strip()) or low.startswith('vị thế')):internal=False
        if not internal:out.append(line)
    return '\n'.join(out).strip()


def growth_rows(code,root=R.ROOT,asof=None):
    from research_context_v30551 import public_context,today
    from client_presentation_v30553 import public_allowed
    asof=asof or today()
    def ended(k):
        y=2000+int(k[-2:]);q=int(k[1]);return date(y,3*q,(31,30,30,31)[q-1])<=asof
    result={x['period']:x['growth'] for x in R.quarterly_growth(code,root) if x['growth'] is not None and ended(x['period'])}
    extra={};sources={}
    for x in public_context(code,root,asof):
        q=x.get('quarter_growth')
        if x.get('type')!='reported' or not public_allowed(code,x) or not isinstance(q,dict):continue
        p=q.get('period','');v=R.number(q.get('value'))
        if re.fullmatch(r'Q[1-4]/\d{2}',p) and ended(p) and v is not None and p not in result:
            extra.setdefault(p,set()).add(v);sources.setdefault(p,set()).add((x['source'],x['date']))
    for p,v in extra.items():
        if len(v)==1:result[p]=next(iter(v))
    values=sorted(result.items(),key=lambda r:(int(r[0][-2:]),int(r[0][1])))[-8:]
    refs=sorted({s for p,_ in values if len(extra.get(p,()))==1 for s in sources[p]})
    return values,refs


def fmt(v):
    n=R.number(v)
    return (f'{n:,.2f}'.rstrip('0').rstrip('.').translate(str.maketrans(',.','.,')) if n is not None else R.clean(v)) or '—'


def render(code,groups,meta,price,day,valuation_note,flow=None,root=R.ROOT,frames_d=None,asof_prices=None):
    import streamlit as st
    import pandas as pd
    import plotly.graph_objects as go
    from stock_workspace_v302 import quarterly,quality,meaningful_history
    from research_publish_v3055 import saved_notes
    from research_broker_v305 import snapshot,pct
    from research_context_v30551 import today,public_context
    from client_presentation_v30553 import download,public_allowed
    from research_ui_v30552 import forecast_rows
    code=R.symbol(code);asof=today();p=R.profile(code,root);meta=meta or {}
    group,_=R.peer_group(code,groups)
    st.divider();st.subheader('Tổng quan doanh nghiệp')
    st.markdown('**'+code+' · '+p['name']+'**')
    st.caption(' · '.join(x for x in (p['sector'] or group,p['exchange']) if x))
    vals=[]
    for k in ('Vốn hóa','P/E','P/B','ROE'):
        # Metadata may contain preformatted strings. Do not guess units.
        val=R.clean(meta.get(k)); vals.append((k,val or '—'))
    for col,(k,v) in zip(st.columns(4),vals):col.metric(k,v)
    st.caption(valuation_note or 'Định giá tham chiếu; kỳ dữ liệu có thể khác phiên giá.')
    info=R.row_for(root,'thong_tin_chung.csv',code)
    details=[(k,fmt(info.get(k))) for k in ('Vốn điều lệ (tỷ)','SLCP lưu hành (cp)','%freefloat','%room NN còn lại') if R.clean(info.get(k))]
    if details:
        for col,(k,v) in zip(st.columns(len(details)),details):col.metric(k,v)
    try: notes,_=saved_notes(code,root)
    except (OSError,ValueError,TypeError,KeyError):notes={}
    # Only approved company-profile descriptions, not automatic thesis/risk narratives.
    for item in notes.get('profile',[]):
        st.markdown(item['text']);st.caption(item['source']+' · '+item['date'])
    website=R.source_url(info.get('Website'))
    if website:st.markdown('[Website doanh nghiệp]('+website+')')
    st.subheader('Kết quả kinh doanh')
    try: quarters=quarterly(code,root,asof)
    except (ValueError,OSError,TypeError,KeyError):quarters=[]
    if quarters:
        with st.container(border=True):
            for col,k,label in zip(st.columns(2),('revenue_vnd','parent_profit_vnd'),('Doanh thu thuần (tỷ đồng)','LNST công ty mẹ (tỷ đồng)')):
                series=[(r['period'],r[k]/1e9) for r in quarters if r[k] is not None]
                with col:
                    st.markdown('**'+label+'**')
                    if series:st.bar_chart(pd.DataFrame(series,columns=['Quý','Giá trị']),x='Quý',y='Giá trị',height=180)
                    else:st.caption('Chưa có dữ liệu.')
            st.caption('BCTC hợp nhất · số liệu từng quý · không nội suy kỳ thiếu.')
            st.markdown('Nguồn: '+' · '.join(f"[{r['period']} · {r['source']}]({r['url']})" for r in quarters))
    else:st.caption('Chưa có chuỗi doanh thu và lợi nhuận tuyệt đối theo quý đủ dữ liệu chuẩn hóa.')
    try: growth,refs=growth_rows(code,root,asof)
    except (OSError,ValueError,TypeError,KeyError):growth,refs=[],[]
    if growth:
        with st.container(border=True):
            st.markdown('**Tăng trưởng LNST công ty mẹ so với cùng kỳ (%)**')
            fig=go.Figure(go.Bar(x=[k for k,_ in growth],y=[v for _,v in growth],marker_color=['#299e85' if v>=0 else '#c36c70' for _,v in growth],text=[fmt(v)+'%' for _,v in growth],textposition='auto'))
            fig.update_layout(height=185,margin=dict(l=5,r=5,t=8,b=5),showlegend=False,yaxis=dict(ticksuffix='%'),xaxis=dict(categoryorder='array',categoryarray=[k for k,_ in growth]))
            st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False},key='onepage_growth_'+code)
            st.caption('Nguồn: Dữ liệu tài chính MIN Trading'+(' · '+' · '.join(s+' ('+d+')' for s,d in refs) if refs else '')+' · không phải LNST tuyệt đối.')
    # Existing explicitly sourced forecasts are quantitative reference data, not manual opinions.
    try: forecasts=forecast_rows([x for x in public_context(code,root,asof) if public_allowed(code,x)])
    except (OSError,ValueError,TypeError,KeyError):forecasts=[]
    for f in forecasts:
        with st.container(border=True):
            st.markdown('**Dự phóng '+f['label']+' · '+f['source']+'**')
            for col,(year,val,status) in zip(st.columns(len(f['values'])),f['values']):
                col.metric(str(year)+'F',fmt(val)+' tỷ đồng')
                if status.startswith('Tính'):col.caption('Ước tính theo dự phóng')
            st.caption('Dự phóng, không phải kết quả thực tế. Nguồn: ['+f['source']+' ('+f['date']+')]('+f['url']+').')
    blocks=R.financial_blocks(code,root)
    for i,b in enumerate(blocks):
        with st.container(border=True):
            st.markdown('**Chỉ tiêu tài chính · '+(b['period'] or 'Kỳ chưa xác định')+'**')
            data=list(b['values'].items())
            for j in range(0,len(data),4):
                for c,(k,v) in zip(st.columns(len(data[j:j+4])),data[j:j+4]):c.metric(k,fmt(v))
            st.caption('Nguồn: '+(b['source'] or 'Dữ liệu tài chính MIN Trading')+(' · '+b['updated'] if b['updated'] else '')+(' · '+b['caution'] if b['caution'] else ''))
    if not blocks and not growth and not quarters:st.caption('Chưa có số liệu tài chính phù hợp cho mã này.')
    st.subheader('Luận điểm đầu tư & rủi ro')
    try:
        shared=livestream_note(code,root)
        manual=manual_notes(code,root) if not shared else dict(thesis=shared,risks='',sources='',updated='')
    except (ValueError,OSError,UnicodeError):
        shared='';manual={k:'' for k in ('thesis','risks','sources','updated')};st.warning('Chưa đọc được bản nhận định.')
    if shared:
        with st.container(border=True):
            st.markdown(shared)
        st.caption('Nhận định MIN Trading · số liệu trong bài theo thời điểm tác giả cập nhật.')
    else:
        if manual['updated']:st.caption('Cập nhật nhận định: '+manual['updated'])
        for col,k,title in zip(st.columns(2),('thesis','risks'),('🟢 Luận điểm & động lực tăng trưởng','🔴 Rủi ro cần theo dõi')):
            with col:
                with st.container(border=True):
                    st.markdown('**'+title+'**')
                    if manual[k]:st.markdown(manual[k])
                    else:st.caption('Chưa có nhận định được cập nhật.')
        if manual['sources']:st.markdown('Nguồn tham khảo: '+manual['sources'])
    if manual['thesis'] or manual['risks']:
        # Export only the manual content; never export historic AI or unapproved notes.
        def plain(s):return re.sub(r'^\s*#{1,6}\s*|\*\*|__','',s,flags=re.M)
        import textwrap
        def export_rows(s):
            # The existing exporter caps each item and reports overflow beyond 10 items.
            rows=[]
            for paragraph in plain(s).splitlines():
                if paragraph.strip():rows.extend(('',v) for v in textwrap.wrap(paragraph,800,break_long_words=True,break_on_hyphens=False))
            return rows
        export=dict(code=code,name=p['name'],asof=str(asof),subtitle='Nhận định đầu tư'+(' · '+manual['updated'] if manual['updated'] else ''),sections=[(h,export_rows(manual[k])) for h,k in ([('NHẬN ĐỊNH ĐẦU TƯ','thesis')] if shared else [('LUẬN ĐIỂM ĐẦU TƯ','thesis'),('RỦI RO','risks')])],metrics=[],metric_date='',sources=[plain(manual['sources'])] if manual['sources'] else [],forecasts=[],growth=[])
        download(st,export,'research')
    else:st.session_state.pop('min_client_png_research',None)
    st.subheader('Định giá & giá mục tiêu CTCK')
    s=snapshot(notes.get('targets',[]),price,day,asof)
    if s['rows']:
        st.dataframe([{'CTCK':t['broker'],'Ngày':t['date'],'Khuyến nghị':t.get('rating') or '—','Giá mục tiêu (đ)':fmt(t['target_vnd']),'So với EOD':pct(t['gap'])} for t in s['rows']],hide_index=True,use_container_width=True)
        if s['median'] is not None:
            a,b=st.columns(2);a.metric('Trung vị mẫu (đ)',fmt(s['median']));b.metric('Chênh lệch so với EOD',pct(s['gap']))
        st.caption('Báo cáo đã đối chiếu trong 180 ngày · giá EOD '+str(day or 'chưa có')+' · không phải giá mục tiêu của MIN Trading.')
        st.markdown('Nguồn: '+' · '.join(f"[{t['broker']} ({t['date']})]({t['url']})" for t in s['rows']))
    else:st.caption('Chưa có giá mục tiêu CTCK được đối chiếu trong 180 ngày gần nhất.')
    hist=R.history(code,root)
    if hist:
        with st.container(border=True):
            st.markdown('**Lịch sử định giá**')
            d=pd.DataFrame(hist).set_index('date')
            for col,k in zip(st.columns(2),('P/E','P/B')):
                with col:
                    if meaningful_history(hist,k):st.line_chart(d[[k]],height=155)
                    else:st.caption(k+' · chưa đủ mốc dữ liệu độc lập.')
            st.caption('Dữ liệu định giá tham chiếu · '+str(len(hist))+' mốc.')
            with st.expander('Bảng lịch sử định giá'):
                st.dataframe(d.reset_index(),hide_index=True,use_container_width=True)
    st.subheader('Dòng tiền')
    q=quality(code,root)
    if q:
        a,b=st.columns(2);a.metric('CFO TTM (tỷ đồng)',fmt(q['cfo']));b.metric('LNST hợp nhất TTM (tỷ đồng)',fmt(q['profit']));st.caption(q['period']+' · '+q['note']+' · '+q['source'])
    if flow:flow()
    elif not q:st.caption('Chưa có dữ liệu dòng tiền phù hợp.')
    st.subheader('So sánh ngành')
    try:
        from stock_peer_fa_v3061 import render as render_peers
        render_peers(code,groups,root,frames_d,asof_prices)
    except (OSError,ValueError,TypeError,KeyError,ImportError,OverflowError):
        st.caption('Chưa thể đọc bộ dữ liệu chấm điểm ngành cùng cơ sở.')
    links={}
    for key in ('profile','catalysts','targets'):
        for item in notes.get(key,[]):
            u=R.source_url(item.get('url'))
            if u:links[u]=str(item.get('source',''))+' · '+str(item.get('date',''))
    if links:
        with st.expander('Tài liệu tham khảo doanh nghiệp'):
            st.markdown(' · '.join(f'[{label}]({u})' for u,label in links.items()))
    st.caption('Nội dung phục vụ nghiên cứu và tham khảo, không phải khuyến nghị đầu tư.')
