"""B27 read-only research candidates. No canonical mapping or scoring changes.
Exact full ICB paths, or dated issuer evidence guarded by symbol, board, parent and path.
"""
import collections
import datetime as dt
import json
from pathlib import Path
from sector_icb_mapping_v33181b25 import key
from sector_universe_v33181 import NO_CHILD
from sector_mapping_audit_v33181b24 import write_csv
REVISION = 'V33181B27'
REVIEW_DATE = dt.date(2026, 12, 27)
REVIEW_DAYS = 90

# Complete paths reviewed against the B24 audit; only labels sufficiently specific.
_PATH_RULES = {
    ((1, '1000', 'Nguyên vật liệu'), (2, '1700', 'Tài nguyên Cơ bản'), (3, '1730', 'Lâm nghiệp và Giấy'), (4, '1737', 'Sản xuất giấy')): ('Gỗ & giấy', 'Sản xuất giấy'),
    ((1, '1000', 'Nguyên vật liệu'), (2, '1700', 'Tài nguyên Cơ bản'), (3, '1750', 'Kim loại'), (4, '1753', 'Nhôm')): ('Kim loại màu', 'Nhôm'),
    ((1, '1000', 'Nguyên vật liệu'), (2, '1700', 'Tài nguyên Cơ bản'), (3, '1770', 'Khai khoáng'), (4, '1771', 'Khai thác Than')): ('Khai khoáng', 'Khai thác than'),
    ((1, '1000', 'Nguyên vật liệu'), (2, '1700', 'Tài nguyên Cơ bản'), (3, '1770', 'Khai khoáng'), (4, '1777', 'Khai thác vàng')): ('Khai khoáng', 'Khai thác vàng'),
    ((1, '2000', 'Công nghiệp'), (2, '2700', 'Hàng & Dịch vụ Công nghiệp'), (3, '2720', 'Hàng công nghiệp'), (4, '2723', 'Containers & Đóng gói')): ('Hàng công nghiệp', 'Bao bì & đóng gói'),
    ((1, '2000', 'Công nghiệp'), (2, '2700', 'Hàng & Dịch vụ Công nghiệp'), (3, '2730', 'Điện tử & Thiết bị điện'), (4, '2737', 'Thiết bị điện')): ('Hàng công nghiệp', 'Thiết bị điện'),
    ((1, '2000', 'Công nghiệp'), (2, '2700', 'Hàng & Dịch vụ Công nghiệp'), (3, '2750', 'Công nghiệp nặng'), (4, '2757', 'Máy công nghiệp')): ('Hàng công nghiệp', 'Máy công nghiệp'),
    ((1, '2000', 'Công nghiệp'), (2, '2700', 'Hàng & Dịch vụ Công nghiệp'), (3, '2770', 'Vận tải'), (4, '2775', 'Đường sắt')): ('Vận tải – Logistics', 'Đường sắt'),
    ((1, '3000', 'Hàng Tiêu dùng'), (2, '3500', 'Thực phẩm và đồ uống'), (3, '3530', 'Bia và đồ uống'), (4, '3533', 'Sản xuất bia')): ('Thực phẩm', 'Bia'),
    ((1, '3000', 'Hàng Tiêu dùng'), (2, '3500', 'Thực phẩm và đồ uống'), (3, '3530', 'Bia và đồ uống'), (4, '3537', 'Đồ uống & giải khát')): ('Thực phẩm', 'Đồ uống & giải khát'),
    ((1, '3000', 'Hàng Tiêu dùng'), (2, '3700', 'Hàng cá nhân & Gia dụng'), (3, '3760', 'Hàng cá nhân'), (4, '3763', 'Hàng May mặc')): ('Hàng tiêu dùng', 'May mặc'),
    ((1, '3000', 'Hàng Tiêu dùng'), (2, '3700', 'Hàng cá nhân & Gia dụng'), (3, '3760', 'Hàng cá nhân'), (4, '3765', 'Giầy dép')): ('Hàng tiêu dùng', 'Giày dép'),
    ((1, '4000', 'Dược phẩm và Y tế'), (2, '4500', 'Y tế'), (3, '4530', 'Thiết bị và Dịch vụ Y tế'), (4, '4533', 'Chăm sóc y tế')): ('Y tế', 'Chăm sóc y tế'),
    ((1, '4000', 'Dược phẩm và Y tế'), (2, '4500', 'Y tế'), (3, '4530', 'Thiết bị và Dịch vụ Y tế'), (4, '4535', 'Thiết bị y tế')): ('Y tế', 'Thiết bị y tế'),
    ((1, '4000', 'Dược phẩm và Y tế'), (2, '4500', 'Y tế'), (3, '4530', 'Thiết bị và Dịch vụ Y tế'), (4, '4537', 'Dụng cụ y tế')): ('Y tế', 'Dụng cụ y tế'),
    ((1, '5000', 'Dịch vụ Tiêu dùng'), (2, '5300', 'Bán lẻ'), (3, '5330', 'Phân phối thực phẩm & dược phẩm'), (4, '5337', 'Phân phối thực phẩm')): ('Bán lẻ', 'Phân phối thực phẩm'),
    ((1, '5000', 'Dịch vụ Tiêu dùng'), (2, '5500', 'Truyền thông'), (3, '5550', 'Truyền thông'), (4, '5557', 'Sách, ấn bản & sản phẩm văn hóa')): ('Truyền thông', 'Xuất bản'),
    ((1, '5000', 'Dịch vụ Tiêu dùng'), (2, '5700', 'Du lịch và Giải trí'), (3, '5750', 'Du lịch & Giải trí'), (4, '5753', 'Khách sạn')): ('Du lịch & giải trí', 'Khách sạn'),
    ((1, '5000', 'Dịch vụ Tiêu dùng'), (2, '5700', 'Du lịch và Giải trí'), (3, '5750', 'Du lịch & Giải trí'), (4, '5757', 'Nhà hàng và quán bar')): ('Du lịch & giải trí', 'Nhà hàng'),
    ((1, '7000', 'Tiện ích Cộng đồng'), (2, '7500', 'Điện, nước & xăng dầu khí đốt'), (3, '7570', 'Nước & Khí đốt'), (4, '7577', 'Nước')): ('Nước & tiện ích khác', 'Nước'),
    ((1, '8000', 'Tài chính'), (2, '8500', 'Bảo hiểm'), (3, '8530', 'Bảo hiểm phi nhân thọ'), (4, '8536', 'Bảo hiểm phi nhân thọ')): ('Bảo hiểm', 'Bảo hiểm phi nhân thọ'),
    ((1, '8000', 'Tài chính'), (2, '8500', 'Bảo hiểm'), (3, '8530', 'Bảo hiểm phi nhân thọ'), (4, '8538', 'Tái bảo hiểm')): ('Bảo hiểm', 'Tái bảo hiểm'),
    ((1, '8000', 'Tài chính'), (2, '8500', 'Bảo hiểm'), (3, '8570', 'Bảo hiểm nhân thọ'), (4, '8575', 'Bảo hiểm nhân thọ')): ('Bảo hiểm', 'Bảo hiểm nhân thọ'),
    ((1, '8000', 'Tài chính'), (2, '8600', 'Bất động sản'), (3, '8630', 'Bất động sản'), (4, '8637', 'Tư Vấn, Định giá, Môi giới Bất động sản')): ('Bất động sản', 'Môi giới & dịch vụ BĐS'),
    ((1, '8000', 'Tài chính'), (2, '8700', 'Dịch vụ tài chính'), (3, '8770', 'Dịch vụ tài chính'), (4, '8771', 'Quản lý tài sản')): ('Tài chính phi ngân hàng', 'Quản lý tài sản'),
    ((1, '8000', 'Tài chính'), (2, '8700', 'Dịch vụ tài chính'), (3, '8770', 'Dịch vụ tài chính'), (4, '8773', 'Tài chính cá nhân')): ('Tài chính phi ngân hàng', 'Tài chính cá nhân'),
}
PATH_RULES = {key(p): v for p, v in _PATH_RULES.items()}
if len(PATH_RULES) != len(_PATH_RULES): raise ValueError("duplicate path")

