"""Legacy notes + company-specific facts + pending report metadata, strictly separate from approvals."""
from pathlib import Path
from datetime import date,datetime,timedelta,timezone
import argparse,json,re
import research_data_v301 as R
from research_quality_v3053 import atomic_json
from research_collect_v3051 import universe

def today():return datetime.now(timezone(timedelta(hours=7))).date()
def read(p,limit=256000):
    if not p.is_file():return {}
    if p.stat().st_size>limit:raise ValueError('oversize research context')
    r=json.loads(p.read_text(encoding='utf-8-sig'))
    if not isinstance(r,dict):raise ValueError('bad research context')
    return r

def facts(code,root=R.ROOT,asof=None):
    code=R.symbol(code);asof=asof or today();out=[]
    for b in R.financial_blocks(code,root):
        if not b['values']:continue
        out.append(dict(label='Chỉ tiêu FA theo nguồn',period=b['period'] or 'chưa xác định kỳ',source=b['file']+' · '+b['source'],values=b['values'],caution=b['caution']))
    q=[x for x in R.quarterly_growth(code,root) if x['growth'] is not None and int(x['period'][-2:])+2000<=asof.year and (int(x['period'][-2:])+2000<asof.year or int(x['period'][1])*3<asof.month or (int(x['period'][1])*3==asof.month and asof.day>=30))]
    if q:
        out.append(dict(label='Tăng trưởng LNST công ty mẹ YoY (%)',period=q[-1]['period'],source='lnst_quy.csv',values={x['period']:x['growth'] for x in q[-4:]},caution='Chỉ là tăng trưởng cùng kỳ trong bảng nội bộ, không phải LNST tuyệt đối; kỳ trống không nội suy.'))
    h=[x for x in R.history(code,root) if x['date']<=asof.isoformat()]
    if h:
        x=h[-1];out.append(dict(label='Chỉ số tài chính/định giá tham chiếu',period=x['date'],source='fundamentals_history.csv',values={k:v for k,v in x.items() if k!='date'},caution='Ngày chụp dữ liệu, không phải ngày công bố BCTC; không suy ra khuyến nghị từ các tỷ số.'))
    return out

def reports(code,root=R.ROOT,asof=None):
    code=R.symbol(code);asof=asof or today();raw=read(Path(root)/'research_pending_index'/f'{code}.json')
    if not raw:return []
    if raw.get('symbol')!=code:raise ValueError('pending index ticker mismatch')
    return [r for r in raw.get('reports',[]) if isinstance(r,dict) and R.source_url(r.get('url')) and (not r.get('date') or r['date']<=asof.isoformat())]

def public_context(code,root=R.ROOT,asof=None):
    code=R.symbol(code);asof=asof or today();r=read(Path(root)/'research_public_context'/f'{code}.json')
    if not r:return []
    if r.get('symbol')!=code:raise ValueError('context ticker mismatch')
    return [x for x in r.get('items',[]) if x.get('type') in ('reported','forecast','risk') and R.source_url(x.get('url')) and x.get('date','9999')<=asof.isoformat() and R.clean(x.get('text'))]

def build_index(archive,root=R.ROOT):
    """Only report metadata, no raw excerpts, no approvals or targets. Additive per ticker."""
    root=Path(root);codes=universe(root);by={}
    if not isinstance(archive,list) or len(archive)>20000:raise ValueError('bad archive')
    for r in archive:
        if not isinstance(r,dict):continue
        code=r.get('symbol');url=R.source_url(r.get('url'));broker=R.clean(r.get('broker'));title=R.clean(r.get('title'))
        if code not in codes or not url or not broker or not title:continue
        stamp=r.get('report_date')
        try:stamp=date.fromisoformat(stamp).isoformat() if stamp else None
        except (ValueError,TypeError):stamp=None
        # A report's headline may contain a price target or rating; explicitly label as headline only.
        item=dict(url=url,broker=broker[:60],title=title[:240],date=stamp,quality=r.get('quality') if r.get('quality') in ('candidate','metadata_only','quarantined') else 'unknown')
        by.setdefault(code,{})[(broker.casefold(),url)]=item
    for code,items in by.items():
        p=root/'research_pending_index'/f'{code}.json';prior=reports(code,root,date.max)
        merged={(r['broker'].casefold(),r['url']):r for r in prior};merged.update(items)
        rows=sorted(merged.values(),key=lambda r:(r.get('date') or '',r['broker'],r['url']),reverse=True)[:100]
        data=dict(symbol=code,reports=rows)
        if read(p)!=data:atomic_json(p,data)
    return len(by)

