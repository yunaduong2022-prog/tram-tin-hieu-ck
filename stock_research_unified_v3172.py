"""PHR-only unified research view. Snapshot is not a live FA or stock-master input."""
from pathlib import Path
from contextlib import nullcontext
import re
from html import escape
from research_glossary_v3181 import show_glossary
from research_refinement_v3185 import broker_gap_html
from stock_research_premium_v3172 import css,premium_summary,financial_rows,figure,earnings_without_chart,compact_cash,FORECAST_ROWS
from stock_research_professional_v3171 import (summary_html, earnings_chart, project_tracker, broker_chart, cash_history, peer_rows, HOSE, VSDC)

ROOT = Path(__file__).resolve().parent / 'research_phr_snapshot'
SNAPSHOT_DAY = '2026-12-16'
NAV = [('chart','Tổng quan'),('technical','Kỹ thuật'),('overview','Kinh doanh'),('finance','Tài chính'),('valuation','Định giá'),('sector-strength','Sức mạnh ngành'),('flow','Dòng tiền'),('broker','CTCK'),('events','Tin & sự kiện'),('thesis','Rủi ro')]
IDS = dict(business='minbusiness', earnings='minkq', quality='minprofit', cash='mincash', value='minvalue', broker='minbroker', risk='minrisk')
METRICS = ('P/E','P/B','ROE','Vốn hóa')
SNAPSHOT_METRICS = ('6,11x','1,38x','24,15%','6.732 tỷ')
PEERS = ('DPR','TRC','GVR','HRC','DRI')

def enabled(code):
    return str(code).strip().upper() == 'PHR'

def header_metrics(code, metrics):
    # Do not publish the conflicting stock-master numbers in the headline.
    # Keep the original values in the valuation audit, and never change FA inputs.
    return [m for m in metrics if m.get('label') not in METRICS] if enabled(code) else metrics

def load_parts(root=ROOT):
    raw=(Path(root)/'detail.html').read_text(encoding='utf-8')
    summary=(Path(root)/'summary.html').read_text(encoding='utf-8')
    style=re.match(r'<style>.*?</style>',raw,re.S).group()
    parts={k:re.findall(r'<section id="phr-snapshot-'+v+r'"[^>]*>.*?</section>',raw,re.S) for k,v in IDS.items()}
    if any(len(v)!=1 for v in parts.values()):raise ValueError('Unexpected PHR snapshot section layout')
    parts={k:v[0] for k,v in parts.items()}
    numbers={'business':'01','earnings':'02a','quality':'02b','cash':'02c','value':'03','broker':'05','risk':'07'}
    for k in parts:parts[k]=re.sub(r'(<span class="num">)\d+(</span>)',lambda m:m[1]+numbers[k]+m[2],parts[k],count=1)
    source=re.search(r'<div class="source">.*?</div>',raw,re.S)
    if not source:raise ValueError('Snapshot provenance missing')
    source=source.group().replace('#phr-snapshot-top','#min311-chart')
    # One navigation bar (native page jump bar). Summary tiles are contextual shortcuts only.
    summary,n=re.subn(r'<nav\b[^>]*>.*?</nav>','',summary,flags=re.S)
    if n!=1:raise ValueError('Unexpected summary navigation')
    summary=summary.replace('PHR · Research Intelligence','PHR · Tổng quan nghiên cứu').replace('Ảnh chụp nghiên cứu 16/12/2026 · BCTC hợp nhất Q3/2026 · Không tự cập nhật. Không thay thế giá, FA hay TA trực tiếp của ứng dụng.','WiData · snapshot 16/12/2026 · BCTC hợp nhất Q3/2026 · Không tự cập nhật. Định giá tham khảo, chưa đối chiếu đầy đủ với nguồn FA.')
    return style,parts,summary,source

def audit_rows(meta):
    from stock_onepage_v3060 import fmt
    return [{'Chỉ tiêu':key,'WiData · 16/12/2026':value,'MIN Trading · cơ sở hiện tại':fmt((meta or {}).get(key))} for key,value in zip(METRICS,SNAPSHOT_METRICS)]

def render_summary(st,code,header="",dark=True):
    if not enabled(code):return False
    _,_,summary,_=load_parts()
    from compact_research_v3177 import CSS as compact_css, summary_html as compact_summary
    from valuation_intelligence_v3175 import load_snapshot, R, date
    snapshot=load_snapshot(R.ROOT,date.today())
    summary=compact_summary(summary,snapshot)
    from research_intelligence_v3199 import summary as intelligence_summary
    summary=intelligence_summary(summary)
    from research_intelligence_v3199 import display_brand
    summary=display_brand(summary)
    from research_design_v3180 import CSS as final_css, header_metrics
    header=header_metrics(header,snapshot)
    from emerald_research_v3179 import css as emerald_css, summary_html as emerald_summary
    st.html(emerald_summary(premium_summary(summary,header,dark))+compact_css+emerald_css(dark)+final_css)
    show_glossary(st,'summary')
    st.caption('Luận điểm: lợi nhuận quý III tăng nhờ thu nhập khác, trong khi biên gộp giảm; cần kiểm chứng lịch thu tiền chuyển đổi đất.')
    return True

