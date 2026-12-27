"""Read-only pilot on the existing research pages. Legacy scoring stays untouched."""
from __future__ import annotations
from pathlib import Path
import pandas as pd
import sector_universe_v33181 as U

def _load(st,raw,asof):
    root=Path(__file__).resolve().parent/'data'
    # Read provider sources on each rerun so changes are not frozen in a watchlist.
    # Price evidence is computed from the same raw frame supplied by the host.
    return U.from_raw(raw,asof,root)

def _frame(rows):
    data=[]
    for r in rows:
        data.append({'Mã':r['symbol'],'Doanh nghiệp':r['name'] or '—','Ngành cấp 1':r['parent'],'Nhóm cấp 2':r['child'],'Sàn (bằng chứng)':r['exchange'],'Sàn snapshot (tham khảo)':r['exchange_snapshot_hint'] or '—','Trạng thái niêm yết':{'active':'Đang giao dịch','suspended':'Tạm ngừng','unknown':'Chưa xác minh'}.get(r['listing_status'],r['listing_status']),'EOD đúng ngày':'Có' if r['price_asof'] else '—','Có lịch sử giá':'Có' if r['price_history'] else '—','Có bản ghi BCTC':'Có' if r['bctc_record'] else '—','Nguồn phân ngành':r['sources'] or '—','Ngày nguồn':r['source_dates'].replace('undated','chưa rõ ngày') or '—','Nhãn gốc':r['source_labels'] or '—','Ngày sàn':r['listing_date'] or '—','Kiểm tra':{'classified':'Đã ánh xạ','snapshot_undated':'Snapshot chưa rõ ngày','child_conflict':'Lệch nhóm cấp 2','missing':'Thiếu nhãn','unmapped':'Nhãn chưa chuẩn hóa','conflict':'Lệch ngành','listing_conflict':'Lệch loại/trạng thái niêm yết'}.get(r['classification'],r['classification'])})
    return pd.DataFrame(data)

def render_compact(st,raw,asof,key):
    from sector_master_ui_v33181b2 import master_note
    if master_note(st,asof):return
    try:
        u=_load(st,raw,asof); s=U.summary(u)
        with st.expander('Độ phủ danh mục ngành động · thử nghiệm',expanded=False):
            st.caption(f"{s['classified']}/{s['total_candidates']} mã ứng viên đã ánh xạ ngành · EOD {s['asof']} · Không lọc vốn hóa/thanh khoản.")
            st.caption(f"Có ngày nguồn: {s['dated_or_mixed_classified']} · Chỉ có snapshot chưa rõ ngày: {s['snapshot_undated_only']}.")
            st.caption('Bảng sức mạnh hiện hữu vẫn tính theo rổ nghiên cứu cũ; chưa dùng rổ động để xếp hạng.')
            st.dataframe(pd.DataFrame([{'Ngành cấp 1':k,'Số mã':v} for k,v in s['parents'].items()]),hide_index=True,use_container_width=True)
            if s['issues']:st.warning('Có nguồn chưa đọc được: '+', '.join(s['issues']))
    except (OSError,ValueError,TypeError,KeyError,ImportError) as e:
        st.caption('Danh mục động chưa đọc được ('+type(e).__name__+'); rổ cũ không thay đổi.')

