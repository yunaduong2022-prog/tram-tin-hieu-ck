"""Stock workspace routing and source-aware per-symbol financial reads, V3.0.2."""
from datetime import date
from pathlib import Path
import json
import math
import re
import research_data_v301 as R

SECTIONS=('Kỹ thuật','Tổng quan','Kết quả kinh doanh','Luận điểm & rủi ro','Định giá','Dòng tiền','So sánh ngành','Sự kiện & nguồn')
STATE_PREFIXES=('min302_', 'rng_', 'dnse_rng_', 'mob_bars_', 'mob_chart_', 'vip_scores_stock_chart_', 'foreign_period_v3_stock', 'dnse_eod_cards_short')

def preserve_state(state):
    # Interrupt Streamlit widget cleanup for this workspace, not large frames or other tabs.
    for k in list(state.keys()):
        # Buttons are ephemeral; Streamlit rejects assigning their session state.
        # Also ignore reset keys from sessions created before V3.0.6.7.1.
        if k in ('min302_layers_eod_reset', 'min302_layers_hour_reset', 'min302_layers_dnse_reset'):
            continue
        if k.startswith(STATE_PREFIXES):
            state[k]=state[k]


def fmt(v,d=2):
    n=R.number(v)
    if n is None: return '—'
    return f'{n:,.{d}f}'.translate(str.maketrans(',.','.,'))


def valuation(code, meta, price_vnd, day, *, bds_state=None, ck_state=None):
    """Use the *same eligible EOD values* as existing sector FA, never merge mismatched dates.
    Metadata fallback is explicitly labelled, not a current valuation assertion.
    No score changes. Existing FA loaders already cache their results by file version.
    """
    code=R.symbol(code); result=dict(meta or {})
    fallback='Định giá metadata tham chiếu · ngày/nguồn có thể khác FA hoặc phiên giá; chưa đồng bộ cơ sở chuyên ngành.'
    px=R.number(price_vnd)
    if not day or px is None or px<=0: return result,fallback
    try: date.fromisoformat(day)
    except ValueError: return result,fallback
    try:
        if bds_state is None:
            # only small CSV membership lookup, not every sector's full price store
            if R.row_for(R.ROOT,'bds_fa_valuation_basis.csv',code):
                import bds_fa_eod
                bds_state=bds_fa_eod.load()
        if bds_state and bds_state.get('day')==day:
            v=bds_state.get('valuations',{}).get(code); e=bds_state.get('results',{}).get(code)
            if v and e and e.get('score') is not None and math.isclose(v['price'],px,rel_tol=1e-9):
                q=v['basis']; r=R.row_for(R.ROOT,'bds_fa_inputs.csv',code)
                shares=R.number(q.get('CP tham chiếu ZIP')); roe=R.number(r.get('ROE TTM đã xác minh (%)'))
                result.update({'_canonical_v302':True,'P/E':fmt(v['pe']), 'P/B':fmt(v['pb']), 'EPS':fmt(v['eps'],0),'BVPS':fmt(v['bvps'],0), 'ROE':fmt(roe)+'%' if roe is not None else '—',
                               'Vốn hóa':fmt(px*shares/1e9,0)+' tỷ' if shares is not None and shares>0 else '—'})
                diff=R.number(q.get('Chênh lệch CP (%)'))
                note=f"Định giá EOD {day} (ước tính) · cùng FA BĐS · BCTC {q.get('Kỳ BCTC','—')} · vốn hóa theo CP tham chiếu, chưa điều chỉnh thay đổi vốn sau kỳ."
                if diff is not None and abs(diff)>1: note+=' Cảnh báo: CP tham chiếu lệch vốn góp '+fmt(diff)+'%.'
                return result,note
        if ck_state is None and R.row_for(R.ROOT,'ck_fa_inputs.csv',code):
            import ck_fa
            ck_state=ck_fa.load()
        if ck_state and ck_state.get('day')==day:
            v=ck_state.get('prices',{}).get(code); e=ck_state.get('results',{}).get(code)
            if v and e and e.get('score') is not None and math.isclose(v[2],px,rel_tol=1e-9):
                q=e['raw']; shares=R.number(q.get('CP lưu hành Q3 nguồn'));roe=R.number(q.get('ROE TTM (%)'))
                result.update({'_canonical_v302':True,'P/E':fmt(v[1]),'P/B':fmt(v[0]),'EPS':fmt(q.get('EPS TTM tham chiếu (đ)'),0),'BVPS':fmt(q.get('BVPS tham chiếu (đ)'),0), 'ROE':fmt(roe)+'%' if roe is not None else '—',
                               'Vốn hóa':fmt(px*shares/1e9,0)+' tỷ' if shares is not None and shares>0 else '—'})
                note=f"Định giá EOD {day} (ước tính) · cùng FA chứng khoán · BCTC {q.get('Kỳ BCTC','—')} · vốn hóa theo CP tham chiếu."
                diff=R.number(q.get('Chênh lệch CP (%)'))
                if diff is not None and abs(diff)>1: note+=' Cảnh báo: CP tham chiếu lệch vốn góp '+fmt(diff)+'%.'
                return result,note
    except (OSError,ValueError,TypeError,KeyError,OverflowError):
        pass
    return result,fallback


