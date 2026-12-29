"""B35 local research subindustry layer. No changes to canonical taxonomy or scoring.
Full path rules are distinct from issuer evidence and undated legacy suggestions.
"""
import datetime as dt
from collections import Counter
import pandas as pd
from sector_icb_mapping_v33181b25 import key
from sector_subindustry_v33181b27 import review, ISSUER_RULES
from sector_universe_v33181 import NO_CHILD
from ma_bds_subsectors import SUBSECTORS

REVISION = 'V33181B35'
PENDING = 'Chưa phân nhóm chi tiết'
ALL = 'Toàn ngành'
REVIEW_DATE = dt.date(2026,12,29)
_PATH_RULES = {
    ((1, '0001', 'Dầu khí'), (2, '0500', 'Dầu khí'), (3, '0570', 'Thiết bị, Dịch vụ và Phân phối Dầu khí'), (4, '0573', 'Thiết bị và Dịch vụ Dầu khí')): ('Dầu khí', 'Thiết bị & dịch vụ dầu khí'),
    ((1, '1000', 'Nguyên vật liệu'), (2, '1700', 'Tài nguyên Cơ bản'), (3, '1730', 'Lâm nghiệp và Giấy'), (4, '1733', 'Lâm sản và Chế biến gỗ')): ('Gỗ & giấy', 'Lâm sản & chế biến gỗ'),
    ((1, '2000', 'Công nghiệp'), (2, '2700', 'Hàng & Dịch vụ Công nghiệp'), (3, '2730', 'Điện tử & Thiết bị điện'), (4, '2733', 'Hàng điện & điện tử')): ('Hàng công nghiệp', 'Hàng điện & điện tử'),
    ((1, '2000', 'Công nghiệp'), (2, '2700', 'Hàng & Dịch vụ Công nghiệp'), (3, '2750', 'Công nghiệp nặng'), (4, '2753', 'Xe tải & Đóng tàu')): ('Hàng công nghiệp', 'Xe tải & đóng tàu'),
    ((1, '2000', 'Công nghiệp'), (2, '2700', 'Hàng & Dịch vụ Công nghiệp'), (3, '2770', 'Vận tải'), (4, '2773', 'Vận tải Thủy')): ('Vận tải – Logistics', 'Vận tải thủy'),
    ((1, '2000', 'Công nghiệp'), (2, '2700', 'Hàng & Dịch vụ Công nghiệp'), (3, '2770', 'Vận tải'), (4, '2777', 'Kho bãi, hậu cần và bảo dưỡng')): ('Vận tải – Logistics', 'Kho bãi & hậu cần (ICB)'),
    ((1, '2000', 'Công nghiệp'), (2, '2700', 'Hàng & Dịch vụ Công nghiệp'), (3, '2770', 'Vận tải'), (4, '2779', 'Dịch vụ vận tải')): ('Vận tải – Logistics', 'Dịch vụ vận tải'),
    ((1, '2000', 'Công nghiệp'), (2, '2700', 'Hàng & Dịch vụ Công nghiệp'), (3, '2790', 'Tư vấn & Hỗ trợ Kinh doanh'), (4, '2791', 'Tư vấn & Hỗ trợ KD')): ('Hàng công nghiệp', 'Tư vấn & hỗ trợ kinh doanh'),
    ((1, '2000', 'Công nghiệp'), (2, '2700', 'Hàng & Dịch vụ Công nghiệp'), (3, '2790', 'Tư vấn & Hỗ trợ Kinh doanh'), (4, '2793', 'Đào tạo & Việc làm')): ('Hàng công nghiệp', 'Đào tạo & việc làm'),
    ((1, '2000', 'Công nghiệp'), (2, '2700', 'Hàng & Dịch vụ Công nghiệp'), (3, '2790', 'Tư vấn & Hỗ trợ Kinh doanh'), (4, '2797', 'Nhà cung cấp thiết bị')): ('Hàng công nghiệp', 'Nhà cung cấp thiết bị'),
    ((1, '3000', 'Hàng Tiêu dùng'), (2, '3300', 'Ô tô và phụ tùng'), (3, '3350', 'Ô tô và phụ tùng'), (4, '3353', 'Sản xuất ô tô')): ('Hàng tiêu dùng', 'Ô tô (ICB)'),
    ((1, '3000', 'Hàng Tiêu dùng'), (2, '3300', 'Ô tô và phụ tùng'), (3, '3350', 'Ô tô và phụ tùng'), (4, '3355', 'Phụ tùng ô tô')): ('Hàng tiêu dùng', 'Phụ tùng ô tô'),
    ((1, '3000', 'Hàng Tiêu dùng'), (2, '3500', 'Thực phẩm và đồ uống'), (3, '3530', 'Bia và đồ uống'), (4, '3535', 'Vang & Rượu mạnh')): ('Thực phẩm', 'Vang & rượu mạnh'),
    ((1, '3000', 'Hàng Tiêu dùng'), (2, '3700', 'Hàng cá nhân & Gia dụng'), (3, '3720', 'Hàng gia dụng'), (4, '3722', 'Đồ gia dụng lâu bền')): ('Hàng tiêu dùng', 'Đồ gia dụng lâu bền'),
    ((1, '3000', 'Hàng Tiêu dùng'), (2, '3700', 'Hàng cá nhân & Gia dụng'), (3, '3720', 'Hàng gia dụng'), (4, '3724', 'Đồ gia dụng một lần')): ('Hàng tiêu dùng', 'Đồ gia dụng một lần'),
    ((1, '3000', 'Hàng Tiêu dùng'), (2, '3700', 'Hàng cá nhân & Gia dụng'), (3, '3720', 'Hàng gia dụng'), (4, '3726', 'Thiết bị gia dụng')): ('Hàng tiêu dùng', 'Thiết bị gia dụng'),
    ((1, '3000', 'Hàng Tiêu dùng'), (2, '3700', 'Hàng cá nhân & Gia dụng'), (3, '3740', 'Hàng hóa giải trí'), (4, '3743', 'Điện tử tiêu dùng')): ('Hàng tiêu dùng', 'Điện tử tiêu dùng'),
    ((1, '3000', 'Hàng Tiêu dùng'), (2, '3700', 'Hàng cá nhân & Gia dụng'), (3, '3740', 'Hàng hóa giải trí'), (4, '3747', 'Đồ chơi')): ('Hàng tiêu dùng', 'Đồ chơi'),
    ((1, '3000', 'Hàng Tiêu dùng'), (2, '3700', 'Hàng cá nhân & Gia dụng'), (3, '3760', 'Hàng cá nhân'), (4, '3767', 'Hàng cá nhân')): ('Hàng tiêu dùng', 'Hàng cá nhân'),
    ((1, '3000', 'Hàng Tiêu dùng'), (2, '3700', 'Hàng cá nhân & Gia dụng'), (3, '3780', 'Thuốc lá'), (4, '3785', 'Thuốc lá')): ('Hàng tiêu dùng', 'Thuốc lá'),
    ((1, '4000', 'Dược phẩm và Y tế'), (2, '4500', 'Y tế'), (3, '4570', 'Dược phẩm'), (4, '4573', 'Công nghệ sinh học')): ('Dược phẩm', 'Công nghệ sinh học (ICB)'),
    ((1, '5000', 'Dịch vụ Tiêu dùng'), (2, '5300', 'Bán lẻ'), (3, '5370', 'Bán lẻ'), (4, '5373', 'Bán lẻ phức hợp')): ('Bán lẻ', 'Bán lẻ phức hợp'),
    ((1, '5000', 'Dịch vụ Tiêu dùng'), (2, '5300', 'Bán lẻ'), (3, '5370', 'Bán lẻ'), (4, '5377', 'Dịch vụ tiêu dùng chuyên ngành')): ('Bán lẻ', 'Dịch vụ tiêu dùng chuyên ngành'),
    ((1, '5000', 'Dịch vụ Tiêu dùng'), (2, '5300', 'Bán lẻ'), (3, '5370', 'Bán lẻ'), (4, '5379', 'Phân phối hàng chuyên dụng')): ('Bán lẻ', 'Phân phối hàng chuyên dụng'),
    ((1, '5000', 'Dịch vụ Tiêu dùng'), (2, '5500', 'Truyền thông'), (3, '5550', 'Truyền thông'), (4, '5553', 'Giải trí & Truyền thông')): ('Truyền thông', 'Giải trí & truyền thông'),
    ((1, '5000', 'Dịch vụ Tiêu dùng'), (2, '5500', 'Truyền thông'), (3, '5550', 'Truyền thông'), (4, '5555', 'Dịch vụ truyền thông')): ('Truyền thông', 'Dịch vụ truyền thông'),
    ((1, '5000', 'Dịch vụ Tiêu dùng'), (2, '5700', 'Du lịch và Giải trí'), (3, '5750', 'Du lịch & Giải trí'), (4, '5755', 'Dịch vụ giải trí')): ('Du lịch & giải trí', 'Dịch vụ giải trí'),
    ((1, '5000', 'Dịch vụ Tiêu dùng'), (2, '5700', 'Du lịch và Giải trí'), (3, '5750', 'Du lịch & Giải trí'), (4, '5759', 'Vận tải hành khách & Du lịch')): ('Du lịch & giải trí', 'Vận tải hành khách & du lịch'),
    ((1, '6000', 'Viễn thông'), (2, '6500', 'Viễn thông'), (3, '6530', 'Viễn thông cố định'), (4, '6535', 'Viễn thông cố định')): ('Công nghệ – Viễn thông', 'Viễn thông cố định'),
    ((1, '6000', 'Viễn thông'), (2, '6500', 'Viễn thông'), (3, '6570', 'Viễn thông di động'), (4, '6575', 'Viễn thông di động')): ('Công nghệ – Viễn thông', 'Viễn thông di động'),
    ((1, '7000', 'Tiện ích Cộng đồng'), (2, '7500', 'Điện, nước & xăng dầu khí đốt'), (3, '7570', 'Nước & Khí đốt'), (4, '7573', 'Phân phối xăng dầu & khí đốt')): ('Dầu khí', 'Phân phối xăng dầu & khí đốt'),
    ((1, '8000', 'Tài chính'), (2, '8700', 'Dịch vụ tài chính'), (3, '8770', 'Dịch vụ tài chính'), (4, '8775', 'Tài chính đặc biệt')): ('Tài chính phi ngân hàng', 'Tài chính đặc biệt'),
    ((1, '9000', 'Công nghệ Thông tin'), (2, '9500', 'Công nghệ Thông tin'), (3, '9530', 'Phần mềm & Dịch vụ Máy tính'), (4, '9533', 'Dịch vụ Máy tính')): ('Công nghệ – Viễn thông', 'Dịch vụ CNTT'),
    ((1, '9000', 'Công nghệ Thông tin'), (2, '9500', 'Công nghệ Thông tin'), (3, '9530', 'Phần mềm & Dịch vụ Máy tính'), (4, '9535', 'Internet')): ('Công nghệ – Viễn thông', 'Internet'),
    ((1, '9000', 'Công nghệ Thông tin'), (2, '9500', 'Công nghệ Thông tin'), (3, '9530', 'Phần mềm & Dịch vụ Máy tính'), (4, '9537', 'Phần mềm')): ('Công nghệ – Viễn thông', 'Phần mềm'),
    ((1, '9000', 'Công nghệ Thông tin'), (2, '9500', 'Công nghệ Thông tin'), (3, '9570', 'Thiết bị và Phần cứng'), (4, '9572', 'Phần cứng')): ('Công nghệ – Viễn thông', 'Phần cứng'),
    ((1, '9000', 'Công nghệ Thông tin'), (2, '9500', 'Công nghệ Thông tin'), (3, '9570', 'Thiết bị và Phần cứng'), (4, '9574', 'Thiết bị văn phòng')): ('Công nghệ – Viễn thông', 'Thiết bị văn phòng'),
    ((1, '9000', 'Công nghệ Thông tin'), (2, '9500', 'Công nghệ Thông tin'), (3, '9570', 'Thiết bị và Phần cứng'), (4, '9578', 'Thiết bị viễn thông')): ('Công nghệ – Viễn thông', 'Thiết bị viễn thông'),
}
PATH_RULES = {key(p): v for p,v in _PATH_RULES.items()}
# Same full provider paths as B27, no board-only inference.
ELECTRIC = ISSUER_RULES['NT2'][1]
MATERIALS = ISSUER_RULES['NNC'][1]
PROPERTY = ISSUER_RULES['KBC'][1]
CHEM = ISSUER_RULES['DPM'][1]
# Dated, public business evidence. These are research exposures, not proof of revenue majority.
SOURCES = {
    'TMP': ('Điện', ELECTRIC, ('Thủy điện',), 'https://tmhpp.com.vn/gioi-thieu'),
    'VPD': ('Điện', ELECTRIC, ('Thủy điện',), 'https://vnpd.com.vn/vi/gioi-thieu'),
    'BTP': ('Điện', ELECTRIC, ('Nhiệt điện',), 'https://www.btp.com.vn/c2/vi-VN/gioi-thieu/Gioi-Thieu-1'),
    'HNA': ('Điện', ELECTRIC, ('Thủy điện',), 'https://huana.com.vn/gioi-thieu-27-4/'),
    'PPC': ('Điện', ELECTRIC, ('Nhiệt điện than',), 'https://www.evn.com.vn/d/vi-VN/news/EVNGENCO2-chuan-bi-san-sang-cho-mua-kho-nam-2027-60-14-510101'),
    'HND': ('Điện', ELECTRIC, ('Nhiệt điện than',), 'https://www.evn.com.vn/d/vi-VN/news/EVNGENCO2-chuan-bi-san-sang-cho-mua-kho-nam-2027-60-14-510101'),
    'QTP': ('Điện', ELECTRIC, ('Nhiệt điện than',), 'https://www.evn.com.vn/d/vi-VN/news/EVN-tap-trung-chuan-bi-phuong-an-san-xuat-dien-cao-diem-mua-kho-2026-60-14-507193'),
    'GEG': ('Điện', ELECTRIC, ('Thủy điện','Điện gió','Điện mặt trời'), 'https://geccom.vn/'),
    'REE': ('Điện', ELECTRIC, ('Thủy điện','Điện gió','Điện mặt trời'), 'https://www.reecorp.com/linh-vuc-hoat-dong/nang-luong-2/'),
    'POW': ('Điện', ELECTRIC, ('Nhiệt điện khí','Nhiệt điện than'), 'https://pvpower.vn/vi/post/pv-power-tru-cot-dien-khi-trong-bao-dam-nguon-dien-quoc-gia-7179.htm'),
    'GHC': ('Điện', ELECTRIC, ('Thủy điện','Điện mặt trời'), 'https://ghc.vn/gioi-thieu/tong-quan-cong-ty-2009'),
    'DHA': ('Vật liệu xây dựng', MATERIALS, ('Đá xây dựng',), 'https://www.dnse.com.vn/senses/tin-tuc/ba-co-phieu-da-xay-dung-cho-song-dau-tu-cong-cuoi-nam-35287625'),
    'VLB': ('Vật liệu xây dựng', MATERIALS, ('Đá xây dựng',), 'https://www.dnse.com.vn/senses/tin-tuc/ba-co-phieu-da-xay-dung-cho-song-dau-tu-cong-cuoi-nam-35287625'),
    'NT2': ('Điện', ELECTRIC, ('Nhiệt điện khí',), ISSUER_RULES['NT2'][3]),
}
# Reuse legacy research lists only as candidates, never approval. Exact current parent + path required.
LEGACY = {}
def _legacy(parent,path,label,codes,origin):
    for code in codes:
        LEGACY.setdefault(code,[]).append((parent,path,label,origin))
