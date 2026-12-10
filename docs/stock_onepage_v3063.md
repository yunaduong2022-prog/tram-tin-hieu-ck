# V3.0.6.3 — Financial history & sector comparison

Không sửa engine.py, app.py, bộ tính điểm FA, dữ liệu đầu vào FA, Backtest, hoặc nội dung nhận định Livestream.

## Kho tài chính

`data/financial_history_v3063/quarterly.csv`: chỉ giữ ticker, period_kind, year, quarter, public_date, isa3, isa22, isa20 từ Income Statement.csv. Đơn vị VND, quý riêng, không nội suy. Chỉ hiển thị quý đã kết thúc và có ngày công bố hợp lệ theo tệp; đồ thị 8 quý lịch. Không khẳng định đã kiểm tra BCTC gốc hoặc xác nhận phạm vi hợp nhất. Các dữ liệu BCTC gốc đã duyệt (ví dụ VRE) vẫn giữ và hiển thị riêng.

`valuation.csv`: 4 chuỗi P/E và P/B Vietcap/SSI, không ghép nối, không suy diễn ngày giao dịch; thời điểm hiển thị là kỳ báo cáo. Không dùng cho backtest. `manifest.json` ghi tên và hash archive, hash CSV gốc, số dòng.

Khi có ZIP mới cùng schema, xuất vào thư mục staging rỗng (không tự ghi đè kho):

```powershell
py -3.12 -S -X utf8 import_financial_history_v3063.py "C:\path\financials.zip" "C:\path\financial_staging"
```

Đối chiếu phạm vi mã, kỳ, ngày công bố, quyền sử dụng/phân phối dữ liệu trước khi commit. Không thay thế toàn bộ kho nếu ZIP mới chỉ chứa một nhóm ngành; cần hợp nhất theo mã/kỳ có kiểm chứng, không tự chọn khi xung đột.

## Cập nhật thủ công tổng quan

Tại `data/nhan_dinh_ma/IDC.md` (nguồn chung Livestream), đặt các mục công khai trước kịch bản. Ví dụ cấu trúc, không phải dữ liệu thực tế:

```markdown
## Tổng quan doanh nghiệp
Mô hình kinh doanh, vị thế, mảng doanh thu, dự án.

## Luận điểm đầu tư
Nội dung tác giả.

## Rủi ro
Nội dung tác giả.

## Nguồn tham khảo
Nguồn tác giả.

## Kịch bản nói
Chỉ dành cho Livestream, không hiển thị trên trang cổ phiếu.
```

Không tự động đổi nội dung cũ. Nếu không có phần Tổng quan, dùng mô tả doanh nghiệp đã duyệt nếu có. Không tự viết.

## Giá mục tiêu CTCK

Copy `data/stock_manual_targets_v3063/TEMPLATE.csv` thành `IDC.csv`, nhập mỗi báo cáo một dòng: `broker,date,rating,target_vnd,url`. Ngày ISO YYYY-MM-DD, giá VND/cp, URL HTTPS báo cáo. Chỉ hiển thị trong 180 ngày, bỏ giá không hợp lệ, loại mục tiêu cùng CTCK/ngày có xung đột theo logic snapshot cũ. Bảng thủ công tách biệt nguồn đã đối chiếu; không coi dữ liệu nhập là đã kiểm chứng. Không có giá mục tiêu thực tế mới được thêm tự động.

## So sánh ngành

Cùng phân ngành KCN là danh sách tham khảo (có cả doanh nghiệp đa ngành liên quan); giao với tập đủ cơ sở FA hiện hành. Không mở rộng universe FA. Tổng điểm và trọng số giữ nguyên, kể cả điểm định giá dùng trung vị toàn rổ FA. Trung vị hiển thị là thống kê mô tả theo cột trên tập có dữ liệu, không thay đổi mốc chấm điểm. Màu dựa trên điểm gốc chia điểm tối đa: >=80% xanh, <=30% đỏ; ô thiếu hoặc tiêu chí nhiều thành phần/không ánh xạ duy nhất không tô màu. Bảng chính rút gọn, bảng chi tiết và bảng điểm đầy đủ vẫn mở được; cột mã cố định. Các ngành khác giữ toàn ngành nếu chưa có mapping phân ngành.

Kiểm tra thực tế trên GitHub Actions rồi mới merge. Nghiệm thu IDC, VRE, KDH, SSI, MBB; riêng MBB/GAS nếu thiếu dữ liệu cùng cơ sở phải giữ thông báo thiếu. Xác minh RAM/tốc độ trên Streamlit Cloud, không suy ra từ dung lượng file.