def meaningful_history(hist,key):
    vals=[R.number(r.get(key)) for r in hist]
    vals=[v for v in vals if v is not None]
    return len(vals)>=4 and len(set(vals))>=2


def quarterly(code, root=R.ROOT, asof=None):
    """Optional reviewed per-company quarterly input, explicit VND unit and consolidated scope.
    Accept only real discrete quarters, no cumulative YTD or TTM, no guessed or filled gaps.
    Duplicate conflicts rejected, latest reviewed restatement wins if later publication.
    """
    code=R.symbol(code); asof=asof or date.today()
    path=Path(root)/'stock_research'/f'{code}_quarters.json'
    if not path.is_file(): return []
    if path.stat().st_size>256_000: raise ValueError('quarterly file too large')
    doc=json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(doc,dict) or doc.get('symbol')!=code or doc.get('unit')!='VND' or doc.get('scope')!='consolidated' or doc.get('frequency')!='discrete_quarter':
        raise ValueError('invalid quarterly metadata')
    selected={}; conflicts=set()
    for r in doc.get('rows',[]):
        if not isinstance(r,dict) or r.get('reviewed') is not True: continue
        period=R.clean(r.get('period')); m=re.fullmatch(r'(20\d\d)-Q([1-4])',period)
        url=R.source_url(r.get('url')); src=R.clean(r.get('source')); stamp=R.clean(r.get('published'))
        try: published=date.fromisoformat(stamp)
        except ValueError: continue
        if not m or not src or not url or published>asof: continue
        year,q=map(int,m.groups()); end=date(year,q*3, (31,30,30,31)[q-1])
        if published<end: continue
        vals={k:R.number(r.get(k)) for k in ('revenue_vnd','parent_profit_vnd','cfo_vnd')}
        if all(x is None for x in vals.values()): continue
        item={'period':period,'published':stamp,'source':src,'url':url,**vals}
        old=selected.get(period)
        if old is None or stamp>old['published']: selected[period]=item;conflicts.discard(period)
        elif stamp==old['published'] and any(vals[k]!=old[k] for k in vals): conflicts.add(period)
    return [selected[k] for k in sorted(selected) if k not in conflicts][-12:]


def quality(code,root=R.ROOT):
    """Source-qualified existing BDS cash flow, no inferred recurring profit."""
    r=R.row_for(root,'bds_fa_inputs.csv',R.symbol(code))
    if 'tỷ đồng' not in R.clean(r.get('Đơn vị CFO')).lower(): return None
    cfo=R.number(r.get('CFO TTM')); profits=R.number(r.get('LNST hợp nhất TTM (tỷ)'))
    if cfo is None or profits is None or not R.clean(r.get('Kỳ nguồn')): return None
    return {'period':r['Kỳ nguồn'],'cfo':cfo,'profit':profits,'source':r.get('Nguồn CFO 2023–2025',''), 'note':'CFO TTM và LNST hợp nhất TTM theo bảng tổng hợp FA; chưa đối chiếu BCTC gốc.'}