for label,codes in SUBSECTORS.items():
    names={'Nhà ở – đô thị':'BĐS dân cư','Khu công nghiệp':'BĐS khu công nghiệp','Thương mại – bán lẻ':'BĐS thương mại','Dịch vụ – môi giới':'Môi giới & dịch vụ BĐS','Đa ngành – kết hợp':'BĐS đa ngành'}
    # Mixed cases stay in thematic research, no single-primary assignment.
    if label!='Đa ngành – kết hợp':
        _legacy('Bất động sản',PROPERTY,names[label],codes,'ma_bds_subsectors.py (rổ nghiên cứu cũ, chưa duyệt lại)')
_legacy('Vật liệu xây dựng',MATERIALS,'Xi măng',('HT1','BCC','BTS'),'min_sector_leaders_v3163.py')
_legacy('Hóa chất',CHEM,'Phân bón',('DPM','DCM','BFC','LAS','SFG','VAF','DDV'),'watchlist.py')
# Not based on issuer name matching; source-specific path exact-match remains mandatory.

def _valid_date(day):
    return 0 <= (day-REVIEW_DATE).days <= 90

def _matches(row, parent, path):
    return row['parent']==parent and key(row['icb'])==key(path)

def classify(row,day):
    base=review(row,day)
    rec=dict(symbol=row['symbol'],exchange=row['exchange'],parent=row['parent'],canonical_child=row['child'],
             child=PENDING,state='NEEDS_REVIEW',source='',reviewed='',exposures=())
    if row['mapping']!='min_label':
        rec.update(state='EXCLUDED_'+row['mapping'].upper());return rec
    # Existing canonical labels are preserved in a separate column; research can refine technology only by full path.
    match=PATH_RULES.get(key(row['icb']))
    if row['child']!=NO_CHILD:
        rec.update(child=row['child'],state='CANONICAL',source='B25 canonical')
        if match and match[0]==row['parent'] and row['parent']=='Công nghệ – Viễn thông':
            rec.update(child=match[1],state='ICB_RESEARCH',source='ICB full path; canonical retained')
        return rec
    new=SOURCES.get(row['symbol'])
    if new:
        parent,path,groups,url=new
        if not _matches(row,parent,path):
            rec.update(state='ISSUER_CONTEXT_CHANGED');return rec
        if _valid_date(day):
            rec.update(child=groups[0] if len(groups)==1 else 'Điện đa nguồn',state='SOURCE_RESEARCH',source=url,reviewed=REVIEW_DATE.isoformat(),exposures=groups)
            return rec
        # Do not erase older valid B27 evidence; otherwise pending.
    if base['state']=='MULTI_BUSINESS_REVIEW':
        rec.update(state='MULTI_BUSINESS_REVIEW',source=base['evidence_url'],reviewed=base['reviewed_date'],exposures=tuple(x.strip() for x in base['proposed_child'].split('|')));return rec
    if base['state']=='ISSUER_CANDIDATE':
        rec.update(child=base['proposed_child'],state='SOURCE_RESEARCH',source=base['evidence_url'],reviewed=base['reviewed_date'],exposures=(base['proposed_child'],));return rec
    if base['state']=='ISSUER_REVIEW_EXPIRED':
        rec.update(state='ISSUER_REVIEW_EXPIRED');return rec
    # B27 context guard rejected the code on a board change; check the exact current parent/path
    # before using an independently labelled legacy candidate. Never imply verified listing.
    legacy=[(c,o) for p,path,c,o in LEGACY.get(row['symbol'],[]) if _matches(row,p,path)]
    if len(set(c for c,o in legacy))==1:
        rec.update(child=legacy[0][0],state='LEGACY_CANDIDATE',source=legacy[0][1]);return rec
    if base['state']=='ICB_CANDIDATE':
        rec.update(child=base['proposed_child'],state='ICB_RESEARCH',source='ICB full path');return rec
    if match and match[0]==row['parent']:
        rec.update(child=match[1],state='ICB_RESEARCH',source='ICB full path');return rec
    return rec


