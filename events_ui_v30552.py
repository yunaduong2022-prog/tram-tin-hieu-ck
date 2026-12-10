"""Compact date timeline. Only receives already-filtered event records."""
from datetime import date
from html import escape
from urllib.parse import quote
import research_data_v301 as R

COLORS={'Cổ tức':'#5bc9a3','ĐHĐCĐ / họp cổ đông':'#d9b66d','Công bố KQKD':'#83aefa','Quyền mua / phát hành':'#bd9bef','Ngày đăng ký cuối cùng':'#a6aeba','Giao dịch không hưởng quyền':'#a6aeba','Dự án':'#d9b66d','Sự kiện khác':'#e58a8a'}

def merge_rows(rows,predicted):
    allrows=[dict(r) for r in rows]
    for r in predicted:
        allrows.append(dict(start=r['date'],end=r['date'],kind='Công bố KQKD',title=f'Dự kiến công bố KQKD Q{r["quarter"]}/{r["year"]}',status='estimated',detail='Trung vị độ trễ công bố cùng quý từ lịch sử đã xác minh.',basis=r['basis'],source='Lịch sử công bố'))
    return sorted(allrows,key=lambda r:(r['start'],r['end'],r['title']))

def link(label,u):
    u=R.source_url(u)
    return f'<a href="{escape(quote(u,safe=":/?&=%#@+-._"),quote=True)}" target="_blank" rel="noopener noreferrer" style="font-size:.76rem;white-space:nowrap">{escape(label)}</a>' if u else ''

def row_html(r):
    day=r['start'].strftime('%d/%m');year=r['start'].year
    dates='' if r['end']==r['start'] else ' · Đến '+r['end'].strftime('%d/%m/%Y')
    status={'confirmed':'Đã công bố','tentative':'Dự kiến theo nguồn','estimated':'Ước tính từ lịch sử'}[r['status']]
    if r.get('basis'):
        links=' · '.join(link(b['date'].strftime('%d/%m/%Y'),b['url']) for b in r['basis'])
    else:links=link(r.get('source','Nguồn'),r.get('url',''))
    published=' · '+r['published'].strftime('%d/%m/%Y') if r.get('published') else ''
    color=COLORS.get(r['kind'],COLORS['Sự kiện khác'])
    return (f'<div style="display:flex;gap:.75rem;align-items:flex-start;padding:.48rem 0;border-top:1px solid rgba(128,145,160,.22)">'
      f'<div style="min-width:3.8rem;padding:.42rem .35rem;border-radius:7px;background:rgba(128,145,160,.13);text-align:center;line-height:1.25"><strong style="font-size:1.05rem">{day}</strong><div style="font-size:.72rem;opacity:.7">{year}</div></div>'
      f'<div style="flex:1;min-width:0;line-height:1.4"><div style="font-size:.72rem;font-weight:600;color:{color}">{escape(r["kind"].upper())}</div><strong style="font-size:1rem;overflow-wrap:anywhere">{escape(r["title"])}</strong>'
      f'<div style="font-size:.88rem;opacity:.86;overflow-wrap:anywhere">{escape(r.get("detail","")+dates)}</div>'
      f'<div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:.3rem;font-size:.78rem"><span style="opacity:.72">{escape(status+published)}</span><span>{links}</span></div></div></div>')

def render_rows(rows,predicted,code=None):
    import streamlit as st
    entries=merge_rows(rows,predicted)
    if not entries:
        st.caption('90 ngày tới · Chưa có lịch sự kiện được xác nhận; doanh nghiệp có thể công bố thêm.')
        st.session_state.pop('min_client_png_events',None)
        return
    st.caption(f'90 ngày tới · {len(entries)} sự kiện · giờ Việt Nam')
    if entries:st.markdown(''.join(row_html(r) for r in entries[:3]),unsafe_allow_html=True)
    else:st.caption('Chưa có lịch sự kiện được xác nhận; doanh nghiệp có thể công bố thêm.')
    if len(entries)>3:
        with st.expander(f'Xem thêm {len(entries)-3} sự kiện'):
            st.markdown(''.join(row_html(r) for r in entries[3:]),unsafe_allow_html=True)
    st.caption('Lịch sự kiện có thể được điều chỉnh theo thông báo mới.'+(' Ngày KQKD ước tính có thể sớm hoặc muộn hơn.' if predicted else ''))
    if code:
        from client_presentation_v30553 import download,event_export_model
        from stock_events_v3055 import today_vn
        download(st,event_export_model(code,R.profile(code)['name'],entries,today_vn()),'events')