def render_quarterly(code):
    import streamlit as st
    with st.container(border=True):
        st.markdown('**Doanh thu và LNST công ty mẹ · theo quý**')
        try: rows=quarterly(code)
        except (OSError,ValueError,TypeError,KeyError):
            rows=[];st.warning('File quý không hợp lệ; không hiển thị số chưa xác minh.')
        if rows:
            import pandas as pd
            d=pd.DataFrame([{'Quý':r['period'],'Doanh thu (tỷ)':r['revenue_vnd']/1e9 if r['revenue_vnd'] is not None else None,'LNST mẹ (tỷ)':r['parent_profit_vnd']/1e9 if r['parent_profit_vnd'] is not None else None} for r in rows])
            for col,k in zip(st.columns(2),('Doanh thu (tỷ)','LNST mẹ (tỷ)')):
                if d[k].notna().any(): col.bar_chart(d,x='Quý',y=k,height=190)
            st.dataframe(d,hide_index=True,use_container_width=True)
            st.caption(f'{len(rows)}/12 quý có dữ liệu · BCTC hợp nhất · quý riêng · VND quy đổi tỷ · không nội suy.')
            present={r['period'] for r in rows}
            y,q=int(rows[0]['period'][:4]),int(rows[0]['period'][-1]); last=int(rows[-1]['period'][:4])*4+int(rows[-1]['period'][-1])
            missing=[f'{i//4}-Q{i%4+1}' for i in range(y*4+q-1,last) if f'{i//4}-Q{i%4+1}' not in present]
            if missing: st.caption('Quý thiếu trong khoảng: '+', '.join(missing))
            for r in rows: st.link_button(f"{r['period']} · {r['source']} · {r['published']}",r['url'])
        else:
            r=R.row_for(R.ROOT,'bds_fa_inputs.csv',R.symbol(code))
            st.caption('Chưa có chuỗi quý tuyệt đối được chuẩn hóa và duyệt nguồn.')
            # Existing source has numbers but unspecified unit; never present them as billions.
            raw=R.facts(r,{'DTT quý (đơn vị nguồn)':'Doanh thu quý','LNST công ty mẹ quý (đơn vị nguồn)':'LNST mẹ quý'})
            if raw:
                st.caption('Dữ liệu thô '+R.clean(r.get('Kỳ nguồn'))+' · chưa xác minh đơn vị, không dùng để tính tỷ đồng: '+ ' · '.join(f'{k}: {fmt(v)}' for k,v in raw.items()))
                url=R.source_url(r.get('Nguồn dữ liệu quý bổ sung')) or R.source_url(r.get('Nguồn'))
                if url: st.link_button('Tài liệu được ghi trong kho',url)
    q=quality(code)
    if q:
        with st.container(border=True):
            st.markdown('**Chất lượng lợi nhuận · dòng tiền**')
            a,b=st.columns(2);a.metric('CFO TTM (tỷ)',fmt(q['cfo']));b.metric('LNST hợp nhất TTM (tỷ)',fmt(q['profit']))
            if q['cfo']<0 and q['profit']>0: st.warning('LNST dương nhưng CFO TTM âm: cần kiểm tra vốn lưu động, khoản phải thu và dòng tiền. Không tự kết luận lợi nhuận bất thường.')
            st.caption(q['period']+' · '+q['note']+' · '+q['source'])


def render_research(section,code,groups,meta,price,day,valuation_note):
    import streamlit as st
    from stock_research_v301 import render
    try:
        render(code,groups,meta,price,day,section=section,valuation_note=valuation_note)
    except (OSError,ValueError,TypeError,KeyError) as exc:
        st.warning('Hồ sơ chưa đọc được: '+type(exc).__name__+' · chọn Kỹ thuật để trở lại biểu đồ.')
