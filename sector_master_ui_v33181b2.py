"""Separate catalog observation and EOD dates. No scoring or finance calculation edits."""
from pathlib import Path
import datetime as dt
import pandas as pd
import sector_master_v33181b2 as M
import sector_universe_v33181 as U
from sector_mapping_audit_v33181b24 import coverage
from sector_public_http_v33181b2 import ICT
ROOT=Path(__file__).resolve().parent/'data'

def load():
    return M.latest(ROOT,dt.datetime.now(ICT).date())

def master_note(st,asof,code=None):
    try:doc=load()
    except (OSError,ValueError,TypeError,KeyError):st.caption('Danh mục SSI/Vietcap chưa đọc được; giữ rổ cũ.');return False
    if doc is None:return False
    s=M.summary(doc)
    if code:
        r=next((r for r in doc['rows'] if r['symbol']==str(code).strip().upper()),None)
        if not r:st.caption('Danh mục SSI/Vietcap: mã chưa có trong snapshot hiện tại; không suy diễn hủy niêm yết.');return True
        st.caption(f"Danh mục quan sát {doc['observed_date']}: {r['parent']} · {r['child']} · Sàn {r['exchange']} · ICB: {' / '.join(x[2] for x in r['icb']) or '—'}. Điểm sức mạnh vẫn dùng rổ cũ.")
    else:
        h=coverage(doc['rows'])['HOSE']
        st.caption(f"Danh mục SSI/Vietcap {doc['observed_date']}: HOSE {h['min_mapped']}/{h['total']} mã đã ánh xạ MIN · Toàn bộ 3 sàn {s['min_mapped']}/{s['total']} mã. Chưa dùng để tính điểm ngành.")
    return True

def render_master(st,raw,asof):
    try:doc=load()
    except (OSError,ValueError,TypeError,KeyError):st.warning('Snapshot SSI/Vietcap không hợp lệ. Giữ danh mục kiểm tra cũ.');return False
    if doc is None:return False
    s=M.summary(doc);rows=doc['rows'];d=U.day(asof);obs,priced=U.raw_symbols(raw,d) if d else (set(),set())
    with st.expander('Danh mục ngành động SSI / Vietcap · Kiểm tra độ phủ',expanded=False):
        st.caption(f"Danh mục quan sát {doc['observed_at']} · Giá EOD đối chiếu {asof} · Hai thời điểm độc lập; không dùng snapshot mới để tính lịch sử. Không xác nhận trạng thái niêm yết.")
        a,b,c,e=st.columns(4);a.metric('Mã cổ phiếu',s['total']);b.metric('Có ICB nguồn',s['icb_matched']);c.metric('Đã ánh xạ MIN',s['min_mapped']);e.metric('Có EOD đúng ngày',sum(r['symbol'] in priced for r in rows))
        st.caption('Không lọc vốn hóa hoặc thanh khoản. Rổ tính sức mạnh hiện hữu chưa thay đổi.')
        st.dataframe(pd.DataFrame([{'Sàn':b,'Tổng mã':v['total'],'Có ICB':v['icb_matched'],'Đã ánh xạ MIN':v['min_mapped'],'Chưa ánh xạ':v['unmapped_icb'],'Xung đột':v['icb_conflict'],'Thiếu ICB':v['missing_icb'],'Độ phủ MIN (%)':v['min_mapping_pct']} for b,v in coverage(rows).items()]),hide_index=True,use_container_width=True)
        parents=sorted(set(r['parent'] for r in rows)); p=st.selectbox('Ngành cấp 1',['Toàn bộ',*parents],key='min_b2_parent')
        if p!='Toàn bộ':rows=[r for r in rows if r['parent']==p];child=st.selectbox('Nhóm cấp 2',['Toàn ngành',*sorted(set(r['child'] for r in rows))],key='min_b2_child_'+p);rows=[r for r in rows if child=='Toàn ngành' or r['child']==child]
        board=st.selectbox('Sàn',['HOSE','HNX','UPCOM','Tất cả'],key='min_b2_board');q=st.text_input('Tìm mã',key='min_b2_search').strip().upper();rows=[r for r in rows if (board=='Tất cả' or r['exchange']==board) and q in r['symbol']]
        st.caption(f'{len(rows)} mã trong lựa chọn · Sàn theo quan sát nguồn, không phải trạng thái đang giao dịch.')
        st.dataframe(pd.DataFrame([{'Mã':r['symbol'],'Sàn':r['exchange'],'Ngành cấp 1':r['parent'],'Nhóm cấp 2':r['child'],'ICB nguồn':' / '.join(x[2] for x in r['icb']) or '—','EOD đúng ngày':'Có' if r['symbol'] in priced else '—','Có lịch sử giá':'Có' if r['symbol'] in obs else '—'} for r in rows]),hide_index=True,use_container_width=True)
        if s['min_mapped']<s['total']:st.warning('Một số nhãn ICB chưa ánh xạ sang taxonomy MIN; giữ nguyên mã và nhãn nguồn, không tự đoán.')
    return True