def catalog(doc,board='HOSE',review_day=None):
    day=review_day or dt.date.fromisoformat(doc['observed_date'])
    rows=[classify(r,day) for r in doc['rows'] if r['exchange']==board]
    if len({r['symbol'] for r in rows})!=len(rows):raise ValueError('duplicate subindustry symbol')
    by={r['symbol']:r for r in rows}; groups={}
    for r in rows:
        if r['state'].startswith('EXCLUDED_'):continue
        groups.setdefault(r['parent'],{}).setdefault(r['child'],[]).append(r['symbol'])
    return {'rows':by,'groups':{p:{c:sorted(v) for c,v in sorted(g.items())} for p,g in sorted(groups.items())}}


def members(cat,parent,child):
    g=cat['groups'].get(parent,{})
    return sorted(c for v in g.values() for c in v) if child==ALL else g.get(child,[])


def evidence_table(cat,parent):
    return pd.DataFrame([{'Mã':r['symbol'],'Nhóm con MIN':r['child'],'Ngành con chuẩn':r['canonical_child'],'Trạng thái':r['state'],'Nguồn':r['source'],'Rà soát':r['reviewed']} for r in cat['rows'].values() if r['parent']==parent and not r['state'].startswith('EXCLUDED_')])


def groups_table(result,cat,parent):
    # Individual metrics from existing parent calculation. No subindustry score, no volume totals.
    out=[]; stocks=result['stocks']
    for child,codes in cat['groups'].get(parent,{}).items():
        t=stocks.reindex(codes).reindex(columns=['% kỳ','RS kỳ']); n=len(codes); good=t['% kỳ'].count()
        valid=child!=PENDING and good>=2 and good/n>=.6
        states=Counter(cat['rows'][c]['state'] for c in codes)
        out.append({'Nhóm con MIN':child,'Số mã':n,'Độ phủ':f'{good}/{n}','% kỳ':t['% kỳ'].mean() if valid else float('nan'),'RS kỳ':t['RS kỳ'].mean() if valid and t['RS kỳ'].count()==good else float('nan'),'Bằng chứng':', '.join(f'{k}: {v}' for k,v in sorted(states.items()))})
    return pd.DataFrame(out)


def current_catalog(doc,board='HOSE'):
    # This is a current research view, not a historical classification/backtest.
    today=dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).date()
    return catalog(doc,board, max(today,dt.date.fromisoformat(doc['observed_date'])))

def exposures(doc,review_day=None):
    # Dated multi-source labels may overlap; never used in main/child scoring.
    c=catalog(doc,review_day=review_day);return {s:r for s,r in c['rows'].items() if r['source'].startswith('https://') and r['exposures']}
