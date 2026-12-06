"""Read-only FA screener adapter. Scoring stays in the existing VIP engines."""
import hashlib
import csv
import math
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

SCORE = 'Điểm FA'
GRADE = 'Xếp loại FA'
STATUS = 'Trạng thái FA'
PARTIAL = 'FA tài chính /85'
COLS = (SCORE, GRADE, STATUS, PARTIAL)


def finite(value, scale=100):
    try:
        v = float(value)
        return v if not isinstance(value, bool) and math.isfinite(v) and 0 <= v <= scale else None
    except (ValueError, TypeError, OverflowError):
        return None


def grade(score):
    if score is None:
        return 'Chưa đánh giá'
    return next(label for minimum, label in ((80, 'Rất tốt'), (65, 'Tốt'), (50, 'Khá'), (30, 'Trung bình'), (0, 'Yếu')) if score >= minimum)


def generic_coverage(vip, fd):
    sector = fd.get('FA ngành')
    weights = vip.FA_WEIGHTS.get(sector, {'ROE': 40, 'P/E': 30, 'P/B': 30})
    total = 0
    for k, w in weights.items():
        v = vip._f(fd.get(k))
        if v is not None and not (sector in vip.FA_WEIGHTS and k in vip.FA_SANITY and abs(v) > vip.FA_SANITY[k]):
            total += w
    return total


def score_one(code, fd, price, day, asof, vip, bank_review, research_rows, bank_prices, reference_codes, specialized_codes):
    score, tags, bank = vip.fa_score_for_symbol(code, fd, price_k=price, price_date=day, asof=asof)
    score = finite(score)
    partial = None
    status = 'Chưa đủ dữ liệu'
    if bank is not None:
        if score is not None:
            status = 'Đủ dữ liệu · BANK FA'
        elif code in research_rows:
            # Same precedence and same score function as vip_score_bridge.bank_shared_display.
            review = bank_review.score(research_rows[code], *bank_prices.get(code, (None, None, False)))
            score = finite(review.get('FA tham khảo /100'))
            if score is not None:
                status = 'Tham khảo · BANK FA ước tính'
            else:
                partial = finite(review.get('Tài chính /85'), 85)
                if partial is not None:
                    status = 'Thiếu P/B · chỉ có /85'
            if review.get('Rủi ro') == 'Cảnh báo' and (score is not None or partial is not None):
                status += ' · Cảnh báo rủi ro'
        if bank.get('risk') and 'Cảnh báo' not in status:
            status += ' · Cảnh báo rủi ro'
    elif score is not None:
        if code in reference_codes or any('tham chiếu' in str(t).lower() or 'tham khảo' in str(t).lower() for t in tags or []):
            status = 'Tham khảo'
        elif code in specialized_codes:
            status = 'Đủ điểm theo ngành · EOD ước tính'
        else:
            coverage = generic_coverage(vip, fd)
            status = 'Đủ chỉ tiêu FA' if coverage == 100 else f'Tham khảo · độ phủ {coverage}%'
    return (score, grade(score), status, partial)


def bank_rows(st, bank_review):
    # Follow the chart's fixed-config precedence, without showing an upload widget.
    try:
        config = st.secrets.get('bank_fixed_v2')
    except (FileNotFoundError, KeyError):
        config = None
    if config is not None:
        try:
            return bank_review.fixed_rows(config) or {}, False
        except (ValueError, TypeError, KeyError, UnicodeError, OSError, csv.Error):
            return {}, True
    return st.session_state.get(bank_review.STATE) or {}, False


def data_signature(root):
    # Include all local financial input revisions, not just the EOD key.
    files = sorted((Path(root) / 'data').glob('*.csv')) + [Path(root) / 'data/eod_meta.json']
    sig = []
    for path in files:
        try:
            stat = path.stat()
            sig.append((path.name, stat.st_size, stat.st_mtime_ns))
        except OSError:
            sig.append((path.name, -1, -1))
    return tuple(sig)


def enrich(data, daily, fund_map, asof, data_key, st, vip):
    import bank_web_review as review
    import reference_fa
    import bds_fa
    import ck_fa
    codes = tuple(sorted(set(data['Mã'].astype(str).str.strip().str.upper())))
    rows, config_error = bank_rows(st, review)
    # Only a per-session cache: uploaded/private bank inputs never enter st.cache_data.
    private_sig = hashlib.sha256(repr(rows).encode('utf-8')).hexdigest()
    fund_sig = hashlib.sha256(repr([(c, fund_map.get(c, {})) for c in codes]).encode('utf-8')).hexdigest()
    key = (str(data_key), str(asof), codes, data_signature(Path(__file__).resolve().parent), fund_sig, private_sig,
           datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).date().isoformat(), config_error)
    cached = st.session_state.get('_min_fa_filter_cache_v1')
    now = time.monotonic()
    if cached and cached[0] == key and now - cached[1] < 300:
        scores, errors = cached[2], cached[3]
    else:
        view = daily[['Mã', 'Ngày', 'Giá đóng cửa']].copy()
        view['Mã'] = view['Mã'].astype(str).str.strip().str.upper()
        view = view.dropna(subset=['Ngày']).sort_values('Ngày').drop_duplicates('Mã', keep='last').set_index('Mã')
        prices = review.current_prices(daily, asof)
        scores, errors = {}, 0
        for code in codes:
            if code not in view.index or code in ('VNINDEX', 'VN30', 'VN100', 'VNMIDCAP', 'VNSMALLCAP'):
                scores[code] = (None, grade(None), 'Chưa có EOD cổ phiếu', None)
                continue
            try:
                row = view.loc[code]
                scores[code] = score_one(code, fund_map.get(code, {}) or {}, row['Giá đóng cửa'], row['Ngày'], asof,
                                        vip, review, rows, prices, reference_fa.SYMBOLS, bds_fa.SYMBOLS | ck_fa.SYMBOLS)
            except Exception:
                # Fail closed for this symbol; never substitute an invented FA.
                scores[code] = (None, grade(None), 'Lỗi nguồn FA', None)
                errors += 1
        st.session_state['_min_fa_filter_cache_v1'] = (key, now, scores, errors)
    if config_error:
        st.warning('BANK FA: cấu hình dữ liệu quý không hợp lệ; không dùng dữ liệu tham khảo ngân hàng từ cấu hình này.')
    if errors:
        st.caption(f'{errors} mã không đọc được điểm FA; không gán điểm giả.')
    out = data.copy()
    up = out['Mã'].astype(str).str.strip().str.upper()
    for i, col in enumerate(COLS):
        out[col] = up.map({c: v[i] for c, v in scores.items()})
    out[SCORE] = pd.to_numeric(out[SCORE], errors='coerce')
    out[PARTIAL] = pd.to_numeric(out[PARTIAL], errors='coerce')
    return out


def filter_scores(data, minimum):
    if minimum <= 0:
        return data
    if SCORE not in data:
        return data.iloc[0:0]
    values = pd.to_numeric(data[SCORE], errors='coerce')
    return data.loc[values.between(minimum, 100)]
