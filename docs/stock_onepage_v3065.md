# MIN Trading V3.0.6.5 — One Page Research

- Trên trang Cổ phiếu: giữ biểu đồ kỹ thuật và Backtest, sau đó sáu mục hiển thị liên tục, không dùng tab nghiên cứu.
- 01 Tổng quan; 02 Kết quả kinh doanh và FA ngành; 03 Luận điểm và rủi ro; 04 Định giá và so sánh cùng ngành; 05 Dòng tiền; 06 Sự kiện doanh nghiệp.
- Hiển thị nguyên văn luận điểm trực tiếp, song song với rủi ro và mốc kỳ vọng; chỉ bảng chi tiết/lịch sử/ngữ cảnh số liệu được thu gọn. Không tự sinh nhận định hoặc dữ liệu.
- Giữ lựa chọn kỳ tài chính 4/8/12 quý, theo năm, LNST mẹ/hợp nhất riêng, dữ liệu theo nguồn, ảnh phân tích và lịch sử luận điểm.
- app.py chỉ thay đổi vị trí callback sự kiện; engine.py và module chấm điểm FA không đổi.
- Cập nhật các kiểm thử bố cục cũ mâu thuẫn với yêu cầu mới; không vô hiệu hóa kiểm thử tài chính hoặc scoring. Workflow mới kiểm tra không có tab và đủ sáu mục trên Streamlit AppTest.

## Cài đặt an toàn
Chỉ sử dụng CAP_NHAT_3065.ps1 trong gói này. Bộ cài yêu cầu main sạch và origin đúng, pull fast-forward, tạo backup và worktree validation riêng; kiểm tra checksum source/payload, chạy toàn bộ unittest research trước khi push. Không tự merge hoặc deploy main. Nếu source khác checksum, dừng và lấy ZIP repository mới nhất; không bỏ qua kiểm tra.

Chỉ merge khi MIN Research V3.0.6.5 / One page research layout validation SUCCESS và các check bắt buộc đạt. Sau merge kiểm tra trang IDC, FPT, MBB, SSI và HPG; kiểm tra 4/8/12 quý, ảnh PNG, dòng tiền và sự kiện. Nếu cần rollback, revert PR V3.0.6.5 trên GitHub, không ghi đè dữ liệu mới trên main bằng backup cũ.

## Kiểm thử cục bộ
Nguồn tái dựng từ các gói trước và InstallerFix V3.0.6.4, không phải bản tải trực tiếp của origin/main. 5/5 test V3.0.6.5, 20/20 test V3.0.6.3–4 (có pandas). Toàn bộ 186 test có 4 lỗi GVR/sự kiện đã xuất hiện y hệt trên baseline 181 test; không thay đổi hoặc bỏ qua các test đó. Chưa chạy Streamlit AppTest tại máy chủ do thiếu Streamlit; GitHub Actions phải xác nhận.
