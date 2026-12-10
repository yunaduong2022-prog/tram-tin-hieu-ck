"""Read-only peer comparison using the same evaluators as VIP/Livestream.
No alternative scoring formula, API or private bank dataset publication.
"""
from importlib import import_module
import research_data_v301 as R

ENGINES=(('bank_fa','Ngân hàng','BANKS'),('bds_fa','Bất động sản','SYMBOLS'),('ck_fa','Chứng khoán','SYMBOLS'),('port_fa','Cảng biển','SYMBOLS'),('shipping_fa','Vận tải biển hàng hóa','SYMBOLS'),('steel_fa','Thép','SYMBOLS'),('oil_fa','Dầu khí','SYMBOLS'),('fertilizer_fa','Phân bón','SYMBOLS'),('retail_fa','Bán lẻ','SYMBOLS'))
LABELS={'PB':'P/B','HTK':'HTK/TTS','MNTTT':'Người mua trả tiền trước','CFO':'CFO 3 năm','pb_hist':'P/B so lịch sử','pb_industry':'P/B so ngành','pe_hist':'P/E so lịch sử','pe_industry':'P/E so ngành','dio':'Tồn kho (ngày)','wc':'Vốn lưu động (ngày)'}

def engine_for(code):
    for name,label,attr in ENGINES:
        m=import_module(name)
        if code in getattr(m,attr):return name,label,m,getattr(m,attr)
    return None


def result_set(name,m,code,universe,frames_d=None,asof=None,bank_reference=None):
    """Select exactly the valuation basis used for the selected stock; no mixed dates."""
    if name=='bank_fa':
        from bank_web_review import current_prices
        prices=current_prices(frames_d,asof)
        out={}
        for s in sorted(universe):
            px,day,_=prices.get(s,(None,None,False))
            e=m.for_symbol(s,price_k=px,price_date=day,asof=asof)
            if e['period'] and (e['score'] is not None or e['partial'] is not None):out[s]=e
        selected=out.get(code)
        if selected:
            out={s:e for s,e in out.items() if e['period']==selected['period'] and e['price_date']==selected['price_date']}
            return out,'BANK FA · '+selected['period']+(' · Phiên P/B '+selected['price_date'] if selected['price_date'] else '')
        if bank_reference and code in bank_reference:
            from bank_web_review import score as review_score
            selected=bank_reference[code]; reference={}
            for sym,row in bank_reference.items():
                if sym not in universe or row['period_end']!=selected['period_end']:continue
                x=review_score(row,*prices.get(sym,(None,None,False)))
                if x['Tài chính /85'] is None:continue
                vals={k:x.get(k) for k in m.WEIGHTS};vals['PB']=x['P/B ứng viên']
                pts={k:x.get(k+' điểm') for k in m.WEIGHTS};pts['PB']=x['Điểm P/B /15']
                reference[sym]=dict(values=vals,points=pts,score=x['FA tham khảo /100'],coverage=sum(w for k,w in m.WEIGHTS.items() if pts[k] is not None),price_date=x['Phiên giá'])
            if code in reference:
                day=reference[code]['price_date'];reference={s:e for s,e in reference.items() if e['price_date']==day}
                return reference,'BANK FA tham khảo · '+selected['period_end']+(' · P/B ước tính EOD '+day if day else ' · chưa có P/B EOD')
        return {},'BANK FA: chưa có bộ dữ liệu xác minh cùng kỳ cho mã đang xem'
    if name=='bds_fa':
        state=import_module('bds_fa_eod').load(); live=state['results']; selected=live.get(code)
        if selected and selected['score'] is not None:return live,'BCTC Q3/2026 · EOD '+str(state['day'])+' (ước tính)'
        return m.load(),'BCTC Q3/2026 · định giá tham chiếu kỳ Q3, không phải EOD'
    if name=='ck_fa':
        state=m.load();live=state['results'];selected=live.get(code)
        if selected and selected['score'] is not None:return live,'BCTC Q3/2026 · EOD '+str(state['day'])+' (ước tính)'
        return m.cached_snapshot(m.stamp(m.PATH)),'BCTC Q3/2026 · định giá tham chiếu kỳ Q3, không phải EOD'
    if name=='retail_fa':return m.all_scores(),'BCTC Q3/2026 · định giá tham khảo '+m.ASOF+'; không phải EOD'
    # The existing lookup enforces price, flags and eligible-universe restrictions.
    selected,_=m.lookup(code)
    if not selected:return {},'Mã chưa đủ điều kiện so sánh theo bộ FA ngành'
    signature=(selected.get('mode'),selected.get('day'),selected.get('raw',{}).get('period'))
    out={}
    for s in sorted(universe):
        try:e,_=m.lookup(s)
        except (ValueError,TypeError,KeyError,OverflowError):continue
        if e and (e.get('mode'),e.get('day'),e.get('raw',{}).get('period'))==signature:out[s]=e
    basis='BCTC Q3/2026 · '+('EOD '+str(signature[1])+' (ước tính)' if signature[0]=='eod' else 'Định giá tham khảo, không phải EOD')
    return out,basis


