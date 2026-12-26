"""B25 conservative ICB-to-MIN research crosswalk. No symbol overrides or source rows.
Rules apply only to previously unmapped complete paths. Parent only; not business-level proof.
"""
from sector_universe_v33181 import norm, NO_CHILD
REVISION = "V33181B25"

# Four exact provider levels (code + normalized label); no numeric-prefix inference.
_RULES = [
    (((1, '1000', 'Nguyên vật liệu'), (2, '1700', 'Tài nguyên Cơ bản'), (3, '1730', 'Lâm nghiệp và Giấy'), (4, '1733', 'Lâm sản và Chế biến gỗ')), 'Gỗ & giấy'),
    (((1, '1000', 'Nguyên vật liệu'), (2, '1700', 'Tài nguyên Cơ bản'), (3, '1730', 'Lâm nghiệp và Giấy'), (4, '1737', 'Sản xuất giấy')), 'Gỗ & giấy'),
    (((1, '1000', 'Nguyên vật liệu'), (2, '1700', 'Tài nguyên Cơ bản'), (3, '1750', 'Kim loại'), (4, '1753', 'Nhôm')), 'Kim loại màu'),
    (((1, '1000', 'Nguyên vật liệu'), (2, '1700', 'Tài nguyên Cơ bản'), (3, '1750', 'Kim loại'), (4, '1755', 'Kim Loại màu')), 'Kim loại màu'),
    (((1, '1000', 'Nguyên vật liệu'), (2, '1700', 'Tài nguyên Cơ bản'), (3, '1750', 'Kim loại'), (4, '1757', 'Thép và sản phẩm thép')), 'Thép'),
    (((1, '2000', 'Công nghiệp'), (2, '2300', 'Xây dựng và Vật liệu'), (3, '2350', 'Xây dựng và Vật liệu'), (4, '2353', 'Vật liệu xây dựng & Nội thất')), 'Vật liệu xây dựng'),
    (((1, '2000', 'Công nghiệp'), (2, '2700', 'Hàng & Dịch vụ Công nghiệp'), (3, '2730', 'Điện tử & Thiết bị điện'), (4, '2733', 'Hàng điện & điện tử')), 'Hàng công nghiệp'),
    (((1, '2000', 'Công nghiệp'), (2, '2700', 'Hàng & Dịch vụ Công nghiệp'), (3, '2730', 'Điện tử & Thiết bị điện'), (4, '2737', 'Thiết bị điện')), 'Hàng công nghiệp'),
    (((1, '2000', 'Công nghiệp'), (2, '2700', 'Hàng & Dịch vụ Công nghiệp'), (3, '2750', 'Công nghiệp nặng'), (4, '2753', 'Xe tải & Đóng tàu')), 'Hàng công nghiệp'),
    (((1, '2000', 'Công nghiệp'), (2, '2700', 'Hàng & Dịch vụ Công nghiệp'), (3, '2750', 'Công nghiệp nặng'), (4, '2757', 'Máy công nghiệp')), 'Hàng công nghiệp'),
    (((1, '2000', 'Công nghiệp'), (2, '2700', 'Hàng & Dịch vụ Công nghiệp'), (3, '2790', 'Tư vấn & Hỗ trợ Kinh doanh'), (4, '2791', 'Tư vấn & Hỗ trợ KD')), 'Hàng công nghiệp'),
    (((1, '2000', 'Công nghiệp'), (2, '2700', 'Hàng & Dịch vụ Công nghiệp'), (3, '2790', 'Tư vấn & Hỗ trợ Kinh doanh'), (4, '2793', 'Đào tạo & Việc làm')), 'Hàng công nghiệp'),
    (((1, '2000', 'Công nghiệp'), (2, '2700', 'Hàng & Dịch vụ Công nghiệp'), (3, '2790', 'Tư vấn & Hỗ trợ Kinh doanh'), (4, '2797', 'Nhà cung cấp thiết bị')), 'Hàng công nghiệp'),
    (((1, '2000', 'Công nghiệp'), (2, '2700', 'Hàng & Dịch vụ Công nghiệp'), (3, '2790', 'Tư vấn & Hỗ trợ Kinh doanh'), (4, '2799', 'Chất thải & Môi trường')), 'Dịch vụ môi trường'),
    (((1, '4000', 'Dược phẩm và Y tế'), (2, '4500', 'Y tế'), (3, '4530', 'Thiết bị và Dịch vụ Y tế'), (4, '4533', 'Chăm sóc y tế')), 'Y tế'),
    (((1, '4000', 'Dược phẩm và Y tế'), (2, '4500', 'Y tế'), (3, '4530', 'Thiết bị và Dịch vụ Y tế'), (4, '4535', 'Thiết bị y tế')), 'Y tế'),
    (((1, '4000', 'Dược phẩm và Y tế'), (2, '4500', 'Y tế'), (3, '4530', 'Thiết bị và Dịch vụ Y tế'), (4, '4537', 'Dụng cụ y tế')), 'Y tế'),
    (((1, '5000', 'Dịch vụ Tiêu dùng'), (2, '5500', 'Truyền thông'), (3, '5550', 'Truyền thông'), (4, '5553', 'Giải trí & Truyền thông')), 'Truyền thông'),
    (((1, '5000', 'Dịch vụ Tiêu dùng'), (2, '5500', 'Truyền thông'), (3, '5550', 'Truyền thông'), (4, '5555', 'Dịch vụ truyền thông')), 'Truyền thông'),
    (((1, '5000', 'Dịch vụ Tiêu dùng'), (2, '5500', 'Truyền thông'), (3, '5550', 'Truyền thông'), (4, '5557', 'Sách, ấn bản & sản phẩm văn hóa')), 'Truyền thông'),
    (((1, '5000', 'Dịch vụ Tiêu dùng'), (2, '5700', 'Du lịch và Giải trí'), (3, '5750', 'Du lịch & Giải trí'), (4, '5753', 'Khách sạn')), 'Du lịch & giải trí'),
    (((1, '5000', 'Dịch vụ Tiêu dùng'), (2, '5700', 'Du lịch và Giải trí'), (3, '5750', 'Du lịch & Giải trí'), (4, '5755', 'Dịch vụ giải trí')), 'Du lịch & giải trí'),
    (((1, '5000', 'Dịch vụ Tiêu dùng'), (2, '5700', 'Du lịch và Giải trí'), (3, '5750', 'Du lịch & Giải trí'), (4, '5757', 'Nhà hàng và quán bar')), 'Du lịch & giải trí'),
    (((1, '5000', 'Dịch vụ Tiêu dùng'), (2, '5700', 'Du lịch và Giải trí'), (3, '5750', 'Du lịch & Giải trí'), (4, '5759', 'Vận tải hành khách & Du lịch')), 'Du lịch & giải trí'),
    (((1, '7000', 'Tiện ích Cộng đồng'), (2, '7500', 'Điện, nước & xăng dầu khí đốt'), (3, '7530', 'Sản xuất & Phân phối Điện'), (4, '7535', 'Sản xuất & Phân phối Điện')), 'Điện'),
    (((1, '7000', 'Tiện ích Cộng đồng'), (2, '7500', 'Điện, nước & xăng dầu khí đốt'), (3, '7570', 'Nước & Khí đốt'), (4, '7573', 'Phân phối xăng dầu & khí đốt')), 'Dầu khí'),
    (((1, '7000', 'Tiện ích Cộng đồng'), (2, '7500', 'Điện, nước & xăng dầu khí đốt'), (3, '7570', 'Nước & Khí đốt'), (4, '7575', 'Tiện ích khác')), 'Nước & tiện ích khác'),
    (((1, '7000', 'Tiện ích Cộng đồng'), (2, '7500', 'Điện, nước & xăng dầu khí đốt'), (3, '7570', 'Nước & Khí đốt'), (4, '7577', 'Nước')), 'Nước & tiện ích khác'),
    (((1, '8000', 'Tài chính'), (2, '8700', 'Dịch vụ tài chính'), (3, '8770', 'Dịch vụ tài chính'), (4, '8771', 'Quản lý tài sản')), 'Tài chính phi ngân hàng'),
    (((1, '8000', 'Tài chính'), (2, '8700', 'Dịch vụ tài chính'), (3, '8770', 'Dịch vụ tài chính'), (4, '8773', 'Tài chính cá nhân')), 'Tài chính phi ngân hàng'),
    (((1, '8000', 'Tài chính'), (2, '8700', 'Dịch vụ tài chính'), (3, '8770', 'Dịch vụ tài chính'), (4, '8775', 'Tài chính đặc biệt')), 'Tài chính phi ngân hàng'),
]

def key(levels):
    return tuple((i, c, norm(n)) for i, c, n in levels)

RULES = {key(path): (parent, NO_CHILD) for path, parent in _RULES}
if len(RULES) != len(_RULES):
    raise ValueError("Duplicate ICB crosswalk rule")

def lookup(levels):
    return RULES.get(key(levels))