def render(st,code,groups,meta,price,day,valuation_note,flow=None,root=None,show_summary=True,interactive=False,dark=True,events=None,sector_strength=None,separate_profile=False):
    if not enabled(code):return False
    import research_data_v301 as R
    from stock_navigation_v311 import anchor
    from stock_onepage_v3060 import manual_notes,livestream_note,fmt
    from stock_profile_ui_v3062 import sections,compact_markdown
    from research_publish_v3055 import saved_notes
    root=R.ROOT if root is None else root
    style,parts,summary,source=load_parts()
    from research_data_engine_v3172 import implied_valuation
    valuation_check=implied_valuation(parts['earnings'])
    from stock_research_professional_v3171 import CSS
    from compact_research_v3177 import CSS as compact_css, business_html
    from emerald_research_v3179 import css as emerald_css, plan_html, flow_title
    from research_design_v3180 import CSS as final_css, land_labels
    from research_layout_v3187 import CSS as layout_css, business_layout, split_section, detail_html, broker_layout
    from research_final_v3188 import CSS as final_refine_css, quality_html, cash_html, risk_html, chart_labels, broker_detail
    def show_html(body):st.html(style+CSS+css(dark)+compact_css+emerald_css(dark)+final_css+layout_css+final_refine_css+'<div class="phr-research">'+body+'</div>')
    def show(*keys):show_html(''.join(parts[k] for k in keys))
    def rows_table(rows):
        if rows:st.dataframe([{k:('—' if v is None or v=='' else v) for k,v in x.items()} for x in rows],hide_index=True,use_container_width=True)
    if show_summary:render_summary(st,code,dark=dark)
    parts['business']=business_layout(land_labels(business_html(project_tracker(parts['business']))))
    if not interactive:parts['broker']=broker_chart(parts['broker'])
    from research_ui_v3197 import compact_cash_panel, risk_status
    parts['cash']=compact_cash_panel(cash_html(compact_cash(parts['cash'])))
    parts['quality']=quality_html(parts['quality'])
    parts['risk']=risk_status(risk_html(parts['risk']))
    import research_intelligence_v3199 as research3199
    parts['business']=research3199.business(parts['business'])
    parts['earnings']=research3199.earnings(parts['earnings'])
    parts['quality']=research3199.quality(parts['quality'])
    parts['cash']=research3199.cash(parts['cash'])
    parts['risk']=research3199.risk(parts['risk'])
    for _brand_key in ('business','earnings','quality','cash','risk'):
        parts[_brand_key]=research3199.display_brand(parts[_brand_key])
    anchor(st,'overview');show('business')
    show_glossary(st,'business')
    # Preserve approved company profile and manual source, without the old valuation block.
    manual={};notes={}
    try:
        shared=livestream_note(code,root)
        manual=sections(shared) if shared else manual_notes(code,root)
        notes,_=saved_notes(code,root)
        info=R.row_for(root,'thong_tin_chung.csv',code)
        with st.expander('Mô hình kinh doanh & tài liệu gốc' if separate_profile else 'Hồ sơ doanh nghiệp & tài liệu gốc'):
            if manual.get('profile'):st.markdown(compact_markdown(manual['profile']))
            else:
                for item in notes.get('profile',[]):st.markdown(item['text']);st.caption(item['source']+' · '+item['date'])
                if not notes.get('profile'):
                    from stock_official_v3067 import profile
                    from research_context_v30551 import today
                    official=profile(code,root,today())
                    if official:st.markdown(official['text']);st.caption(official['source']+' · '+official['published'])
            website=R.source_url(info.get('Website'))
            if website and not separate_profile:st.markdown('[Website doanh nghiệp]('+website+')')
            for key in ('Vốn điều lệ (tỷ)','%freefloat','%room NN còn lại'):
                if not separate_profile and R.clean(info.get(key)):st.write(key+': '+fmt(info[key]))
    except (OSError,ValueError,TypeError,KeyError,ImportError) as exc:st.caption('Chưa đọc được hồ sơ nguồn cũ: '+type(exc).__name__)
    anchor(st,'finance')
    from financial_premium_v3318f1b import render as render_financial_premium
    if render_financial_premium(st, code, dark=dark, interactive=interactive):
        show_glossary(st,'financial')
        show_glossary(st,'cash')
        # Retain the legacy source and qualitative notes, without a second dashboard
        # in the default reading flow. Public fragment IDs belong to the new sections.
        with st.expander('Đối chiếu WiData · kế hoạch, nhận định & dữ liệu nghiên cứu lưu trữ',expanded=False):
            st.caption('WiData · snapshot 16/12/2026 · nguồn độc lập, không đồng nhất với CSV Vietcap. Các bảng/KPI dưới đây giữ kỳ gốc, không theo bộ lọc ở trên.')
            parts['earnings']=plan_html(earnings_without_chart(parts['earnings']))
            archived=''.join(parts[k] for k in ('earnings','quality','cash'))
            archived=re.sub(r'id="phr-snapshot-(minkq|minprofit|mincash)"',r'id="phr-archive-\1"',archived)
            show_html(archived)
    else:
        from financial_easy_read_v3318 import render as _financial_easy_read_v3318
        _financial_easy_read_v3318(st, code, load_parts(), dark=dark)
        mode=st.radio('Kỳ biểu đồ tài chính',('Quý','Năm','TTM'),horizontal=True,key='phr3171_fin_period') if interactive else 'Quý'
        if interactive:
            data=financial_rows(parts['earnings'],mode)
            parts['earnings']=plan_html(earnings_without_chart(parts['earnings']))
            with (st.container(border=True) if not dark else nullcontext()):
                head,body=split_section(parts['earnings'])
                show_html(head)
                with st.container(key="min3187_financial_grid"):
                    left,right=st.columns([55,45],gap="small")
                    with left:show_html(detail_html(body))
                    with right:
                        with st.container(key="min3180_earnings"):
                            st.plotly_chart(chart_labels(figure(data,('Doanh thu','LNST mẹ'),dark,'Doanh thu & LNST mẹ · '+mode)),use_container_width=True,theme=None,key='phr3172_earnings',config={'displaylogo':False})
                        st.caption('Tỷ đồng · chỉ cộng các quý liên tiếp đủ dữ liệu; năm chỉ hiển thị năm đủ 4 quý. Bảng/KPI ở trên vẫn là Q3/2026.')
        else:
            parts['earnings']=plan_html(earnings_chart(parts['earnings'],mode))
            show('earnings')
        show_glossary(st,'financial')
        show('quality','cash')
        show_glossary(st,'cash')
        if interactive:
            with st.expander('Biên gộp · các quý đã đối chiếu trong snapshot',expanded=False):
                with st.container(key="min3180_margin"):
                    st.plotly_chart(figure([('Q3/25',23.61),('Q2/26',34.19),('Q3/26',15.31)],('Biên gộp',),dark,'Biên lợi nhuận gộp','%'),use_container_width=True,theme=None,key='phr3172_margin',config={'displaylogo':False})
                st.caption('Ba mốc có số liệu; các quý còn thiếu không được nội suy.')
    from stock_workspace_v302 import quarterly
    try:
        reviewed=quarterly(code,root)
        if reviewed:
            with st.expander('BCTC gốc đã đối chiếu · nguồn độc lập'):
                rows_table([{'Quý':r['period'],'Doanh thu (tỷ)':r['revenue_vnd']/1e9 if r['revenue_vnd'] is not None else None,'LNST mẹ (tỷ)':r['parent_profit_vnd']/1e9 if r['parent_profit_vnd'] is not None else None,'Nguồn':r['source'],'Ngày':r['published']} for r in reviewed])
                for r in reviewed:st.markdown(f"[{r['period']} · {r['source']}]({r['url']})")
    except (OSError,ValueError,TypeError,KeyError):st.caption('Chưa đọc được BCTC gốc lưu trữ.')
    anchor(st,'valuation')
    from valuation_intelligence_v3175 import render as render_valuation3175
    render_valuation3175(st,code,groups,root,day,dark,interactive)
    with st.expander('Đối chiếu nguồn định giá & vốn hóa',expanded=False):
        show('value')
        st.warning('P/E, P/B, ROE vẫn cần đối chiếu với FA. Vốn hóa PHR tại 16/12 đã xác minh theo số CP niêm yết mới; không ghi đè EPS hoặc điểm FA.')
        rows_table(audit_rows(meta))
        st.caption(f"Đối chiếu số học snapshot: EPS theo CP cuối kỳ ≈ {valuation_check['eps']:,.0f} đ; P/E tương ứng ≈ {valuation_check['pe']:.2f}x. Đây không phải EPS bình quân gia quyền theo BCTC. Không thay engine FA.")
        st.caption(valuation_note or 'Cơ sở nguồn MIN Trading chưa xác minh.')
        st.markdown('**Vốn hóa đã đối chiếu:** 243.897.799 CP × 27.600 đồng = 6.731,58 tỷ. Phát hành thêm 108.398.601 CP; giao dịch bổ sung 02/11/2026. [HOSE 2113/TB-SGDHCM]('+HOSE+') · [VSDC]('+VSDC+'). Chỉ áp dụng số CP mới cho giá sau ngày giao dịch bổ sung; chưa chuẩn hóa EPS/ROE.')
        shares=R.row_for(root,'shares_outstanding.csv',code)
        if shares:st.caption('Bản ghi CP lưu hành Stock Master (nguồn gốc): '+ ' · '.join(str(k)+'='+str(v) for k,v in shares.items() if R.clean(v)))
        st.caption('Ngày EOD ứng dụng: '+str(day or '—')+' · snapshot: '+SNAPSHOT_DAY)
    with st.expander('Nguồn lưu trữ cũ · so sánh & lịch sử định giá',expanded=False):
        try:
            _,stamp,peers=R.peers(code,groups,root)
            st.markdown('**So sánh cao su tự nhiên · nguồn lưu trữ**')
            st.caption('Mốc '+(stamp or 'chưa rõ')+' · chỉ so cùng nguồn, không trộn với WiData; GVR là tập đoàn đa ngành. Không gồm sản xuất săm lốp.')
            rows_table(peer_rows(peers,PEERS))
            if not any(x.get('Mã')=='PHR' for x in peers):st.caption('PHR: thiếu bản ghi cùng ngày/nguồn; không ghép số WiData vào bảng.')
            if not any(x['Mã'] in PEERS for x in peers):st.caption('Chưa có dữ liệu cùng mốc cho nhóm so sánh.')
            hist=R.history(code,root)
            if hist:
                with st.expander('Lịch sử định giá · nguồn lưu trữ'):
                    rows_table(hist)
        except (OSError,ValueError,TypeError,KeyError):st.caption('Chưa đọc được dữ liệu so sánh lưu trữ.')
    if sector_strength is not None:sector_strength()
    anchor(st,'flow')
    st.html(flow_title(dark))
    if flow:flow()
    else:st.caption('Chưa có dữ liệu giao dịch.')
    show_glossary(st,'flow')
    anchor(st,'broker')
    parts['broker']=broker_gap_html(parts['broker'],price,day)
    with (st.container(border=True) if not dark else nullcontext()):
        if interactive:
            head,body,band=broker_layout(parts['broker'],price,day)
            show_html(head)
            with st.container(key="min3187_broker_grid"):
                left,right=st.columns([55,45],gap="small")
                with left:show_html(detail_html(broker_detail(body,band)))
                with right:
                    with st.container(key="min3180_forecast"):
                        st.plotly_chart(chart_labels(figure(FORECAST_ROWS,('FPTS','TCBS','BSC'),dark,'LNST dự phóng · theo từng CTCK')),use_container_width=True,theme=None,key='phr3172_forecast',config={'displaylogo':False})
                    st.caption('WiData 16/12/2026 · chưa đối chiếu phạm vi LNST từng báo cáo gốc; BSC 2028 chưa có dữ liệu, không phải 0.')
        else:show('broker')
    show_glossary(st,'broker')
    try:
        from research_broker_v305 import snapshot
        from stock_financial_history_v3063 import manual_targets
        from research_context_v30551 import today
        targets=list(notes.get('targets',[]))+manual_targets(code,root,today())
        # Additional original-source targets remain separate, not merged into WiData consensus.
        if targets:
            with st.expander('Báo cáo CTCK lưu trữ · đối chiếu nguồn'):
                for t in snapshot(targets,price,day,today())['rows']:
                    st.markdown(f"[{t['broker']} · {t['date']}]({t['url']}) · {fmt(t['target_vnd'])} đ")
    except (OSError,ValueError,TypeError,KeyError,ImportError):st.caption('Chưa đọc được báo cáo CTCK lưu trữ.')
    if not dark:
        for label,cls in (('Luận điểm tích cực','min3174-positive'),('Rủi ro cần giám sát','min3174-risk'),('Kịch bản cơ bản thuận lợi','min3174-positive'),('Kịch bản cơ bản bất lợi','min3174-risk')):
            parts['risk']=parts['risk'].replace(label, f'<span class="{cls}">{label}</span>',1)
    if events is not None:events()
    anchor(st,'thesis');show('risk')
    show_glossary(st,'risk')
    if manual.get('thesis') or manual.get('risks'):
        with st.expander('Nhận định MIN Trading · nội dung gốc'):
            from stock_research_dashboard_v3064 import render_thesis
            from research_context_v30551 import today
            render_thesis(st,code,manual,root,today(),None,hide_empty=True)
    st.html(style+'<div class="phr-research">'+source+'</div>')
    return True
