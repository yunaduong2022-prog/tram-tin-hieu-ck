# MIN Trading V3.0.6.4 — Research Dashboard

- 6 tab dưới biểu đồ: Tổng quan, Tài chính, Luận điểm, Định giá, Dòng tiền, So sánh ngành. Sự kiện và backtest giữ nguyên ở vị trí trên. Dùng `st.tabs` để chuyển tab không làm mất widget; các tab đều được render, không phải lazy loading hay tác vụ nền.
- Tài chính: 4/8/12 quý hoặc 5 năm đã kết thúc; không cộng năm/quý thiếu, không ghép nguồn. TTM và YoY tách doanh thu, LNST mẹ và LNST hợp nhất. Chỉ tính tỷ lệ tăng trưởng khi mẫu số dương. Dữ liệu Vietcap chưa đối chiếu BCTC gốc, nguồn khác giữ riêng. Không sửa dữ liệu gốc hoặc điểm FA/TA.
- Luận điểm: nguyên văn tác giả, trích câu mở đầu, tối đa 4 số liệu cùng ngữ cảnh, ý phân tích, rủi ro, mốc thời gian được nhắc tới, dữ liệu kiểm chứng và cảnh báo phạm vi kỳ so sánh khi thấy từ “giảm nhẹ”. Cảnh báo chỉ gợi ý rà soát, không xác nhận mâu thuẫn, không sửa nội dung. Luận điểm gốc trong expander. Không dùng AI hay tự suy diễn động lực/mốc thời gian. Ngày cập nhật chỉ lấy từ nhận định gốc.
- PNG: giữ exporter MIN hiện hành, thêm số liệu tăng trưởng quý có nguồn rõ; nội dung tác giả giữ riêng, nguồn ghi rõ. Không có dữ liệu thì không tạo số.
- Lịch sử: web chỉ đọc tệp `data/stock_manual_history_v3064/<Mã>/<YYYY-MM-DD>.md`; tác giả chủ động lưu bằng `python archive_research_v3064.py IDC --date YYYY-MM-DD` trước khi cập nhật. Chưa có tệp lịch sử thì ghi rõ. Không sửa/ghi đè nhận định hiện hành hoặc lưu kịch bản nội bộ.
- Định giá: metadata có nhãn nguồn, định giá EOD khi module gốc có dữ liệu; đường P/E P/B Vietcap và SSI riêng, trung vị theo khoảng 3/5 năm (chỉ kỳ có hệ số dương, tối thiểu 4 kỳ; xem số kỳ thực tế), không ngụ ý đủ độ phủ. So sánh trung vị ngành dùng bảng FA sẵn có.
- Dòng tiền doanh nghiệp và giao dịch tách riêng; CFO/LNST hợp nhất cùng cơ sở, mẫu số dương. Giữ callback giao dịch khối ngoại/DNSE.
- Chỉ tiêu ngành bổ sung: sao chép `data/stock_sector_facts_v3064/TEMPLATE.csv` thành `<Mã>.csv`; chỉ nhập chỉ tiêu đúng nhóm `SECTOR_FIELDS` trong `stock_research_dashboard_v3064.py`, giá trị số và đúng đơn vị, kỳ báo cáo, ngày công bố ISO, tên nguồn, URL HTTPS. Không có nguồn thì không hiển thị giá trị. Không thay thế hoặc tự chấm điểm FA, không thu thập trực tuyến. Kiểm tra quyền công bố trước khi commit.

## Kiểm thử và triển khai
Chạy installer từ gói ZIP. Nó chỉ tạo commit và đẩy nhánh validate; không tự merge. Tạo PR; đợi check **MIN Research V3.0.6.4 / Research dashboard and investment thesis validation** SUCCESS, các check bắt buộc khác SUCCESS. Nếu absent/skipped/pending/failure không merge. Sau merge kiểm tra IDC/MBB/SSI/FPT/HPG và ảnh phân tích trực tiếp trên web. Kiểm thử Streamlit/GitHub Actions phải chạy ở repo thực; máy đóng gói không có Streamlit.

## Rollback
Backup chứa file bị sửa và BASE_COMMIT.txt; trước merge chỉ cần đóng PR. Sau merge dùng Revert PR tạo commit mới, không reset cưỡng bức main. Không xóa lịch sử nghiên cứu tác giả.
