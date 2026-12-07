"""Ngành > Vị thế cổ phiếu ngành: chọn một ngành, xem cổ phiếu nào đang dẫn đầu và cổ phiếu nào tụt lại.

Mục tiêu: tìm MÃ DẪN ĐẦU, không chỉ tìm ngành mạnh. Với ngành được chọn, trang hiển thị:
    1) Bảng xếp hạng toàn bộ mã trong ngành (hạng RS, giá, Score, RS, ROE, trạng thái, vị thế).
    2) Bốn góc nhìn, mỗi góc nhìn là danh sách thẻ (cùng bố cục thẻ MUA / CHỜ MUA của app):
       - Mạnh nhất ngành theo RS
       - Xu hướng tăng và thanh khoản cải thiện
       - Đang tích lũy, gần điểm mua hoặc đã vượt nền
       - Yếu hơn ngành hoặc có tín hiệu suy yếu
    3) Dưới bảng xếp hạng: bảng nhiệt tăng trưởng LNST công ty mẹ (YoY) theo quý của ngành (data/lnst_quy.csv).
    4) Bảng xếp hạng cơ bản của ngành theo snapshot nguồn (data/xep_hang_nganh.csv): hạng tổng / tài chính / kinh doanh, định giá,
       ROE, ROA, doanh thu, lợi nhuận. Một file cho nhiều ngành; ngành nào có dòng trong file thì tự hiện bảng.
    Thẻ chỉ bổ sung một khối "Vị thế trong ngành" (hạng RS, RS so với ngành, thanh khoản), không thêm chỉ báo mới.

Mọi nhãn theo quy tắc ở CFG bên dưới. Phần tính (build_sector_frame) không phụ thuộc Streamlit.
Chỉ để tham khảo, không phải khuyến nghị đầu tư.
"""
from __future__ import annotations

import html as _html
import inspect
import os
import re

import numpy as np
import pandas as pd
import streamlit as st

import engine as E
import sector_dashboard as SD
import waiting_buy as WB

# ------------------------------------------------------------------ QUY TẮC (sửa ở đây)
CFG = {
    "leader_top_n": 3,        # số mã dẫn đầu RS tối đa (ngành ít mã thì lấy tối đa 1/2 số mã)
    "leader_min_rs": E.RS_STABLE,   # mã dẫn đầu phải có RS20 >= ngưỡng này (không gọi "dẫn đầu" khi chính nó cũng thua thị trường)
    "ret_sessions": 20,       # luật "yếu hơn ngành" luôn đo trên 20 phiên (không phụ thuộc khung xếp hạng đang chọn, tránh nhiễu 1 phiên)
    "liq_up": 1.10,           # GTGD TB 5 phiên / TB 20 phiên >= ngưỡng => thanh khoản cải thiện
    "weak_gap": -3.0,         # yếu hơn ngành: hiệu suất 20 phiên thấp hơn TB ngành từ x điểm % ...
    "min_stocks": 3,          # ngành có ít hơn ngần này mã thì xếp hạng chỉ mang tính tham khảo
}

# Khung xếp hạng RS: số phiên giao dịch. Tháng = 20 phiên để khớp RS20 của app.
PERIODS = {"Ngày": 1, "Tuần": 5, "Tháng": 20, "3 Tháng": 63}
DEFAULT_PERIOD = "Tháng"

VIEW_LEAD, VIEW_TREND, VIEW_ACCUM, VIEW_WEAK = (
    "Mạnh nhất theo RS", "Xu hướng tăng + thanh khoản", "Tích lũy / gần điểm mua", "Yếu hơn ngành / suy yếu")
VIEWS = [VIEW_LEAD, VIEW_TREND, VIEW_ACCUM, VIEW_WEAK]
VIEW_HELP = {
    VIEW_LEAD: "Các mã có RS cao nhất ngành ở khung đang chọn (Ngày / Tuần / Tháng / 3 Tháng, so với VN-Index hoặc proxy thị trường), chưa có tín hiệu suy yếu.",
    VIEW_TREND: "Giá trên MA20, MA10 trên MA20, trung hạn không giảm, và dòng tiền đang quay lại (GTGD 5 phiên so với TB20, "
                "khối lượng tăng dần hoặc dòng tiền sớm).",
    VIEW_ACCUM: "Các mã thuộc nhóm *Điểm mua đã xác nhận* hoặc *Sắp có điểm mua* của mục Chờ mua: đã có tín hiệu mua, "
                "đang test hỗ trợ, siết nền giá hoặc gần vùng mua.",
    VIEW_WEAK: "Mã có tín hiệu hạ tỷ trọng / suy yếu, tín hiệu bán giá-khối lượng, hoặc thua trung bình ngành rõ rệt "
               "khi giá nằm dưới MA20.",
}
# Thứ tự ưu tiên trong góc nhìn "Tích lũy / gần điểm mua" (mã có thể mua ngay trước, rồi tới các trạng thái chờ)
_ACCUM_ORDER = {WB.GOOD_ENTRY: 0, WB.BUY_SIGNAL: 1, WB.WATCH: 2, WB.NEAR_ZONE: 3, WB.EARLY_UP: 4, WB.ACCUM: 5}

CSS = """
<style>
.srt-wrap{overflow-x:auto;border:1px solid var(--line);border-radius:10px;background:var(--card);margin-bottom:10px}
.srt{border-collapse:collapse;width:100%;font-size:13px;color:var(--txt);table-layout:auto}
.srt th{background:var(--bg2);color:var(--txt2);font-weight:700;text-align:center;padding:9px 6px;border-bottom:1px solid var(--line);
  line-height:1.3;white-space:normal;vertical-align:middle}
.srt td{padding:8px 6px;border-bottom:1px solid var(--line2);text-align:center;vertical-align:middle;line-height:1.4}
.srt tbody tr:hover td{background:var(--line2)}
.srt td.code{font-weight:800;color:var(--accent);white-space:nowrap}
.srt td.txt{text-align:left;white-space:normal;word-break:break-word;min-width:190px}
.srt td.num{white-space:nowrap}
.srt .pos{color:var(--green)}.srt .neg{color:var(--red)}
.sr-ctx{background:var(--card2);border:1px solid var(--line2);border-radius:12px;padding:10px 12px;margin:2px 0 14px}
.sr-ctx-t{font-size:11.5px;font-weight:800;letter-spacing:.4px;text-transform:uppercase;color:var(--muted);margin-bottom:7px}
.sr-chips{display:flex;flex-wrap:wrap;gap:6px}
.sr-chip{display:inline-block;padding:3px 10px;border-radius:999px;font-size:12.5px;font-weight:700;
  background:var(--tag-gray-bg);color:var(--tag-gray-fg)}
.sr-chip.g{background:var(--tag-green-bg);color:var(--tag-green-fg)}
.sr-chip.a{background:var(--tag-amber-bg);color:var(--tag-amber-fg)}
.sr-chip.r{background:var(--tag-red-bg);color:var(--red)}
.sr-why{font-size:13px;line-height:1.5;color:var(--txt);margin-top:8px}
.srt td.heat{white-space:nowrap;font-variant-numeric:tabular-nums;color:var(--txt2);font-weight:600}
.srt td.agg,.srt tr.agg td{border-top:1px solid var(--line);border-bottom:1px solid var(--line);font-weight:800}
.srt td.na{color:var(--muted)}
.sr-sec{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 18px;margin:6px 0 16px}
.sr-sec b{color:var(--txt2)}
.sr-sec span{display:inline-block;margin-right:18px;font-size:13.5px;color:var(--muted)}
.snap-head{display:flex;justify-content:space-between;align-items:center;gap:12px;margin:6px 0 10px}
.snap-title{font-size:17px;font-weight:800;color:var(--txt2);letter-spacing:.2px;text-transform:uppercase;display:flex;align-items:center;gap:10px}
.snap-title:before{content:"";display:inline-block;width:5px;height:22px;border-radius:3px;background:#6A3FD1}
.snap-upd{font-size:12.5px;color:var(--muted);white-space:nowrap}
.snap-wrap{overflow-x:auto;border:1px solid var(--line);border-radius:12px;background:var(--card);margin-bottom:8px}
.snap{border-collapse:collapse;width:100%;font-size:13.5px;color:var(--txt)}
.snap thead th{background:#6A3FD1;color:#fff;font-weight:700;text-align:center;padding:11px 8px;line-height:1.3;vertical-align:middle;
  border-right:1px solid rgba(255,255,255,.18);white-space:normal}
.snap thead th:last-child{border-right:0}
.snap thead th small{display:block;font-weight:500;font-size:11px;opacity:.85}
.snap td{padding:9px 10px;border-bottom:1px solid var(--line2);text-align:center;vertical-align:middle;white-space:nowrap;font-variant-numeric:tabular-nums}
.snap tbody tr:nth-child(even) td{background:var(--card2)}
.snap tbody tr:hover td{background:var(--line2)}
.snap td.stt{font-weight:800;color:var(--txt2)}
.snap td.code{font-weight:800;color:var(--txt2)}
.snap td.rk{font-weight:700;color:#8F6BFF}
.snap td.n{text-align:right;padding-right:14px}
.snap td.n.b{font-weight:600;color:var(--txt2)}
.snap td.pos{color:var(--green);font-weight:600}.snap td.neg{color:var(--red);font-weight:600}
</style>
"""