# Public issuer sources, reviewed 2026-12-27. Last bool marks multi-business evidence.
ISSUER_RULES = {
    'DPM': ('Hóa chất', ((1, '1000', 'Nguyên vật liệu'), (2, '1300', 'Hóa chất'), (3, '1350', 'Hóa chất'), (4, '1357', 'Sản phẩm hóa dầu, Nông dược & Hóa chất khác')), 'Phân bón', 'https://dpm.vn/vi/ve-phu-my', 'Doanh nghiệp phân bón và hóa chất; ứng viên nhóm phân bón, cần duyệt tỷ trọng nếu dùng để tính điểm.', False),
    'VSH': ('Điện', ((1, '7000', 'Tiện ích Cộng đồng'), (2, '7500', 'Điện, nước & xăng dầu khí đốt'), (3, '7530', 'Sản xuất & Phân phối Điện'), (4, '7535', 'Sản xuất & Phân phối Điện')), 'Thủy điện', 'https://vshpc.evn.com.vn/c2/vi-VN/gioi-thieu/Gioi-thieu-2', 'Vận hành các nhà máy thủy điện Vĩnh Sơn, Sông Hinh và Thượng Kon Tum.', False),
    'NNC': ('Vật liệu xây dựng', ((1, '2000', 'Công nghiệp'), (2, '2300', 'Xây dựng và Vật liệu'), (3, '2350', 'Xây dựng và Vật liệu'), (4, '2353', 'Vật liệu xây dựng & Nội thất')), 'Đá xây dựng', 'https://nuinho.vn/gioi-thieu.html', 'Doanh nghiệp khai thác đá và sản xuất vật liệu xây dựng.', False),
    'GEG': ('Điện', ((1, '7000', 'Tiện ích Cộng đồng'), (2, '7500', 'Điện, nước & xăng dầu khí đốt'), (3, '7530', 'Sản xuất & Phân phối Điện'), (4, '7535', 'Sản xuất & Phân phối Điện')), 'Điện tái tạo', 'https://geccom.vn/thong-tin-chung', 'Phát triển các loại hình năng lượng tái tạo; không tách riêng điện gió hoặc mặt trời.', False),
    'GMD': ('Vận tải – Logistics', ((1, '2000', 'Công nghiệp'), (2, '2700', 'Hàng & Dịch vụ Công nghiệp'), (3, '2770', 'Vận tải'), (4, '2777', 'Kho bãi, hậu cần và bảo dưỡng')), 'Cảng biển | Bưu chính & logistics', 'https://www.gemadept.com.vn/he-sinh-thai-cang-logistics/', 'Cảng và logistics tích hợp; chưa xác định nhóm con duy nhất.', True),
    'HPG': ('Thép', ((1, '1000', 'Nguyên vật liệu'), (2, '1700', 'Tài nguyên Cơ bản'), (3, '1750', 'Kim loại'), (4, '1757', 'Thép và sản phẩm thép')), 'Thép xây dựng | Tôn mạ & ống thép', 'https://www.hoaphat.com.vn/gioi-thieu', 'Gang thép, sản phẩm thép và các mảng ngoài thép; chưa xác định nhóm con duy nhất.', True),
    'HSG': ('Thép', ((1, '1000', 'Nguyên vật liệu'), (2, '1700', 'Tài nguyên Cơ bản'), (3, '1750', 'Kim loại'), (4, '1757', 'Thép và sản phẩm thép')), 'Tôn mạ & ống thép', 'https://hoasengroup.vn/vi/gioi-thieu/', 'Sản xuất tôn mạ và ống thép.', False),
    'HT1': ('Vật liệu xây dựng', ((1, '2000', 'Công nghiệp'), (2, '2300', 'Xây dựng và Vật liệu'), (3, '2350', 'Xây dựng và Vật liệu'), (4, '2353', 'Vật liệu xây dựng & Nội thất')), 'Xi măng', 'https://www.vicemhatien.com.vn/tong-quan', 'Doanh nghiệp sản xuất xi măng.', False),
    'KBC': ('Bất động sản', ((1, '8000', 'Tài chính'), (2, '8600', 'Bất động sản'), (3, '8630', 'Bất động sản'), (4, '8633', 'Bất động sản')), 'BĐS khu công nghiệp', 'https://kinhbaccity.vn/gioi-thieu.htm', 'Hoạt động phát triển nhiều khu công nghiệp; có cả hoạt động đô thị.', False),
    'KSB': ('Vật liệu xây dựng', ((1, '2000', 'Công nghiệp'), (2, '2300', 'Xây dựng và Vật liệu'), (3, '2350', 'Xây dựng và Vật liệu'), (4, '2353', 'Vật liệu xây dựng & Nội thất')), 'Đá xây dựng | BĐS khu công nghiệp', 'https://ksb.vn/gioi-thieu/', 'Khai thác đá và phát triển hạ tầng KCN; chưa xác định tỷ trọng hoạt động chính.', True),
    'LHG': ('Bất động sản', ((1, '8000', 'Tài chính'), (2, '8600', 'Bất động sản'), (3, '8630', 'Bất động sản'), (4, '8633', 'Bất động sản')), 'BĐS khu công nghiệp', 'https://longhau.com.vn/gioi-thieu-chung', 'Hồ sơ doanh nghiệp xác nhận mã LHG và bất động sản công nghiệp.', False),
    'NKG': ('Thép', ((1, '1000', 'Nguyên vật liệu'), (2, '1700', 'Tài nguyên Cơ bản'), (3, '1750', 'Kim loại'), (4, '1757', 'Thép và sản phẩm thép')), 'Tôn mạ & ống thép', 'https://www.namkimsteel.vn/', 'Danh mục sản phẩm tôn mạ, ống thép mạ kẽm.', False),
    'NLG': ('Bất động sản', ((1, '8000', 'Tài chính'), (2, '8600', 'Bất động sản'), (3, '8630', 'Bất động sản'), (4, '8633', 'Bất động sản')), 'BĐS dân cư', 'https://www.namlongvn.com/phat-trien-khu-do-thi-nha-o/', 'Phát triển khu đô thị và nhà ở.', False),
    'NT2': ('Điện', ((1, '7000', 'Tiện ích Cộng đồng'), (2, '7500', 'Điện, nước & xăng dầu khí đốt'), (3, '7530', 'Sản xuất & Phân phối Điện'), (4, '7535', 'Sản xuất & Phân phối Điện')), 'Nhiệt điện', 'https://pvpnt2.vn/gioi-thieu/san-pham-dich-vu', 'Hoạt động chính là vận hành nhà máy điện tuabin khí.', False),
    'SHP': ('Điện', ((1, '7000', 'Tiện ích Cộng đồng'), (2, '7500', 'Điện, nước & xăng dầu khí đốt'), (3, '7530', 'Sản xuất & Phân phối Điện'), (4, '7535', 'Sản xuất & Phân phối Điện')), 'Thủy điện', 'https://shp.vn/trang-chu.aspx', 'Doanh nghiệp thủy điện và các nhà máy phát điện.', False),
    'SZC': ('Bất động sản', ((1, '8000', 'Tài chính'), (2, '8600', 'Bất động sản'), (3, '8630', 'Bất động sản'), (4, '8633', 'Bất động sản')), 'BĐS khu công nghiệp', 'https://sonadezi.com.vn/vi/projects/kcn-chau-duc/', 'Đơn vị quản lý dự án khu công nghiệp Châu Đức.', False),
}


