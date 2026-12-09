"""Read-only sector facts. Never modifies FA or technical calculations."""
from __future__ import annotations
from datetime import date
from pathlib import Path
import research_data_v301 as R
from ma_bds_subsectors import SUBSECTORS

# The classification is the existing research/watchlist taxonomy, not exchange classification.
TOPICS = {
 'Nhà ở – đô thị': 'Người mua trả tiền trước; tồn kho theo dự án; presales; pháp lý; tiến độ mở bán/bàn giao; quỹ đất; trái phiếu; dòng tiền; nợ vay',
 'Khu công nghiệp': 'Diện tích thương phẩm; tỷ lệ lấp đầy; giá thuê; FDI; pháp lý đất; tiến độ giải phóng mặt bằng; nợ vay',
 'Thương mại – bán lẻ': 'Tỷ lệ lấp đầy; NOI; giá thuê; lượng khách; diện tích cho thuê; đặt cọc; chi phí vận hành; tiến độ dự án; dòng tiền',
 'Dịch vụ – môi giới': 'Doanh số môi giới; giao dịch; phải thu; pháp lý dự án phân phối; dòng tiền',
 'Đa ngành – kết hợp': 'Cơ cấu doanh thu theo mảng; giao dịch liên quan; tiến độ dự án; nợ vay; dòng tiền',
 'Ngân hàng': 'NIM; CASA; tín dụng; NPL; nợ nhóm 2; LLR; CAR; thu nhập ngoài lãi',
 'Chứng khoán': 'Thị phần; margin; margin/VCSH; tự doanh; FVTPL; chi phí vốn; vốn khả dụng',
 'Thép': 'Sản lượng; giá bán; nguyên liệu; công suất; tồn kho; biên lợi nhuận; nợ vay',
 'Bán lẻ': 'SSSG; số cửa hàng; doanh thu/cửa hàng; tồn kho; biên lợi nhuận; dòng tiền',
 'Công nghệ': 'Backlog; hợp đồng ký mới; doanh thu nước ngoài; biên lợi nhuận; nhân sự; AI',
 'Xây dựng': 'Backlog; phải thu; tiến độ thi công; dòng tiền; nợ vay',
 'Dầu khí': 'Giá dầu; backlog; giá thuê giàn; công suất; tiến độ dự án; chi phí',
 'Điện': 'Sản lượng; công suất; giá bán; PPA; nhiên liệu; thủy văn',
 'Thủy sản': 'Đơn hàng; giá bán; thị trường xuất khẩu; thuế quan; nguyên liệu',
 'May mặc': 'Đơn hàng; công suất; tỷ giá; nguyên liệu; biên lợi nhuận',
 'Cảng biển': 'Sản lượng; công suất cảng; giá dịch vụ; đầu tư mở rộng; chi phí',
 'Vận tải biển hàng hóa': 'Giá cước; công suất đội tàu; hợp đồng; nhiên liệu; nợ vay',
 'Bảo hiểm': 'Doanh thu phí; tỷ lệ bồi thường; combined ratio; danh mục đầu tư',
 'Phân bón': 'Giá bán; sản lượng; khí đầu vào; công suất; biên lợi nhuận',
 'Cao su': 'Sản lượng; giá cao su; chuyển đổi đất; chi phí; dòng tiền',
}

def group_for(code, groups):
    code=R.symbol(code)
    for label,codes in SUBSECTORS.items():
        if code in codes: return label
    found=[g for g,codes in groups.items() if g not in R.EXCLUDED and code in codes]
    return found[0] if len(found)==1 and found[0] in TOPICS else 'Đa ngành / chưa xác định'

def fmt(n,d=1):
    return '—' if n is None else f'{n:,.{d}f}'.translate(str.maketrans(',.','.,'))

def delta(current,prior):
    if current is None or prior is None or prior<=0: return None
    return (current/prior-1)*100

def change_text(current,prev,year):
    out=[]
    for label,base in [('QoQ',prev),('YoY',year)]:
        n=delta(current,base)
        out.append(f'{label}: {"+" if n>=0 else ""}{fmt(n)}%' if n is not None else f'{label}: chưa đủ cơ sở')
    return ' · '.join(out)