def legacy_note(code,root=R.ROOT):
    root=Path(root);code=R.symbol(code)
    p=root/'stock_research'/f'{code}.json'
    if 'legacy_note' in read(p).get('withdrawn_sections',[]):return ''
    live=root/'nhan_dinh_ma'/f'{code}.md'
    if live.exists():return R.archived_note(code,root)
    return R.archived_note(code,root/'research_baseline_v30551')

def render_context(code,notes,groups,root=R.ROOT):
    import streamlit as st
    # Keep original user-written notes visible, verbatim, not reclassified as reviewed research.
    note=legacy_note(code,root)
    if note:
        with st.container(border=True):
            st.markdown('**Nhận định đầu tư riêng trước đây · '+code+'**')
            st.caption('Ghi chú nội bộ lưu trữ; chưa xác minh lại, không phải nhận định hiện tại.')
            st.text(note)
    elif not notes.get('thesis'):st.caption('Chưa có ghi chú riêng lưu trữ cho mã này.')
    items=public_context(code,root)
    if items:
        with st.container(border=True):
            st.markdown('**Nghiên cứu riêng doanh nghiệp · thông tin công khai**')
            st.caption('Đã đối chiếu trang nguồn công khai; chưa phải hồ sơ được quản trị viên duyệt xuất bản.')
            for x in items:
                label={'reported':'Số liệu đã được báo cáo','forecast':'Dự phóng CTCK','risk':'Rủi ro theo nguồn'}[x['type']]
                st.text(label+' · '+x['text'])
                st.caption(x['source']+' · '+x['date']);st.link_button('Xem nguồn · '+label+' · '+x['date'],x['url'])
    if not notes.get('thesis') or not notes.get('risks'):
        with st.container(border=True):
            st.markdown('**Dữ kiện FA riêng doanh nghiệp · '+code+'**')
            blocks=facts(code,root)
            if not blocks:st.caption('Chưa có số liệu FA có thể dùng trong kho; không nội suy từ mã cùng ngành.')
            for b in blocks:
                st.markdown('**'+b['label']+'**')
                st.text(' · '.join(k+': '+f'{v:,.2f}'.rstrip('0').rstrip('.').translate(str.maketrans(',.','.,')) for k,v in b['values'].items()))
                st.caption(b['period']+' · '+b['source']+' · '+b['caution'])
            own=[r for r in R.drivers(code,groups,root) if r.get('Phạm vi')==code]
            if own:
                st.markdown('**Yếu tố riêng cần kiểm chứng**')
                for r in own:st.text(r['Nội dung'])
                st.caption('Ghi chú nội bộ theo mã, chưa xác minh; không dùng như luận điểm đã duyệt.')
    rows=reports(code,root)
    with st.expander(f'Báo cáo CTCK chờ kiểm chứng · {len(rows)}',expanded=bool(rows) and not bool(notes.get('thesis'))):
        if not rows:st.caption('Chưa có báo cáo trong chỉ mục thu thập.')
        for r in rows[:12]:
            st.text(r['broker']+' · '+(r.get('date') or 'Ngày chưa xác nhận')+' · '+r['title'])
            st.caption('Tiêu đề từ nguồn, chưa duyệt nội dung/giá mục tiêu.');st.link_button('Mở nguồn · '+r['broker']+' · '+r['title'][:65],r['url'])
        if len(rows)>12:st.caption(f'Còn {len(rows)-12} báo cáo trong kho; xem Research Data Center.')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--root',type=Path,default=R.ROOT);a=p.parse_args()
    if a.archive.stat().st_size>100_000_000:raise ValueError('oversize archive')
    print('Indexed symbols:',build_index(json.loads(a.archive.read_text(encoding='utf-8-sig')),a.root))