def review(row, day):
    rec = dict(symbol=row['symbol'], exchange=row['exchange'], parent=row['parent'],
               canonical_child=row['child'], proposed_child='', state='NEEDS_REVIEW',
               evidence_type='', evidence_url='', reviewed_date='', reason='')
    if row['mapping'] != 'min_label':
        rec['state'] = 'EXCLUDED_'+row['mapping'].upper(); return rec
    if row['child'] != NO_CHILD:
        rec.update(state='EXISTING_CANONICAL', proposed_child=row['child']); return rec
    path = key(row['icb'])
    ref = ISSUER_RULES.get(row['symbol'])
    if ref:
        parent, expected, child, url, note, mixed = ref
        if row['exchange'] != 'HOSE' or parent != row['parent'] or key(expected) != path:
            rec['state'] = 'ISSUER_CONTEXT_CHANGED'; return rec
        if not 0 <= (day-REVIEW_DATE).days <= REVIEW_DAYS:
            rec['state'] = 'ISSUER_REVIEW_EXPIRED'; return rec
        rec.update(state='MULTI_BUSINESS_REVIEW' if mixed else 'ISSUER_CANDIDATE',
                   proposed_child=child, evidence_type='issuer_website', evidence_url=url,
                   reviewed_date=REVIEW_DATE.isoformat(), reason=note)
        return rec
    match = PATH_RULES.get(path)
    if match and match[0] == row['parent']:
        rec.update(state='ICB_CANDIDATE', proposed_child=match[1], evidence_type='exact_icb_path',
                   reason='Specific full ICB path; not independent issuer verification')
    return rec


