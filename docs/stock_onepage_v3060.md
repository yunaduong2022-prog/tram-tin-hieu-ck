# V3.0.6.0 — One-page Stock Profile / Manual Research
- Bỏ radio không gian phân tích từng mã; biểu đồ, lịch sự kiện và phân tích kỹ thuật giữ nguyên; sau đó là tổng quan, KQKD, luận điểm/rủi ro thủ công, định giá, dòng tiền, so sánh ngành trên cùng trang cuộn.
- Giữ các mục công cụ toàn thị trường ở thanh Cổ phiếu, không thay đổi engine kỹ thuật, Backtest, FA, bộ lọc.
- Không tự hiển thị luận điểm/rủi ro cũ hoặc bản nháp AI. Tất cả dữ liệu cũ giữ nguyên trong repo. Cập nhật thủ công tại data/stock_manual_notes/<MÃ>.md theo README.
- Tắt workflow AI Search và bước AI trả phí tùy chọn trong collector; vẫn thu thập báo cáo thường và sự kiện. Không cần API key.
- Số liệu tự động hiện hữu chỉ hiển thị nếu có dữ liệu; không bổ sung số giả. Chuỗi quý GVR giữ số Q3 đã đối chiếu. Giá mục tiêu chỉ lấy báo cáo đã đối chiếu. Dòng tiền DNSE (có truy cập R2) chỉ chạy khi người dùng bật.
- Xuất PNG nhận định thủ công dùng bộ xuất hiện có, giới hạn độ dài theo bộ xuất; lịch sự kiện vẫn xuất PNG như trước.
- Kiểm thử UI bằng AppTest ở GitHub; không có browser production trong bộ cài.