# ------------------------------------------------------------------ TÍNH TOÁN (không phụ thuộc Streamlit)
def _num(x, default=np.nan) -> float:
    try:
        v = float(x)
        return v if np.isfinite(v) else default
    except (TypeError, ValueError):
        return default


def _stock_stats(raw: pd.DataFrame, symbols: list[str], mkt: pd.Series) -> pd.DataFrame:
    """Hiệu suất và RS theo từng khung (Ngày / Tuần / Tháng / 3 Tháng) + GTGD 5 phiên / TB20.

    RS = (giá cuối / giá đầu kỳ của mã) / (chỉ số thị trường cuối / đầu kỳ), cùng công thức RS20 của engine.
    GTGD xấp xỉ = giá đóng cửa × khối lượng.
    """
    d = SD._clean(raw)
    rows = []
    for sym in symbols:
        g = d[d["Mã"] == sym].sort_values("Ngày")
        close, dates = g["Giá đóng cửa"].to_numpy(float), g["Ngày"].to_numpy()
        hi_a = pd.to_numeric(g["Giá cao nhất"], errors="coerce").to_numpy(float) if "Giá cao nhất" in g else np.full(len(g), np.nan)
        lo_a = pd.to_numeric(g["Giá thấp nhất"], errors="coerce").to_numpy(float) if "Giá thấp nhất" in g else np.full(len(g), np.nan)
        row = {"Mã": sym}
        for label, n in PERIODS.items():
            ret = rs = np.nan
            if len(close) > n and close[-n - 1] > 0:
                ret = (close[-1] / close[-n - 1] - 1) * 100
                m0, m1 = mkt.get(pd.Timestamp(dates[-n - 1]), np.nan), mkt.get(pd.Timestamp(dates[-1]), np.nan)
                if pd.notna(m0) and pd.notna(m1) and m0 > 0 and m1 > 0:
                    rs = (close[-1] / close[-n - 1]) / (m1 / m0)
            row[f"Hiệu suất {label}"], row[f"RS {label}"] = ret, rs
            # Biên độ giá: thấp nhất / cao nhất trong đúng n phiên gần nhất (Ngày = nến của phiên mới nhất)
            hi, lo = (np.nanmax(hi_a[-n:]), np.nanmin(lo_a[-n:])) if len(close) >= n and not np.isnan(hi_a[-n:]).all() and not np.isnan(lo_a[-n:]).all() else (np.nan, np.nan)
            row[f"Cao {label}"], row[f"Thấp {label}"] = hi, lo
        liq = np.nan
        vol = g["Khối lượng khớp lệnh"].to_numpy(float)
        if len(g) >= 20 and not np.isnan(vol[-20:]).any():
            val = close * vol
            m20 = val[-20:].mean()
            liq = val[-5:].mean() / m20 if m20 > 0 else np.nan
        row["Thanh khoản 5p/TB20"] = liq
        rows.append(row)
    return pd.DataFrame(rows)