def render(st,raw,asof):
    from sector_master_ui_v33181b2 import render_master
    if render_master(st,raw,asof):return
    try:u=_load(st,raw,asof); s=U.summary(u)
    except (OSError,ValueError,TypeError,KeyError,ImportError) as e:
        st.warning('Danh mục động chưa đọc được ('+type(e).__name__+').');return
    with st.expander('Danh mục ngành động · cấp 1 / cấp 2 (thử nghiệm)',expanded=False):
        st.caption(f"Ngày giá đối chiếu: {s['asof']} · Danh sách ứng viên từ các nguồn hiện có; chưa chứng minh toàn bộ cổ phiếu đang niêm yết. Không lọc vốn hóa hay thanh khoản.")
        a,b,c,d=st.columns(4)
        a.metric('Mã ứng viên',s['total_candidates']);b.metric('Đã ánh xạ ngành',s['classified']);c.metric('Có giá đúng ngày',s['price_asof']);d.metric('Có bản ghi BCTC',s['bctc_record'])
        st.caption(f"Có ngày nguồn: {s['dated_or_mixed_classified']} · Chỉ có snapshot chưa rõ ngày: {s['snapshot_undated_only']}.")
        parents=U.groups(u); opts=['Toàn bộ danh mục',*parents,'Chưa xác định / chưa chuẩn hóa']
        p=st.selectbox('Ngành cấp 1',opts,key='min33181_parent')
        if p==opts[0]:rows=u['rows']
        elif p==opts[-1]:rows=[r for r in u['rows'] if r['parent'] in (U.UNKNOWN,U.UNMAPPED)]
        else:
            rows=[r for r in u['rows'] if r['parent']==p]
            subs=U.groups(u,p); sub=st.selectbox('Nhóm cấp 2',['Toàn ngành',*subs],key='min33181_child_'+p)
            if sub!='Toàn ngành':rows=[r for r in rows if r['child']==sub]
        ex=st.selectbox('Sàn (tùy chọn)',['Tất cả','HOSE','HNX','UPCOM',U.UNKNOWN],key='min33181_exchange')
        if ex!='Tất cả':rows=[r for r in rows if r['exchange']==ex]
        q=st.text_input('Tìm mã cổ phiếu (tùy chọn)',key='min33181_symbol').strip().upper()
        if q:rows=[r for r in rows if q in r['symbol']]
        st.caption(f"{len(rows)} mã · {sum(r['price_asof'] for r in rows)} có giá đúng ngày · {sum(r['bctc_record'] for r in rows)} có bản ghi BCTC (không phải xác nhận kỳ mới nhất).")
        if rows:st.dataframe(_frame(rows),hide_index=True,use_container_width=True,height=min(540,38*(len(rows)+1)))
        else:st.info('Không có mã phù hợp với lựa chọn hiện tại.')
        if s['classified']<s['total_candidates']:st.warning('Danh mục nguồn chưa phủ hết các mã. Các mã chưa xác minh được ngành vẫn được giữ, không gán ngành theo suy đoán.')
        if st.checkbox('Hiện nguồn và kiểm tra độ phủ',key='min33181_show_sources'):
            st.dataframe(pd.DataFrame([{'Nguồn':k,'Số dòng':v['rows'],'Cột':', '.join(v['columns'])} for k,v in s['inputs'].items()]),hide_index=True,use_container_width=True)
            if s['issues']:st.warning(', '.join(s['issues']))
            st.caption('Sàn chỉ ghi theo bằng chứng có ngày; thông tin chưa xác minh không phải là hủy niêm yết. Nhãn snapshot chưa rõ ngày chỉ dùng tham khảo ở kỳ hiện tại, không chứng minh ngành lịch sử. Sàn snapshot không phải xác nhận niêm yết.')
    st.caption('Các biểu đồ và bảng điểm hiện hữu vẫn sử dụng rổ nghiên cứu cũ; danh mục động chưa thay thế công thức xếp hạng.')

def render_stock(st,raw,asof,code):
    from sector_preview_v33181b28 import configured
    doc = configured(st)
    if doc is not None:
        from sector_preview_ui_v33181b28 import stock
        from nav import goto
        st.caption('Bảng sức mạnh hiện hữu phía trên vẫn theo rổ nghiên cứu cũ; khối B29 bên dưới là xem trước độc lập.')
        return stock(st,doc,raw,asof,code,goto)
    from sector_master_ui_v33181b2 import master_note
    if master_note(st,asof,code):return
    try:u=_load(st,raw,asof); r=next((x for x in u['rows'] if x['symbol']==str(code).strip().upper()),None)
    except (OSError,ValueError,TypeError,KeyError,ImportError):r=None
    if not r:st.caption('Danh mục động: chưa có bằng chứng phân loại mã này.');return
    st.caption(f"Danh mục động (thử nghiệm): {r['parent']} · {r['child']} · Sàn: {r['exchange']} · Nguồn: {r['sources'] or 'chưa xác minh'}.")
    if r['parent'] not in (U.UNKNOWN,U.UNMAPPED):
        members=U.groups(u).get(r['parent'],[]);st.caption(f'{len(members)} mã cùng ngành cấp 1; số liệu sức mạnh phía trên vẫn tính theo rổ cũ.')
