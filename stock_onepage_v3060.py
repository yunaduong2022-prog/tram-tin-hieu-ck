"""Single-symbol research dashboard. No AI narrative or automatic publishing."""
from pathlib import Path
from datetime import date, datetime, timedelta, timezone
import re
import research_data_v301 as R

HEADINGS={'tổng quan doanh nghiệp':'profile','luận điểm đầu tư':'thesis','rủi ro':'risks','nguồn tham khảo':'sources','cập nhật':'updated'}

def manual_notes(code,root=R.ROOT):
    code=R.symbol(code)
    path=Path(root)/'stock_manual_notes'/f'{code}.md'
    out=dict(thesis='',risks='',sources='',updated='',profile='')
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
        if internal and (re.match(r'^#{1,6}\s',line.strip()) and (low.startswith(('[phần ', 'triển vọng','luận điểm đầu tư','rủi ro','nguồn tham khảo')))) or (internal and low.startswith('vị thế')):internal=False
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


def render(code,groups,meta,price,day,valuation_note,flow=None,root=R.ROOT,frames_d=None,asof_prices=None,events=None,foundation=False,navigation=False,sector_strength=None,premium_summary_slot=None,separate_profile=False):
    import streamlit as st
    from stock_profile_ui_v3062 import sections, compact_markdown, facts_html
    from research_glossary_v3181 import show_glossary
    import pandas as pd
    import plotly.graph_objects as go
    from stock_workspace_v302 import quarterly,quality,meaningful_history
    from research_publish_v3055 import saved_notes
    from research_broker_v305 import snapshot,pct
    from research_context_v30551 import today,public_context
    from client_presentation_v30553 import download,public_allowed
    from research_ui_v30552 import forecast_rows
    from stock_financial_history_v3063 import quarters as export_quarters, valuations as export_valuations, show_quarters, show_valuations, manual_targets
    from stock_research_dashboard_v3064 import render_thesis, period_metrics, format_bn, format_pct, LABELS, valuation_stats, financial_table, separate_financial_facts
    from stock_financial_history_v3063 import source_rows, window
    from stock_company_research_v312 import render_ytd,render_profile,render_macro,review_flags,cashflow_comment,render_research_facts
    from stock_research_dashboard_v3064 import sector_key
    code=R.symbol(code);asof=today();p=R.profile(code,root);meta=meta or {}
    try: all_quarters=source_rows(code,root,"quarterly.csv",asof)
    except (OSError,ValueError,TypeError,KeyError):all_quarters=[]
    last_period,ttm,quarter_yoy,ttm_yoy=period_metrics(all_quarters,window(asof))
    try:
        shared=livestream_note(code,root)
        manual=manual_notes(code,root) if not shared else sections(shared)
    except (ValueError,OSError,UnicodeError):
        shared='';manual={k:'' for k in ('thesis','risks','sources','updated','profile')};st.warning('Chưa đọc được bản nhận định.')
    group,_=R.peer_group(code,groups)
    from stock_navigation_v311 import anchor,nav
    has_thesis=bool(manual["thesis"] or manual["risks"])
    has_context=bool(all_quarters or sector_key(code,groups))
    sections_to_show=[("overview","Tổng quan doanh nghiệp"),("finance","Kết quả kinh doanh & sức khỏe tài chính")]+([("thesis","Luận điểm đầu tư")] if has_thesis or has_context or not foundation else [])+[("valuation","Định giá & so sánh cùng ngành"),("flow","Dòng tiền")]
    numbers={key:i+1 for i,(key,_) in enumerate(sections_to_show)}
    from stock_research_layout_v3318f3e1a import enabled as _layout_enabled, heading as _layout_heading
    _layout_pilot=navigation and _layout_enabled(code)
    if _layout_pilot:
        import theme as _layout_theme
    def heading(key,label):
        if _layout_pilot and key != 'thesis':
            if key == 'overview':
                label = 'Hoạt động kinh doanh & tổng quan doanh nghiệp'
            _layout_heading(st,key,label,_layout_theme.is_dark())
        elif _layout_pilot:
            st.markdown('**'+label+'**')
        else:
            if navigation: anchor(st,key)
            st.subheader(f'{numbers[key]:02d} · {label}')
    if navigation:
        anchor(st,"research")
        # The single research jump bar is placed above the summary in page_stock.
    else:st.divider()
    st.caption("MIN CHỨNG KHOÁN · NGHIÊN CỨU CỔ PHIẾU "+("V3.1.4.1" if navigation else "V3.1.0" if foundation else "V3.0.6.8"))
    _f3e1_data=None
    if code=='IDC':
        from financial_dashboard_general_v3318f3e1 import load as _load_financial_f3e1
        _f3e1_data=_load_financial_f3e1(st,code)
    elif _layout_pilot and code!='PHR':
        from financial_dashboard_hose_v3318f3e2b import load as _load_financial_hose
        _f3e1_data=_load_financial_hose(st,code,asof)
    if premium_summary_slot is not None and _layout_pilot and code != 'PHR':
        # Same read-only data object as the financial dashboard, no additional R2 fetch.
        from stock_research_hose_premium_v3318f3e2c import render as _render_hose_summary
        with premium_summary_slot.container():
            try:
                _render_hose_summary(st,code,_f3e1_data,p,groups,root,asof,price,day,_layout_theme.is_dark())
            except (OSError,ValueError,TypeError,KeyError,ImportError,ArithmeticError):
                st.caption('Tổng quan doanh nghiệp: chưa thể đọc đủ nguồn. Các mục chi tiết vẫn hiển thị.')
    left,right=st.columns([1,1.2]) if navigation and not _layout_pilot else (st.container(),st.container())
    with left:
        heading('overview','Tổng quan doanh nghiệp')
        st.markdown('**'+code+' · '+p['name']+'**')
        st.caption(' · '.join(x for x in (p['sector'] or group,p['exchange']) if x))
        info=R.row_for(root,'thong_tin_chung.csv',code)
        details=[(k,fmt(info.get(k))) for k in ('Vốn điều lệ (tỷ)','SLCP lưu hành (cp)','%freefloat','%room NN còn lại') if R.clean(info.get(k))]
        if details and not separate_profile:
            st.html(facts_html(details))
        try: notes,_=saved_notes(code,root)
        except (OSError,ValueError,TypeError,KeyError):notes={}
        # Only approved company-profile descriptions, not automatic thesis/risk narratives.
        if manual.get('profile'):
            st.markdown(compact_markdown(manual['profile']))
            st.caption('Nguồn: MIN Chứng Khoán.')
        else:
            for item in notes.get('profile',[]):
                st.markdown(item['text']);st.caption(item['source']+' · '+item['date'])
            if not notes.get('profile'):
                from stock_official_v3067 import profile
                official=profile(code,root,asof)
                if official:
                    _business_rendered=False
                    if _layout_pilot:
                        from stock_research_presentation_v3318f3e1b import render_business
                        _business_rendered=render_business(st,code,official,_layout_theme.is_dark())
                        if not _business_rendered and code!='PHR':
                            from financial_dashboard_hose_v3318f3e2b import render_business as _render_business_hose
                            _business_rendered=_render_business_hose(st,code,official,_layout_theme.is_dark(),root,asof,groups)
                    if not _business_rendered and (not navigation or not render_profile(st,code,official)):st.markdown(official['text'])
                    st.caption('Nguồn: '+official['source']+' · '+official['published'])
                    st.markdown('[Công bố doanh nghiệp]('+official['url']+')')
                elif _layout_pilot:st.caption('Chưa có hồ sơ mô hình kinh doanh được xác nhận trong nguồn hiện có.')
                elif not foundation:st.caption('Chưa có thông tin mô hình kinh doanh.')
        if p["valuation"]:
            with st.expander("Định giá hồ sơ lưu trữ") if navigation else st.container():
                st.html(facts_html([(k,fmt(v)) for k,v in p["valuation"].items()]))
                st.caption("Định giá tham khảo · "+(p["valuation_date"] or "chưa rõ ngày"))
        website=R.source_url(info.get('Website'))
        if website and not separate_profile:st.markdown('[Website doanh nghiệp]('+website+')')
    with right:
        if not (_layout_pilot and _f3e1_data is not None):
            heading('finance','Kết quả kinh doanh & sức khỏe tài chính')
        if navigation and all_quarters and _f3e1_data is None:
            latest=next((q for q in all_quarters if q['period']==last_period),{})
            values=[]
            for k,label in [('revenue_vnd','Doanh thu quý'),('parent_profit_vnd','LNST công ty mẹ quý')]:
                v=R.number(latest.get(k));y=R.number(quarter_yoy.get(k))
                if v is not None:values.append((label,fmt(v/1e9)+' tỷ',y))
            if values:st.html(facts_html(values));st.caption(last_period+' · Vietcap; chưa đối chiếu BCTC gốc.')
            render_ytd(st,all_quarters,asof,quarter_yoy)
    _f3e1_active=False
    if _f3e1_data is not None:
        if _layout_pilot: anchor(st,'finance')
        from financial_dashboard_general_v3318f3e1 import render as _render_financial_f3e1
        import theme as _finance_theme_f3e1
        if code=='IDC':
            _f3e1_active=_render_financial_f3e1(st,code,dark=_finance_theme_f3e1.is_dark(),result=_f3e1_data)
        else:
            from financial_dashboard_hose_v3318f3e2b import render as _render_financial_hose
            _f3e1_active=_render_financial_hose(st,code,_f3e1_data,dark=_finance_theme_f3e1.is_dark())
    if navigation and code not in ('PHR','IDC'):
        from financial_dashboard_hose_v3318f3e2b import show_status as _show_hose_fin_status
        _show_hose_fin_status(st,code,_layout_pilot,_f3e1_active)
    try: quarters=quarterly(code,root,asof)
    except (ValueError,OSError,TypeError,KeyError):quarters=[]
    imported=[r for r in all_quarters if r["period"] in window(asof)]
    if not _f3e1_active or st.checkbox('Xem dữ liệu tài chính và dự phóng nguồn cũ · đối chiếu riêng',key='idc_f3e1_legacy_finance' if code=='IDC' else 'hose_f3e2b_legacy_finance_'+code):
        if all_quarters:
            _archive_premium=False
            if _layout_pilot and code!='IDC':
                from stock_research_hose_v3318f3e2 import render_archive
                _archive_premium=render_archive(st,code,all_quarters,asof,_layout_theme.is_dark())
            if not _archive_premium:
                selection=st.radio('Kỳ hiển thị',['4 quý','8 quý','12 quý','Theo năm'],index=1,horizontal=True,key='min3064_period_'+code)
                show_quarters(st,all_quarters,asof,'export_quarters_'+code,selection=selection)
            with st.expander('Bảng kết quả kinh doanh · '+last_period,expanded=False):
                st.html(financial_table(all_quarters,last_period,ttm,quarter_yoy,ttm_yoy))
                st.caption('Nguồn: Vietcap · Chưa đối chiếu BCTC gốc.')
                st.caption('LNST mẹ và hợp nhất là hai chỉ tiêu riêng. TTM là tổng 4 quý liên tiếp. YoY chỉ tính khi đủ kỳ và mẫu số dương; không trộn nguồn.')
            if quarters:
                with st.expander('Báo cáo tài chính đã đối chiếu'):
                    st.caption('Nguồn: BCTC gốc, trình bày riêng với Vietcap.')
                    st.dataframe([{'Quý':r['period'],'Doanh thu (tỷ)':r['revenue_vnd']/1e9 if r['revenue_vnd'] is not None else None,'LNST mẹ (tỷ)':r['parent_profit_vnd']/1e9 if r['parent_profit_vnd'] is not None else None} for r in quarters],hide_index=True,use_container_width=True)
                    st.markdown('Nguồn: '+' · '.join(f"[{r['period']} · {r['source']}]({r['url']})" for r in quarters))
        elif quarters:
            with st.container(border=True):
                for col,k,label in zip(st.columns(2),('revenue_vnd','parent_profit_vnd'),('Doanh thu thuần (tỷ đồng)','LNST công ty mẹ (tỷ đồng)')):
                    series=[(r['period'],r[k]/1e9) for r in quarters if r[k] is not None]
                    with col:
                        st.markdown('**'+label+'**')
                        if series:st.bar_chart(pd.DataFrame(series,columns=['Quý','Giá trị']),x='Quý',y='Giá trị',height=180)
                        else:st.caption('Chưa có dữ liệu.')
                st.caption('BCTC hợp nhất · số liệu từng quý · không nội suy kỳ thiếu.')
                st.markdown('Nguồn: '+' · '.join(f"[{r['period']} · {r['source']}]({r['url']})" for r in quarters))
        else:st.caption('Chưa đủ dữ liệu doanh thu và LNST từng quý để vẽ biểu đồ.')
        try: growth,refs=growth_rows(code,root,asof)
        except (OSError,ValueError,TypeError,KeyError):growth,refs=[],[]
        if growth:
            with st.container(border=True):
                st.markdown('**Tăng trưởng LNST công ty mẹ so với cùng kỳ (%)**')
                fig=go.Figure(go.Bar(x=[k for k,_ in growth],y=[v for _,v in growth],marker_color=['#299e85' if v>=0 else '#c36c70' for _,v in growth],text=[fmt(v)+'%' for _,v in growth],textposition='auto'))
                fig.update_layout(height=185,margin=dict(l=5,r=5,t=8,b=5),showlegend=False,yaxis=dict(ticksuffix='%'),xaxis=dict(categoryorder='array',categoryarray=[k for k,_ in growth]))
                st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False},key='onepage_growth_'+code)
                st.caption('Nguồn: Dữ liệu tài chính MIN Chứng Khoán'+(' · '+' · '.join(s+' ('+d+')' for s,d in refs) if refs else '')+' · không phải LNST tuyệt đối.')
        # Existing explicitly sourced forecasts are quantitative reference data, not manual opinions.
        try: forecasts=forecast_rows([x for x in public_context(code,root,asof) if public_allowed(code,x)])
        except (OSError,ValueError,TypeError,KeyError):forecasts=[]
        for f in forecasts:
            with st.container(border=True):
                st.markdown('**Dự phóng '+f['label']+' · '+f['source']+'**')
                st.html(facts_html([(str(year)+'F'+(' · Ước tính' if status.startswith('Tính') else ''),fmt(val)+' tỷ đồng') for year,val,status in f['values']]))
                st.caption('Dự phóng, không phải kết quả thực tế. Nguồn: ['+f['source']+' ('+f['date']+')]('+f['url']+').')
        blocks=R.financial_blocks(code,root)
        for i,b in enumerate(blocks):
            visible,detail=separate_financial_facts(b,last_period,ttm,quarter_yoy,ttm_yoy) if all_quarters else (list(b['values'].items()),[])
            with st.container(border=True):
                st.markdown('**Hiệu quả hoạt động & sức khỏe tài chính · '+(b['period'] or 'Kỳ chưa xác định')+'**')
                data=[(k if k not in ('Tăng trưởng LNST TTM YoY (%)','Tăng trưởng LNST TTM (%)','LNST TTM (tỷ)') else k+' · phạm vi theo nguồn',v) for k,v in visible]
                if data:st.html(facts_html([(k,fmt(v)) for k,v in data]))
                source_label=b['source'] or 'MIN Chứng Khoán · tổng hợp'
                if source_label.startswith('ZIP financials-industry_2020-2026 (Vietcap; lịch sử chỉ số có SSI bổ sung)'):
                    source_label='Vietcap · SSI (lịch sử chỉ số)'
                st.caption('Nguồn: '+source_label+(' · '+b['updated'] if b['updated'] else '')+' · Chưa đối chiếu độc lập.')

                with st.expander('Chi tiết nguồn và phương pháp'):
                    if b['source']:st.caption('Nguồn chi tiết: '+b['source'])
                    if b['caution']:st.caption(b['caution'])
                    if detail:
                        st.caption('Chỉ tiêu đối chiếu từ nguồn khác hoặc chưa xác định phạm vi. Không gộp với bảng Vietcap.')
                        st.html(facts_html([(k,fmt(v)) for k,v in detail]))
        if not blocks and not growth and not quarters and not all_quarters:st.caption('Chưa có số liệu tài chính phù hợp cho mã này.')
    show_glossary(st,'financial')
    if navigation:
        from stock_sector_context_v312 import render_sector_context
        render_sector_context(st,code,group,all_quarters,asof,include_sector=False)
        render_macro(st,root,asof,sector_key(code,groups))
    from stock_research_dashboard_v3064 import render_sector_facts
    render_sector_facts(st,code,groups,root,asof,hide_empty=foundation)
    if not foundation or has_thesis or has_context:
        if not navigation:st.divider()
        heading('thesis','Luận điểm đầu tư')
        if navigation:
            render_research_facts(st,code,root,asof,groups,all_quarters,quarter_yoy)
            flags=review_flags(manual.get('thesis','')+' '+manual.get('risks',''))
            from stock_research_dashboard_v3064 import note_review
            review=note_review(manual.get('thesis',''),quarter_yoy if imported else None)
            if review:flags.insert(0,review)
            if flags:
                st.caption('Bài nhận định gốc cần rà soát · '+str(len(flags))+' điểm cần kiểm chứng.')
                with st.expander('Rà soát nhận định · chi tiết',expanded=False):
                    for flag in flags:st.write(flag)
            if has_thesis:
                with st.expander('Đọc bài nhận định MIN Chứng Khoán · nội dung gốc',expanded=False):
                    render_thesis(st,code,manual,root,asof,quarter_yoy if imported else None,hide_empty=foundation)
        else:render_thesis(st,code,manual,root,asof,quarter_yoy if imported else None,hide_empty=foundation)
        if shared:st.caption('Nhận định MIN Chứng Khoán')
    if manual['thesis'] or manual['risks']:
        # Export only the manual content; never export historic AI or unapproved notes.
        def plain(s):return re.sub(r'^\s*#{1,6}\s*|\*\*|__','',s,flags=re.M)
        import textwrap
        def export_rows(s):
            # The existing exporter caps each item and reports overflow beyond 10 items.
            rows=[]
            for paragraph in plain(s).splitlines():
                if paragraph.strip():rows.extend(('',v,'MIN Chứng Khoán') for v in textwrap.wrap(paragraph,800,break_long_words=True,break_on_hyphens=False))
            return rows
        export=dict(code=code,name=p['name'],asof=str(asof),subtitle='Nhận định đầu tư'+(' · '+manual['updated'] if manual['updated'] else ''),sections=[(h,export_rows(manual[k])) for h,k in [('LUẬN ĐIỂM ĐẦU TƯ','thesis'),('RỦI RO','risks')]],metrics=[],metric_date='',sources=[plain(manual['sources'])] if manual['sources'] else [],forecasts=[],growth=[])
        from stock_research_export_v3064 import download_research
        download_research(st,export,manual,quarter_yoy,last_period)
    else:st.session_state.pop('min_client_png_research',None)
    if not navigation:st.divider()
    heading('valuation','Định giá & so sánh cùng ngành')
    from valuation_intelligence_v3175 import render as render_valuation3175
    import theme as valuation_theme3175
    render_valuation3175(st,code,groups,root,day,valuation_theme3175.is_dark())
    from stock_research_quality_v3068 import displayed_multiple,fmt_ratio
    values=[(k,fmt_ratio(displayed_multiple(meta[k]))) for k in ('P/E','P/B') if R.clean(meta.get(k))]
    if values:
        if not navigation:st.html(facts_html(values))
        st.caption(valuation_note or 'Định giá tham khảo')
    def _render_broker_section():
        s=snapshot(notes.get('targets',[]),price,day,asof)
        if s['rows']:
            st.dataframe([{'CTCK':t['broker'],'Ngày':t['date'],'Khuyến nghị':t.get('rating') or '—','Giá mục tiêu (đ)':fmt(t['target_vnd']),'So với EOD':pct(t['gap'])} for t in s['rows']],hide_index=True,use_container_width=True)
            if s['median'] is not None:
                st.html(facts_html([('Trung vị mẫu (đ)',fmt(s['median'])),('Chênh lệch so với EOD',pct(s['gap']))]))
            st.caption('Báo cáo đã đối chiếu trong 180 ngày · giá EOD '+str(day or 'chưa có')+' · không phải giá mục tiêu của MIN Chứng Khoán.')
            st.markdown('Nguồn: '+' · '.join(f"[{t['broker']} ({t['date']})]({t['url']})" for t in s['rows']))
        elif not foundation:st.caption('Chưa có giá mục tiêu CTCK được đối chiếu trong 180 ngày gần nhất.')
        try:
            mt=snapshot(manual_targets(code,root,asof),price,day,asof)
        except (OSError,ValueError,TypeError,KeyError):mt={'rows':[]}
        if mt['rows']:
            with st.container(border=True):
                st.markdown('**Giá mục tiêu CTCK · tham khảo**')
                st.dataframe([{'CTCK':t['broker'],'Ngày':t['date'],'Khuyến nghị':t['rating'],'Giá mục tiêu (đ)':fmt(t['target_vnd']),'So với EOD':pct(t['gap'])} for t in mt['rows']],hide_index=True,use_container_width=True)
                st.caption('Chưa đối chiếu độc lập; trình bày riêng với báo cáo đã đối chiếu.')
                st.markdown('Nguồn: '+' · '.join(f"[{t['broker']} ({t['date']})]({t['url']})" for t in mt['rows']))
        show_glossary(st,'broker')
        if _layout_pilot and not s['rows'] and not mt['rows']:
            st.caption('Chưa có báo cáo CTCK phù hợp trong nguồn hiện có.')
    if not _layout_pilot: _render_broker_section()
    vh=export_valuations(code,root,asof)
    if vh and _layout_pilot:
        st.caption('Vietcap / SSI theo kỳ báo cáo; không so chéo với hệ số phiên hoặc rổ FA khác ngày. Không kết luận mức chiết khấu từ các nguồn khác cơ sở.')
        show_valuations(st,vh,'valuation_export_'+code,expanded=False)
    elif vh:
        from stock_research_quality_v3068 import render_comparison
        raw_valuation=source_rows(code,root,'valuation.csv',asof,True)
        render_comparison(st,meta,raw_valuation,asof)
        show_valuations(st,vh,'valuation_export_'+code,expanded=False)
    hist=R.history(code,root)
    if hist:
        with st.expander('Lịch sử định giá', expanded=False):
            d=pd.DataFrame(hist).set_index('date')
            for col,k in zip(st.columns(2),('P/E','P/B')):
                with col:
                    if meaningful_history(hist,k):st.line_chart(d[[k]],height=155)
                    else:st.caption(k+' · chưa đủ mốc dữ liệu độc lập.')
            st.caption('Dữ liệu định giá tham chiếu · '+str(len(hist))+' mốc.')
            st.dataframe(d.reset_index(),hide_index=True,use_container_width=True)
    st.markdown('**So sánh doanh nghiệp cùng ngành**')
    if _layout_pilot:st.caption('Bảng FA theo kỳ báo cáo; không phải cùng mốc với thẻ định giá snapshot phía trên. Không trộn các hệ số.')
    try:
        from stock_peer_fa_v3061 import render as render_peers
        render_peers(code,groups,root,frames_d,asof_prices)
    except (OSError,ValueError,TypeError,KeyError,ImportError,OverflowError):
        st.caption('Chưa có dữ liệu so sánh ngành phù hợp.')
    links={}
    for key in ('profile','catalysts','targets'):
        for item in notes.get(key,[]):
            u=R.source_url(item.get('url'))
            if u:links[u]=str(item.get('source',''))+' · '+str(item.get('date',''))
    if links:
        with st.expander('Tài liệu tham khảo doanh nghiệp'):
            st.markdown(' · '.join(f'[{label}]({u})' for u,label in links.items()))
    if not navigation:st.divider()
    if sector_strength is not None:sector_strength()
    heading('flow','Dòng tiền')
    if _layout_pilot and (code=='IDC' or _f3e1_active):
        st.caption('Dòng tiền doanh nghiệp theo BCTC thuộc mục Tài chính. Dữ liệu CFO nguồn FA cũ chỉ để đối chiếu riêng; không thay thế kỳ R2 thiếu hoặc chưa đối soát.')
    if not _layout_pilot or (code!='IDC' and not _f3e1_active) or st.checkbox('Xem dòng tiền doanh nghiệp · nguồn FA/lưu trữ cũ',key='min_e1c_legacy_cfo_'+code):
        st.markdown('**Dòng tiền doanh nghiệp**')
        q=quality(code,root)
        if q:
            st.html(facts_html([('CFO TTM (tỷ đồng)',fmt(q['cfo'])),('LNST hợp nhất TTM (tỷ đồng)',fmt(q['profit'])),('CFO/LNST hợp nhất TTM',format_pct(q['cfo']/q['profit']*100) if q['profit']>0 else '—')]))
            st.caption(q['period']+' · Nguồn: bảng tổng hợp FA. Chưa đối chiếu BCTC gốc.')
            with st.expander('Chi tiết nguồn dòng tiền'):
                st.caption(q['note']+' · '+q['source'])
        else:st.caption('Chưa có dòng tiền doanh nghiệp cùng cơ sở.')
        from stock_research_quality_v3068 import render_cashflow_history
        render_cashflow_history(st,quarters,code)
        if foundation:
            from stock_foundation_v310 import render_annual_cfo,cashflow_warning
            render_annual_cfo(st,R.row_for(root,'bds_fa_inputs.csv',code),q,code)
            caution=cashflow_warning(q)
            if caution:st.caption(caution)
            elif navigation and cashflow_comment(q):st.markdown(cashflow_comment(q))
        show_glossary(st,'cash')
    st.markdown('**Dòng tiền giao dịch**')
    if flow:flow()
    else:st.caption('Chưa có dữ liệu dòng tiền giao dịch phù hợp.')
    show_glossary(st,'flow')
    if _layout_pilot:
        _layout_heading(st,'broker','Góc nhìn công ty chứng khoán',_layout_theme.is_dark())
        _render_broker_section()
    if not foundation:
        st.divider()
        st.subheader('06 · Sự kiện doanh nghiệp')
    if events is not None:events()
    else:
        from stock_events_v3055 import render as render_events
        render_events(code)
    if _layout_pilot:
        _layout_heading(st,'thesis','Rủi ro cần theo dõi',_layout_theme.is_dark())
        from stock_research_common_v3318f3e1c import risk_html
        risk=risk_html(code,_layout_theme.is_dark(),groups=groups)
        if risk:st.html(risk)
        if manual.get('risks'):
            with st.expander('Nhận định rủi ro lưu trữ · chưa cập nhật',expanded=False):
                st.markdown(compact_markdown(manual['risks']))
                st.caption('Nguồn: nhận định MIN Chứng Khoán · '+(manual.get('updated') or 'chưa rõ ngày cập nhật'))
        elif not risk:
            st.caption('Chưa có nội dung rủi ro riêng đã xác minh cho mã này.')