# Specialty rows are used only with explicit periods, units and provenance.
def sector_facts(code,groups,root=R.ROOT,asof=None):
    code=R.symbol(code); asof=asof or date.today(); group=group_for(code,groups)
    out=[]
    def add(title,text,source,period):
        out.append(dict(title=title,text=text,source=source,period=period))
    def num(r,k): return R.number(r.get(k))
    def dated(stamp):
        try: return date.fromisoformat(str(stamp)[:10])<=asof
        except ValueError: return False
    r=R.row_for(root,'bds_fa_inputs.csv',code)
    if r and group in SUBSECTORS and r.get('Kỳ nguồn')=='Q3/2026' and dated(r.get('Ngày cập nhật nguồn')):
        source=R.clean(r.get('Nguồn HTK và MNTTT Q3/2026'))
        period='Q3/2026'
        asset=num(r,'Tổng tài sản Q3 (tỷ)')
        for title,keys,why in [
            ('Người mua trả tiền trước ngắn hạn',('Người mua trả tiền trước NH Q3/2026 (tỷ)','Người mua trả tiền trước NH Q2/2026 (tỷ)','Người mua trả tiền trước NH Q3/2025 (tỷ)'), 'Phản ánh khoản ứng trước đã ghi nhận; không đồng nhất với presales hay doanh thu chắc chắn. Cần đối chiếu dự án, điều kiện bàn giao và khoản ứng trước dài hạn.'),
            ('Hàng tồn kho ròng',('HTK ròng Q3 (tỷ)','HTK ròng Q2/2026 (tỷ)','HTK ròng Q3/2025 (tỷ)'), 'Cần xem cơ cấu từng dự án, pháp lý, tiến độ xây dựng và khả năng thu hồi vốn; tăng tồn kho không mặc nhiên là xấu.')]:
            cur,prev,yr=(num(r,k) for k in keys)
            if source and cur is not None and cur>=0:
                prev=prev if prev is not None and prev>=0 else None; yr=yr if yr is not None and yr>=0 else None
                s=f'{fmt(cur)} tỷ đồng · {change_text(cur,prev,yr)}.'
                if title=='Hàng tồn kho ròng' and asset is not None and asset>0: s+=f' Chiếm {fmt(cur/asset*100)}% tổng tài sản.'
                if group=='Thương mại – bán lẻ': why+=' Với mô hình cho thuê, đây không phải chỉ tiêu cốt lõi thay cho tỷ lệ lấp đầy và NOI.'
                add(title,s+' '+why,source,period)
        debt,eq,short,long=(num(r,k) for k in ('Nợ vay/VCSH (lần)','VCSH Q3 (tỷ)','Nợ vay NH Q3 (tỷ)','Nợ vay DH Q3 (tỷ)'))
        ds=R.clean(r.get('Nguồn nợ vay') or r.get('Nguồn tính ZIP') or r.get('Nguồn'))
        if debt is not None and debt>=0 and ds:
            s=f'Nợ vay/VCSH {fmt(debt,2)} lần.'
            if all(x is not None and x>=0 for x in (short,long)) and eq is not None and eq>0 and abs((short+long)/eq-debt)<0.02:
                s+=f' Nợ vay ngắn hạn {fmt(short)} tỷ, dài hạn {fmt(long)} tỷ; VCSH {fmt(eq)} tỷ.'
            add('Đòn bẩy tài chính',s+' Cần đối chiếu lịch đáo hạn, tiền có thể sử dụng và dòng tiền trả nợ; không kết luận an toàn chỉ từ tỷ lệ này.',ds,period)
        cfo=num(r,'CFO TTM'); cs=R.clean(r.get('Nguồn tính ZIP') or r.get('Nguồn TTM bổ sung') or r.get('Nguồn'))
        if cfo is not None and cs and 'tỷ đồng' in R.clean(r.get('Đơn vị CFO')):
            add('Dòng tiền hoạt động kinh doanh',f'CFO TTM {fmt(cfo)} tỷ đồng. '+('Dòng tiền âm; cần đối chiếu biến động vốn lưu động và tiến độ dự án.' if cfo<0 else 'Dòng tiền dương; cần kiểm tra tính lặp lại và nghĩa vụ trả nợ.'),cs,'TTM đến Q3/2026')
    # Reuse current adapters, preserving source block rather than merging mismatched periods.
    for b in R.financial_blocks(code,root):
        if not b['period'] or not dated(b['updated']): continue
        if b['file']=='bds_fa_inputs.csv': continue
        if b['file']=='bank_fa_inputs.csv':
            br=R.row_for(root,b['file'],code,'symbol')
            if str(br.get('reviewed','')).lower()!='yes' or not b['source']: continue
        allow={'NIM (%)','CASA (%)','NPL (%)','LLR (%)','ROE (%)','Margin/VCSH (%)','Dư nợ margin (tỷ)','Tỷ lệ vốn khả dụng (%)','Tăng trưởng DT TTM (%)','Tăng trưởng LNST TTM (%)','Biên LN gộp (%)','Biên EBITDA hoạt động (%)','Nợ ròng/EBITDA (lần)','Khả năng trả lãi (lần)','Thanh toán hiện hành (lần)','Tăng trưởng DT (%)','Tăng trưởng LN (%)'}
        vals=[f'{k}: {fmt(v,2)}' for k,v in b['values'].items() if k in allow]
        if vals: add('Chỉ tiêu tài chính theo ngành',' · '.join(vals)+'. Đọc theo định nghĩa và kỳ của nguồn; không tự suy diễn nguyên nhân.',b['source'] or b['file'],b['period'])
    return group,out

