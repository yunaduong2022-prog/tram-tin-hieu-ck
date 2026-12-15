"""Shared sector membership and dated exchange evidence, no vendor requests."""
from collections import defaultdict
from pathlib import Path

UNKNOWN = 'Chưa phân loại'
NON_SECTORS = {'VN30', 'Danh mục cũ của bạn', 'Họ Vingroup', 'Họ Gelex'}


def sector_memberships(codes, groups=None):
    if groups is None:
        from watchlist import GROUPS
        groups = GROUPS
    lookup = defaultdict(list)
    for group, members in groups.items():
        if group in NON_SECTORS or group.startswith('Họ '):
            continue
        for code in members:
            code = str(code).strip().upper()
            if group not in lookup[code]:
                lookup[code].append(group)
    return {str(code).strip().upper(): tuple(lookup[str(code).strip().upper()]) or (UNKNOWN,) for code in codes}


def metadata_rows(codes, asof=None, data_dir=None, groups=None):
    from price_colors import day_key, exchange
    from security_master import evidence
    day = day_key(asof)
    root = Path(data_dir) if data_dir is not None else Path(__file__).resolve().parent / 'data'
    known = evidence(root, day) if day else {}
    members = sector_memberships(codes, groups)
    rows = []
    for code, sectors in members.items():
        info = known.get(code, {})
        ex = exchange(info.get('exchange')) if info.get('security_type') != 'other' else ''
        rows.append({'Mã': code, 'Ngành': ' / '.join(sectors), 'Sàn': ex or UNKNOWN,
                     'Nhóm ngành': sectors, 'Ngày nguồn sàn': info.get('evidence_date') if ex else None,
                     'Nguồn sàn': info.get('source') if ex else None})
    return rows


def filter_rows(rows, industry='Tất cả', exchange='Tất cả', watch=None):
    watch = None if watch is None else {str(c).strip().upper() for c in watch}
    return [r for r in rows if (industry == 'Tất cả' or industry in r['Nhóm ngành'])
            and (exchange == 'Tất cả' or exchange == r['Sàn'])
            and (watch is None or r['Mã'] in watch)]
