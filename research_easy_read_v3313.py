"""Human-readable presentation of the existing daily price context (no signals)."""
from collections.abc import Mapping

POSITION = {
    'near_support': 'Giá đang ở gần vùng hỗ trợ tham chiếu.',
    'near_resistance': 'Giá đang kiểm định vùng kháng cự; chưa mặc định đã vượt qua.',
    'middle': 'Giá đang nằm trong vùng tham chiếu; chưa xác nhận hướng thoát vùng.',
    'breakout': 'Engine ghi nhận giá vượt vùng kháng cự theo quy tắc hiện có.',
    'above_unconfirmed': 'Giá ở trên kháng cự nhưng chưa đủ điều kiện xác nhận.',
    'retest': 'Giá đang kiểm định lại vùng đã vượt trước đó.',
    'extended': 'Giá đã đi xa vùng tham chiếu; không mặc định còn điểm vào phù hợp.',
    'breakdown': 'Giá đã mất vùng hỗ trợ tham chiếu; cấu trúc giá suy yếu.',
}


def position_text(ctx, *, fresh):
    if not fresh or not isinstance(ctx, Mapping):
        return 'Đọc nhanh: chưa đủ dữ liệu ngày cập nhật để đánh giá vị trí giá.'
    status = ctx.get('status')
    if not isinstance(status,str) or status not in POSITION:
        return 'Đọc nhanh: chưa xác định được vị trí giá theo quy tắc hiện có.'
    return 'Đọc nhanh: '+POSITION[status]