def subindustry_audit(doc, directory=None):
    day = dt.date.fromisoformat(doc['observed_date'])
    rows = [review(r, day) for r in doc['rows']]
    if len({r['symbol'] for r in rows}) != len(rows): raise ValueError('duplicate audit symbol')
    def stats(items):
        c=collections.Counter(r['state'] for r in items)
        single = c['ISSUER_CANDIDATE'] + c['ICB_CANDIDATE']
        return dict(total=len(items), canonical_child=c['EXISTING_CANONICAL'], icb_candidates=c['ICB_CANDIDATE'],
                    issuer_candidates=c['ISSUER_CANDIDATE'], multi_business_review=c['MULTI_BUSINESS_REVIEW'],
                    candidate_plus_existing=single+c['EXISTING_CANONICAL'],
                    remaining_review=len(items)-single-c['EXISTING_CANONICAL'], states=dict(c))
    groups = {b:stats([r for r in rows if b=='ALL' or r['exchange']==b]) for b in ('ALL','HOSE','HNX','UPCOM')}
    result=dict(version=REVISION, observed_at=doc['observed_at'], scope='read_only_research_candidates',
                coverage=groups, canonical_changes=0, production_scoring_changed=False, published=False)
    if directory:
        p=Path(directory); p.mkdir(parents=True,exist_ok=True)
        fields=list(rows[0]) if rows else ['symbol','exchange','parent','canonical_child','proposed_child','state','evidence_type','evidence_url','reviewed_date','reason']
        write_csv(p/'subindustry_review.csv',fields,rows)
        write_csv(p/'hose_subindustry_review.csv',fields,[r for r in rows if r['exchange']=='HOSE'])
        write_csv(p/'subindustry_pending.csv',fields,[r for r in rows if r['state'] not in ('EXISTING_CANONICAL','ICB_CANDIDATE','ISSUER_CANDIDATE')])
        counts=collections.Counter((r['exchange'],r['parent'],r['proposed_child'],r['state']) for r in rows if r['proposed_child'])
        write_csv(p/'subindustry_groups.csv',['exchange','parent','child','state','count'],[dict(exchange=b,parent=pa,child=ch,state=s,count=n) for (b,pa,ch,s),n in sorted(counts.items())])
        (p/'subindustry_coverage.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return result
