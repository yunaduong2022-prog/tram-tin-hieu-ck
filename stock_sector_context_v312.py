"""Company seasonality from as-of quarterly source; qualitative sector checklist only."""
from datetime import date
from statistics import median
from stock_foundation_v310 import number,fmt_vn

def seasonality(rows,asof):
    by={};duplicates=set()
    for r in rows:
        try:
            y,q=map(int,r['period'].split('-Q'));pub=date.fromisoformat(r['published'][:10]);end=date(y,q*3,(31,30,30,31)[q-1])
        except (ValueError,TypeError,KeyError,IndexError):continue
        if y>=asof.year or not end<=pub<=asof:continue
        k=(y,q);v=number(r.get('parent_profit_vnd'))
        if k in by and by[k]!=v:duplicates.add(k)
        by[k]=v
    out=[]
    # A year with a loss quarter is excluded from share analysis (ratios can mislead).
    for y in range(asof.year-5,asof.year):
        keys=[(y,q) for q in range(1,5)];v=[by.get(k) for k in keys]
        if any(k in duplicates for k in keys) or any(x is None or x<0 for x in v) or sum(v)<=0:continue
        out.append(dict(year=y,h2=100*(v[2]+v[3])/sum(v),q4=100*v[3]/sum(v),peak=max(range(4),key=v.__getitem__)+1))
    return out

KCN={'IDC','KBC','SZC','SIP','NTC','LHG','D2D','MH3','SZL','TIP','BCM','VGC'}

def render_sector_context(st,code,sector,rows,asof):
    data=seasonality(rows,asof)
    if not data and code not in KCN:return
    with st.expander('Bối cảnh ngành & tính mùa vụ',expanded=True):
        if data:
            st.dataframe([{'Năm':x['year'],'LNST mẹ H2/cả năm':fmt_vn(x['h2'],1)+'%','LNST mẹ Q4/cả năm':fmt_vn(x['q4'],1)+'%','Quý cao nhất':'Q'+str(x['peak'])} for x in data],hide_index=True,use_container_width=True)
        if len(data)>=3:
            h2=median(x['h2'] for x in data);q4=median(x['q4'] for x in data)
            st.caption(f'Trung vị {len(data)} năm đủ dữ liệu: H2 {fmt_vn(h2,1)}%, Q4 {fmt_vn(q4,1)}%. Không ngoại suy lợi nhuận quý tới.')
        else:st.caption(f'Chỉ có {len(data)} năm đủ điều kiện trong 5 năm gần nhất; chưa đủ 3 năm để nhận định mùa vụ.')
        st.caption('Vietcap · LNST công ty mẹ, quý riêng đã công bố đến '+asof.strftime('%d/%m/%Y')+'; loại năm thiếu quý, có quý lỗ hoặc tổng không dương. Chưa đối chiếu BCTC gốc.')
        if code in KCN:
            st.markdown('**Bất động sản khu công nghiệp · yếu tố cần theo dõi**')
            st.write('Doanh thu/lợi nhuận có thể biến động theo tiến độ bàn giao, phương pháp hạch toán và nền so sánh. Theo dõi quỹ đất, hợp đồng thuê, FDI, pháp lý và tỷ lệ lấp đầy.')
            st.write('Nếu lãi suất tăng: tiền gửi có thể tăng thu nhập lãi, nhưng nợ vay và chi phí dự án cũng có thể tăng; khách thuê có thể trì hoãn mở rộng. Cần đối chiếu tiền gửi, nợ vay, kỳ hạn và chi phí lãi thực tế của từng doanh nghiệp.')
            st.caption('Khung phân tích định tính, không phải xác nhận lãi suất hiện tại hoặc dự báo riêng của doanh nghiệp.')