# Titles are only descriptive tags; original approved evidence is preserved verbatim.
TITLE_RULES=[('pháp lý','Pháp lý và tiến độ dự án'),('shophouse','Tiến độ dự án và mở bán'),('dòng tiền','Chất lượng dòng tiền'),('thanh lý','Lợi nhuận bất thường'),('thu nhập tài chính','Cơ cấu lợi nhuận'),('biên noi','Chi phí và hiệu quả vận hành'),('lấp đầy','Hiệu suất khai thác và tài chính'),('cho thuê','Hoạt động cho thuê'),('hợp đồng','Đơn hàng và hợp đồng'),('margin','Cho vay ký quỹ và thanh khoản'),('chi phí tín dụng','Chi phí tín dụng'),('than luyện cốc','Chi phí nguyên liệu'),('lnst','Triển vọng lợi nhuận'),('lntt','Kết quả kinh doanh'),('roe','Khả năng sinh lời')]
def title_for(item):
    if item.get('title'): return item['title']
    s=item['text'].casefold()
    return next((v for k,v in TITLE_RULES if k in s),'Nhận định từ báo cáo')

def source_summary(notes,facts=(),extra=()):
    names=set(extra)
    for k in ('thesis','risks','catalysts'):
        names.update(x['source'].split(' · ')[0] for x in notes.get(k,[]) if x.get('source'))
    if facts: names.add('Kho FA MIN Trading (chi tiết tại Sự kiện & nguồn)')
    return 'Nguồn tổng hợp: '+('; '.join(sorted(names)) if names else 'chưa có nguồn phù hợp')+'.'

def render_sector(code,groups,notes,drivers=()):
    import streamlit as st
    group,facts=sector_facts(code,groups)
    st.caption('Nhóm phân tích: '+group+' · Số liệu trong kho FA, nhận định báo cáo và yếu tố cần kiểm chứng được tách riêng.')
    for col,key,label in zip(st.columns(2),('thesis','risks'),('🟢 Luận điểm đầu tư','🔴 Rủi ro cần theo dõi')):
        with col:
            with st.container(border=True):
                st.markdown('**'+label+'**')
                for i,r in enumerate(sorted(notes.get(key,[]),key=lambda x:x['date'],reverse=True),1):
                    st.markdown(f'**{i:02d} · {title_for(r)}**')
                    st.text(r['text'])
                if not notes.get(key): st.caption('Chưa có nhận định doanh nghiệp đã duyệt nguồn.')
    st.markdown('**Phân tích chỉ tiêu trọng yếu theo ngành**')
    for x in facts:
        st.markdown('**'+x['title']+' · '+x['period']+'**')
        st.text(x['text'])
    if not facts: st.caption('Chưa có chỉ tiêu chuyên ngành đủ kỳ và nguồn trong kho.')
    with st.expander('Các yếu tố cần bổ sung hoặc xác minh'):
        st.text(TOPICS.get(group,'Cơ cấu kinh doanh, tăng trưởng, dòng tiền, đòn bẩy, rủi ro ngành và định giá.'))
        st.caption('Danh sách theo dõi, không phải khẳng định doanh nghiệp có vấn đề. Chưa có nguồn dự án thì không kết luận pháp lý, tiến độ hay doanh số mở bán.')
    if notes.get('catalysts'):
        with st.expander('Sự kiện và chất xúc tác đã ghi nhận'):
            for x in notes['catalysts']: st.text(x['text'])
    if drivers:
        with st.expander('Ghi chú ngành nội bộ (tham khảo)'):
            for x in drivers: st.text(x.get('Nội dung',''))
    return source_summary(notes,facts,tuple(x.get('Nguồn') or 'Ghi chú nội bộ chưa xác minh' for x in drivers))
