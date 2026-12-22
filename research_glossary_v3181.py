"""Presentation-only Vietnamese glossary for stock research."""
TERMS = {
    'summary': [('BCTC','Báo cáo tài chính'),('LNST mẹ','Lợi nhuận sau thuế thuộc cổ đông công ty mẹ'),('CFO','Dòng tiền thuần từ hoạt động kinh doanh'),('CTCK','Công ty chứng khoán'),('TTM','12 tháng gần nhất'),('YoY','So với cùng kỳ năm trước')],
    'business': [('KCN','Khu công nghiệp'),('ĐHĐCĐ','Đại hội đồng cổ đông'),('CNC','Công nghệ cao'),('ha','Hecta (10.000 m²)')],
    'financial': [('LNST','Lợi nhuận sau thuế'),('LNTT','Lợi nhuận trước thuế'),('LN gộp','Doanh thu thuần trừ giá vốn'),('LN thuần HĐKD','Lợi nhuận thuần từ hoạt động kinh doanh'),('YoY','So với cùng kỳ năm trước'),('QoQ','So với quý trước'),('TTM','12 tháng gần nhất'),('YTD','Lũy kế từ đầu năm')],
    'cash': [('CFO','Dòng tiền thuần từ hoạt động kinh doanh'),('LNST hợp nhất','Lợi nhuận sau thuế của toàn bộ tập đoàn hợp nhất'),('CFO/LNST','Tỷ lệ dòng tiền kinh doanh trên lợi nhuận sau thuế'),('9T','9 tháng đầu năm'),('Thanh toán hiện hành','Tài sản ngắn hạn chia nợ ngắn hạn')],
    'valuation': [('P/E','Giá cổ phiếu chia EPS'),('P/B','Giá cổ phiếu chia BVPS'),('EPS','Lợi nhuận trên mỗi cổ phiếu'),('BVPS','Giá trị sổ sách trên mỗi cổ phiếu'),('ROE','Tỷ suất lợi nhuận trên vốn chủ sở hữu'),('ROA','Tỷ suất lợi nhuận trên tổng tài sản'),('TTM','12 tháng gần nhất'),('TB','Trung bình'),('P10–P90','Các mốc 10% đến 90% của mẫu đã sắp xếp'),('P50','Trung vị'),('SD','Độ lệch chuẩn'),('đpt','Điểm phần trăm')],
    'flow': [('NN','Nhà đầu tư nước ngoài'),('Mua/bán ròng','Giá trị mua trừ giá trị bán'),('CP','Cổ phiếu'),('Lũy kế','Tổng trong khoảng thời gian đang xét')],
    'broker': [('CTCK','Công ty chứng khoán'),('F','Dự phóng (ví dụ 2027F là dự phóng năm 2027)'),('LNST','Lợi nhuận sau thuế'),('Chênh thị giá','Chênh lệch giá mục tiêu so với giá tham chiếu; không phải lợi nhuận cam kết')],
    'score': [('FA','Phân tích cơ bản'),('TA','Phân tích kỹ thuật'),('EOD','Dữ liệu cuối phiên')],
    'technical': [('MA','Đường trung bình động'),('Vol/MA10','Khối lượng so với trung bình 10 nến'),('RS','Sức mạnh tương đối so với chỉ số tham chiếu'),('RSI','Chỉ số sức mạnh tương đối của biến động giá'),('Ichimoku','Hệ thống chỉ báo xu hướng và vùng hỗ trợ/kháng cự'),('ATR','Biên độ biến động thực trung bình'),('MACD','Chỉ báo hội tụ/phân kỳ trung bình động'),('D/W/M','Ngày/tuần/tháng')],
    'backtest': [('Backtest','Kiểm thử chiến lược trên dữ liệu quá khứ'),('PF','Tổng lãi gộp chia tổng lỗ gộp tuyệt đối'),('Drawdown','Mức sụt giảm từ đỉnh vốn'),('Win rate','Tỷ lệ giao dịch có lãi')],
    'news': [('RSS','Luồng tin do trang báo cung cấp'),('HOSE','Sở Giao dịch Chứng khoán TP.HCM'),('CBTT','Công bố thông tin'),('Free-float','Tỷ lệ cổ phiếu tự do chuyển nhượng')],
    'risk': [('FA','Phân tích cơ bản'),('P/E TTM','Giá cổ phiếu chia EPS 12 tháng gần nhất')],
}
def caption_text(group):
    return ' · '.join('**'+term+':** '+desc for term,desc in TERMS[group])
def show_glossary(st,group):
    if group == 'technical' and hasattr(st,'expander'):
        with st.expander('Giải thích thuật ngữ kỹ thuật',expanded=False):
            st.caption('**Giải thích thuật ngữ:** '+caption_text(group))
    else:
        st.caption('**Giải thích thuật ngữ:** '+caption_text(group))
