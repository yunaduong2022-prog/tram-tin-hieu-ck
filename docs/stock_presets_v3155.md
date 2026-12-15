# MIN Trading V3.1.5.5 — Research presets & data audit

## Thống kê giao dịch

- Năm cấu hình nhanh: toàn bộ rổ, cổ phiếu dẫn dắt (≥5.000 tỷ, GTGD TB20 ≥20 tỷ, tổng hợp), trading ngắn hạn (≥2.000 tỷ, ≥10 tỷ, bứt phá), xu hướng trung hạn (≥5.000 tỷ, ≥20 tỷ, dẫn dắt), Bluechip thanh khoản cao (≥10.000 tỷ, ≥50 tỷ, tổng hợp). Tất cả là cấu hình nghiên cứu, không phải khuyến nghị. Chọn rồi bấm Áp dụng; đặt lại ngành, sàn, phạm vi và chế độ xem về mặc định để tránh sót điều kiện cũ. Tùy chỉnh bằng bộ lọc hiện có.
- Lưu bộ lọc: ghi lựa chọn vào query param `min3155_filter` của URL, không ghi thông tin cá nhân, Watchlist, thông tin tài khoản, file nguồn hay bí mật. Ctrl+D để lưu trang vào bookmark của trình duyệt. Có thể lưu nhiều bookmark với tên riêng. Khi mở lại URL, phục hồi lựa chọn một lần và mở Thống kê giao dịch; sửa bộ lọc không tự sửa bookmark cũ. Cấu hình thuộc URL, không phải lưu tài khoản xuyên thiết bị. Nếu ngành/sàn đã không còn trong dữ liệu, quay về Tất cả; bộ lọc phiên hiện tại vẫn theo danh mục đang có. Tùy chọn loại snapshot không loại mã thiếu vốn hóa khi không đặt ngưỡng vốn hóa; khi đặt ngưỡng, mã thiếu luôn bị loại như V3.1.5.4.
- Mã CK trong bảng xếp hạng là liên kết đến phân tích ở tab mới; tab gốc giữ nguyên bộ lọc. URL chỉ chấp nhận mã 3 ký tự hợp lệ thuộc rổ đang nghiên cứu. Không mở tab tự động. Nếu trình duyệt chặn link, dùng Chi tiết theo mã / Mở phân tích cổ phiếu như cũ.
- Tăng tương phản màu tăng/giảm trong bảng xếp hạng theo theme, không đổi màu trần/sàn/tham chiếu; rút gọn tiêu đề GTGD TB20* (tỷ) là ước tính. Không thay đổi thuật toán điểm, dữ liệu đầu vào, FA/TA/backtest, thứ hạng hay bộ lọc cũ.
- Loại vốn hóa snapshot là tùy chọn, mặc định tắt. Vốn hóa tính theo SLCP tham chiếu vẫn là ước tính, không xác minh SLCP cùng phiên. Không dùng cho nghiên cứu lịch sử.

## Độ phủ Stock Master

- Xuất CSV trong Nguồn dữ liệu, độ phủ & phương pháp xếp hạng. File gồm toàn bộ rổ nghiên cứu trước lọc, nguồn/ngày sàn, nguồn/ngày vốn hóa, SLCP tham chiếu và cột Cần rà soát. Không tự gán dữ liệu thiếu hoặc xung đột. Không sửa dữ liệu gốc.
- Chưa có danh mục vendor mới để bổ sung 133 mã thiếu vốn hóa, 169 mã thiếu ngành, 115 mã thiếu sàn theo ảnh EOD 15/12/2026. Số này có thể thay đổi mỗi phiên. Công cụ `stock_catalog_v3153.py` hiện có chỉ được chạy trên thiết bị Windows đã đăng ký và được cấp quyền Vnstock; không gọi vendor trong CI hoặc Streamlit. Khi có dữ liệu đã xác minh, cập nhật nguồn chuẩn hiện có (data/stock_catalog_v3153, data/xep_hang_nganh.csv, data/shares_outstanding.csv...) qua quy trình dữ liệu riêng có kiểm tra ngày/đơn vị. Không ghi đè snapshot chưa xác minh.

## Validation

- Source nền là bản tái dựng V3.1.5.4 từ các gói trước, bộ cài kiểm tra các anchor trước khi ghi. GitHub main thực tế phải khớp mới chạy.
- Unit tests không cần thư viện bên ngoài; runtime AppTest + Chromium sandbox smoke chạy qua CI. Không khẳng định đã kiểm thử Streamlit Cloud. Local Chromium bị policy chặn truy cập URL, local Streamlit chưa cài được. Không merge nếu workflow mới hoặc check hồi quy không SUCCESS.
