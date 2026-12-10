# MIN Research V3.0.5.6.1 — Research Search & AI Analyst

## Phạm vi
- Giữ nguyên app.py, engine.py, Dual Ichimoku, MA20/50/200, bộ lọc, FA, Backtest, lịch sự kiện và bố cục khách hàng. Thay đổi chỉ ở hai module trình bày nghiên cứu để thêm nguồn công khai GVR đã đối chiếu, cùng dữ liệu GVR, collector mới, docs và tests.
- GVR: giữ nguyên 3 mục nguồn cũ, thêm 8 mục nguồn đã đối chiếu TCBS, ACBS, Vietcap. 7 nhóm luận điểm, 4 nhóm rủi ro; Q3/2026 tăng LNST công ty mẹ 75,9% theo TCBS được bổ sung riêng vào biểu đồ nghiên cứu, không ghi đè lnst_quy.csv hoặc bảng chấm điểm FA. Dữ liệu lịch sử nội bộ vẫn được ghi đúng kỳ. Các dự án ACBS ghi rõ thời điểm tháng 6 và là kế hoạch khi phù hợp.
- Tìm kiếm theo mã và tên doanh nghiệp, truy vấn theo mô hình kinh doanh (lens/sector đang dùng); 4 nhóm truy vấn: BCTC, động lực, dự án/rủi ro và giá mục tiêu. API web search chỉ để phát hiện đường dẫn trích dẫn, giới hạn tên miền; tải tài liệu gốc nếu robots cho phép, kiểm tra mã, ngày, phạm vi, bỏ nguồn chưa đạt. Dùng lại tài liệu scoped có ngày và hash từ collector cũ. Bản nháp AI chỉ dựa trên bằng chứng thu được; không tự xuất bản, không dùng tóm tắt AI làm bằng chứng gốc.
- Mỗi ý có ID bằng chứng, nguồn/URL/ngày, loại nội dung và kỳ; kiểm tra ID, nhóm, độ dài, số lượng và cờ số cần đối chiếu. Cờ số chỉ hỗ trợ người duyệt, không chứng minh số liệu chính xác. Mục tiêu tối đa 8 luận điểm, 5 rủi ro, 1 theo dõi; không áp đặt số lượng tối thiểu.
- Chỉ tiêu giá mục tiêu lấy từ bộ trích xuất báo cáo gốc; mọi dữ liệu vẫn là ứng viên. Phần BCTC mới nhất là truy vấn tìm kiếm, chưa xây dựng bộ đồng bộ BCTC toàn danh mục hay tự động sửa FA.

## Chạy thử (không phát sinh API)
Sau khi CI PASS và merge, Actions -> MIN Research Search and AI Analyst -> Run workflow -> main. `symbols=GVR,FPT,MBB`, `limit=3`, `live=false`, `force=false`. Artifact `research-search-plan-*` có plan.json và audit.json. Chạy không gọi API, không thu thập dữ liệu thật, không xuất bản.

## Chạy tìm kiếm thật (có thể phát sinh phí riêng)
Repository Settings -> Secrets and variables -> Actions. Tạo Repository secret `OPENAI_API_KEY` (không gửi key trong chat, không commit vào code). Tạo Repository variable `OPENAI_RESEARCH_MODEL` với model Responses API hỗ trợ web_search và structured outputs, ví dụ `gpt-6.2-sol` nếu tài khoản API có quyền. Cần billing API riêng; ChatGPT Plus không bao gồm phí API. Tài liệu: https://developers.openai.com/api/docs/guides/tools-web-search ; https://developers.openai.com/api/docs/models/gpt-6.2-sol .
Chạy workflow main với `live=true`, `symbols=GVR,FPT,MBB`, `limit=3`. Tối đa 2 request Responses/ticker, tối đa 5 built-in tool calls/request tìm kiếm, tối đa 6 URL tài liệu/ticker; không retry tự động; dừng khi lỗi quyền/giới hạn API 401/403/429. Không cam kết chi phí bằng giới hạn request (phí token và search tool khác nhau). Kiểm tra Usage/Billing trên API.

## Lịch tự động
Mặc định tắt. Sau nghiệm thu, tự tạo variable `MIN_RESEARCH_SEARCH_AUTO=true` để bật lịch 19:10 Việt Nam hằng ngày. `MIN_RESEARCH_SEARCH_LIMIT=3` (1–8). Không đặt variable này khi chưa đồng ý phát sinh phí định kỳ. Có cache theo lần thử 7 ngày; ưu tiên mã chưa nghiên cứu, mã có báo cáo mới trong nhóm đã nghiên cứu, rồi lần thử lâu nhất. Khi cần kiểm tra mã cụ thể dùng `force=true` (chỉ áp dụng khi nhập symbols). Một vòng 495 mã cần khoảng 62 ngày nếu 8 mã/ngày, không bảo đảm bao phủ hết ngay. Không chạy nghiên cứu khi mở Streamlit.

## Đọc kết quả và xuất bản
Artifact live: `plan.json`, `audit.json`, `state.json` (mới nhất theo mã + metadata 3 bản trước, giữ bản nháp tốt khi tìm kiếm thất bại), `drafts/<MÃ>.json`, `review.md`, `search_archive.json`, `review_decisions.template.json`. Template có mọi cờ xác minh false, reviewer rỗng. Chỉ chọn nội dung cần duyệt, đối chiếu TẤT CẢ bằng chứng và báo cáo gốc, kiểm tra quyền sử dụng, sửa tóm tắt, ghi reviewer và hai cờ true nếu thực sự đã hoàn thành. Lưu bản chọn `decisions.json` (không để các dòng chưa duyệt). Bản quyết định không được giả lập người duyệt. Bước staging đã có từ V3.0.5.5:

```
python research_publish_v3055.py --archive search_archive.json --decisions decisions.json --out reviewed_stage
```

Lệnh tạo JSON staging, KHÔNG ghi vào data/stock_research và KHÔNG push. So sánh với dữ liệu hiện tại, đưa bản đã duyệt vào data/stock_research qua PR riêng. Với luận điểm dùng nhiều nguồn, kiểm chứng tất cả ID và chọn chứng cứ chính đủ nội dung hoặc tách thành các ý nhỏ; pipeline xuất bản hiện lưu 1 nguồn chính mỗi ý. Không bật xuất bản tự động. `reviewed_stage` phải là thư mục mới. Giữ nguyên nguồn/luận điểm đã có, xử lý mâu thuẫn thủ công.

Kho bản nháp dùng GitHub Artifacts 90 ngày, khôi phục từ lần live thành công; không phải kho vĩnh viễn. Không tìm thấy bản cũ thì rotation khởi tạo mới; hồ sơ đã xuất bản không bị xóa. Không mở rộng/bật AlphaStock, không thay collector sự kiện, chưa đồng bộ BCTC toàn thị trường. Cần nghiệm thu quyền API, chất lượng nguồn trực tiếp và Streamlit trên repository thực tế. Các nguồn GVR là nội dung được đối chiếu trong phiên này, không phải kết quả API tự động; không phải lời khuyên đầu tư.