def build_sector_frame(symbols: list[str], res_df: pd.DataFrame, wait_df: pd.DataFrame, raw: pd.DataFrame,
                       fund_map: dict | None = None, mkt: pd.Series | None = None, period: str = DEFAULT_PERIOD) -> pd.DataFrame:
    """Bảng một dòng / mã trong ngành, kèm hạng RS, RS so với ngành và các cờ phân loại 4 góc nhìn."""
    fund_map = fund_map or {}
    syms = list(dict.fromkeys(str(s).upper() for s in symbols))
    scr = res_df[res_df["Mã"].isin(syms)].copy()
    if scr.empty:
        return pd.DataFrame()
    wcols = [c for c in ("Mã", "Trạng thái", "Danh sách", "Hành động", "Hành động bán", "Lý do") if c in wait_df.columns]
    d = scr.merge(wait_df[wcols], on="Mã", how="left")
    if mkt is None:
        mkt = E.market_series(raw)[0]
    d = d.merge(_stock_stats(raw, list(d["Mã"]), mkt), on="Mã", how="left")
    n = len(d)

    # Hạng RS ở cả 4 khung (để thấy mã mạnh bền hay chỉ bật 1-2 phiên) và chênh lệch với trung bình đều của ngành
    for label in PERIODS:
        d[f"Hạng {label}"] = d[f"RS {label}"].rank(ascending=False, method="min").astype("Int64")
        d[f"Chênh {label}"] = d[f"Hiệu suất {label}"] - d[f"Hiệu suất {label}"].mean()
    # Cột của khung đang chọn
    d["RS"] = d[f"RS {period}"]
    d["Hạng RS"] = d[f"Hạng {period}"]
    d["Hiệu suất (%)"] = d[f"Hiệu suất {period}"]
    d["Cao nhất"], d["Thấp nhất"] = d[f"Cao {period}"], d[f"Thấp {period}"]
    d["Biên độ (%)"] = (d["Cao nhất"] / d["Thấp nhất"] - 1) * 100
    d["Biên độ giá"] = [("—" if pd.isna(lo) or pd.isna(hi) else f"{lo:,.2f} – {hi:,.2f}")
                        for lo, hi in zip(d["Thấp nhất"], d["Cao nhất"])]
    d["RS vs ngành"] = d[f"Chênh {period}"]          # điểm %, so với trung bình đều của ngành cùng kỳ
    sector_ret = d["Hiệu suất (%)"].mean()
    d["ROE (%)"] = d["Mã"].map(lambda c: _num((fund_map.get(c) or {}).get("ROE")))
    d["P/E"] = d["Mã"].map(lambda c: _num((fund_map.get(c) or {}).get("P/E")))
    d["P/B"] = d["Mã"].map(lambda c: _num((fund_map.get(c) or {}).get("P/B")))

    price, ma20 = pd.to_numeric(d["Giá"], errors="coerce"), pd.to_numeric(d["MA20"], errors="coerce")
    above_ma20 = price > ma20
    liq = d["Thanh khoản 5p/TB20"]

    # --- Yếu hơn ngành / suy yếu
    risk_list = d["Danh sách"].eq(WB.L_RISK)
    sell_sig = d["Hành động bán"].eq("BÁN") | (pd.to_numeric(d["PV_signal"], errors="coerce") < 0)
    gap_ref = d["Chênh Tháng"]          # luật yếu hơn ngành luôn đo trên 20 phiên
    lag = (gap_ref <= CFG["weak_gap"]) & ~above_ma20
    d["_weak"] = (risk_list | sell_sig | lag).fillna(False)
    d["Lý do yếu"] = [
        "; ".join(x for x in (
            "đã có tín hiệu hạ tỷ trọng / xu hướng suy yếu" if rl else "",
            "có tín hiệu bán (giá-khối lượng)" if ss else "",
            f"thua trung bình ngành {abs(gap):.1f} điểm % và nằm dưới MA20" if lg else "") if x)
        for rl, ss, lg, gap in zip(risk_list, sell_sig, lag, gap_ref)]

    # --- Mạnh nhất theo RS
    top_n = max(1, min(CFG["leader_top_n"], n // 2))
    d["_lead"] = ((d["Hạng RS"] <= top_n) & (d["RS"] >= CFG["leader_min_rs"]) & ~d["_weak"]).fillna(False)

    # --- Xu hướng tăng + thanh khoản cải thiện
    trend_up = above_ma20 & d["Trend_NganHan"].eq("TĂNG") & d["Trend_TrungHan"].ne("GIẢM")
    liq_ok = (liq >= CFG["liq_up"]) | d["VolStep"].fillna(False).astype(bool) | d["EarlyFlow"].fillna(False).astype(bool)
    d["_trend_up"] = trend_up.fillna(False)
    d["_liq_ok"] = liq_ok.fillna(False)
    d["_trend"] = (d["_trend_up"] & d["_liq_ok"] & ~d["_weak"])

    # --- Tích lũy / gần điểm mua / đã vượt nền
    d["_accum"] = d["Danh sách"].isin([WB.G1, WB.G2]) & ~d["_weak"]

    # Cột Trạng thái trên bảng: ghi chú Wyckoff (đứng trước) + trạng thái Chờ mua (bỏ khi Wyckoff chưa xác định: "-" hoặc "Đi ngang")
    wy = d["Wyckoff"].fillna("-").astype(str).str.strip() if "Wyckoff" in d else pd.Series("-", index=d.index)
    d["Trạng thái + Wyckoff"] = [st_ if w in ("-", "", "Đi ngang") else f"Wyckoff: {w} · {st_}" for st_, w in zip(d["Trạng thái"].astype(str), wy)]

    d["Xu hướng"] = np.where(d["_trend_up"], "Tăng", np.where(above_ma20.fillna(False), "Trung tính", "Yếu"))

    def tags(r):
        t = []
        if r["_lead"]: t.append("Dẫn đầu RS")
        if r["_trend"]: t.append("Tăng + dòng tiền")
        if r["_accum"]: t.append("Có thể mua ngay" if r.get("Hành động") == "Vào ngay" else "Tích lũy / gần điểm mua")
        if r["_weak"]: t.append("Yếu / suy yếu")
        return " · ".join(t) if t else "Trung tính"
    d["Vị thế"] = d.apply(tags, axis=1)
    d.attrs["sector_ret"] = float(sector_ret) if pd.notna(sector_ret) else np.nan
    d.attrs["n"] = n
    d.attrs["top_n"] = top_n
    d.attrs["period"] = period
    return d.sort_values(["Hạng RS", "Score"], ascending=[True, False], na_position="last").reset_index(drop=True)


def view_frame(d: pd.DataFrame, view: str) -> pd.DataFrame:
    """Các mã thuộc một góc nhìn, đã sắp xếp theo thứ tự ưu tiên của góc nhìn đó."""
    if d.empty:
        return d
    if view == VIEW_LEAD:
        return d[d["_lead"]].sort_values("Hạng RS")
    if view == VIEW_TREND:
        return d[d["_trend"]].sort_values(["Score", "RS"], ascending=False)
    if view == VIEW_ACCUM:
        x = d[d["_accum"]].copy()
        x["_o"] = x["Trạng thái"].map(_ACCUM_ORDER).fillna(9)
        return x.sort_values(["_o", "Score"], ascending=[True, False]).drop(columns="_o")
    return d[d["_weak"]].sort_values("Chênh Tháng")


# ------------------------------------------------------------------ KHỐI "VỊ THẾ TRONG NGÀNH" TRÊN THẺ
def _fmt(x, f="{:.2f}", na="—"):
    return na if pd.isna(x) else f.format(x)


def context_html(r: pd.Series, view: str, n: int, period: str = DEFAULT_PERIOD) -> str:
    """Khối ngữ cảnh ngành gắn vào thẻ MUA / CHỜ MUA: hạng RS, RS so với ngành, thanh khoản và lý do mã nằm ở góc nhìn này."""
    esc = _html.escape
    rank, gap, liq = r["Hạng RS"], r["RS vs ngành"], r["Thanh khoản 5p/TB20"]
    chips = []
    if pd.notna(rank):
        chips.append((f"Hạng RS {period} {int(rank)}/{n}", "g" if int(rank) <= max(1, n // 3) else "r" if int(rank) > n - max(1, n // 3) else ""))
    if pd.notna(gap):
        chips.append((f"{gap:+.1f} điểm % so với ngành ({period})", "g" if gap > 0 else "r"))
    if pd.notna(liq):
        chips.append((f"GTGD 5p/TB20 {liq:.1f}x", "g" if liq >= CFG["liq_up"] else "a" if liq < 0.9 else ""))
    if pd.notna(r.get("Thấp nhất")) and pd.notna(r.get("Cao nhất")):
        chips.append((f"Biên độ {period}: {r['Thấp nhất']:,.2f} – {r['Cao nhất']:,.2f}", ""))
    chips.append((f"Xu hướng {str(r['Xu hướng']).lower()}", {"Tăng": "g", "Yếu": "r"}.get(r["Xu hướng"], "")))
    if view == VIEW_LEAD:
        why = f"RS {period} {_fmt(r['RS'])}, đứng thứ {int(rank)} trong {n} mã của ngành." if pd.notna(rank) else ""
    elif view == VIEW_TREND:
        why = "Giá trên MA20, MA10 trên MA20 và dòng tiền đang quay lại."
    elif view == VIEW_ACCUM:
        why = f"Mục Chờ mua xếp ở trạng thái: {r['Trạng thái']}."
    else:
        why = (str(r["Lý do yếu"])[:1].upper() + str(r["Lý do yếu"])[1:] + ".") if r.get("Lý do yếu") else ""
    return ('<div class="sr-ctx"><div class="sr-ctx-t">Vị thế trong ngành</div><div class="sr-chips">'
            + "".join(f'<span class="sr-chip {c}">{esc(t)}</span>' for t, c in chips)
            + "</div>" + (f'<div class="sr-why">{esc(why)}</div>' if why else "") + "</div>")


# ------------------------------------------------------------------ TĂNG TRƯỞNG LNST CÔNG TY MẸ THEO QUÝ (YoY)
RUBBER_RANK_PATH = "data/cao_su_q3_2026.csv"


def rubber_rank_html(path: str = RUBBER_RANK_PATH) -> tuple[str, int]:
    """Bảng xếp hạng tài chính/kinh doanh ngành cao su Q3/26 từ snapshot người dùng cung cấp."""
    if not os.path.exists(path):
        return "", 0
    try:
        d = pd.read_csv(path, encoding="utf-8-sig")
    except (OSError, pd.errors.ParserError, UnicodeDecodeError):
        return "", 0
    if d.empty or "Vốn hóa (tỷ đồng)" not in d.columns:
        return "", 0
    d["Vốn hóa (tỷ đồng)"] = pd.to_numeric(d["Vốn hóa (tỷ đồng)"], errors="coerce")
    # Luôn áp dụng ngưỡng tại lúc hiển thị, không chỉ dựa vào dữ liệu đã lọc sẵn.
    d = d[d["Vốn hóa (tỷ đồng)"] >= 1000].copy()
    if d.empty:
        return "", 0

    esc = _html.escape
    cols = ["STT", "Mã CP", "Xếp hạng", "Xếp hạng tài chính", "Xếp hạng kinh doanh",
            "Vốn hóa (tỷ đồng)", "KLGD MA20 (CP)", "EPS (đồng/CP)", "P/E", "P/B",
            "Giá trị sổ sách (đồng/CP)", "ROE (%)", "ROA (%)", "DTT", "LNST công ty mẹ"]
    head = "".join(f"<th>{esc(c).replace(' (', '<br>(')}</th>" for c in cols)
    formats = {
        "Vốn hóa (tỷ đồng)": "{:,.0f}", "KLGD MA20 (CP)": "{:,.0f}",
        "EPS (đồng/CP)": "{:,.0f}", "P/E": "{:.2f}", "P/B": "{:.2f}",
        "Giá trị sổ sách (đồng/CP)": "{:,.0f}", "ROE (%)": "{:.2f}%",
        "ROA (%)": "{:.2f}%", "DTT": "{:,.1f}", "LNST công ty mẹ": "{:,.1f}",
    }
    rows = []
    for _, r in d.iterrows():
        cells = []
        for c in cols:
            v = r.get(c)
            if pd.isna(v):
                rendered = "-"
            elif c == "Mã CP":
                rendered = esc(str(v))
            elif c in ("DTT", "LNST công ty mẹ"):
                number = float(v)
                rendered = f"{number:,.0f}" if number.is_integer() else f"{number:,.1f}"
            elif c in formats:
                rendered = formats[c].format(float(v))
            else:
                rendered = str(int(float(v))) if c in ("STT", "Xếp hạng", "Xếp hạng tài chính", "Xếp hạng kinh doanh") else esc(str(v))
            cls = "code" if c == "Mã CP" else "num"
            cells.append(f'<td class="{cls}">{rendered}</td>')
        rows.append("<tr>" + "".join(cells) + "</tr>")
    return f'<div class="srt-wrap"><table class="srt"><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>', len(d)


# ------------------------------------------------------------------ BẢNG XẾP HẠNG CƠ BẢN NGÀNH (SNAPSHOT NGUỒN)
SNAP_PATH = "data/xep_hang_nganh.csv"
SNAP_ID = ["Ngành", "Nhóm trong app", "Kỳ", "Cập nhật", "STT", "Mã CP"]
# (cột trong file, tiêu đề, đơn vị nhỏ dưới tiêu đề, kiểu hiển thị): rk = hạng, n = số, b = số đậm, pct = %, g = tăng trưởng tô xanh/đỏ, int = số nguyên
SNAP_RANK = [("Xếp hạng", "Xếp hạng", "", "rk"), ("Xếp hạng tài chính", "Xếp hạng tài chính", "", "rk0"),
             ("Xếp hạng kinh doanh", "Xếp hạng kinh doanh", "", "rk0"), ("Vốn hóa (tỷ đồng)", "Vốn hóa", "", "n"),
             ("KLGD MA20 (CP)", "KLGD MA20", "(CP)", "n")]
SNAP_VIEWS = {
    "Định giá & hiệu quả": SNAP_RANK + [("EPS (đồng/CP)", "EPS", "(Đồng/CP)", "n"), ("P/E", "P/E", "", "n"), ("P/B", "P/B", "", "n"),
                                       ("Giá trị sổ sách (đồng/CP)", "Giá trị sổ sách", "(Đồng/CP)", "n"), ("ROE (%)", "ROE", "", "pct"),
                                       ("ROA (%)", "ROA", "", "pct")],
    "Doanh thu & lợi nhuận": SNAP_RANK + [("Số CP lưu hành (CP)", "Số CP lưu hành", "(CP)", "int"), ("DTT", "DTT", "", "n"),
                                         ("LNST công ty mẹ", "LNST", "công ty mẹ", "n"),
                                         ("Tăng trưởng DTT (YoY %)", "Tăng trưởng DTT", "(YoY)", "g"),
                                         ("Tăng trưởng LNST công ty mẹ (YoY %)", "Tăng trưởng LNST", "công ty mẹ (YoY)", "g")],
}
SNAP_DEFAULT_VIEW = "Định giá & hiệu quả"
SNAP_MIN_CAP = 900          # chỉ hiện mã có vốn hóa TRÊN ngưỡng này (tỷ đồng); đặt 0 để hiện tất cả


def _sig3(v: float) -> str:
    """3 chữ số có nghĩa như bảng nguồn: >=100 -> 0 số lẻ, >=10 -> 1, còn lại 2. Dấu trừ dùng ký tự '−'."""
    a = abs(v)
    t = f"{a:,.0f}" if a >= 100 else f"{a:.1f}" if a >= 10 else f"{a:.2f}"
    return ("−" if v < 0 and float(t.replace(",", "")) != 0 else "") + t


@st.cache_data(show_spinner=False, max_entries=2)
def load_snapshots(path: str = SNAP_PATH, mtime: float = 0.0) -> pd.DataFrame:
    """data/xep_hang_nganh.csv: mỗi dòng một mã của một ngành ở một kỳ. Thiếu file hoặc sai định dạng thì trả bảng rỗng."""
    if not os.path.exists(path):
        return pd.DataFrame()
    try:
        d = pd.read_csv(path, encoding="utf-8-sig")
    except (OSError, pd.errors.ParserError, UnicodeDecodeError):
        return pd.DataFrame()
    d.columns = [str(c).strip() for c in d.columns]
    if not {"Ngành", "Mã CP"} <= set(d.columns):
        return pd.DataFrame()
    for c in d.columns:
        if c not in ("Ngành", "Nhóm trong app", "Kỳ", "Cập nhật", "Mã CP"):
            d[c] = pd.to_numeric(d[c].astype(str).str.replace(",", "").str.replace("−", "-").str.replace("%", "").str.strip(), errors="coerce")
    d["Mã CP"] = d["Mã CP"].astype(str).str.upper().str.strip()
    for c in ("Nhóm trong app", "Kỳ", "Cập nhật"):
        if c not in d.columns:
            d[c] = ""
        d[c] = d[c].fillna("").astype(str).str.strip()
    return d


def snapshot_for(d: pd.DataFrame, sector: str) -> pd.DataFrame:
    """Dòng của ngành đang chọn: khớp tên ngành trong app (cột 'Nhóm trong app') hoặc tên ngành theo nguồn. Nhiều kỳ thì lấy bản cập nhật mới nhất."""
    if d is None or d.empty:
        return pd.DataFrame()
    key = str(sector).strip().casefold()
    m = (d["Nhóm trong app"].str.casefold() == key) | (d["Ngành"].astype(str).str.strip().str.casefold() == key)
    x = d[m].copy()
    if x.empty:
        return x
    x["_dt"] = pd.to_datetime(x["Cập nhật"], dayfirst=True, errors="coerce")
    best = x.sort_values("_dt", ascending=False, kind="stable").iloc[0]
    x = x[(x["Ngành"] == best["Ngành"]) & (x["Kỳ"] == best["Kỳ"]) & (x["Cập nhật"] == best["Cập nhật"])]
    sort_key = "STT" if "STT" in x.columns and x["STT"].notna().any() else "Vốn hóa (tỷ đồng)"
    return x.sort_values(sort_key, ascending=(sort_key == "STT"), kind="stable").drop(columns="_dt").reset_index(drop=True)


def snapshot_html(x: pd.DataFrame, view: str) -> str:
    """Bảng kiểu nguồn: tiêu đề tím, STT, mã, hạng, rồi các chỉ tiêu của nhóm đang chọn. Ô trống hiện '-'."""
    esc = _html.escape
    cols = SNAP_VIEWS[view]
    first = x.iloc[0]
    head = ('<tr><th>STT</th><th>Mã CP</th>'
            + "".join(f"<th>{esc(t)}" + (f"<small>{esc(u)}</small>" if u else "") + "</th>" for _, t, u, _ in cols) + "</tr>")
    rows = []
    for i, r in x.iterrows():
        stt = r.get("STT")
        cells = [f'<td class="stt">{int(stt) if pd.notna(stt) else i + 1}</td>', f'<td class="code">{esc(str(r["Mã CP"]))}</td>']
        for c, _, _, kind in cols:
            v = r.get(c)
            if v is None or pd.isna(v):
                cells.append('<td class="n">-</td>' if kind not in ("rk", "rk0") else "<td>-</td>")
            elif kind in ("rk", "rk0"):
                cells.append(f'<td class="{"rk" if kind == "rk" else ""}">{int(v)}</td>')
            elif kind == "int":
                cells.append(f'<td class="n b">{v:,.0f}</td>')
            elif kind == "pct":
                cells.append(f'<td class="n">{_sig3(float(v))}%</td>')
            elif kind == "g":
                cells.append(f'<td class="n {"pos" if v > 0 else "neg" if v < 0 else ""}">{_sig3(float(v))}%</td>')
            elif c in ("Vốn hóa (tỷ đồng)", "KLGD MA20 (CP)", "Giá trị sổ sách (đồng/CP)", "EPS (đồng/CP)"):
                cells.append(f'<td class="n b">{("−" if v < 0 else "") + f"{abs(v):,.0f}"}</td>')
            else:
                cells.append(f'<td class="n b">{_sig3(float(v))}</td>')
        rows.append("<tr>" + "".join(cells) + "</tr>")
    title = f"BẢNG XẾP HẠNG NGÀNH {esc(str(first['Ngành']).upper())}" + (f" - {esc(first['Kỳ'])}" if first["Kỳ"] else "")
    upd = f'<div class="snap-upd">Cập nhật: {esc(first["Cập nhật"])}</div>' if first["Cập nhật"] else ""
    return (f'<div class="snap-head"><div class="snap-title">{title}</div>{upd}</div>'
            f'<div class="snap-wrap"><table class="snap"><thead>{head}</thead><tbody>{"".join(rows)}</tbody></table></div>')


LNST_PATH = "data/lnst_quy.csv"     # cột: Ngành, Mã, Vốn hóa, Thanh khoản (CP), Q3/24, ..., Tổng hợp (1 = dòng tổng cả ngành); số %, để trống nếu chưa có
_LNST_Q = re.compile(r"^Q[1-4]/\d{2}$")
_LNST_SCALE = 100.0                  # |tăng trưởng| từ mức này trở lên tô đậm nhất


def load_lnst(path: str = LNST_PATH) -> pd.DataFrame:
    """Đọc data/lnst_quy.csv. Không có file hoặc lỗi đọc thì trả bảng rỗng (trang vẫn chạy bình thường)."""
    try:
        df = pd.read_csv(path, encoding="utf-8-sig")
    except (OSError, ValueError, pd.errors.ParserError):
        return pd.DataFrame()
    df.columns = [str(c).strip() for c in df.columns]
    if not {"Ngành", "Mã"} <= set(df.columns):
        return pd.DataFrame()
    df["Ngành"], df["Mã"] = df["Ngành"].astype(str).str.strip(), df["Mã"].astype(str).str.strip()
    return df


def _pct_text(v: float) -> str:
    """Cùng kiểu hiển thị với bảng nguồn: >=100 không lẻ (có dấu phẩy nghìn), 10-100 một số lẻ, dưới 10 hai số lẻ."""
    a = abs(v)
    return f"{v:,.0f}%" if a >= 100 else f"{v:.1f}%" if a >= 10 else f"{v:.2f}%"


def _heat_bg(v: float) -> str:
    """Nền ô: xanh khi lãi tăng, đỏ khi giảm / lỗ; càng lệch xa 0 càng đậm (bão hòa ở ±_LNST_SCALE%)."""
    if pd.isna(v) or abs(v) < 1:
        return ""
    a = 0.12 + 0.50 * min(abs(v) / _LNST_SCALE, 1.0)
    return f"background:rgba({'22,163,74' if v > 0 else '220,38,38'},{a:.2f})"


def lnst_sector_html(df: pd.DataFrame, sector: str) -> str:
    """Bảng nhiệt LNST công ty mẹ YoY của một ngành. Rỗng nếu chưa có dữ liệu cho ngành đó."""
    if df is None or df.empty:
        return ""
    d = df[df["Ngành"].str.casefold() == str(sector).strip().casefold()]
    if d.empty:
        return ""
    qcols = [c for c in d.columns if _LNST_Q.match(c)]
    if not qcols:
        return ""
    esc = _html.escape
    head = "<th>Mã CP</th><th>Vốn hóa</th><th>Thanh khoản<br>(CP)</th>" + "".join(f"<th>{esc(q)}</th>" for q in qcols)
    rows = []
    for _, r in d.iterrows():
        # dòng tổng hợp cả ngành: cột "Tổng hợp" = 1, hoặc Mã trùng tên ngành
        agg = r["Mã"].casefold() == str(sector).strip().casefold() or pd.to_numeric(r.get("Tổng hợp"), errors="coerce") == 1
        tds = [f'<td class="code">{esc(r["Mã"])}</td>']
        for c in ("Vốn hóa", "Thanh khoản (CP)"):
            v = pd.to_numeric(r.get(c), errors="coerce")
            tds.append(f'<td class="num">{"-" if pd.isna(v) else f"{v:,.0f}"}</td>')
        for q in qcols:
            v = pd.to_numeric(r[q], errors="coerce")
            tds.append('<td class="num na">-</td>' if pd.isna(v)
                       else f'<td class="num heat" style="{_heat_bg(v)}">{_pct_text(float(v))}</td>')
        rows.append(("<tr class='agg'>" if agg else "<tr>") + "".join(tds) + "</tr>")
    return f'<div class="srt-wrap"><table class="srt"><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


BCTC_PATH = "data/bctc.csv"
_BCTC_COLS = [("Kỳ BCTC", "{}"), ("DT thuần TTM (tỷ)", "{:,.0f}"), ("Tăng trưởng DT thuần (%)", "{:+.1f}%"),
              ("LN sau thuế TTM (tỷ)", "{:,.0f}"), ("Tăng trưởng LN sau thuế (%)", "{:+.1f}%"), ("Biên LN ròng TTM (%)", "{:.1f}%")]


def bctc_sector_html(symbols: list[str], path: str = BCTC_PATH) -> str:
    """Bảng doanh thu, lợi nhuận 4 quý gần nhất (TTM) của các mã trong ngành từ data/bctc.csv. Rỗng nếu chưa có số nào."""
    try:
        d = pd.read_csv(path, encoding="utf-8-sig")
    except (OSError, ValueError, pd.errors.ParserError):
        return ""
    if "Mã" not in d.columns:
        return ""
    d["Mã"] = d["Mã"].astype(str).str.upper().str.strip()
    d = d[d["Mã"].isin({str(x).upper() for x in symbols})]
    num = [c for c, _ in _BCTC_COLS if c != "Kỳ BCTC" and c in d.columns]
    if d.empty or not num:
        return ""
    for c in num:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d = d[d[num].notna().any(axis=1)]
    if d.empty:
        return ""
    d = d.sort_values("LN sau thuế TTM (tỷ)", ascending=False, na_position="last") if "LN sau thuế TTM (tỷ)" in d.columns else d
    esc = _html.escape
    cols = [(c, f) for c, f in _BCTC_COLS if c in d.columns]
    head = "<th>Mã CP</th>" + "".join(f"<th>{esc(c).replace(' (', '<br>(')}</th>" for c, _ in cols)
    rows = []
    for _, r in d.iterrows():
        tds = [f'<td class="code">{esc(r["Mã"])}</td>']
        for c, f in cols:
            v = r[c]
            if pd.isna(v):
                tds.append('<td class="num na">-</td>')
            elif c == "Kỳ BCTC":
                tds.append(f'<td class="num">{esc(str(v))}</td>')
            elif c.startswith("Tăng trưởng"):
                tds.append(f'<td class="num heat" style="{_heat_bg(float(v))}">{f.format(float(v))}</td>')
            else:
                tds.append(f'<td class="num">{f.format(float(v))}</td>')
        rows.append("<tr>" + "".join(tds) + "</tr>")
    return f'<div class="srt-wrap"><table class="srt"><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


def sectors_with_profit_data(groups: dict, lnst: pd.DataFrame | None = None, bctc_path: str = BCTC_PATH) -> set[str]:
    """Các ngành đã có số doanh thu / lợi nhuận: có dòng trong data/lnst_quy.csv hoặc có mã với số TTM trong data/bctc.csv."""
    out: set[str] = set()
    names = {}
    if lnst is not None and not lnst.empty:
        names = {n.casefold() for n in lnst["Ngành"].dropna().astype(str)}
    have_codes: set[str] = set()
    try:
        b = pd.read_csv(bctc_path, encoding="utf-8-sig")
        num = [c for c, _ in _BCTC_COLS if c != "Kỳ BCTC" and c in b.columns]
        if "Mã" in b.columns and num:
            for c in num:
                b[c] = pd.to_numeric(b[c], errors="coerce")
            have_codes = set(b.loc[b[num].notna().any(axis=1), "Mã"].astype(str).str.upper().str.strip())
    except (OSError, ValueError, pd.errors.ParserError):
        pass
    for sec, syms in groups.items():
        if str(sec).strip().casefold() in names or any(str(x).upper() in have_codes for x in syms):
            out.add(sec)
    return out


def _profit_section(sector: str, symbols: list[str]) -> None:
    """Nội dung trang Vị thế cổ phiếu ngành: doanh thu và lợi nhuận của các cổ phiếu trong ngành."""
    st.subheader("Tăng trưởng LNST công ty mẹ (YoY)")
    lnst_html = lnst_sector_html(_lnst_cached(os.path.getmtime(LNST_PATH) if os.path.exists(LNST_PATH) else 0.0), sector)
    if lnst_html:
        st.caption("So với cùng quý năm trước. Xanh = lãi tăng, đỏ = lãi giảm hoặc lỗ; càng đậm càng lệch xa 0. "
                   "Ô \"-\" là chưa có số liệu. Khi lãi cùng kỳ rất nhỏ hoặc âm, % tăng trưởng có thể rất lớn hoặc đảo dấu nên cần xem cùng giá trị tuyệt đối.")
        st.markdown(lnst_html, unsafe_allow_html=True)
    else:
        st.caption(f"Chưa có dữ liệu LNST theo quý cho ngành {sector}. Thêm các dòng có cột Ngành = \"{sector}\" vào {LNST_PATH}.")

    st.subheader("Doanh thu và lợi nhuận 4 quý gần nhất (TTM)")
    bctc_html = bctc_sector_html(symbols)
    if bctc_html:
        st.caption("Doanh thu thuần và lợi nhuận sau thuế cộng 4 quý gần nhất (tỷ đồng); tăng trưởng so với 4 quý liền trước đó. Nguồn: data/bctc.csv.")
        st.markdown(bctc_html, unsafe_allow_html=True)
    else:
        st.caption(f"Chưa có số doanh thu, lợi nhuận TTM cho ngành {sector} trong {BCTC_PATH} (các cột DT thuần TTM, LN sau thuế TTM và tăng trưởng đang để trống).")


# ------------------------------------------------------------------ GIAO DIỆN
@st.cache_data(show_spinner=False, max_entries=2)
def _sector_metrics(_raw: pd.DataFrame, key: str):
    return SD.calculate_sector_metrics(_raw)


@st.cache_data(show_spinner=False)
def _lnst_cached(mtime: float) -> pd.DataFrame:
    return load_lnst()


_STRETCH_DF = ({"width": "stretch"} if "width" in inspect.signature(st.dataframe).parameters
               else {"use_container_width": True})
PER_VIEW = 9
_TXT_COLS = ("Trạng thái", "Vị thế")


def _rank_table_html(show: pd.DataFrame, period: str) -> str:
    """Bảng xếp hạng dạng HTML: cột chữ dài (Trạng thái, Vị thế) tự xuống dòng, bảng vừa khung nên đọc hết không phải cuộn ngang.
    Viết liền không thụt lề để Markdown không coi là khối code."""
    esc = _html.escape
    rank_cols = [f"Hạng RS ({period})", *[f"Hạng {p}" for p in PERIODS]]
    fmt = {"Giá": "{:.2f}", "% phiên": "{:+.2f}%", f"Biên độ {period} (%)": "{:.1f}%", "Score": "{:.1f}", f"RS {period}": "{:.2f}",
           "RS so với ngành (điểm %)": "{:+.1f}", f"Hiệu suất {period}": "{:+.1f}%", "GTGD 5p / TB20": "{:.2f}x", "ROE (%)": "{:.1f}%", "P/E": "{:.1f}", "P/B": "{:.2f}"}
    signed = {"% phiên", "RS so với ngành (điểm %)", f"Hiệu suất {period}"}
    head = "".join(f"<th>{esc(str(c)).replace(' (', '<br>(')}</th>" for c in show.columns)   # phần trong ngoặc xuống dòng riêng
    rows = []
    for _, r in show.iterrows():
        tds = []
        for c in show.columns:
            v = r[c]
            if c in _TXT_COLS:
                tds.append(f'<td class="txt">{esc("" if pd.isna(v) else str(v))}</td>')
            elif c == "Mã":
                tds.append(f'<td class="code">{esc(str(v))}</td>')
            elif c in rank_cols:
                tds.append(f'<td class="num">{"" if pd.isna(v) else f"{int(v)}"}</td>')
            elif c in fmt:
                if pd.isna(v):
                    tds.append('<td class="num">-</td>')
                else:
                    cls = (" pos" if float(v) > 0 else " neg" if float(v) < 0 else "") if c in signed else ""
                    if c in ("Giá", "% phiên"):
                        from price_colors import display
                        px = display(r.get("Mã"),r.get("Giá"),r.get("% phiên"))
                        if c == "% phiên" and px.verified: v=px.pct
                        tds.append(f'<td class="num" style="color:{px.color}">{fmt[c].format(float(v))}</td>')
                    else:
                        tds.append(f'<td class="num{cls}">{fmt[c].format(float(v))}</td>')
            else:
                tds.append(f'<td class="num">{esc("" if pd.isna(v) else str(v))}</td>')
        rows.append("<tr>" + "".join(tds) + "</tr>")
    return f'<div class="srt-wrap"><table class="srt"><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


def render(raw: pd.DataFrame, data_key: str, res_df: pd.DataFrame, wait_df: pd.DataFrame, groups: dict,
           fund_map: dict, card_renderer, mkt: pd.Series | None = None, mode: str = "rank"):
    """card_renderer(row_chờ_mua, ctx_html, view_key) vẽ một thẻ (do app.py cung cấp để dùng đúng thẻ MUA / CHỜ MUA).
    mode = "rank": Ngành > Xếp hạng cổ phiếu (bảng xếp hạng cơ bản ngành, bảng RS kèm P/E, P/B, ROE, bốn góc nhìn dạng thẻ);
    mode = "profit": Ngành > Vị thế cổ phiếu ngành (doanh thu và lợi nhuận của các cổ phiếu trong ngành)."""
    profit = mode == "profit"
    st.title("💰 Vị thế cổ phiếu ngành · Doanh thu & lợi nhuận" if profit else "📋 Xếp hạng cổ phiếu trong ngành")
    if profit:
        st.caption("Doanh thu và lợi nhuận của từng cổ phiếu trong ngành: tăng trưởng LNST công ty mẹ theo quý (so cùng kỳ năm trước) "
                   "và doanh thu, lợi nhuận 4 quý gần nhất (TTM) từ data/bctc.csv. Chỉ để tham khảo, không phải khuyến nghị đầu tư.")
    else:
        st.caption("Tìm mã dẫn đầu, không chỉ tìm ngành mạnh. RS = hiệu suất của mã chia hiệu suất VN-Index (hoặc proxy thị trường) cùng kỳ; "
                   "\"so với ngành\" là chênh lệch hiệu suất của mã với trung bình đều của ngành cùng kỳ. "
                   "Chọn khung Ngày / Tuần / Tháng / 3 Tháng để đổi cách xếp hạng. "
                   "Chỉ để tham khảo, không phải khuyến nghị đầu tư.")
    st.markdown(CSS, unsafe_allow_html=True)

    metrics, info = _sector_metrics(raw, data_key)
    have = set(res_df["Mã"])
    sectors = [s for s, syms in groups.items() if any(str(x).upper() in have for x in syms)]
    if metrics.empty or not sectors:
        st.info("Chưa đủ dữ liệu để xếp hạng cổ phiếu theo ngành.")
        return
    order = metrics.sort_values("RS 1 tháng (điểm %) ", ascending=False, na_position="last")["Nhóm ngành"].tolist()
    size = {s: sum(str(x).upper() in have for x in groups[s]) for s in sectors}
    # Ngành đủ mã (>= min_stocks) xếp trước, mỗi nhóm theo RS ngành giảm dần; ngành chỉ 1-2 mã không làm ngành mặc định
    sectors = sorted(sectors, key=lambda s: (size[s] < CFG["min_stocks"], order.index(s) if s in order else 999))

    if profit:    # trang doanh thu / lợi nhuận: chỉ liệt kê ngành đã có số liệu
        _ok = sectors_with_profit_data(groups, _lnst_cached(os.path.getmtime(LNST_PATH) if os.path.exists(LNST_PATH) else 0.0))
        sectors = [x for x in sectors if x in _ok]
        if not sectors:
            st.info(f"Chưa ngành nào có số doanh thu, lợi nhuận. Thêm dữ liệu vào {LNST_PATH} hoặc {BCTC_PATH}.")
            return

    # Mở từ bản đồ ngành ở Tổng quan ngành thì giữ đúng ngành đó
    pre = st.session_state.get("sector_detail")
    if "sr_sector" not in st.session_state or st.session_state["sr_sector"] not in sectors:
        st.session_state["sr_sector"] = pre if pre in sectors else sectors[0]
    sector = st.selectbox("Chọn ngành", sectors, key="sr_sector",
                          help="Sắp theo RS 1 tháng của ngành, ngành mạnh nhất ở đầu danh sách.")

    if profit:
        _profit_section(sector, groups[sector])
        return

    st.session_state.setdefault("sr_period", DEFAULT_PERIOD)
    period = st.segmented_control("Khung xếp hạng", list(PERIODS), key="sr_period",
                                  help="Ngày = 1 phiên, Tuần = 5 phiên, Tháng = 20 phiên, 3 Tháng = 63 phiên giao dịch.") or DEFAULT_PERIOD
    d = build_sector_frame(groups[sector], res_df, wait_df, raw, fund_map, mkt, period)
    if d.empty:
        st.info("Ngành này chưa có mã nào có dữ liệu giá mới nhất.")
        return
    n = d.attrs["n"]

    # --- Ngữ cảnh ngành
    row = metrics[metrics["Nhóm ngành"] == sector]
    if not row.empty:
        row = row.iloc[0]
        c = st.columns(5)
        c[0].metric("Trạng thái ngành", str(row["Trạng thái"]))
        c[1].metric("Hiệu suất 1 tháng", SD._fmt_pct(row["Hiệu suất 1 tháng (%)"]))
        c[2].metric("RS ngành 1 tháng", SD._fmt_pct(row["RS 1 tháng (điểm %) "]))
        c[3].metric("Trên MA20", SD._fmt_pct(row["Trên MA20 (%)"], 0).replace("+", ""))
        c[4].metric("Số mã có dữ liệu", f"{n}")
    if n < CFG["min_stocks"]:
        st.warning(f"Ngành này chỉ có {n} mã có dữ liệu, thứ hạng chỉ mang tính tham khảo.")

    # --- Snapshot xếp hạng cơ bản ngành cao su từ bảng Q3/26 người dùng cung cấp
    rubber_n = 0
    if str(sector).strip().casefold() == "cao su":
        st.subheader("Bảng xếp hạng ngành cao su · Q3/26")
        st.caption("Dữ liệu snapshot cập nhật 06/06/2026. Đã loại các mã có vốn hóa dưới 1.000 tỷ đồng; thứ hạng giữ theo bảng nguồn.")
        rubber_html, rubber_n = rubber_rank_html()
        if rubber_html:
            st.markdown(rubber_html, unsafe_allow_html=True)
            st.caption(f"Còn {rubber_n} mã sau khi lọc vốn hóa ≥ 1.000 tỷ đồng. Số liệu được giữ theo bảng nguồn.")
        else:
            st.info("Chưa có dữ liệu xếp hạng cơ bản ngành cao su trong data/cao_su_q3_2026.csv.")

    # --- Bảng xếp hạng cơ bản ngành theo snapshot nguồn (data/xep_hang_nganh.csv)
    snap = snapshot_for(load_snapshots(SNAP_PATH, os.path.getmtime(SNAP_PATH) if os.path.exists(SNAP_PATH) else 0.0), sector)
    if str(sector).strip().casefold() == "cao su" and rubber_n:
        snap = pd.DataFrame()                      # cao su đã có bảng riêng ở trên, tránh hiện hai bảng trùng nội dung
    n_all = len(snap)
    if not snap.empty and SNAP_MIN_CAP and "Vốn hóa (tỷ đồng)" in snap.columns:
        snap = snap[snap["Vốn hóa (tỷ đồng)"] > SNAP_MIN_CAP].reset_index(drop=True)      # áp ngưỡng lúc hiển thị, kể cả khi file có mã nhỏ hơn
    if not snap.empty:
        st.session_state.setdefault("sr_snap_view", SNAP_DEFAULT_VIEW)
        sview = st.segmented_control("Nhóm chỉ tiêu", list(SNAP_VIEWS), key="sr_snap_view") or SNAP_DEFAULT_VIEW
        st.markdown(snapshot_html(snap, sview), unsafe_allow_html=True)
        st.caption(f"{len(snap)} mã" + (f" (đã loại {n_all - len(snap)} mã vốn hóa ≤ {SNAP_MIN_CAP:,} tỷ đồng)" if n_all > len(snap) else f" vốn hóa trên {SNAP_MIN_CAP:,} tỷ đồng")
                   + " theo bảng nguồn, thứ hạng (tổng, tài chính, kinh doanh) giữ nguyên như nguồn, không tính lại trong app. "
                   "DTT và LNST theo đơn vị của bảng nguồn. Ô \"-\" là nguồn chưa có số liệu. Sửa hoặc thêm mã trong "
                   f"{SNAP_PATH} (một file cho nhiều ngành).")

    # --- Bảng xếp hạng
    st.subheader(f"Bảng xếp hạng theo RS · {period}")
    st.caption("Cột Hạng Ngày / Tuần / Tháng / 3 Tháng cho thấy mã mạnh bền (hạng cao ở mọi khung) hay chỉ bật vài phiên gần đây.")
    rank_cols = [f"Hạng {p}" for p in PERIODS]
    show = d[["Hạng RS", "Mã", *rank_cols, "Giá", "Chg_%", "Biên độ giá", "Biên độ (%)", "Score", "RS", "RS vs ngành", "Hiệu suất (%)",
              "Thanh khoản 5p/TB20", "P/E", "P/B", "ROE (%)", "Xu hướng", "Trạng thái + Wyckoff", "Vị thế"]].rename(columns={
        "Trạng thái + Wyckoff": "Trạng thái",
        "Hạng RS": f"Hạng RS ({period})", "Chg_%": "% phiên",
        "Biên độ giá": f"Thấp nhất – Cao nhất ({period})", "Biên độ (%)": f"Biên độ {period} (%)", "RS": f"RS {period}",
        "RS vs ngành": "RS so với ngành (điểm %)", "Hiệu suất (%)": f"Hiệu suất {period}",
        "Thanh khoản 5p/TB20": "GTGD 5p / TB20"})
    st.markdown(_rank_table_html(show, period), unsafe_allow_html=True)
    if d["ROE (%)"].isna().all() and d["P/B"].isna().all() and d["P/E"].isna().all():
        st.caption("Chưa có dữ liệu P/E, P/B, ROE cho ngành này (data/fundamentals.csv hoặc data/nhap_tay.csv).")

    # --- Bốn góc nhìn
    st.subheader("Cổ phiếu theo vị thế")
    counts = {v: len(view_frame(d, v)) for v in VIEWS}
    labels = {v: f"{v} ({counts[v]})" for v in VIEWS}
    default = next((v for v in VIEWS if counts[v]), VIEW_LEAD)
    st.session_state.setdefault("sr_view", default)
    view = st.segmented_control("Góc nhìn", VIEWS, key="sr_view", format_func=lambda v: labels[v]) or default
    st.caption(VIEW_HELP[view])
    vd = view_frame(d, view)
    if vd.empty:
        st.info("Không có mã nào ở góc nhìn này trong ngành đang chọn.")
        return
    codes_now = vd
    show_all = len(codes_now) > PER_VIEW and st.checkbox(f"Hiện tất cả {len(codes_now)} mã", key=f"sr_all_{view}")
    cols = st.columns(3)
    for i, (_, r) in enumerate(codes_now.head(len(codes_now) if show_all else PER_VIEW).iterrows()):
        w = wait_df[wait_df["Mã"] == r["Mã"]]
        if w.empty:
            continue
        with cols[i % 3]:
            card_renderer(w.iloc[0], context_html(r, view, n, period), VIEWS.index(view))
    if len(codes_now) > PER_VIEW and not show_all:
        st.caption(f"Đang hiển thị {PER_VIEW}/{len(codes_now)} mã đứng đầu góc nhìn này.")
    with st.expander("ℹ️ Quy tắc phân loại"):
        st.markdown(
            f"- **Mạnh nhất theo RS**: hạng RS ở khung đang chọn ({period}) thuộc top {d.attrs['top_n']} (ngành ít mã thì lấy tối đa một nửa), "
            f"RS ≥ {CFG['leader_min_rs']:.2f}, chưa có tín hiệu suy yếu.\n"
            f"- **Xu hướng tăng + thanh khoản**: giá trên MA20, MA10 > MA20, trung hạn không phải GIẢM; và GTGD 5 phiên ≥ "
            f"{CFG['liq_up']:.1f} lần TB20, hoặc khối lượng tăng 3 phiên liên tiếp, hoặc có dòng tiền sớm.\n"
            "- **Tích lũy / gần điểm mua**: nhóm *Điểm mua đã xác nhận* và *Sắp có điểm mua* ở mục Chờ mua (gồm Tích lũy / Siết nền giá, "
            "Gần vùng mua, Điểm mua đẹp và Đã có tín hiệu mua theo chiến lược, tức đã bứt khỏi nền).\n"
            f"- **Yếu hơn ngành / suy yếu**: nhóm *Hạ tỷ trọng / Xu hướng suy yếu*, hoặc có tín hiệu bán, hoặc hiệu suất 20 phiên (cố định, không đổi theo khung) thấp hơn "
            f"trung bình ngành từ {abs(CFG['weak_gap']):.0f} điểm % trở lên khi giá dưới MA20.\n\n"
            "Một mã có thể xuất hiện ở nhiều góc nhìn. Ngưỡng nằm trong `CFG` của `sector_ranking.py`. "
            "Hiệu suất ngành là trung bình đều các mã, chưa theo vốn hóa.")

# MIN_GLOBAL_UI_284: semantic market colors