def records(results,weights,labels,code):
    """Points are passed through unchanged; missing points stay None."""
    values=[];points=[]
    for s,e in sorted(results.items(),key=lambda t:(t[0]!=code,t[1].get('score') is None,-(t[1].get('score') or 0),t[0])):
        v=e.get('values',e.get('v',{})); p=e.get('points',e.get('p',{})); score=R.number(e.get('score'))
        a={'Mã':s}; b={'Mã':s}
        for k,w in weights.items():
            label=labels.get(k,k)
            point=R.number(p.get(k));b[f'{label} /{w:g}']=point
            if k in ('pb_hist','pb_industry','pe_hist','pe_industry','P/B lịch sử','P/B ngành'):
                # Raw valuation columns show the actual ratio and separate benchmark, not a score disguised as a ratio.
                base='pb' if k.lower().startswith('pb') or k.startswith('P/B') else 'pe'
                actual=v.get(base,v.get('P/B' if base=='pb' else 'P/E'))
                ref=v.get(k,v.get('sector_'+base) if k.endswith('industry') else None)
                if k=='P/B lịch sử':ref=v.get('P/B TB')
                if k=='P/B ngành':ref=e.get('industry_pb',e.get('industry'))
                if k=='pb_industry' and ref is None:ref=v.get('sector_pb')
                if k=='pe_hist' and e.get('ph') is not None:ref=e['ph']
                a['P/B' if base=='pb' else 'P/E']=R.number(actual)
                a[label+' (mốc so sánh)']=R.number(ref)
            elif k=='CFO':
                for y,x in zip((2023,2024,2025),e.get('cfo',[])):a[f'CFO {y} (tỷ)']=R.number(x)
            elif k=='MNTTT':
                for t in ('MNTTT/HTK','MNTTT YoY'):a[t+' (%)']=R.number(v.get(t))
            elif k=='HTK':a['HTK/TTS (%)']=R.number(v.get('HTK/TTS'))
            else:
                a[label]=R.number(v.get(k))
                if k in ('dio','wc'):a[label+' · mốc lịch sử']=R.number(v.get(k+'_hist'))
        for row in (a,b):row.update({'Độ phủ (%)':R.number(e.get('coverage')),'Điểm FA':score})
        values.append(a);points.append(b)
    return values,points


def render(code,groups,root=R.ROOT,frames_d=None,asof=None):
    import streamlit as st
    import pandas as pd
    info=engine_for(code)
    if not info:
        label,stamp,rows=R.peers(code,groups,root)
        if len(rows)>1:
            st.caption(label+' · '+stamp+' · Chưa có bộ FA ngành riêng; chỉ đối chiếu P/E, P/B, ROE cùng mốc dữ liệu.')
            show=[{k:r.get(k) for k in ('Mã','ROE','P/E','P/B','Điểm FA')} for r in rows]
            # The historical score may use a different source; do not imply recalculation.
            st.dataframe(pd.DataFrame(show).rename(columns={'Điểm FA':'FA lưu trữ'}),hide_index=True,use_container_width=True)
        else:st.caption('Chưa có nhóm đối chiếu hoặc bộ tiêu chí FA ngành phù hợp.')
        if code in groups.get('Cao su',[]):
            raw=list(R.rows(root,'cao_su_q3_2026.csv'))
            if any(R.clean(x.get('Mã CP'))==code for x in raw):
                cols=('Mã CP','Xếp hạng','Xếp hạng tài chính','Xếp hạng kinh doanh','ROE (%)','ROA (%)','P/E','P/B')
                rows2=[{k:(R.clean(x.get(k)) if k=='Mã CP' else R.number(x.get(k))) for k in cols} for x in raw if R.clean(x.get('Mã CP'))]
                if rows2:
                    rows2.sort(key=lambda x:(x['Mã CP']!=code,x['Xếp hạng'] is None,x['Xếp hạng'] or 0))
                    with st.expander('Bảng xếp hạng cao su lưu trữ'):
                        st.caption('Theo bảng xếp hạng ngành hiện có; không phải điểm FA tính lại hoặc định giá EOD.')
                        st.dataframe(rows2,hide_index=True,use_container_width=True)
        return
    name,label,m,universe=info
    bank_reference=None
    if name=='bank_fa':
        # Session uploads remain private to that session. Server-wide bank data is
        # used here only when the owner explicitly authorized public distribution.
        from bank_web_review import STATE,fixed_rows
        bank_reference=st.session_state.get(STATE)
        try:
            cfg=st.secrets.get('bank_fixed_v2')
            if cfg and cfg.get('mode')=='public' and cfg.get('distribution_rights_confirmed') is True:
                bank_reference=fixed_rows(cfg)
        except (FileNotFoundError,KeyError,ValueError,TypeError):pass
    results,basis=result_set(name,m,code,universe,frames_d,asof,bank_reference)
    st.caption(label+' · '+basis+' · Cùng bộ tiêu chí chấm điểm FA hiện có.')
    if not results or code not in results:
        st.caption('Chưa đủ dữ liệu so sánh theo cùng cơ sở. Không lấy điểm từ bộ FA khác thay thế.')
        return
    labels={**getattr(m,'LABELS',{}),**LABELS}
    for k in ('roe','roa','margin','net_margin','rev_growth','profit_growth','equity_ratio','ROE','ROA','NIM','CASA','NPL','LLR','Biên LNG','Biên LNR','Tăng trưởng DT','Tăng trưởng LNST','VCSH/TTS','Margin/VCSH'):
        if k in m.WEIGHTS:labels[k]=labels.get(k,k)+' (%)'
    for k in ('cfo_ratio','debt_eq','netdebt_ebitda','interest_cover','current_ratio','Nợ vay/VCSH','ev','ev_ebitda','pe','P/E','PB'):
        if k in m.WEIGHTS:labels[k]=labels.get(k,k)+(' (%)' if k=='cfo_ratio' and name=='retail_fa' else ' (lần)')
    # Scoring policy may use business-model-specific thresholds within a sector.
    if name in ('bds_fa','steel_fa','oil_fa','fertilizer_fa','retail_fa','port_fa','shipping_fa'):
        st.caption('Các mô hình kinh doanh trong cùng ngành có thể khác nhau; điểm theo ngưỡng của từng bộ FA, không phải khuyến nghị mua/bán.')
    a,b=records(results,m.WEIGHTS,labels,code)
    def table(rows):
        df=pd.DataFrame(rows)
        # Only highlight the selected ticker, not a score-based buy/sell suggestion.
        sty=df.style.apply(lambda row:['background-color: rgba(39,158,133,.17)' if row['Mã']==code else '' for _ in row],axis=1).format(precision=2,na_rep='—')
        st.dataframe(sty,hide_index=True,use_container_width=True)
    table(a)
    with st.expander('Điểm từng tiêu chí FA (theo trọng số ngành)'):
        table(b)
        st.caption('Điểm lấy trực tiếp từ engine hiện có; ô trống là thiếu dữ liệu, không phải 0. Điểm tổng không tính lại.')
    st.caption(f'{len(results)}/{len(universe)} mã cùng cơ sở so sánh. Các mã không đạt điều kiện hoặc khác mốc định giá không được ghép vào bảng.')
