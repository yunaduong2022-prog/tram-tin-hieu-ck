import glob
import html as htmllib
import inspect
import json
import math
import os
import re

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import engine as E
import live_technical_panel as LTP
import live_resistance_levels as LRL
import hourly_native_1h as NH
import dnse_chart_source as DC
import signal_source_policy as SSP
import startup_accel as SC
import fund_guard as FG
import ichimoku_dual as IDU
import setups as SU
import supertrend as SPT
import stock_drivers as SDV
import hull_suite as HUL
import watchlist as WL
import wyckoff as WYK
import nav as NAV
import theme as TH
import brand as BR
import stock_tabs as ST
import ma_structure_view as MAV  # MIN_MA_STRUCTURE_V1
import state_map_view as SMV  # MIN_STATE_MAP_V1
import min_t2_swing as T2S  # MIN_T2_SWING_V1
import min_t2_buy_now as T2BUY  # MIN_T2_BUYNOW_BRIDGE_V1
import mtf_levels as ML
import waiting_buy as WB
import action_summary as AS
import rsi_divergence as DV
import foreign_flow as FF
import sector_dashboard as SD
import sector_ranking as SR
import sector_rotation as SRT
import market_view as MV
import vnindex_view as VV
import cap_groups as CG
import cap_filter as CF
import market_overview as MO
import us_overnight_macro as UOM
import macro_vn_dashboard as MVN  # Macro Vietnam phase 1
import my_watchlist as MW
import my_portfolio as MP
import vip_picks as VP
import fa_filter as FAF  # MIN_FA_FILTER_V1
import filter_presets_local as FPL
import breakout_filter as BO
import streak_filter as SF
import reversal_filter as RF
import backtest_view as BV            # Bộ lọc & Backtest > Backtest chiến lược + số liệu backtest cho thẻ setup
import xep_hang_nganh as XH
import nhom_nganh_homnay as NNH          # Thị trường > Nhóm ngành: xếp hạng sức mạnh nhóm ngành hôm nay
import dong_dan_song as DDS              # Ngành > Dòng dẫn sóng
import sell_card
import dry_supply as DS
import stock_map as SM
import crosshair as CH
import draw_tools as DT

st.set_page_config(layout="wide", page_title="Trạm Tín Hiệu | Min Chứng Khoán", page_icon=BR.page_icon())
# Private R2 mirror (only when [market_sync] is configured in Streamlit Secrets).
import r2_bridge as R2B
_R2_SYNC_STATUS = R2B.sync_for_streamlit()


# Read-only synthetic R2 transport test. Does not load market data.
if st.query_params.get('r2_check') == '1':
    from r2_cloud_probe import render_probe as _render_r2_probe
    _render_r2_probe()
    st.stop()


# MIN_FILTER_UI_283: sync before UI
TH.sync_native_theme()
TH.inject()
st.markdown(WYK.CSS, unsafe_allow_html=True)      # CSS khối ghi chú Wyckoff trong thẻ (wy-*)

st.markdown("""
<style>
 .ticket-buy{background:var(--tag-green-bg);border-left:5px solid var(--accent);padding:12px 15px;border-radius:8px;color:var(--tag-green-fg);margin-bottom:12px}
 .card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin-bottom:14px}
 .ct{font-weight:700;font-size:14px;margin-bottom:8px;color:var(--txt)}
 .row{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:3px 0;font-size:13px}
 .muted{color:var(--muted);font-size:12px;line-height:1.5}
 .big{font-size:24px;font-weight:800;line-height:1.2;margin:2px 0 6px}
 .mtf-top{display:flex;justify-content:space-between;align-items:stretch;gap:12px}
 .mtf-code{display:flex;align-items:center;font-size:56px;font-weight:800;line-height:1;letter-spacing:-.5px;color:var(--txt2)}
 .mtf-right{display:flex;align-items:center;justify-content:flex-end;gap:14px;flex-wrap:wrap}
 .mtf-px{display:flex;flex-direction:column;justify-content:center;line-height:1.2;text-align:right}
 .mtf-px b{font-size:30px;font-weight:800}.mtf-px span{font-size:12.5px;font-weight:600}
 .c-red{color:var(--red)}.c-green{color:var(--green)}.c-amber{color:var(--amber)}.c-gray{color:var(--muted)}
 .tag{display:inline-block;padding:2px 9px;border-radius:999px;font-size:12px;font-weight:600}
 .tag-red{background:var(--tag-red-bg);color:var(--red)}.tag-green{background:var(--tag-green-bg);color:var(--tag-green-fg)}
 .tag-amber{background:var(--tag-amber-bg);color:var(--tag-amber-fg)}.tag-gray{background:var(--tag-gray-bg);color:var(--tag-gray-fg)}
 .box{background:var(--bg2);border-radius:8px;padding:8px 12px;margin:8px 0}
 .bar{height:7px;background:var(--bar);border-radius:99px;overflow:hidden;margin:6px 0 4px}
 .bar>div{height:100%;border-radius:99px}.bg-red{background:var(--red)}.bg-green{background:var(--green)}.bg-gray{background:#9CA3AF}
 .chip{display:inline-block;min-width:42px;text-align:center;padding:2px 6px;border-radius:6px;font-size:12px;font-weight:700;margin-right:8px}
 .chip-red{background:var(--tag-red-bg);color:var(--red)}.chip-green{background:var(--tag-green-bg);color:var(--tag-green-fg)}.chip-gray{background:var(--tag-gray-bg);color:var(--tag-gray-fg)}
 .item{padding:6px 0;border-bottom:1px solid var(--line2);font-size:13px}
 .multi-tf-title{font-weight:700;font-size:12px;color:var(--txt);margin:10px 0 6px}
 .multi-tf-container{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:6px 0}
 .tf-subcard{background:var(--card2);border:1px solid var(--line);border-radius:6px;padding:8px 10px;min-width:0}
 .tf-title{font-size:11.5px;font-weight:700;text-transform:uppercase;color:var(--txt);border-bottom:1px solid var(--line);padding-bottom:3px;margin-bottom:5px;display:flex;justify-content:space-between;gap:4px}
 .tf-info{font-size:11px;color:var(--muted);margin-bottom:3px}
 .tf-info b{color:var(--txt2)}
 .tf-comment{font-size:10.5px;color:var(--txt);font-style:italic;background:var(--bg2);padding:3px 6px;border-radius:4px;margin-top:4px}
 .strategy-box{background:var(--tag-green-bg);border:1px solid var(--line);border-radius:6px;padding:8px 12px;font-size:11.5px;margin-top:8px;color:var(--tag-green-fg);line-height:1.6}
 .strategy-box.warn{background:var(--tag-amber-bg);color:var(--tag-amber-fg)}
 .strategy-box.bad{background:var(--tag-red-bg);color:var(--red)}
</style>
""", unsafe_allow_html=True)

st.markdown(f"<style>{DV.css()}</style>", unsafe_allow_html=True)   # cảnh báo phân kỳ RSI trong thẻ

st.markdown("""
<style>
/* Lưới hiển thị các thẻ cổ phiếu */
.stock-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:16px;margin-top:16px}
/* Thẻ cổ phiếu */
.stock-card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;box-shadow:0 2px 6px var(--shadow);
 transition:transform .15s ease,box-shadow .15s ease;display:flex;flex-direction:column;justify-content:space-between;height:100%}
.stock-card:hover{transform:translateY(-2px);box-shadow:0 6px 16px var(--shadow);border-color:var(--muted)}
/* Header thẻ */
.stock-header{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:8px}
.stock-code{font-size:22px;font-weight:800;color:var(--txt2);line-height:1}
.stock-company{font-size:11px;color:var(--muted);margin-top:4px;display:-webkit-box;-webkit-line-clamp:1;-webkit-box-orient:vertical;overflow:hidden}
/* Giá & biến động */
.price-box{display:flex;align-items:baseline;gap:10px;margin:10px 0;background:var(--card2);padding:8px 12px;border-radius:8px}
.price-val{font-size:20px;font-weight:800}
.price-chg{font-size:13px;font-weight:700}
/* Chỉ số cơ bản (lưới 2x2) */
.metrics-grid{display:grid;grid-template-columns:1fr 1fr;gap:6px 12px;font-size:12px;color:var(--muted);margin-bottom:12px}
.metric-item b{color:var(--txt2)}
.ma-summary{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;margin:2px 0 10px}
.ma-item{background:var(--card2);border:1px solid var(--line2);border-radius:7px;padding:6px 7px;min-width:0}
.ma-label{font-size:10px;color:var(--muted);font-weight:700;letter-spacing:.2px}
.ma-value{font-size:13px;font-weight:800;color:var(--txt2);margin:2px 0;white-space:nowrap}
.ma-state{font-size:10px;font-weight:650;line-height:1.25;overflow-wrap:anywhere}
.ma-up{color:var(--green)}.ma-down{color:var(--red)}.ma-unknown{color:var(--muted)}
.ma-overview{margin:-3px 0 10px;padding:2px 0}
.ma-overview .ma-pills{display:flex;flex-wrap:wrap;gap:6px 8px;align-items:center}
.ma-overview .ma-pill{display:inline-block;border-radius:999px;padding:4px 12px;font-size:13px;font-weight:700;line-height:1.3}
.ma-overview .ma-pill.ma-positive{background:#DDF1EB;color:#08785E}
.ma-overview .ma-pill.ma-caution{background:#FDE6D6;color:#C2570C}
.ma-overview .ma-pill.ma-negative{background:#FCE4E8;color:#C02645}
.ma-overview .ma-pill.ma-neutral{background:#EEF1F5;color:#626B78}
.ma-overview .ma-note{margin-top:7px;font-size:13px;font-weight:500;color:var(--muted);line-height:1.4}
.stock-card.in-box{border:none;box-shadow:none;padding:2px 2px 0;background:transparent;transform:none}
.stock-title{display:flex;align-items:center;flex-wrap:wrap;gap:8px 10px}
.stock-card .price-box{margin:8px 0 10px}
.stock-card .metrics-grid{border-top:1px solid var(--line2);padding-top:10px;margin-bottom:10px}
.stock-card .tag-container{margin-bottom:6px}
/* Nhãn dự báo & chip */
.badge-forecast{padding:4px 8px;border-radius:6px;font-size:11px;font-weight:700;white-space:nowrap}
.tag-container{display:flex;flex-wrap:wrap;gap:4px;padding-top:10px;border-top:1px solid var(--line2)}
.tag-chip{background:var(--tag-green-bg);color:var(--tag-green-fg);font-size:10.5px;font-weight:600;padding:2px 8px;border-radius:12px}
/* Thẻ thống kê khu vực Kết quả lọc */
.kq-stat{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:5px 10px;box-shadow:none;height:100%}
.kq-l{font-size:11px;font-weight:700;letter-spacing:.5px;color:var(--muted);text-transform:uppercase}
.kq-v{font-size:21px;font-weight:800;color:var(--txt2);line-height:1.15;margin:2px 0 1px}
.kq-v.up{color:var(--green)}
.kq-s{font-size:12px;color:var(--muted)}
</style>
""", unsafe_allow_html=True)

_STRETCH = ({"width": "stretch"} if "width" in inspect.signature(st.plotly_chart).parameters
            else {"use_container_width": True})
_STRETCH_DF = ({"width": "stretch"} if "width" in inspect.signature(st.dataframe).parameters
               else {"use_container_width": True})
TF_LABEL = {"1H": "Giờ (1H)", "D": "Ngày (1D)", "W": "Tuần (1W)", "M": "Tháng (1M)"}
BARS_SHOWN = {"1H": 180, "D": 200, "W": 156, "M": 120}
MA_LAYER = "Giá MA (D/W/M)"                              # lớp chỉ hiện GIÁ TRỊ MA20/MA50 ngày + tuần + tháng dưới dòng chỉ số, không vẽ đường
CANDLE_UP, CANDLE_DN = "#16A34A", "#F23645"      # màu nến tăng / giảm (kiểu TradingView), đặt ngay trong app.py nên không phụ thuộc vnindex_view.py
MA20_COLOR = "#FF4FD8"          # đường MA20 + nhãn giá bên phải: hồng magenta, không trùng Ichimoku (xanh dương / cam / xanh lá nhạt / hồng cam), Supertrend, Hull, EMA, Bollinger, nến. Muốn đổi màu chỉ sửa dòng này
LAYER_OPTS = ["Dự báo", "Tín hiệu quá khứ", "Dual Ichimoku", "Vùng giá", MA_LAYER, "MA20", "Bollinger",
              "Wyckoff", "EMA 50/200", "Supertrend", "Hull Suite", "Khối lượng", "VNINDEX", "RS vs VNINDEX", "MACD", "RSI", "StochRSI"]
LAYER_DEFAULT = ["Dự báo", "Dual Ichimoku", MA_LAYER, "Bollinger", "Hull Suite", "Khối lượng", "VNINDEX", "RS vs VNINDEX", "MACD", "RSI", "StochRSI"]      # các lớp bật sẵn; lớp khác bấm vào mới hiện
STOCK_EOD_LAYER_DEFAULT = ["Dual Ichimoku", MA_LAYER, "Khối lượng", "RS vs VNINDEX", "RSI"]  # mặc định biểu đồ cổ phiếu D/W/M


# ------------------------------------------------------------------ DỮ LIỆU
@st.cache_data(show_spinner="Đang đọc file Excel...", max_entries=1)
def load_raw(source) -> pd.DataFrame:
    return E.clean_raw(pd.read_excel(source, sheet_name=0))


EOD_CSV, EOD_META = "data/eod_prices.csv", "data/eod_meta.json"
MODE_EOD, MODE_XLS, MODE_LIVE = "Cuối phiên (tự cập nhật)", "Excel CafeF", "Vnstock tự động"


@st.cache_data(show_spinner="Đang đọc dữ liệu cuối phiên...", max_entries=1)
def load_eod(path: str, mtime: float) -> pd.DataFrame:
    return E.clean_raw(pd.read_csv(path, dtype={"Mã": str}))


def read_eod_meta() -> dict:
    try:
        with open(EOD_META, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def apply_manual_overrides(fund_map: dict, cap_map: dict, path: str = "data/nhap_tay.csv") -> None:
    """Số nhập tay trong data/nhap_tay.csv (Mã, Tên công ty, Vốn hóa TT, P/B, ROE) ưu tiên hơn dữ liệu tự động.
    Ô để trống thì dùng dữ liệu tự động. Số thập phân dùng dấu chấm (dấu phẩy cũng được chấp nhận)."""
    if not os.path.exists(path):
        return
    try:
        mt = pd.read_csv(path, dtype=str, encoding="utf-8-sig")
    except Exception:
        return
    mt.columns = [str(c).strip() for c in mt.columns]

    def num(v):
        if not isinstance(v, str) or not v.strip():
            return None
        try:
            return float(v.replace("%", "").replace(" ", "").replace(",", "."))
        except ValueError:
            return None

    for _, row in mt.iterrows():
        code = str(row.get("Mã", "")).strip().upper()
        if not code or code == "NAN":
            continue
        name = row.get("Tên công ty")
        if isinstance(name, str) and name.strip():
            fund_map.setdefault(code, {})["Tên công ty"] = name.strip()
        txt = row.get("Bảng xếp hạng")
        if isinstance(txt, str) and txt.strip():
            fund_map.setdefault(code, {})["Bảng xếp hạng"] = txt.strip()
        for col in ("P/B", "ROE", "P/E", "P/B TB 3N", "P/E TB 3N", "EPS", "Giá trị sổ sách", "KLGD MA20",
                    "Xếp hạng", "Xếp hạng tài chính", "Xếp hạng kinh doanh"):
            v = num(row.get(col))
            if v is not None:
                fund_map.setdefault(code, {})[col] = v
        cap = num(row.get("Vốn hóa TT"))
        if cap is not None:
            cap_map[code] = cap


MIN_CAP_BN = CF.MIN_CAP_BN   # ngưỡng vốn hóa (tỷ đồng) đặt MỘT chỗ ở cap_filter.py; mã chưa biết vốn hóa vẫn giữ. Đặt 0 ở đó để tắt bộ lọc.


def market_cap_map(prices: dict) -> dict:
    """{mã: vốn hóa tỷ đồng}. Ưu tiên tăng dần: data/stock_metadata.csv -> giá đóng cửa x SLCP lưu hành (thong_tin_chung.csv, thiếu thì
    shares_outstanding.csv) -> ô "Vốn hóa TT" nhập tay trong nhap_tay.csv. prices: {mã: giá đóng cửa mới nhất, đơn vị nghìn đồng}."""
    cap_map: dict = {}
    if os.path.exists("data/stock_metadata.csv"):
        try:
            meta = pd.read_csv("data/stock_metadata.csv", dtype={"Mã": str})
            if {"Mã", "Vốn hóa TT"}.issubset(meta.columns):
                cap_map = dict(zip(meta["Mã"].str.upper(), meta["Vốn hóa TT"]))
        except Exception:  # noqa: BLE001
            pass
    try:
        _info = ST._read_csv_by_code(ST.INFO_PATH)
        _sh = ST._read_csv_by_code(ST.SHARES_PATH)
        for _c, _p in prices.items():
            _n = pd.to_numeric(_info.at[_c, "SLCP lưu hành (cp)"], errors="coerce") if (_c in _info.index and "SLCP lưu hành (cp)" in _info.columns) else float("nan")
            if pd.isna(_n) and _c in _sh.index and "Số CP lưu hành" in _sh.columns:
                _n = pd.to_numeric(_sh.at[_c, "Số CP lưu hành"], errors="coerce")
            if pd.notna(_n) and pd.notna(_p) and _n > 0:
                cap_map[_c] = round(float(_p) * float(_n) / 1e6)
    except Exception:  # noqa: BLE001
        pass
    apply_manual_overrides({}, cap_map)
    return cap_map


def drop_small_caps(raw: pd.DataFrame, min_bn: float = MIN_CAP_BN) -> pd.DataFrame:
    """Bỏ các mã vốn hóa từ min_bn tỷ đồng trở xuống khỏi dữ liệu giá ngay từ đầu (đỡ tốn RAM). Chỉ số (VNINDEX...) và mã chưa có vốn hóa được giữ."""
    if not min_bn or raw.empty:
        return raw
    last = raw[["Ngày", "Mã", "Giá đóng cửa"]].sort_values("Ngày").groupby("Mã")["Giá đóng cửa"].last()
    caps = market_cap_map({str(c).upper(): float(p) for c, p in last.items() if pd.notna(p)})
    small = {c for c in last.index
             if str(c).upper() not in E.INDEX_CODES and pd.notna(caps.get(str(c).upper())) and float(caps[str(c).upper()]) <= min_bn}
    return raw[~raw["Mã"].isin(small)] if small else raw


W_KEEP = 260           # số nến TUẦN gần nhất được giữ trong bộ nhớ (khoảng 5 năm). 0 = giữ hết.
KEEP_F64 = {"Giá mở cửa", "Giá cao nhất", "Giá thấp nhất", "Giá đóng cửa", "Khối lượng khớp lệnh", "AD",
            "Resistance_20", "Support_20", "Tenkan", "Kijun", "SpanA", "SpanB", "Chikou_ref"}   # cột giá / mức giá / tích lũy: giữ float64 để so sánh bằng không bị lệch
DAILY_KEEP = 750       # số phiên gần nhất của khung Ngày được giữ trong bộ nhớ (khoảng 3 năm). Tuần / Tháng vẫn giữ toàn bộ lịch sử. 0 = giữ hết.


def _slim_f32(f_: pd.DataFrame) -> pd.DataFrame:
    """Cột chỉ báo float64 -> float32 (giá, khối lượng, mức giá trong KEEP_F64 giữ float64)."""
    for c_ in f_.select_dtypes("float64").columns:
        if c_ not in KEEP_F64:
            f_[c_] = f_[c_].astype("float32")
    return f_


@st.cache_resource(show_spinner="Đang gộp nến Ngày/Tuần/Tháng và tính chỉ báo...", max_entries=1)
def build_frames(raw: pd.DataFrame, ver: str = "") -> dict:
    # Same engine and retention; avoid duplicating the full daily frame.
    from min_memory_ui2811 import build_frames_low_memory
    return build_frames_low_memory(raw, E, _slim_f32, DAILY_KEEP, W_KEEP)


@st.cache_data(show_spinner="Đang phân tích...", max_entries=30)
def analyze_cached(_frames: dict, code: str, tf: str, key: str) -> dict:
    g = _frames[tf]
    return E.analyze_frame(g[g["Mã"] == code], tf)


# ------------------------------------------------------------------ NGUỒN DỮ LIỆU
import realtime_data as RD
import eod_all_symbols as EAO

@st.cache_data(ttl=3600, show_spinner="Đang tải lịch sử OHLCV từ Vnstock...", max_entries=1)
def load_vnstock_history(symbols_tuple: tuple[str, ...], start_date: str) -> pd.DataFrame:
    return RD.fetch_history(list(symbols_tuple), start=start_date)

@st.cache_data(ttl=10, show_spinner=False, max_entries=2)
def load_vnstock_quotes(symbols_tuple: tuple[str, ...]):
    return RD.fetch_quote_board(list(symbols_tuple))

@st.cache_data(ttl=43200, show_spinner=False, max_entries=1)
def load_vn30():
    return WL.fetch_vn30()

@st.cache_data(show_spinner="Đang nhận diện cấu trúc Wyckoff cho cả rổ...", max_entries=2)
def wyckoff_table(_df: pd.DataFrame, key: str) -> dict:
    out = {}
    for code, g in _df.groupby("Mã"):
        try:
            w = WYK.analyze(g.reset_index(drop=True))
        except Exception:
            w = None
        out[code] = WYK.compact(w)
    return out

# KHÔNG gọi vnstock lúc khởi động (nạp thư viện này tốn RAM, dễ vượt giới hạn Streamlit Cloud). Dùng danh sách VN30 trong watchlist.py
# (cần đối chiếu mỗi kỳ cơ cấu); chỉ ở chế độ "Vnstock tự động" mới lấy rổ VN30 từ nguồn.
VN30_LIST, VN30_SRC = list(WL.VN30_DU_PHONG), "danh sách trong watchlist.py (VN30_DU_PHONG)"
MEMBER = WL.membership(VN30_LIST)

HAS_EOD = os.path.exists(EOD_CSV)
# Prepared data is trusted/local and verified against EOD + code/metadata versions.
_PREPARED = None

with st.sidebar:
    st.caption(f"Engine {E.ENGINE_VERSION}")
    try:                                    # đồng hồ RAM tạm thời để đo hiệu quả tối ưu; xóa khối này khi không cần
        import psutil
        st.caption(f"🧠 RAM tiến trình: {psutil.Process(os.getpid()).memory_info().rss / 1048576:.0f} MiB")
    except Exception:  # noqa: BLE001
        pass
    st.header("📂 Dữ liệu")
    data_mode = st.radio("Nguồn dữ liệu", [MODE_EOD, MODE_XLS], index=0 if HAS_EOD else 1,
                         help="Cuối phiên: file data/eod_prices.csv do lịch tự động cập nhật sau giờ đóng cửa (khuyến nghị). "
                              "Vnstock tự động: gọi nguồn liên tục khi mở app, dễ bị giới hạn tần suất.")
    source = None
    if data_mode == MODE_EOD:
        _meta = read_eod_meta()
        if HAS_EOD:
            st.caption("Dữ liệu EOD thu thập trên Windows (đồng bộ riêng tư qua R2 khi được cấu hình)."
                       + (f" Cập nhật lần cuối: {_meta['updated_at']}." if _meta.get("updated_at") else "")
                       + (f" Nguồn: {', '.join(_meta['sources'])}." if _meta.get("sources") else ""))
            if _meta.get("failed") or _meta.get("stopped"):
                st.warning(f"Lần chạy gần nhất chưa lấy đủ: {len(_meta.get('failed', []))} mã lỗi"
                           + (f"; dừng vì: {_meta['stopped']}" if _meta.get("stopped") else "") + ".")
            if _meta.get("adjusted"):
                st.caption("Đã tải lại lịch sử do điều chỉnh giá: " + ", ".join(_meta["adjusted"][:12]))
        else:
            st.info("Chưa có file data/eod_prices.csv. Chạy workflow ở tab Actions trên GitHub (xem README).")
    if data_mode == MODE_XLS:
        uploaded = st.file_uploader("Tải file Excel CafeF (.xlsx)", type=["xlsx"])
        repo_files = sorted(glob.glob("data/*.xlsx"))
        source = uploaded
        if source is None and repo_files:
            source = st.selectbox("Hoặc dùng file trong repo", repo_files, index=len(repo_files) - 1)
    if data_mode == MODE_LIVE:
        picked = st.multiselect("Rổ mã", WL.group_names(), default=WL.DEFAULT_PICK,
                                help="VN30 lấy từ nguồn dữ liệu; các nhóm ngành sửa trong watchlist.py. Một mã có thể thuộc nhiều nhóm.")
        extra_text = st.text_input("Mã thêm tay (phân cách bằng dấu phẩy)", "",
                                   help="Thêm các mã ngoài rổ đã chọn, ví dụ NTP,BVH.")
        extras = [x.strip().upper() for x in extra_text.split(",") if x.strip()]
        VN30_LIST, VN30_SRC = load_vn30()
        MEMBER = WL.membership(VN30_LIST)
        live_symbols = tuple(dict.fromkeys(WL.symbols_for(picked, VN30_LIST) + extras))
        st.caption(f"VN30: {len(VN30_LIST)} mã · nguồn: {VN30_SRC}")
        live_start = st.date_input("Lấy lịch sử từ ngày", value=pd.Timestamp("2024-01-01").date())
        refresh_seconds = st.select_slider("Chu kỳ làm mới bảng giá", options=[5, 10, 15, 30, 60], value=15,
                                           format_func=lambda x: f"{x} giây")
        st.caption(f"Đang chọn {len(live_symbols)} mã. Mỗi mã cần một yêu cầu lịch sử (cache 60 phút) nên lần tải đầu với rổ lớn có thể mất vài phút hoặc bị nguồn giới hạn tần suất; có thể chọn bớt nhóm để thử trước.")
        try:
            from streamlit_autorefresh import st_autorefresh
            st_autorefresh(interval=int(refresh_seconds * 1000), key="market_autorefresh")
        except ImportError:
            st.warning("Chưa có streamlit-autorefresh. Cài dependencies trong requirements.txt để tự làm mới giao diện.")

if data_mode == MODE_EOD:
    _PREPARED = SC.load_if_valid() if HAS_EOD else None
    if not HAS_EOD:
        st.title("📈 Trạm Tín Hiệu Chứng Khoán Việt Nam")
        st.info("Chưa có dữ liệu cuối phiên. Vào GitHub → tab **Actions** → **Cập nhật dữ liệu cuối phiên** → "
                "**Run workflow** (chọn *Tải lại toàn bộ lịch sử*) để tạo file `data/eod_prices.csv`. "
                "Hoặc chọn **Excel CafeF** ở thanh bên.")
        st.stop()
    try:
        raw = _PREPARED["raw"] if _PREPARED is not None else load_eod(EOD_CSV, os.path.getmtime(EOD_CSV))
    except Exception as e:
        st.error(f"Không đọc được data/eod_prices.csv: {e}")
        st.stop()
elif data_mode == MODE_LIVE:
    if not live_symbols:
        st.warning("Nhập ít nhất một mã cổ phiếu.")
        st.stop()
    try:
        raw = load_vnstock_history(live_symbols, live_start.isoformat())
        quote_df, quote_source = load_vnstock_quotes(live_symbols)
        raw = RD.apply_live_quotes(raw, quote_df)
        with st.sidebar:
            st.caption(f"Nguồn bảng giá: {quote_source} · số mã trả về: {len(quote_df)}")
        errors = raw.attrs.get("provider_errors", [])
        if errors:
            st.warning("Một số mã không lấy được lịch sử: " + " | ".join(errors[:4]))
    except Exception as e:
        st.error(f"Không kết nối được Vnstock: {e}")
        st.info("Kiểm tra internet, phiên bản vnstock và hạn mức/nguồn được cấp quyền. Bạn vẫn có thể chuyển về Excel CafeF.")
        st.stop()
else:
    if source is None:
        st.title("📈 Trạm Tín Hiệu Chứng Khoán Việt Nam")
        st.info("👈 Hãy tải file Excel lên, đặt file `.xlsx` trong thư mục `data/`, hoặc chọn **Vnstock tự động** ở thanh bên.")
        st.stop()
    try:
        raw = load_raw(source)
    except Exception as e:
        st.error(f"Lỗi khi đọc hoặc xử lý dữ liệu: {e}")
        st.stop()

try:
    if data_mode == MODE_EOD and _PREPARED is not None:
        frames = _PREPARED["frames"]
    else:
        raw = drop_small_caps(raw if data_mode == MODE_EOD else E.clean_raw(raw))        # unchanged computation if no valid EOD cache
        frames = build_frames(raw, E.ENGINE_VERSION)
except Exception as e:
    st.error(f"Lỗi khi xử lý dữ liệu: {e}")
    st.stop()

df = frames["D"]
latest_date = df["Ngày"].max()
import price_colors as PC


def _min_price_text_color(state):
    if not TH.is_dark() and state.state == "flat":
        return "#95600F"
    return TH.palette()["green"] if state.state == "up" else state.color

PC.bind_daily(df, latest_date)
# V1.9.3: explain inferred colors without calling them exchange-confirmed.
from price_limit_fallback import candidates as _limit_candidates
_MIN315_PRICE_LEGEND = bool(_limit_candidates(PC.PATH.parent, latest_date))

# MIN_GLOBAL_EOD_GUARD_V1
import market_eod_guard as MEG
_MARKET_EOD_STALE = MEG.stale(latest_date)


# TRAM_CK_READONLY_SCL_CLOUD_DIAG_V1
if str(st.query_params.get("diag_scl", "")) == "1":
    import csv as _diag_csv

    def _diag_last_date(rows):
        valid = []
        for value in rows:
            t = pd.to_datetime(value, errors="coerce", dayfirst=True)
            if pd.notna(t):
                valid.append(pd.Timestamp(t))
        return max(valid).strftime("%d/%m/%Y") if valid else "KHONG CO"

    _diag_csv_dates = []
    _diag_csv_rows = 0
    _diag_csv_error = ""
    try:
        with open(EOD_CSV, "r", encoding="utf-8-sig", newline="") as _diag_file:
            for _diag_row in _diag_csv.DictReader(_diag_file):
                if str(_diag_row.get("Mã", "")).strip().upper() == "SCL":
                    _diag_csv_rows += 1
                    _diag_csv_dates.append(_diag_row.get("Ngày", ""))
    except Exception as _diag_err:
        _diag_csv_error = type(_diag_err).__name__

    def _diag_frame(frame):
        try:
            part = frame.loc[frame["Mã"].astype(str).str.upper() == "SCL", "Ngày"]
            return _diag_last_date(part), int(len(part))
        except Exception:
            return "KHONG CO", 0

    _diag_raw_day, _diag_raw_count = _diag_frame(raw)
    _diag_frame_day, _diag_frame_count = _diag_frame(frames["D"])
    _diag_status = _R2_SYNC_STATUS if isinstance(_R2_SYNC_STATUS, dict) else {}
    _diag_r2_flag = ("ACTIVE" if isinstance(_R2_SYNC_STATUS, dict) else "NOT ACTIVE / NO RESULT")
    _diag_outcome = str(_diag_status.get("status", ""))[:40]
    _diag_meta_day = str(read_eod_meta().get("latest_date", ""))[:24]
    st.title("Chẩn đoán EOD SCL trên Streamlit Cloud")
    st.caption("Chỉ đọc dữ liệu, không cập nhật VNStock, không sửa CSV, cache hoặc R2.")
    st.table(pd.DataFrame([
        {"Nguồn": "CSV trên máy chủ", "Nến SCL gần nhất": _diag_last_date(_diag_csv_dates), "Số nến SCL": _diag_csv_rows},
        {"Nguồn": "raw đã nạp", "Nến SCL gần nhất": _diag_raw_day, "Số nến SCL": _diag_raw_count},
        {"Nguồn": "frames[D] vẽ biểu đồ", "Nến SCL gần nhất": _diag_frame_day, "Số nến SCL": _diag_frame_count},
    ]))
    st.write("Ngày EOD chung:", f"{latest_date:%d/%m/%Y}")
    st.write("Ngày metadata:", _diag_meta_day or "Không ghi")
    st.write("Prepared startup cache:", "YES" if _PREPARED is not None else "NO")
    st.write("R2 state:", _diag_r2_flag, _diag_outcome)
    if _diag_csv_error:
        st.error("CSV read error: " + _diag_csv_error)
    if _diag_frame_day == "02/11/2026":
        st.success("frames[D] đã có nến SCL 02/11. Nếu chart còn 30/10, kiểm tra lựa chọn khung, vùng zoom hoặc phiên app cũ.")
    elif _diag_last_date(_diag_csv_dates) == "02/11/2026":
        st.warning("CSV đã có nến mới, nhưng khung biểu đồ còn cũ: kiểm tra prepared cache / clean_raw / frames.")
    else:
        st.error("CSV trên Streamlit chưa có nến 02/11; cần sửa nguồn triển khai/R2 thay vì vẽ thêm nến giả.")
    st.stop()

_sess = raw.groupby("Mã").size()         # số phiên THỰC của từng mã (tính từ dữ liệu gốc; frames chỉ giữ DAILY_KEEP phiên gần nhất để đỡ RAM)
n_sessions = int(_sess.min())
latest_df = df[df["Ngày"] == latest_date]
# TRAM_CK_EOD_LATEST_BAR_CACHE_KEY_V1
# DAILY_KEEP trims each stock back to 750 bars. A newly added SCL candle can
# replace the oldest candle without changing the overall market date or
# len(frames["D"]). The old DATA_KEY then incorrectly reused the cached
# E.analyze_frame() result (analyze_cached excludes _frames from its cache hash).
# Hash the latest ACTUAL daily OHLCV bar for every ticker: tiny (~281 rows),
# deterministic, and sensitive to revised prices or newly available candles.
import hashlib as _cache_hashlib
_cache_cols = ["Mã", "Ngày", "Giá mở cửa", "Giá cao nhất", "Giá thấp nhất",
               "Giá đóng cửa", "Khối lượng khớp lệnh"]
_cache_last_bars = (df[_cache_cols].sort_values(["Mã", "Ngày"])
                    .drop_duplicates(subset=["Mã"], keep="last"))
_cache_bytes = _cache_last_bars.to_csv(
    index=False, date_format="%Y-%m-%d", float_format="%.8g").encode("utf-8")
_cache_bar_id = _cache_hashlib.blake2s(_cache_bytes, digest_size=8).hexdigest()
DATA_KEY = f"{latest_date:%Y%m%d}-{len(df)}-{_cache_bar_id}"
WY_KEY = f"{DATA_KEY}-{float(latest_df['Giá đóng cửa'].sum()):.2f}"
WY_TABLE = _PREPARED["wy"] if data_mode == MODE_EOD and _PREPARED is not None else wyckoff_table(df, WY_KEY)
if data_mode == "Vnstock tự động":
    st.caption(f"🟢 Chế độ tự động · lịch sử OHLCV được cache 60 phút · bảng giá polling mỗi {refresh_seconds} giây. Thời điểm chạy: {pd.Timestamp.now(tz='Asia/Ho_Chi_Minh'):%H:%M:%S %d/%m/%Y} (giờ VN). Giá đang chạy có thể chưa đồng bộ đầy đủ với OHLCV.")
elif data_mode == MODE_EOD:
    _stale = (pd.Timestamp.now(tz="Asia/Ho_Chi_Minh").tz_localize(None).normalize() - latest_date).days
    with st.container(key="min274-eod-stale" if _stale > 4 else "min274-eod-fresh"):
        st.caption(f"🗓️ Dữ liệu cuối phiên đến ngày {latest_date:%d/%m/%Y}"
                   + (" · ⚠ có vẻ chưa cập nhật phiên gần nhất, kiểm tra tab Actions trên GitHub" if _stale > 4 else ""))

# ------------------------------------------------------------------ BẢNG THEO DÕI
@st.cache_data(show_spinner=False, max_entries=2)
def market_cached(_raw: pd.DataFrame, key: str):
    return E.market_series(_raw)


@st.cache_resource(show_spinner="Đang tính Score, RS, MACD/Fisher, MA...", max_entries=1)
def screener_cached(_frames: dict, mkt: pd.Series, key: str) -> pd.DataFrame:
    return E.build_screener(_frames, mkt)


mkt, mkt_src = _PREPARED["market"] if data_mode == MODE_EOD and _PREPARED is not None else market_cached(raw, WY_KEY)
res_df = (_PREPARED["screener"].copy() if data_mode == MODE_EOD and _PREPARED is not None
          else screener_cached(frames, mkt, WY_KEY + "|" + E.ENGINE_VERSION).copy())
# Opportunistic fallback: if cache is missing (e.g. fresh Cloud instance),
# retain the result locally for subsequent launches. Never alters EOD CSV.
if data_mode == MODE_EOD and _PREPARED is None:
    try:
        SC.save({"raw":raw, "frames":frames, "wy":WY_TABLE,
                 "market":(mkt,mkt_src), "screener":res_df.copy()})
        load_eod.clear()  # prepared bundle owns raw; no redundant serialized EOD cache
    except (OSError, ValueError, TypeError) as _cache_exc:
        st.caption("Bộ nhớ đệm khởi động không sẵn sàng; tiếp tục tính toán bình thường.")
# MIN_UI2811_MEMORY_V1
from min_memory_ui2811 import rss_mb as _min_rss_mb, memory_event as _min_memory_event
if data_mode == MODE_EOD and _PREPARED is None:
    _min_memory_event("STARTUP_READY")
_min_rss = _min_rss_mb()
if _min_rss is not None:
    st.sidebar.caption(f"V3.0.2.2 · RAM sau chuẩn bị dữ liệu: {_min_rss:.0f} MiB")
# MIN_FUND_RESEARCH_EXCLUDE_20261124
_RESEARCH_EXCLUDED = frozenset({"CAG", "CPI", "DGT", "HID", "HTN", "POM", "PVE"})
# Keep held positions in the screener for exit/risk management.
_RESEARCH_HELD = set(CF.held_codes())
def _research_filter(table, keep_held=False):
    if "Mã" not in table.columns:
        return table
    excluded = _RESEARCH_EXCLUDED - _RESEARCH_HELD if keep_held else _RESEARCH_EXCLUDED
    return table.loc[~table["Mã"].astype(str).str.upper().isin(excluded)].copy()
res_df = _research_filter(res_df, keep_held=True)
res_df["Nhóm"] = res_df["Mã"].map(lambda c_: ", ".join(MEMBER.get(c_, [])) or "Khác")
_gt = df.groupby("Mã").tail(20)       # GTGD trung bình 20 phiên (tỷ đồng) = giá (nghìn đồng) x khối lượng / 1 triệu; tail() trả về bản sao nên không đụng frames dùng chung
res_df["GTGD20"] = res_df["Mã"].map((_gt["Giá đóng cửa"] * _gt["Khối lượng khớp lệnh"] / 1e6).groupby(_gt["Mã"]).mean().round(1))
res_df["_wy"] = res_df["Mã"].map(WY_TABLE.get)
res_df["Wyckoff"] = res_df["_wy"].map(WYK.label)

# VNINDEX không nằm trong bảng lọc cổ phiếu (res_df) nhưng vẫn xem được ở trang Cổ phiếu / Đa khung: tính riêng một dòng cho chỉ số
INDEX_LIST = sorted({str(c_) for c_ in df["Mã"].unique() if str(c_).upper() in E.INDEX_CODES} - set(res_df["Mã"]))


@st.cache_data(show_spinner=False, max_entries=10)
def index_row_cached(_frames: dict, _mkt: pd.Series, code: str, key: str):
    sub_ = {tf_: g_[g_["Mã"] == code] for tf_, g_ in _frames.items()}
    r_ = E.build_screener(sub_, _mkt, skip_index=False)
    return r_.iloc[0] if len(r_) else None


def stock_row(code):
    """Dòng thông tin của mã: cổ phiếu lấy từ bảng lọc, chỉ số (VNINDEX) tính riêng. Không có dữ liệu thì trả None."""
    r_ = res_df[res_df["Mã"] == code]
    if len(r_):
        return r_.iloc[0]
    return index_row_cached(frames, mkt, code, WY_KEY + "|" + E.ENGINE_VERSION) if code in INDEX_LIST else None


def _wy_note(code, compact_view: bool = False) -> str:
    """Khối Wyckoff (pha A–E + chú thích pha) dùng chung cho mọi thẻ cổ phiếu."""
    return WYK.note_html(WY_TABLE.get(str(code)), compact_view)

def _lean_html(code) -> str:
    """Dòng 'DỰ BÁO NGHIÊNG TĂNG / GIẢM' dùng chung cho mọi thẻ: cùng phép tính với biểu đồ (khung Ngày; |độ nghiêng| >= 1.0)."""
    try:
        a = analyze_cached(frames, str(code), "D", DATA_KEY)
        d = a.get("dir", 0) if a.get("enough") else 0
    except Exception:
        d = 0
    if d > 0:
        return ('<div class="lean-line" style="margin:6px 0 2px;font-size:12px;font-weight:800;letter-spacing:.3px;color:#08785E">'
                '▲ DỰ BÁO NGHIÊNG TĂNG</div>')
    if d < 0:
        return ('<div class="lean-line" style="margin:6px 0 2px;font-size:12px;font-weight:800;letter-spacing:.3px;color:#C02645">'
                '▼ DỰ BÁO NGHIÊNG GIẢM</div>')
    return ""


@st.cache_data(show_spinner=False, max_entries=3)
def _wb_rows(key: str) -> dict:
    """Trạng thái chờ mua / lý do / vùng mua của từng mã (từ bảng Chờ mua), dùng cho khối Tóm tắt nhanh."""
    t = _wb_table()
    cols = [c for c in ("Trạng thái", "Lý do", "Vùng mua từ", "Vùng mua đến") if c in t.columns]
    return t.drop_duplicates("Mã", keep="first").set_index("Mã")[cols].to_dict("index")


def _action_ctx(code):
    """Ngữ cảnh (dict) của khối 'Tóm tắt nhanh · Kết luận hành động' cuối thẻ: gom các tag của thẻ (MA, trạng thái, Dự báo, phân kỳ RSI, Wyckoff,
    hỗ trợ - kháng cự) thành hành động cho 3 vị thế: có cổ phiếu / cầm tiền mặt / đang margin. Quy tắc nằm ở action_summary.py.
    Hàm này chỉ dựng ctx để AS.html / AS.plan dùng chung; trả None nếu chưa có giá."""

    if _MARKET_EOD_STALE:
        return None
    try:
        code = str(code)
        g = df[df["Mã"] == code].sort_values("Ngày")
        c = pd.to_numeric(g["Giá đóng cửa"], errors="coerce")
        if c.empty:
            return None
        if pd.Timestamp(g["Ngày"].iloc[-1]).normalize() != pd.Timestamp(latest_date).normalize():
            return None  # MIN stale EOD action guard
        ma = {n: (float(c.rolling(n).mean().iloc[-1]) if len(c) >= n else None) for n in (20, 50, 200)}
        w = _wb_rows(WY_KEY + "|" + E.ENGINE_VERSION + "|wb14").get(code, {})
        state, reason = str(w.get("Trạng thái", "")), str(w.get("Lý do", ""))
        a = analyze_cached(frames, code, "D", DATA_KEY)
        d = mtf_cached(frames, code, DATA_KEY)["D"]
        # ngày ở chân thẻ: ngày cập nhật dữ liệu; chế độ Vnstock trực tiếp thì nến cuối có thể là phiên đang giao dịch
        _date = f"Phiên ngày {pd.Timestamp(g['Ngày'].iloc[-1]):%d/%m/%Y} (đang cập nhật)" if data_mode == MODE_LIVE else latest_date
        ctx = dict(code=code, date=_date, close=float(c.iloc[-1]), ma20=ma[20], ma50=ma[50], ma200=ma[200],
                   label=WB.status_tag(state, reason)[0] if state else "", state=state, reason=reason,
                   lean=(a.get("dir", 0) if a.get("enough") else 0),
                   div=divergence_cached(frames, code, DATA_KEY + "|" + E.ENGINE_VERSION + "|dv1"),
                   wy=WY_TABLE.get(code), sup=d.get("sup") if d.get("ok") else None, res=d.get("res") if d.get("ok") else None,
                   zone=(w.get("Vùng mua từ"), w.get("Vùng mua đến")) if state in WB.STATE_GROUP and WB.STATE_GROUP[state] in WB.BUY_GROUPS else None)
        return ctx
    except Exception:
        return None


# MIN_ACTION_CARDS_COMPACT_V1: page-local selector; other views use legacy layout.
def _card_view_mode(page):
    mode = st.radio('Chế độ hiển thị thẻ', ['Gọn', 'Chi tiết'], horizontal=True,
                    key='min_action_card_mode_' + page,
                    help='Gọn: luôn hiện kết luận hành động; mở riêng các phân tích chuyên sâu. Chi tiết: hiển thị như trước.')
    st.session_state['_min_action_cards_compact'] = mode != 'Chi tiết'


def _compact_cards():
    return st.session_state.get('_min_action_cards_compact', True)


def _card_extra(label, content):
    return WB.compact_details(label, content) if _compact_cards() else content


def _action_html(code, *, card_view=False) -> str:
    """Khối 'Tóm tắt nhanh · Kết luận hành động' cuối thẻ (quy tắc ở action_summary.py)."""
    try:
        ctx = _action_ctx(code)
        if not ctx:
            return ('<div class="wb-note">Kết luận hành động: Chưa đủ dữ liệu xác nhận.</div>' if card_view else '')
        return AS.html(ctx, compact=_compact_cards(), show_conflict=True) if card_view else AS.html(ctx)
    except Exception:
        return ('<div class="wb-note">Kết luận hành động: Chưa đủ dữ liệu xác nhận.</div>' if card_view else '')


TABLE_COLS = ["ST", "Mã", "Nhóm", "Giá", "Score", "RS vs VNI", "% Biên độ", "Position %", "Zone", "Lực mua/bán",
              "Giá tăng/giảm", "Vol vs tháng trước", "Vol/Avg10", "Nhận xét", "MACD D", "MACD W", "Fisher D",
              "Fisher W", "MA align", "Wyckoff", "Cảnh báo", "Lý do cảnh báo"]
ALERT_OPTS = ["MUA", "BÁN", "Crossover", "Đáy KT", "Không có"]
FLOW_OPTS = {"Vol tăng 3 phiên liên tiếp": "VolStep", "Dòng tiền sớm (gom ngầm)": "EarlyFlow",
             "Cạn cung": "DryUp", "NR4 (biên độ hẹp nhất 4 phiên)": "NR4", "NR7 (biên độ hẹp nhất 7 phiên)": "NR7"}
MA_OPTS = ["Tất cả", "Ngắn hạn - TĂNG (MA10 > MA20)", "Trung hạn - TĂNG (MA20 > MA50 > MA100)",
           "Dài hạn - TĂNG (MA50 > MA100 > MA200)"]
MA_COL = {MA_OPTS[1]: "Trend_NganHan", MA_OPTS[2]: "Trend_TrungHan", MA_OPTS[3]: "Trend_DaiHan"}
WY_OPTS = ["Tích lũy", "Phân phối", "Pha C", "Pha D", "Pha E"]


MIN_SESSIONS_WARN = 60


def short_sessions_note(sess: pd.Series, min_sessions: int = MIN_SESSIONS_WARN) -> tuple[str, str]:
    """Nhận số phiên theo mã -> (mức, nội dung). Mức: "" (không cần báo) | "info" (vài mã mới niêm yết, chỉ ghi chú) |
    "warning" (nhiều mã thiếu dữ liệu, có thể ảnh hưởng chung). Nội dung nêu rõ mã nào thiếu thay vì cảnh báo cả trang."""
    few = sess[sess < min_sessions].sort_values()
    if few.empty:
        return "", ""
    names = ", ".join(f"{c} ({int(n)} phiên)" for c, n in few.head(8).items()) + (f" và {len(few) - 8} mã khác" if len(few) > 8 else "")
    effect = "Ichimoku, MA50/MA200, khung Tuần/Tháng và backtest"
    if len(few) <= max(3, int(0.05 * len(sess))):
        return "info", f"ℹ️ {len(few)} mã chưa đủ {min_sessions} phiên (thường là mã mới niêm yết): {names}. {effect} của riêng các mã này sẽ thiếu hoặc không đáng tin."
    return "warning", f"{len(few)}/{len(sess)} mã dưới {min_sessions} phiên ({names}): {effect} của các mã này sẽ thiếu hoặc không đáng tin."


def header(compact=False):
    if _MARKET_EOD_STALE:
        st.warning(
            f"EOD ch\u01b0a c\u1eadp nh\u1eadt: {latest_date:%d/%m/%Y}. "
            f"Phi\u00ean d\u1ef1 ki\u1ebfn: {MEG.expected_eod():%d/%m/%Y}. "
            "Ch\u1ec9 d\u00f9ng nghi\u00ean c\u1ee9u l\u1ecbch s\u1eed."
        )
    st.caption(f"Dữ liệu đến ngày **{latest_date:%d/%m/%Y}** · {df['Mã'].nunique()} mã · "
               f"trung vị {int(_sess.median()):,} phiên/mã · RS so với {mkt_src}")
    _lv, _msg = short_sessions_note(_sess)
    if compact:
        notes = [_msg] if _lv in ("warning", "info") else []
        if _sess.median() < 250:
            notes.append("Dưới 250 phiên/mã: các chỉ báo dài hạn chỉ tính trên dữ liệu có sẵn.")
        return notes
    if _lv == "warning":
        st.warning(_msg)
    elif _lv == "info":
        st.caption(_msg)
    if _sess.median() < 250:
        st.caption("ℹ️ Dưới 250 phiên/mã: 'đỉnh/đáy 52 tuần', MA200 và cấu trúc dài hạn chỉ tính trên phần dữ liệu có sẵn.")


def wy_match(w, sel):
    if not w:
        return False
    return any((s == "Tích lũy" and w["kind"] == "acc") or (s == "Phân phối" and w["kind"] == "dist")
               or (s.startswith("Pha ") and w["phase"] == s[-1]) for s in sel)


GTGD_DEFAULT = 0.0      # GTGD20 tối thiểu (tỷ đồng) mặc định của ô lọc thanh khoản; 0 = không lọc. Đặt 5-10 nếu muốn mặc định loại mã kém thanh khoản.
_FP_DEFAULTS = {"fp_alerts": ALERT_OPTS, "fp_zones": ["High", "Mid-Sell", "Low"], "fp_score": 0.0, "fp_rs": 0.80, "fp_vol": 0.0,
                "fp_gtgd": GTGD_DEFAULT, "fp_align": "Tất cả", "fp_ma": "Tất cả", "fp_pos52": "Tất cả", "fp_groups": [], "fp_wy": [],
                "fp_flow": [], "fp_search": "", "fp_above200": False, "fp_cap": 0.0, "fp_roe": 0.0, "fp_pb": 0.0, "fp_rr": 0.0}
# Preset một cú bấm: ngưỡng là gợi ý khởi đầu, hãy chỉnh theo phong cách giao dịch của bạn (nên kiểm tra bằng backtest)
FILTER_PRESETS = {
    "Xu hướng khỏe": dict(fp_score=6.0, fp_rs=1.0, fp_above200=True, fp_gtgd=10.0),
    "Dòng tiền vào sớm": dict(fp_flow=["Dòng tiền sớm (gom ngầm)"], fp_vol=1.2, fp_gtgd=10.0),
    "Gần đỉnh 52 tuần": dict(fp_pos52="Gần Đỉnh 52 tuần (≤ 5%)", fp_rs=1.0, fp_gtgd=10.0),
}
_FP_ADV = ("fp_alerts", "fp_zones", "fp_align", "fp_ma", "fp_pos52", "fp_wy", "fp_flow")      # các ô nằm trong mục "Nâng cao"


# MIN_PRICE_MA_FILTER_V1
_PRICE_MA_RULES = (
    ("MA20(D)", "D", 20, "fp_above20d"),
    ("MA20(W)", "W", 20, "fp_above20w"),
    ("MA20(M)", "M", 20, "fp_above20m"),
    ("MA50(D)", "D", 50, "fp_above50d"),
    ("MA50(W)", "W", 50, "fp_above50w"),
    ("MA50(M)", "M", 50, "fp_above50m"),
    ("MA200(D)", "D", 200, "fp_above200"),
)
_PRICE_MA_DISTANCE = "% so MA50(M)"
_FP_DEFAULTS.update({key: False for _, _, _, key in _PRICE_MA_RULES})


def _price_ma_values(data, frame_map):
    """Bản sao kết quả lọc, lấy MA đã tính trên toàn lịch sử trong frames; không gọi mạng."""
    out = data.copy()
    codes = out["Mã"]
    for label, _, _, _ in _PRICE_MA_RULES:
        out[label] = np.nan
    for tf in ("D", "W", "M"):
        frame = frame_map.get(tf)
        if frame is None or frame.empty or not {"Mã", "Ngày"}.issubset(frame.columns):
            continue
        rules = [(label, n) for label, t, n, _ in _PRICE_MA_RULES if t == tf and f"MA{n}" in frame.columns]
        if not rules:
            continue
        cols = ["Mã", "Ngày"] + [f"MA{n}" for _, n in rules]
        rows = frame.loc[frame["Mã"].isin(codes), cols].sort_values(["Mã", "Ngày"])
        if tf == "M":
            # Cùng quy tắc với _ma_row_html: nến tháng cuối (kể cả tháng đang chạy), n tháng liên tiếp.
            maps = {label: {} for label, _ in rules}
            for code, g in rows.groupby("Mã", sort=False):
                months = pd.to_datetime(g["Ngày"], errors="coerce").dt.to_period("M")
                for label, n in rules:
                    tail = months.iloc[-n:]
                    if len(tail) != n or tail.isna().any():
                        continue
                    ordinals = tail.astype("int64").to_numpy()
                    if np.all(np.diff(ordinals) == 1):
                        maps[label][code] = g[f"MA{n}"].iloc[-1]
            for label, _ in rules:
                out[label] = codes.map(maps[label])
        else:
            last = rows.drop_duplicates("Mã", keep="last").set_index("Mã")
            for label, n in rules:
                out[label] = codes.map(last[f"MA{n}"])
    for label, _, _, _ in _PRICE_MA_RULES:
        v = pd.to_numeric(out[label], errors="coerce").astype(float)
        out[label] = v.where(np.isfinite(v) & (v > 0))
    price = pd.to_numeric(out["Giá"], errors="coerce").astype(float)
    price = price.where(np.isfinite(price) & (price > 0))
    out[_PRICE_MA_DISTANCE] = (price / out["MA50(M)"] - 1) * 100
    return out


def _filter_price_ma(data, selected):
    """Strict >, AND, dữ liệu không hợp lệ/thiếu bị loại chỉ khi bật điều kiện."""
    if not selected:
        return data
    price = pd.to_numeric(data["Giá"], errors="coerce")
    ok = np.isfinite(price) & (price > 0)
    for label in selected:
        if label not in data.columns:
            return data.iloc[0:0]
        ma = pd.to_numeric(data[label], errors="coerce")
        ok &= np.isfinite(ma) & (ma > 0) & (price > ma)
    return data.loc[ok]


def _price_ma_missing_note(data, selected):
    if not selected:
        return ""
    d = data.drop_duplicates("Mã")
    missing = [f"{label}: {int(d[label].isna().sum())}" for label in selected if d[label].isna().any()]
    return ("Trong rổ hiện tại, số mã thiếu MA (không đạt điều kiện tương ứng): " + " · ".join(missing)) if missing else ""


# MIN_CAP_RANGE_FILTER_V1
_CAP_ALL = "Tất cả vốn hóa"
_CAP_GROUP = "Theo nhóm vốn hóa"
_CAP_CUSTOM = "Khoảng tùy chỉnh"
_CAP_COL = "Vốn hóa (tỷ)"
_CAP_GROUP_COL = "Nhóm vốn hóa"
_CAP_BANDS = (
    ("Siêu lớn", 100000, None),
    ("Large Cap", 10000, 100000),
    ("Mid Cap", 1000, 10000),
    ("Small Cap", 100, 1000),
    ("Micro Cap", 0, 100),
)
_FP_DEFAULTS.update(fp_cap_mode=_CAP_ALL, fp_cap_groups=[], fp_cap_min=1000.0, fp_cap_max=0.0, fp_fa_min=0)


def _cap_valid(values):
    v = pd.to_numeric(values, errors="coerce").astype(float)
    return v.where(np.isfinite(v) & (v > 0))


def _cap_values(data):
    out = data.copy()
    out[_CAP_COL] = _cap_valid(_meta_series(out["Mã"], "cap"))
    out[_CAP_GROUP_COL] = pd.Series("Chưa có dữ liệu", index=out.index, dtype=object)
    for label, lo, hi in _CAP_BANDS:
        v = out[_CAP_COL]
        mask = v.notna() & (v >= lo)
        if hi is not None:
            mask &= v < hi
        out.loc[mask, _CAP_GROUP_COL] = label
    return out


# MIN_CAP_OPEN_RANGE_V1
def _cap_range_valid(lo, hi):
    return np.isfinite(lo) and np.isfinite(hi) and lo >= 0 and hi >= 0 and (hi == 0 or lo <= hi)


def _cap_active(p):
    mode = p.get("cap_mode", _CAP_ALL)
    if mode == _CAP_CUSTOM:
        return p.get("cap_min", 0) != 0 or p.get("cap_max", 0) != 0 or p.get("min_cap", 0) > 0
    return mode != _CAP_ALL or p.get("min_cap", 0) > 0


def _filter_cap(data, p):
    if not _cap_active(p):
        return data
    d = data if _CAP_COL in data.columns and _CAP_GROUP_COL in data.columns else _cap_values(data)
    v = _cap_valid(d[_CAP_COL])
    ok = v.notna()
    mode = p.get("cap_mode", _CAP_ALL)
    if mode == _CAP_GROUP:
        ok &= d[_CAP_GROUP_COL].isin(p.get("cap_groups", []))
    elif mode == _CAP_CUSTOM:
        lo, hi = p.get("cap_min", 0), p.get("cap_max", 0)
        if not _cap_range_valid(lo, hi):
            return d.iloc[0:0]
        if lo > 0:
            ok &= v >= lo
        if hi > 0:
            ok &= v <= hi
    elif mode != _CAP_ALL:
        return d.iloc[0:0]
    # Tương thích lời gọi cũ; UI mới không bật ngưỡng tối thiểu độc lập.
    if p.get("min_cap", 0) > 0:
        ok &= v >= p["min_cap"]
    return d.loc[ok]


def _cap_filter_panel():
    mode = st.radio("Vốn hóa thị trường", [_CAP_ALL, _CAP_GROUP, _CAP_CUSTOM],
                    key="fp_cap_mode", horizontal=False)
    groups, lo, hi = [], 0.0, 0.0
    if mode == _CAP_GROUP:
        groups = st.multiselect("Nhóm vốn hóa", [b[0] for b in _CAP_BANDS], key="fp_cap_groups",
                                placeholder="Chọn một hoặc nhiều nhóm", help="Tỷ đồng: Siêu lớn ≥100.000; Large 10.000–<100.000; Mid 1.000–<10.000; Small 100–<1.000; Micro <100. Chọn nhiều nhóm = OR; thiếu vốn hóa bị loại khi lọc.")
        if not groups:
            st.caption("Chưa chọn nhóm; không có mã khớp. Chọn Tất cả vốn hóa để bỏ lọc.")
    elif mode == _CAP_CUSTOM:
        c1, c2 = st.columns(2)
        lo = c1.number_input("Vốn hóa từ (tỷ đồng)", min_value=0.0, step=100.0, format="%.0f", key="fp_cap_min", help="0 = không giới hạn tối thiểu.")
        hi = c2.number_input("Vốn hóa đến (tỷ đồng)", min_value=0.0, step=100.0, format="%.0f", key="fp_cap_max", help="0 = không giới hạn tối đa.")
        if not _cap_range_valid(lo, hi):
            st.warning("Khoảng vốn hóa không hợp lệ. Mức đến = 0 là không giới hạn.")
    return mode, groups, lo, hi


def _fp_apply(preset):
    """Callback nút preset / xóa lọc: đặt lại mọi ô về mặc định rồi áp preset (chạy TRƯỚC khi các ô được vẽ lại)."""
    for k_, v_ in _FP_DEFAULTS.items():
        st.session_state[k_] = list(v_) if isinstance(v_, list) else v_
    for k_, v_ in FILTER_PRESETS.get(preset, {}).items():
        st.session_state[k_] = list(v_) if isinstance(v_, list) else v_
    if preset is None:
        st.session_state["kq_search"] = ""
        st.session_state["kq_term"] = "Tất cả"
    st.session_state["_fp21_apply_requested"] = True


# MIN_FILTER_POLISH_V1

def _personal_filter_choices(all_groups):
    return {"fp_alerts": ALERT_OPTS, "fp_zones": _FP_DEFAULTS["fp_zones"], "fp_groups": all_groups,
            "fp_wy": WY_OPTS, "fp_flow": list(FLOW_OPTS), "fp_cap_groups": [b[0] for b in _CAP_BANDS],
            "fp_align": ["Tất cả", "Đã align", "Chưa align"], "fp_ma": MA_OPTS,
            "fp_pos52": ["Tất cả", "Gần Đỉnh 52 tuần (≤ 5%)", "Gần Đáy 52 tuần (≤ 10%)"],
            "fp_cap_mode": [_CAP_ALL, _CAP_GROUP, _CAP_CUSTOM], "kq_term": list(KQ_TERMS), "kq_sort": KQ_SORTS,
            "fp_break_high": BO.OPTIONS, "fp_break_low": BO.OPTIONS,
            **{f"fp_streak_{side}_mode": SF.OPTIONS for side in SF.SIDES},
            **{f"fp_reverse_{side}_mode": RF.OPTIONS for side in RF.SIDES}}


def _personal_filter_panel(all_groups):
    ss = st.session_state
    choices = _personal_filter_choices(all_groups)
    saved = ss.setdefault("_personal_filter_presets_v1", {})
    def store(name, values):
        if name not in saved and len(saved) >= 30:
            raise ValueError("Tối đa 30 bộ lọc; hãy xóa một bộ trước.")
        saved[name] = values
        ss["_personal_filter_notice"] = (True, "Đã lưu: " + name)
    def save():
        try:
            store(FPL.name_checked(ss.get("fp_save_name", "")), FPL.snapshot(ss, _FP_DEFAULTS, choices))
        except (ValueError, TypeError, OverflowError) as e:
            ss["_personal_filter_notice"] = (False, str(e))
    def load(name):
        try:
            FPL.apply(ss, FPL.validate(saved[name], _FP_DEFAULTS, choices))
            ss["_fp21_apply_requested"] = True
            ss["_personal_filter_notice"] = (True, "Đã áp dụng: " + name)
        except (KeyError, ValueError, TypeError) as e:
            ss["_personal_filter_notice"] = (False, str(e))
    def delete(name):
        saved.pop(name, None)
        ss["_personal_filter_notice"] = (True, "Đã xóa: " + name)
    def import_file():
        try:
            upload = ss.get("fp_import_file")
            if upload is None: raise ValueError("Chọn file JSON trước.")
            name, values = FPL.decode(upload.getvalue(), _FP_DEFAULTS, choices)
            store(name, values)
        except (ValueError, TypeError, OverflowError, UnicodeError) as e:
            ss["_personal_filter_notice"] = (False, str(e))
    label = "Bộ lọc cá nhân" + (f" · {len(saved)}" if saved else "")
    panel = st.popover(label) if hasattr(st, "popover") else st.expander(label, expanded=False)
    with panel:
        st.text_input("Tên bộ lọc", key="fp_save_name", max_chars=80, placeholder="FA tốt – Trên MA50 tháng")
        st.button("Lưu bộ lọc", key="fp_save_button", on_click=save, help="Lưu điều kiện đang chỉnh (kể cả chưa áp dụng). Cùng tên sẽ cập nhật bộ lọc đã lưu.")
        if saved:
            selected = st.selectbox("Bộ lọc đã lưu", list(saved), key="fp_saved_select")
            st.button("Áp dụng", key="fp_load_button", on_click=load, args=(selected,))
            st.button("Xóa", key="fp_delete_button", on_click=delete, args=(selected,))
            st.download_button("Tải cấu hình JSON", FPL.encode(selected, saved[selected]), "min_trading_filter.json", "application/json", key="fp_export_json")
        st.file_uploader("Nhập bộ lọc JSON", type=["json"], key="fp_import_file", help="Chọn file đã tải từ MIN Chứng Khoán.")
        st.button("Nhập", key="fp_import_button", on_click=import_file)
        notice = ss.pop("_personal_filter_notice", None)
        if notice:
            (st.success if notice[0] else st.warning)(notice[1])
        st.caption("Lưu trong phiên hiện tại. Tải JSON để dùng lại sau khi đóng trình duyệt; không lưu chung trên server.")


# MIN_FILTER_UI_21
# MIN_BREAKOUT_FILTER_22
_FP_DEFAULTS.update(fp_break_high=BO.OFF, fp_break_low=BO.OFF)
# MIN_STREAK_FILTER_23
_FP_DEFAULTS.update(SF.DEFAULTS)
# MIN_REVERSAL_FILTER_24
_FP_DEFAULTS.update(RF.DEFAULTS)
# The applied dictionary and result cache are session-local, never shared across users.
def _fp21_params(state):
    from copy import deepcopy
    s = {k: deepcopy(state.get(k, v)) for k, v in _FP_DEFAULTS.items()}
    mode = s["fp_cap_mode"]
    price_ma = [label for tf in ("D", "W", "M") for label, t, _, key in _PRICE_MA_RULES if tf == t and s[key]]
    return dict(alerts=s["fp_alerts"], zones=s["fp_zones"], min_score=s["fp_score"], min_rs=s["fp_rs"],
                min_vol=s["fp_vol"], min_gtgd=s["fp_gtgd"], align=s["fp_align"], min_cap=0.0,
                cap_mode=mode, cap_groups=s["fp_cap_groups"] if mode == _CAP_GROUP else [],
                cap_min=s["fp_cap_min"] if mode == _CAP_CUSTOM else 0.0,
                cap_max=s["fp_cap_max"] if mode == _CAP_CUSTOM else 0.0,
                min_fa=s["fp_fa_min"], min_roe=s["fp_roe"], max_pb=s["fp_pb"], min_rr=s["fp_rr"],
                ma_trend=s["fp_ma"], pos52=s["fp_pos52"], groups=s["fp_groups"], wy=s["fp_wy"],
                flow=s["fp_flow"], search=s["fp_search"].upper(), above200="MA200(D)" in price_ma, price_ma=price_ma,
                break_high=s["fp_break_high"], break_low=s["fp_break_low"],
                **{k[3:]: s[k] for k in SF.DEFAULTS},
                **{k[3:]: s[k] for k in RF.DEFAULTS})


def _fp21_select_applied(ss, draft, requested=False):
    from copy import deepcopy
    valid = draft["cap_mode"] != _CAP_CUSTOM or _cap_range_valid(draft["cap_min"], draft["cap_max"])
    valid = valid and SF.valid(draft) and RF.valid(draft)
    if "_fp21_applied" not in ss:
        # Preserve old session selections on first visit; invalid draft cannot replace a valid result.
        ss["_fp21_applied"] = deepcopy(draft if valid else _fp21_params({}))
        ss["_fp21_revision"] = 0
    # Migrate the already-applied snapshot without applying unsubmitted edits.
    for k in ("break_high", "break_low"):
        ss["_fp21_applied"].setdefault(k, BO.OFF)
    for k,v in {**SF.PARAM_DEFAULTS, **RF.PARAM_DEFAULTS}.items():
        ss["_fp21_applied"].setdefault(k,v)
    if requested and valid:
        ss["_fp21_applied"] = deepcopy(draft)
        ss["_fp21_revision"] = ss.get("_fp21_revision", 0) + 1
        ss["kq_page"] = 1
    return deepcopy(ss["_fp21_applied"]), valid


# MIN_FILTER_UI_275: session-local widget memory
def _fp275_restore_draft(ss, defaults):
    """Restore only missing widget keys; never overwrite current user input."""
    from copy import deepcopy
    memory = ss.get("_fp275_draft_memory", {})
    for key, default in defaults.items():
        if key not in ss:
            ss[key] = deepcopy(memory.get(key, default))
        else:
            ss[key] = deepcopy(ss[key])


def _fp275_save_draft(ss, defaults):
    from copy import deepcopy
    ss["_fp275_draft_memory"] = {key: deepcopy(ss.get(key, default)) for key, default in defaults.items()}


def _fp275_group_label(label, count):
    return f"{label} · {count}" if count else label


def filter_panel(show_controls=True):
    ss = st.session_state
    # Self-assignment before widgets prevents hidden conditional inputs from being discarded.
    _fp275_restore_draft(ss, _FP_DEFAULTS)
    for key in FPL.RESULT_DEFAULTS:
        if key in ss:
            ss[key] = ss[key]
    if not show_controls:
        _fp275_save_draft(ss, _FP_DEFAULTS)
        return _fp21_select_applied(ss, _fp21_params(ss), False)[0]
    _btn = {"width": "stretch"} if "width" in inspect.signature(st.button).parameters else {"use_container_width": True}
    all_groups = [g_ for g_ in WL.group_names() if g_ != WL.OLD] + ["Khác"]
    # MIN_FILTER_UI_26: local left pane; action stays outside the scroll area.
    st.markdown("**🔍 Bộ lọc**")
    clicked = st.button("Áp dụng bộ lọc", key="fp21_apply", type="primary", **_btn)
    pc = st.columns(2, gap="small")
    pc[0].button("↺ Xóa lọc", key="fp_btn_reset", on_click=_fp_apply, args=(None,), **_btn)
    with pc[1]:
        _personal_filter_panel(all_groups)
    with st.container(key="min-screener27-filter-body", border=True):
        with st.expander("Bộ lọc nhanh", expanded=False):
            for i_, name_ in enumerate(FILTER_PRESETS, start=1):
                st.button(name_, key=f"fp_btn_{i_}", on_click=_fp_apply, args=(name_,), **_btn,
                          help="Áp dụng ngay bộ lọc nhanh.")
        # MIN_FILTER_UI_25: stable section titles; collapsed widgets retain their keys.
        # Draft counters are separate from the applied-results summary; static expander labels do not change.
        pending = _fp21_params(ss)
        cap_selected = pending["cap_mode"] == _CAP_GROUP or (pending["cap_mode"] == _CAP_CUSTOM and (pending["cap_min"] != 0 or pending["cap_max"] != 0))
        basic_count = sum(bool(x) for x in (pending["groups"], pending["search"], cap_selected, pending["min_fa"], pending["min_roe"], pending["max_pb"]))
        technical_count = len(pending["price_ma"]) + sum(bool(x) for x in (pending["min_score"], pending["min_rs"] > 0.80, pending["min_vol"], pending["min_gtgd"], pending["min_rr"]))
        price_count = sum(pending.get("break_"+side, BO.OFF) != BO.OFF for side in ("high", "low")) + sum(pending.get(f"{prefix}_{side}_mode", module.OFF) != module.OFF for module, prefix in ((SF, "streak"), (RF, "reverse")) for side in module.SIDES)
        group_counts = [("Cơ bản", basic_count), ("Kỹ thuật", technical_count), ("Biến động giá", price_count)]
        selected_groups = " · ".join(f"{label}: {count}" for label, count in group_counts if count)
        advanced_count = sum(ss[k_] != _FP_DEFAULTS[k_] for k_ in _FP_ADV)
        with st.expander(_fp275_group_label("Cơ bản & quy mô", basic_count), expanded=False):
            st.multiselect("Nhóm ngành", all_groups, placeholder="Tất cả nhóm", key="fp_groups",
                           help="Chọn nhiều nhóm = khớp bất kỳ nhóm nào.")
            st.text_input("Tìm mã", key="fp_search")
            _cap_filter_panel()
            st.number_input("Điểm FA tối thiểu (0–100)", min_value=0, max_value=100, step=5, key="fp_fa_min",
                            help="FA là điểm phân tích cơ bản doanh nghiệp theo ngành, thang 0–100. Điểm cao hơn phản ánh đánh giá cơ bản tốt hơn theo mô hình. 0 = không lọc. Điểm tham khảo /100 được dùng; điểm /85 không dùng. Thiếu FA /100 bị loại khi bật.")
            st.number_input("ROE tối thiểu (%)", min_value=0.0, step=1.0, format="%.1f", key="fp_roe",
                            help="ROE là tỷ suất lợi nhuận trên vốn chủ sở hữu (%). 0 = không lọc; thiếu ROE bị loại khi bật.")
            st.number_input("P/B tối đa", min_value=0.0, step=0.1, format="%.2f", key="fp_pb",
                            help="P/B là tỷ lệ giá thị trường trên giá trị sổ sách mỗi cổ phiếu. 0 = không lọc. Chỉ lấy P/B dương không vượt ngưỡng.")
        with st.expander(_fp275_group_label("Kỹ thuật & xu hướng", technical_count), expanded=False):
            # MIN_FILTER_UI_211: explicit price conditions and first-use help.
            st.markdown("**Vị trí giá hiện tại so với đường MA**")
            st.caption("Chỉ lấy cổ phiếu có giá đóng cửa EOD cao hơn các MA được chọn. Chọn nhiều = thỏa tất cả.")
            for tf in ("D", "W", "M"):
                st.caption({"D": "Ngày (D)", "W": "Tuần (W)", "M": "Tháng (M)"}[tf])
                for label, t, n, key in _PRICE_MA_RULES:
                    if tf == t:
                        unit = {"D": "phiên giao dịch", "W": "tuần", "M": "tháng"}[tf]
                        ma_help = (f"Chỉ lấy mã có giá đóng cửa EOD cao hơn trung bình giá đóng cửa {n} {unit} (MA{n}). "
                                   "Chọn nhiều điều kiện = thỏa tất cả; thiếu MA bị loại.")
                        if tf != "D":
                            ma_help += " MA gồm nến kỳ đang chạy theo giá EOD mới nhất."
                        st.checkbox(f"Giá > {label}", key=key, help=ma_help)
            st.number_input("Điểm KT tối thiểu (0–10)", min_value=0.0, max_value=10.0, step=0.5, key="fp_score", help="Score (điểm kỹ thuật) tối thiểu: điểm kỹ thuật tổng hợp xu hướng MA, RS, khối lượng, MACD và khoảng cách đỉnh 52 tuần. 0 = không lọc. Không phải điểm FA.")
            st.number_input("RS tối thiểu (20 phiên)", min_value=0.80, max_value=1.50, step=0.01, format="%.2f", key="fp_rs", help="RS đo sức mạnh giá tương đối với VN-Index trong 20 phiên. Trên 1 = vượt trội, dưới 1 = yếu hơn, bằng 1 = ngang chỉ số. 0.80 = không lọc.")
            st.number_input("KL / TB10 tối thiểu (x)", min_value=0.0, max_value=5.0, step=0.1, key="fp_vol", help="Vol/Avg10 = khối lượng phiên gần nhất chia trung bình khối lượng 10 phiên trước đó. Ví dụ 1.2 = cao hơn 20%. 0 = không lọc.")
            st.number_input("GTGD TB20 tối thiểu (tỷ)", min_value=0.0, step=1.0, format="%.0f", key="fp_gtgd", help="Giá trị giao dịch bình quân tối đa 20 phiên gần nhất, ước tính từ giá đóng cửa nhân khối lượng khớp lệnh, đơn vị tỷ đồng. 0 = không lọc thanh khoản.")
            st.number_input("R:R tối thiểu (vùng gom)", min_value=0.0, step=0.5, format="%.1f", key="fp_rr", help="Tỷ lệ lợi nhuận kỳ vọng so với rủi ro từ vùng gom, mục tiêu và cắt lỗ theo phân tích đa khung. 0 = không lọc.")
        with st.expander(_fp275_group_label("Biến động giá & chuỗi phiên", price_count), expanded=False):
            period_help = "Kỳ quy đổi theo số phiên: " + "; ".join(f"{k} = {v} phiên" for k,v in BO.PERIODS.items()) + ". Không tính phiên hiện tại. Thiếu lịch sử không đạt. Chọn cả hai = OR."
            with st.popover("Giá tăng vượt đỉnh", use_container_width=True):
                st.selectbox("Giá tăng vượt đỉnh", BO.OPTIONS, key="fp_break_high", help="Giá đóng cửa vượt giá cao nhất kỳ trước. " + period_help)
            if ss["fp_break_high"] != BO.OFF:
                st.caption("✓ " + ss["fp_break_high"])
            with st.popover("Giá giảm thủng đáy", use_container_width=True):
                st.selectbox("Giá giảm thủng đáy", BO.OPTIONS, key="fp_break_low", help="Giá đóng cửa thấp hơn giá thấp nhất kỳ trước. " + period_help)
            if ss["fp_break_low"] != BO.OFF:
                st.caption("✓ " + ss["fp_break_low"])
            for module, prefix_name, title, help_text, minimum in (
                (SF, "streak", "Chuỗi phiên đang chạy", "Đếm chuỗi đến EOD mới nhất. Đứng giá ngắt chuỗi. Từ (≥) gồm ngưỡng; Trên (>) không gồm ngưỡng. Hai chiều = OR.", 0),
                (RF, "reverse", "Chuỗi trước đảo chiều", "Phiên EOD mới nhất phải đổi hướng ngay sau chuỗi. Đứng giá ngắt chuỗi. Từ (≥) gồm ngưỡng; Trên (>) không gồm ngưỡng. Hai chiều = OR.", 1),
            ):
                st.markdown("**" + title + "**")
                for side in module.SIDES:
                    prefix = f"fp_{prefix_name}_{side}_"
                    with st.popover(module.LABELS[side], use_container_width=True):
                        mode = st.selectbox(module.LABELS[side], module.OPTIONS, key=prefix+"mode", help=help_text)
                        if mode == "Khoảng":
                            c1, c2 = st.columns(2, gap="small")
                            c1.number_input("Từ phiên", min_value=minimum, max_value=10000, step=1, key=prefix+"n")
                            c2.number_input("Đến phiên", min_value=minimum, max_value=10000, step=1, key=prefix+"end")
                        elif mode != module.OFF:
                            st.number_input("Số phiên", min_value=minimum, max_value=10000, step=1, key=prefix+"n")
                    if ss[prefix+"mode"] != module.OFF:
                        m = ss[prefix+"mode"]
                        n = ss[prefix+"n"]
                        end = ss[prefix+"end"]
                        st.caption("✓ " + (f"{n}–{end} phiên" if m == "Khoảng" else f"{m} {n} phiên"))
        _n_adv = sum(ss[k_] != (list(_FP_DEFAULTS[k_]) if isinstance(_FP_DEFAULTS[k_], list) else _FP_DEFAULTS[k_]) for k_ in _FP_ADV)
        with st.expander(_fp275_group_label("⚙️ Nâng cao", advanced_count), expanded=False):
            if _n_adv:
                st.caption(f"Đang bật {_n_adv} điều kiện")
            alerts = st.multiselect("Cảnh báo / Tín hiệu", ALERT_OPTS, key="fp_alerts",
                                    help="MUA/BÁN: giá + khối lượng · Crossover: MACD/Fisher vừa cắt lên (3 phiên) · "
                                         "Đáy KT: WaveTrend quá bán + RS ổn định")
            zones = st.multiselect("Zone", ["High", "Mid-Sell", "Low"], key="fp_zones")
            wy = st.multiselect("Wyckoff (pha / cấu trúc)", WY_OPTS, placeholder="Tất cả", key="fp_wy",
                                help="Chọn nhiều = khớp bất kỳ mục nào. Pha C/D/E = đã có Spring/UT hoặc SOS/SOW.")
            align = st.selectbox("MA Alignment (MA10>20>50>100>200)", ["Tất cả", "Đã align", "Chưa align"], key="fp_align")
            ma_trend = st.selectbox("Khung cấu trúc - MA", MA_OPTS, key="fp_ma")
            pos52 = st.selectbox("Vị trí giá so với 52 tuần", ["Tất cả", "Gần Đỉnh 52 tuần (≤ 5%)", "Gần Đáy 52 tuần (≤ 10%)"], key="fp_pos52")
            flow = st.multiselect("Dòng tiền sớm & nén biến động", list(FLOW_OPTS), placeholder="Tất cả", key="fp_flow",
                                  help="Chọn nhiều mục = phải thoả tất cả")
    _fp275_save_draft(ss, _FP_DEFAULTS)
    draft = _fp21_params(ss)
    requested = bool(ss.pop("_fp21_apply_requested", False)) or clicked
    applied, valid = _fp21_select_applied(ss, draft, requested)
    if not valid:
        st.warning("Khoảng vốn hóa không hợp lệ; giữ nguyên kết quả đã áp dụng." if SF.valid(draft) and RF.valid(draft) else "Khoảng số phiên không hợp lệ; giữ nguyên kết quả đã áp dụng.")
    elif draft != applied:
        st.caption("Có thay đổi chưa áp dụng. Nhấn Áp dụng bộ lọc để cập nhật kết quả.")
    else:
        st.caption("Đang hiển thị kết quả đã áp dụng.")
    return applied


def _meta_series(codes: pd.Series, col: str) -> pd.Series:
    """Vốn hóa (tỷ đồng) / ROE (%) / P/B theo mã, cùng nguồn với thẻ kết quả lọc (_wb_meta_maps). Thiếu dữ liệu -> NaN."""
    cap_map, fund_map = _wb_meta_maps(WY_KEY)
    up = codes.astype(str).str.upper()
    if col == "cap":
        return pd.to_numeric(up.map(cap_map), errors="coerce")
    return pd.to_numeric(up.map(lambda c_: (fund_map.get(c_) or {}).get(col)), errors="coerce")


def _rr_card_map(codes: tuple) -> dict:
    """R:R của khung Vùng mua - Cắt lỗ - Mục tiêu trên thẻ (mtf_levels._strategy) cho nhiều mã. Kết quả nằm trong mtf_cached nên lần sau gần như tức thì."""
    out = {}
    for c_ in codes:
        try:
            s_ = (mtf_cached(frames, c_, DATA_KEY) or {}).get("strategy") or {}
            out[c_] = float(s_["rr_value"]) if s_.get("ok") and s_.get("rr_value") is not None else np.nan
        except Exception:  # noqa: BLE001
            out[c_] = np.nan
    return out


def fund_filter_note(d: pd.DataFrame, p: dict) -> str:
    """Dòng ghi chú: bao nhiêu mã bị loại vì THIẾU dữ liệu khi bật lọc vốn hóa / ROE / P/B (để không hiểu nhầm là mã không đạt)."""
    codes = d["Mã"].drop_duplicates()
    parts = []
    if _cap_active(p):
        cap = d.drop_duplicates("Mã")[_CAP_COL] if _CAP_COL in d.columns else _meta_series(codes, "cap")
        n_cap = int(_cap_valid(cap).isna().sum())
        if n_cap:
            parts.append(f"vốn hóa: {n_cap}/{len(codes)}")
    if p.get("min_fa", 0) > 0:
        fa = d.drop_duplicates("Mã").get(FAF.SCORE, pd.Series(np.nan, index=codes.index))
        n_fa = int((~pd.to_numeric(fa, errors="coerce").between(0, 100)).sum())
        if n_fa:
            parts.append(f"FA /100: {n_fa}/{len(codes)}")
    for key, col, label in (("min_roe", "ROE", "ROE"), ("max_pb", "P/B", "P/B")):
        if p.get(key, 0) > 0:
            n_ = int(_meta_series(codes, col).isna().sum())
            if n_:
                parts.append(f"{label}: {n_}/{len(codes)}")
    return ("ℹ️ Mã bị loại vì chưa có dữ liệu - " + " · ".join(parts)) if parts else ""


def apply_filters(d: pd.DataFrame, p: dict) -> pd.DataFrame:
    f = d[d["Zone"].isin(p["zones"])]
    sel = set(p["alerts"])
    f = f[f["alerts"].apply(lambda a: bool(sel & set(a)) if a else "Không có" in sel).astype(bool)]
    if p["groups"]:
        f = f[f["Nhóm"].apply(lambda t_: any(g_ in [x.strip() for x in t_.split(",")] for g_ in p["groups"])).astype(bool)]
    if p["wy"]:
        f = f[f["_wy"].apply(lambda w: wy_match(w, p["wy"])).astype(bool)]
    if p["min_score"] > 0:
        f = f[f["Score"] >= p["min_score"]]
    if p["min_rs"] > 0.80:
        f = f[f["RS20"] >= p["min_rs"]]
    if p["min_vol"] > 0:
        f = f[f["Vol/Avg10"].fillna(0) >= p["min_vol"]]
    if p.get("min_gtgd", 0) > 0 and "GTGD20" in f.columns:
        f = f[f["GTGD20"].fillna(0) >= p["min_gtgd"]]
    f = _filter_cap(f, p)
    f = FAF.filter_scores(f, p.get("min_fa", 0))
    if p.get("min_roe", 0) > 0:
        f = f[_meta_series(f["Mã"], "ROE").fillna(-1e9) >= p["min_roe"]]
    if p.get("max_pb", 0) > 0:
        _pb = _meta_series(f["Mã"], "P/B")
        f = f[(_pb > 0) & (_pb <= p["max_pb"])]
    if p.get("min_rr", 0) > 0 and len(f):
        with st.spinner("Đang tính R:R cho cả rổ (lần đầu vài giây)..."):
            _rr = _rr_card_map(tuple(f["Mã"].astype(str).unique()))
        f = f[f["Mã"].astype(str).map(_rr).fillna(0) >= p["min_rr"]]
    if p["align"] != "Tất cả":
        f = f[f["MA align"] == p["align"]]
    if p["ma_trend"] != "Tất cả":
        f = f[f[MA_COL[p["ma_trend"]]] == "TĂNG"]
    if p["pos52"].startswith("Gần Đỉnh"):
        f = f[f["Dist_High_52W"] <= 5.0]
    elif p["pos52"].startswith("Gần Đáy"):
        f = f[f["Dist_Low_52W"] <= 10.0]
    selected_ma = p.get("price_ma", ["MA200(D)"] if p.get("above200") else [])
    f = _filter_price_ma(f, selected_ma)
    for k in p["flow"]:
        f = f[f[FLOW_OPTS[k]]]
    if p["search"]:
        f = f[f["Mã"].str.contains(p["search"], regex=False)]
    return f


def style_table(f: pd.DataFrame):
    zone = {"High": "background-color:#FF3B30;color:#fff;font-weight:600",
            "Low": "background-color:#DDF1EB;color:#0A6B54", "Mid-Sell": "background-color:#FADADD;color:#8A2B3A"}
    good, bad = "color:#0E8A6D;font-weight:600", "color:#C93A52;font-weight:600"
    colors = {"Lực mua mạnh": good, "Bị bán mạnh": bad, "Giá Tăng": good, "Giá Giảm": bad,
              "Vol Tăng": good, "Vol Giảm": bad, "Tăng": good, "Giảm": bad, "Đã align": good,
              "Cắt lên": "background-color:#DDF1EB;color:#0A6B54;font-weight:700",
              "Cắt xuống": "background-color:#FCE4E8;color:#C93A52;font-weight:700",
              "Tăng khỏe / Tiền vào": "background-color:#DDF1EB;color:#0A6B54;font-weight:600",
              "Còn tăng": "background-color:#B7F5A0;color:#14532D;font-weight:600",
              "Giảm mạnh / Áp lực xả": "background-color:#FFB3B3;color:#9B1C1C;font-weight:600",
              "Cầu đỡ / Rút chân": "background-color:#FADADD;color:#8A2B3A",
              "Giảm lành tính": "background-color:#FDECEC;color:#8A2B3A"}
    sty = f.style.format({"Giá": "{:,.2f}", "% Biên độ": "{:.1f}%", "Position %": "{:.1f}%", "Vol/Avg10": "{:.2f}",
                          "Score": "{:.1f}", "RS vs VNI": "{:.2f}"}, na_rep="-")
    ap = lambda x: x.map if hasattr(x, "map") else x.applymap
    sty = ap(sty)(lambda v: zone.get(v, ""), subset=["Zone"])
    sty = ap(sty)(lambda v: colors.get(v, ""),
                  subset=["Lực mua/bán", "Giá tăng/giảm", "Vol vs tháng trước", "Nhận xét", "MACD D", "MACD W",
                          "Fisher D", "Fisher W", "MA align"])
    wyc = lambda v: ("color:#0E8A6D;font-weight:600" if "Tích lũy" in str(v) else
                     "color:#C93A52;font-weight:600" if "Phân phối" in str(v) else "")
    sty = ap(sty)(wyc, subset=["Wyckoff"])

    def alert(v):
        v = str(v)
        return ("background-color:#0E8A6D;color:#fff;font-weight:700" if v.startswith("MUA") else
                "background-color:#C93A52;color:#fff;font-weight:700" if v.startswith("BÁN") else
                "background-color:#FDF1D6;color:#8A5A00;font-weight:700" if v != "-" else "")
    sty = ap(sty)(alert, subset=["Cảnh báo"])
    return ap(sty)(lambda v: "color:#0E8A6D;font-weight:700" if pd.notna(v) and v >= 1 else
                   "color:#C93A52" if pd.notna(v) else "", subset=["RS vs VNI"])


# ------------------------------------------------------------------ POPUP CHI TIẾT
def advice(r):
    """Danh sách (tiêu đề, màu, lời khuyên) từ góc nhìn định lượng."""
    c, atr = r["Giá"], r["ATR"] if pd.notna(r["ATR"]) else r["Giá"] * 0.02
    risk = 1.5 * atr
    sl, t1, t2 = c - risk, c + 2 * risk, c + 3 * risk
    vr = r["Vol/Avg10"] if pd.notna(r["Vol/Avg10"]) else 0
    out = []
    if r["PV_signal"] > 0:
        out.append(("MUA — giá + khối lượng", "green",
                    f"Vùng vào {fp(c - 0.25 * atr)}-{fp(c + 0.25 * atr)} · cắt lỗ {fp(sl)} ({risk / c * 100:.1f}%) · "
                    f"chốt 1: {fp(t1)} (R:R 1:2), chốt 2: {fp(t2)} (1:3). Nếu hôm sau mất {fp(c - 0.5 * atr)} với khối lượng "
                    "lớn thì nên thoát sớm."))
    if r["PV_signal"] < 0:
        out.append(("BÁN — giá + khối lượng", "red",
                    f"Nếu đang nắm giữ: cân nhắc giảm tỷ trọng hoặc dời cắt lỗ lên sát {fp(c - 0.5 * atr)}. Chưa mua mới cho đến "
                    f"khi giá đóng cửa lại trên MA20 ({fp(r['MA20'])}) kèm khối lượng ≥ 1.2×."))
    if "Đáy KT" in r["alerts"]:
        out.append(("Đáy KT — Cảnh báo sớm", "amber",
                    f"WaveTrend {r['WT1']:.0f} ở vùng quá bán, RS vẫn ổn định nên áp lực bán chưa phải kiểu xả cả thị trường. "
                    f"Đây mới là cảnh báo sớm, chưa phải điểm mua: chờ nến đóng cửa trên MA10 ({fp(r['MA10'])}) với Vol/Avg10 ≥ 1.2 "
                    f"(hiện {vr:.2f}). Nếu thăm dò thì tỷ trọng nhỏ, cắt lỗ {fp(sl)}, mục tiêu đầu MA20 ({fp(r['MA20'])})."))
    if "Crossover" in r["alerts"]:
        out.append(("Crossover Signal", "green",
                    f"MACD/Fisher vừa cắt lên: động lượng đang đảo chiều tăng. Ưu tiên khi giá đóng trên MA20 ({fp(r['MA20'])}); "
                    f"điểm vào khi vượt đỉnh phiên, cắt lỗ {fp(sl)}, mục tiêu {fp(t1)}. Tín hiệu yếu đi nếu Vol/Avg10 < 1.0 (hiện {vr:.2f})."))
    if not out:
        out.append(("Chưa có cảnh báo", "gray", "Chưa có điều kiện Mua/Bán/Crossover/Đáy KT: đứng ngoài và theo dõi."))
    return out


def swing_view(r):
    """(văn bản, màu, tooltip, dòng phụ) cho ô % của thẻ mã: giảm từ đỉnh hoặc tăng từ đáy."""
    kind, text = r.get("Swing_kind", ""), r.get("Swing_text", "—")
    chg = r.get("Chg_%", np.nan)
    day = f"Hôm nay {chg:+.2f}% so với phiên kề trước" if pd.notna(chg) else "Chưa đủ dữ liệu phiên kề trước"
    if kind not in ("down", "up") or text == "—":
        return "—", "#374151", day, ""
    ref, dt = r.get("Swing_ref", np.nan), r.get("Swing_date", pd.NaT)
    nm = "Đỉnh gần nhất" if kind == "down" else "Đáy gần nhất"
    tip = f"{nm} {ref:,.2f}" + (f" ({dt:%d/%m/%Y})" if pd.notna(dt) else "") + f" · {day}"
    wv = r.get("Swing_waves", "")
    if isinstance(wv, str) and wv:
        tip += " · " + wv
    hi52, lo52 = r.get("Hi52", np.nan), r.get("Lo52", np.nan)
    sub = f"Đỉnh 78 tuần {hi52:,.2f} · Đáy 78 tuần {lo52:,.2f}" if pd.notna(hi52) and pd.notna(lo52) else ""
    if r.get("Swing_bear", False):                 # hồi kỹ thuật trong xu hướng giảm: không dùng màu xanh của "đảo chiều"
        tr = r.get("Swing_trend_ref", np.nan)
        note = "⚠ Đang hồi trong xu hướng giảm, chưa xác nhận đảo chiều" + (
            f" (đường xu hướng giảm ~{tr:,.2f})" if pd.notna(tr) else "")
        sub = note + ("\n" + sub if sub else "")
        return text, ("#C02645" if kind == "down" else "#B45309"), tip, sub
    return text, ("#C02645" if kind == "down" else "#08785E"), tip, sub


@st.dialog("Chi tiết mã", width="large")
def show_detail(code):
    r = res_df[res_df["Mã"] == code].iloc[0]
    st.subheader(f"{code} · {r['Giá']:,.2f} ({swing_view(r)[0]})")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Score", f"{r['Score']:.1f}/10")
    m2.metric("RS vs VNI", f"{r['RS vs VNI']:.2f}" if pd.notna(r["RS vs VNI"]) else "-")
    m3.metric("MA Alignment", r["MA align"])
    m4.metric("Wyckoff", r["Wyckoff"])

    st.markdown("##### ⚡ Cảnh báo sớm & hành động")
    for title, k, txt in advice(r):
        st.markdown(card(f'{tag(title, k)}', f'<div class="muted" style="font-size:13px">{txt}</div>'),
                    unsafe_allow_html=True)

    st.markdown("##### 📈 Tín hiệu đa khung (MACD & Fisher)")
    st.dataframe(TH.style_df(pd.DataFrame({"Daily": [r["MACD D"], r["Fisher D"]], "Weekly": [r["MACD W"], r["Fisher W"]]},
                              index=["MACD (12-26-9)", "Fisher Transform (9)"])), **_STRETCH_DF)
    st.caption("Cắt lên/xuống = vừa cắt trong 3 nến gần nhất. Khung Tuần cần đủ ~35 tuần dữ liệu, thiếu thì hiện '-'.")

    st.markdown("##### 🏭 Trạng thái ngành & dòng tiền")
    left, right = st.columns(2)
    with left:
        groups = [g_ for g_ in MEMBER.get(code, []) if g_ != WL.OLD]
        if groups:
            for g_ in groups[:3]:
                peers = res_df[res_df["Nhóm"].apply(lambda t_: g_ in [x.strip() for x in t_.split(",")])]
                up, rs, strong = (peers["Giá tăng/giảm"] == "Giá Tăng").mean() * 100, peers["RS20"].mean(), (peers["Score"] >= 5).mean() * 100
                verdict = "Mạnh" if rs > 1 and up >= 50 else "Yếu" if rs < 1 and up < 50 else "Phân hóa"
                st.markdown(card(f'Nhóm: {g_} {tag(verdict, "green" if verdict == "Mạnh" else "red" if verdict == "Yếu" else "amber")}',
                                 row("Số mã trong dữ liệu", len(peers)) + row("% mã đang tăng", f"{up:.0f}%")
                                 + row("RS trung bình", f"{rs:.2f}") + row("% mã Score ≥ 5", f"{strong:.0f}%")),
                            unsafe_allow_html=True)
        else:
            st.info("Mã này chưa thuộc nhóm ngành nào trong watchlist.py.")
        st.markdown(_wy_note(code), unsafe_allow_html=True)
    with right:
        yn = lambda b: "✅" if b else "—"
        st.markdown(card("Dòng tiền nội tại",
                         row("Vol/Avg10", f"{r['Vol/Avg10']:.2f}" if pd.notna(r["Vol/Avg10"]) else "-")
                         + row("Vol tăng 3 phiên liên tiếp", yn(r["VolStep"])) + row("Dòng tiền sớm (gom ngầm)", yn(r["EarlyFlow"]))
                         + row("Cạn cung (vol thấp, giữ MA20)", yn(r["DryUp"])) + row("NR4 / NR7", f'{yn(r["NR4"])} / {yn(r["NR7"])}')
                         + row("MFI 14", f"{r['MFI14']:.0f}" if pd.notna(r["MFI14"]) else "-")
                         + row("A/D 5 phiên", "tăng" if r["AD_up"] else "giảm")), unsafe_allow_html=True)
    st.caption("Chỉ phục vụ nghiên cứu, không phải khuyến nghị đầu tư.")


# ------------------------------------------------------------------ TRANG 1: BỘ LỌC
def _stock_indicators(code: str) -> dict:
    """Tóm tắt trạng thái kỹ thuật từ dữ liệu OHLCV đã tải."""
    g = df[df["Mã"] == code].sort_values("Ngày").reset_index(drop=True)
    if len(g) < 2:
        return {}
    r, prev = g.iloc[-1], g.iloc[-2]
    close = g["Giá đóng cửa"]
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    rsi = (100 - 100/(1 + gain/loss.replace(0, np.nan))).where(loss != 0, 100.0)
    def state(condition, unknown=False):
        return "Chưa rõ" if unknown else ("Tốt" if condition else "Xấu")
    sa, sb = r.get("SpanA", np.nan), r.get("SpanB", np.nan)
    ichi_unknown = pd.isna(sa) or pd.isna(sb) or pd.isna(r.get("Tenkan", np.nan)) or pd.isna(r.get("Kijun", np.nan))
    ichi_good = not ichi_unknown and r["Giá đóng cửa"] > max(sa, sb) and r["Tenkan"] > r["Kijun"]
    macd_unknown = pd.isna(r.get("MACD", np.nan)) or pd.isna(r.get("MACD_sig", np.nan))
    vol_now, vol_prev = r.get(E.VOL, np.nan), prev.get(E.VOL, np.nan)
    vol_unknown = pd.isna(vol_now) or pd.isna(vol_prev)
    chg = r.get("Chg_%", np.nan)
    def trend(cols):
        vals = [r.get(f"MA{x}", np.nan) for x in cols]
        if any(pd.isna(v) for v in vals): return "Chưa rõ"
        return "Tốt" if all(vals[i] > vals[i+1] for i in range(len(vals)-1)) else "Xấu"
    rnow = rsi.iloc[-1] if len(rsi) else np.nan
    rprev = rsi.iloc[-2] if len(rsi) > 1 else np.nan
    return {
        "Vùng giá": "Tốt" if pd.notna(chg) and chg > 0 else "Xấu" if pd.notna(chg) and chg < 0 else "Chưa rõ",
        "Ichimoku": state(ichi_good, ichi_unknown),
        "MACD": state(not macd_unknown and r["MACD"] > r["MACD_sig"], macd_unknown),
        "Volume": state(not vol_unknown and vol_now > vol_prev, vol_unknown),
        "RSI": "Tốt" if pd.notna(rnow) and pd.notna(rprev) and rnow > rprev else "Xấu" if pd.notna(rnow) and pd.notna(rprev) else "Chưa rõ",
        "Ngắn hạn": trend((10, 20)), "Trung hạn": trend((20, 50, 100)), "Dài hạn": trend((50, 100, 200)),
    }


def _ma_summary_html(code: str) -> str:
    """Hiển thị MA20/50/200 theo giá đóng cửa ngày; thiếu lịch sử thì không đoán giá trị."""
    g = df[df["Mã"].astype(str).str.upper() == str(code).upper()].sort_values("Ngày")
    if g.empty or "Giá đóng cửa" not in g:
        close = np.nan
        mas = {20: np.nan, 50: np.nan, 200: np.nan}
    else:
        close_series = pd.to_numeric(g["Giá đóng cửa"], errors="coerce")
        close = close_series.iloc[-1] if len(close_series) else np.nan
        mas = {n: close_series.rolling(n, min_periods=n).mean().iloc[-1]
               if len(close_series) >= n else np.nan for n in (20, 50, 200)}
    items = []
    for n in (20, 50, 200):
        ma = mas[n]
        if pd.isna(close) or pd.isna(ma) or ma == 0:
            value, status, cls = "—", "Chưa đủ dữ liệu", "ma-unknown"
        else:
            diff = (float(close) / float(ma) - 1) * 100
            value = f"{float(ma):,.2f}"
            if abs(diff) < 0.05:
                status, cls = "Sát MA", "ma-unknown"
            elif diff > 0:
                status, cls = f"Trên MA +{diff:.1f}%", "ma-up"
            else:
                status, cls = f"Dưới MA {diff:.1f}%", "ma-down"
        items.append(f'<div class="ma-item"><div class="ma-label">MA{n}</div>'
                     f'<div class="ma-value">{value}</div><div class="ma-state {cls}">{status}</div></div>')
    # Tóm tắt trạng thái dựa trên vị trí giá đóng cửa so với MA ngày.
    # Đây chỉ là mô tả xu hướng, không phải tín hiệu mua/bán.
    pills, note = [], ""
    if any(pd.isna(mas[n]) for n in (20, 50, 200)) or pd.isna(close):
        pills.append('<span class="ma-pill ma-neutral">Trạng thái MA tổng hợp: Chưa đủ dữ liệu</span>')
    else:
        above = {n: float(close) >= float(mas[n]) for n in (20, 50, 200)}
        above20, above50, above200 = above[20], above[50], above[200]
        if not above20 and above50:
            short_text, short_cls = 'Ngắn hạn điều chỉnh', 'ma-caution'
        elif above20:
            short_text, short_cls = 'Ngắn hạn tích cực', 'ma-positive'
        else:
            short_text, short_cls = 'Ngắn hạn suy yếu', 'ma-negative'

        if above50 and above200:
            medium_text, medium_cls = 'Trung hạn tích cực', 'ma-positive'
        elif not above50 and not above200:
            medium_text, medium_cls = 'Trung hạn suy yếu', 'ma-negative'
        else:
            medium_text, medium_cls = 'Trung hạn hỗn hợp', 'ma-neutral'
        pills.append(f'<span class="ma-pill {short_cls}">{short_text}</span>')
        pills.append(f'<span class="ma-pill {medium_cls}">{medium_text}</span>')

        def _join(names):
            return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " và " + names[-1]
        up = [f"MA{n}" for n in (20, 50, 200) if above[n]]
        down = [f"MA{n}" for n in (20, 50, 200) if not above[n]]
        if not down:
            note = f"Giá trên {_join(up)}."
        elif not up:
            note = f"Giá dưới {_join(down)}."
        else:
            note = f"Giá dưới {_join(down)} nhưng trên {_join(up)}."
    overview_html = ('<div class="ma-overview" aria-label="Trạng thái MA tổng hợp">'
                     '<div class="ma-pills">' + ''.join(pills) + '</div>'
                     + (f'<div class="ma-note">{note}</div>' if note else '') + '</div>')
    return '<div class="ma-summary" aria-label="Giá trung bình động ngày">' + ''.join(items) + '</div>' + overview_html


# Chú thích khi rê chuột: 3 chip xu hướng chỉ đo cấu trúc đường MA (không phải khung Ngày/Tuần/Tháng bên dưới).
CHIP_TIPS = {"Ngắn hạn": "MA10 > MA20", "Trung hạn": "MA20 > MA50 > MA100", "Dài hạn": "MA50 > MA100 > MA200"}


def _status_chip(label: str, state: str) -> str:
    bg, fg = {"Tốt": ("#DDF1EB", "#08785E"), "Xấu": ("#FCE4E8", "#C02645"), "Chưa rõ": ("#EEF1F5", "#626B78")}.get(state, ("#EEF1F5", "#626B78"))
    tip = (htmllib.escape(CHIP_TIPS[label]) + f" · {state}") if label in CHIP_TIPS else state
    return f'<span title="{tip}" style="display:inline-block;background:{bg};color:{fg};border-radius:7px;padding:5px 8px;margin:3px 4px 3px 0;font-size:12px;font-weight:650;white-space:nowrap">{label}</span>'


def _forecast(states: dict) -> str:
    good, bad = list(states.values()).count("Tốt"), list(states.values()).count("Xấu")
    if good >= 6 and good - bad >= 4: return "Dự báo tăng mạnh"
    if bad >= 6 and bad - good >= 4: return "Dự báo giảm mạnh"
    if good > bad: return "Dự báo tăng"
    if bad > good: return "Dự báo giảm"
    return "Chưa rõ xu hướng"


_TF_HEAD = {"D": ("📅 D (Ngày)", "#10B981"), "W": ("🗓️ W (Tuần)", "#3B82F6"), "M": ("🏛️ M (Tháng)", "#8B5CF6")}




def sup_text(r):
    """Hỗ trợ: dạng khoảng 'thấp – cao' khi giá nằm trên mây (cả dải mây là vùng đỡ), ngược lại là một mức."""
    if r["sup"] is None:
        return "—"
    return f"{fp(r['sup'])} – {fp(r['sup_hi'])}" if r.get("sup_hi") is not None else fp(r["sup"])
def res_text(r):
    """Kháng cự 1 (đỉnh sóng gần giá nhất phía trên), kèm kháng cự 2 nếu có."""
    if r["res"] is None:
        return "—"
    return f"{fp(r['res'])} · {fp(r['res2'])}" if r.get("res2") is not None else fp(r["res"])
_TREND_CLS = {"Tăng": "c-green", "Giảm": "c-red"}      # còn lại (Tích lũy) màu vàng


@st.cache_data(show_spinner=False, max_entries=30)
def divergence_cached(_frames: dict, code: str, key: str) -> list:
    """Phân kỳ RSI/giá khung D và W của một mã (xem rsi_divergence.py)."""
    return DV.analyze(_frames, code, ("M", "W", "D"))


@st.cache_data(show_spinner=False, max_entries=400)      # mỗi mục chỉ ~1 KB nên giữ đủ cả rổ
def mtf_cached(_frames: dict, code: str, key: str) -> dict:
    pick = lambda tf: _frames[tf][_frames[tf]["Mã"] == code]
    return ML.analyze_dwm_timeframe(pick("D"), pick("W"), pick("M"))


def _min_trading() -> str:
    """Dòng 'Min Chứng Khoán dd/mm/yyyy' cuối khung Vùng mua: ngày cập nhật dữ liệu + 1 ngày (dữ liệu cập nhật chiều, hôm sau mới gửi khách)."""
    return f"Min Chứng Khoán {(pd.Timestamp(latest_date) + pd.Timedelta(days=1)):%d/%m/%Y}"


def mtf_strategy_box(s: dict, code: str = "") -> str:
    """Bảng Vùng mua - Cắt lỗ - Mục tiêu dạng hàng ngang, cùng kiểu khối "Mua ngay" ở Cổ phiếu chờ mua
    (class wb-* lấy từ waiting_buy.card_css). Số liệu lấy nguyên từ ML._strategy, không đổi cách tính."""
    if not s["ok"]:
        return f'<div class="wb-box"><div class="wb-sec"><div class="wb-sub" style="margin:0">{htmllib.escape(s["msg"])}</div></div></div>'
    n = s["num"]
    px = lambda x: f"{x:,.1f}"
    pct = lambda x: f" ({(x / n['close'] - 1) * 100:+.1f}%)"
    go = n["close"] <= n["entry_hi"]
    pc = lambda x: (x / n["close"] - 1) * 100
    rr_cls = "wb-go" if s["rr_value"] >= 1.8 else "wb-wait"
    rr_tag = f'<small class="{rr_cls}" style="margin-left:8px">R:R 1:{s["rr_value"]} · {s["rr_label"]}</small>'
    notes = [s["status"]] + ["⚠ " + w for w in s["warn"] + ([s["tp_note"]] if s["tp_note"] else [])] + ([s["tp2_note"]] if s.get("tp2_note") else [])
    return WB.ladder_html(code, n["close"], n["entry_lo"], n["entry_hi"], go, n["sl"], pc(n["sl"]), n["tp"], pc(n["tp"]), rr_tag,
                          n.get("tp2"), pc(n["tp2"]) if n.get("tp2") is not None else None, "", " ".join(notes), _min_trading())


def mtf_block(res: dict, code: str = "", parts: bool = False):
    """Khối 'Phân tích đa khung D - W - M' + hộp chiến lược cho thẻ kết quả lọc (không có dòng trống / thụt lề để Markdown không vỡ)."""
    subs = []
    for tf in ("D", "W", "M"):
        title, accent = _TF_HEAD[tf]
        r = res[tf]
        if r["ok"]:
            sup = sup_text(r)
            rs = res_text(r)
            body = (f'<div class="tf-info">• Hỗ trợ: <b>{sup}</b></div><div class="tf-info">• Kháng cự: <b>{rs}</b></div>'
                    f'<div class="tf-comment">💬 {htmllib.escape(r["cmt"])}</div>')
            trend = f'<span class="{_TREND_CLS.get(r["trend"], "c-amber")}">{r["trend"]}</span>'
        else:
            body, trend = f'<div class="tf-comment">💬 {htmllib.escape(r["cmt"])}</div>', '<span class="c-gray">—</span>'
        subs.append(f'<div class="tf-subcard" style="border-top:3px solid {accent}"><div class="tf-title"><span>{title}</span>{trend}</div>{body}</div>')
    strat = mtf_strategy_box(res["strategy"], code)
    tf_html = ('<div class="multi-tf-title">📊 PHÂN TÍCH ĐA KHUNG (D - W - M):</div>'
               f'<div class="multi-tf-container">{"".join(subs)}</div>')
    if parts:     # thẻ kết quả lọc: tách khung Vùng mua (đặt lên trên) khỏi phần phân tích D-W-M (đặt dưới RSI/Wyckoff)
        return tf_html, strat
    return tf_html + strat


# ------------------------------------------------------------------ KẾT QUẢ LỌC: thống kê · tìm kiếm · lọc thời hạn · sắp xếp · bảng
KQ_TERMS = {"Tất cả": None, "Ngắn hạn": "Trend_NganHan", "Trung hạn": "Trend_TrungHan", "Dài hạn": "Trend_DaiHan"}
KQ_SORTS = ["Mã A → Z", "Mã Z → A", "Score cao → thấp", "Gần hỗ trợ nhất", "Gần kháng cự nhất", "Gần MA50(M) nhất", "Cách MA50(M) cao → thấp", "Vốn hóa lớn → nhỏ", "Vốn hóa nhỏ → lớn", "FA cao → thấp", "FA thấp → cao"]
KQ_PER_PAGE = {"Thẻ": 12, "Bảng": 50}


def kq_apply(a: pd.DataFrame, query: str, term: str, sort_by: str, _frames=None, data_key: str = "") -> pd.DataFrame:
    """Tập B = Tập A + tìm mã + lọc thời hạn + sắp xếp; không thay đổi Tập A.
    Khoảng cách hỗ trợ/kháng cự tính theo % so với giá đóng cửa của đúng khung D/W/M."""
    b = a
    toks = [t for t in re.split(r"[,\s;]+", str(query or "").upper()) if t]
    if toks:
        up = b["Mã"].astype(str).str.upper()
        b = b[up.apply(lambda c: any(t in c for t in toks))]
    col = KQ_TERMS.get(term)
    if col and col in b.columns:
        b = b[b[col] == "TĂNG"]
    if sort_by == "Mã Z → A":
        b = b.sort_values("Mã", key=lambda x: x.astype(str).str.upper(), ascending=False)
    elif sort_by == "Score cao → thấp" and "Score" in b.columns:
        b = b.sort_values("Score", ascending=False, kind="stable")
    elif sort_by in ("FA cao → thấp", "FA thấp → cao") and FAF.SCORE in b.columns:
        b = b.sort_values(FAF.SCORE, ascending=(sort_by == "FA thấp → cao"), na_position="last", kind="stable")
    elif sort_by in ("Vốn hóa lớn → nhỏ", "Vốn hóa nhỏ → lớn") and _CAP_COL in b.columns:
        b = b.sort_values(_CAP_COL, ascending=(sort_by == "Vốn hóa nhỏ → lớn"), na_position="last", kind="stable")
    elif sort_by in ("Gần MA50(M) nhất", "Cách MA50(M) cao → thấp") and _PRICE_MA_DISTANCE in b.columns:
        if sort_by == "Gần MA50(M) nhất":
            b = b.sort_values(_PRICE_MA_DISTANCE, key=lambda x: x.abs(), na_position="last", kind="stable")
        else:
            b = b.sort_values(_PRICE_MA_DISTANCE, ascending=False, na_position="last", kind="stable")
    elif sort_by in ("Gần hỗ trợ nhất", "Gần kháng cự nhất") and _frames is not None:
        # Tất cả/Ngắn hạn dùng hỗ trợ-kháng cự Ngày; Trung hạn dùng Tuần; Dài hạn dùng Tháng.
        tf = {"Tất cả": "D", "Ngắn hạn": "D", "Trung hạn": "W", "Dài hạn": "M"}.get(term, "D")
        distances = {}
        for code in b["Mã"].astype(str).unique():
            try:
                levels = mtf_cached(_frames, code, data_key)[tf]
                close = levels.get("close")
                if not levels.get("ok") or close is None or float(close) <= 0:
                    distances[code] = np.nan
                    continue
                if sort_by == "Gần hỗ trợ nhất":
                    # Khi hỗ trợ là một vùng mây, lấy mép trên (gần giá nhất).
                    level = levels.get("sup_hi") if levels.get("sup_hi") is not None else levels.get("sup")
                    distance = (float(close) - float(level)) / float(close) * 100 if level is not None else np.nan
                else:
                    level = levels.get("res")
                    distance = (float(level) - float(close)) / float(close) * 100 if level is not None else np.nan
                distances[code] = distance if pd.notna(distance) and distance >= 0 else np.nan
            except Exception:
                distances[code] = np.nan
        b = b.assign(_level_distance=b["Mã"].astype(str).map(distances))
        b = b.sort_values("_level_distance", ascending=True, na_position="last", kind="stable").drop(columns=["_level_distance"])
    else:
        b = b.sort_values("Mã", key=lambda x: x.astype(str).str.upper())
    return b.reset_index(drop=True)


def kq_stat_card(label: str, value, sub: str, up: bool = False) -> str:
    return (f'<div class="kq-stat"><div class="kq-l">{htmllib.escape(label)}</div>'
            f'<div class="kq-v{" up" if up else ""}">{value}</div><div class="kq-s">{htmllib.escape(sub)}</div></div>')


# MIN_KQ_MA_VISIBILITY_V2
def kq_table(b: pd.DataFrame, show_ma: bool = False, full_status: bool = False, raw: bool = False, p=None):
    """Bảng kết quả: khoảng cách MA50 tháng luôn hiện; các cột MA chỉ hiện khi yêu cầu, không sửa dữ liệu lọc."""
    names = {"Mã": "Mã CK", "Giá": "Giá", "Chg_%": "Thay đổi (%)", _PRICE_MA_DISTANCE: _PRICE_MA_DISTANCE, _CAP_COL: _CAP_COL, _CAP_GROUP_COL: _CAP_GROUP_COL, **{c: c for c in FAF.COLS if c != FAF.PARTIAL}, "RS vs VNI": "RS",
             "Trend_NganHan": "Ngắn hạn", "Trend_TrungHan": "Trung hạn", "Trend_DaiHan": "Dài hạn"}
    # Use APPLIED parameters only, never the draft controls. Keep raw MA values at the end.
    p = p or {}
    price_names = {col: f"{label} {p[key]}" if p.get(key) in BO.PERIODS else col
                   for col, label, key in ((BO.LEVEL_COLS["high"], "Đỉnh", "break_high"),
                                           (BO.LEVEL_COLS["low"], "Đáy", "break_low")) if col in b.columns}
    price_names.update({c:c for c in (*SF.COLS.values(), *RF.COLS.values()) if c in b.columns})
    priority = [BO.LEVEL_COLS[side] for side in ("high", "low") if p.get("break_"+side) in BO.PERIODS]
    priority += [module.COLS[side] for module, prefix in ((SF, "streak"), (RF, "reverse"))
                 for side in module.SIDES if p.get(f"{prefix}_{side}_mode", module.OFF) != module.OFF]
    # The distance column remains visible even if no MA filter is enabled.
    if "MA50(M)" in p.get("price_ma", []):
        priority.insert(0, _PRICE_MA_DISTANCE)
    if p.get("cap_mode") == _CAP_GROUP or (p.get("cap_mode") == _CAP_CUSTOM and (p.get("cap_min", 0) or p.get("cap_max", 0))):
        priority.extend((_CAP_COL, _CAP_GROUP_COL))
    if p.get("min_fa", 0) > 0:
        priority.append(FAF.SCORE)
    if p.get("min_rs", 0.80) > 0.80:
        priority.append("RS vs VNI")
    names.update(price_names)
    lead = ["Mã", "Giá", "Chg_%", *priority]
    names = {c: names[c] for c in dict.fromkeys([*lead, *names]) if c in names}
    if show_ma:
        names.update({"MA10": "MA10(D)", "MA20(D)": "MA20(D)", "MA50(D)": "MA50(D)",
                      "MA100": "MA100(D)", "MA200(D)": "MA200(D)",
                      "MA20(W)": "MA20(W)", "MA50(W)": "MA50(W)",
                      "MA20(M)": "MA20(M)", "MA50(M)": "MA50(M)"})
    t = PC.display_frame(b)[[c for c in names if c in b.columns]].rename(columns=names).copy()
    trend_cols = [c for c in ("Ngắn hạn", "Trung hạn", "Dài hạn") if c in t.columns]
    for c in trend_cols:
        t[c] = t[c].map({"TĂNG": "Tăng", "GIẢM": "Giảm", "LẪN LỘN": "Lẫn lộn"}).fillna("Chưa đủ dữ liệu")
    if FAF.STATUS in t.columns and not full_status:
        t[FAF.STATUS] = t[FAF.STATUS].map(FPL.status_short)
    if raw:
        return t
    fmt = {c: "{:,.2f}" for c in ("Giá", "MA10(D)", "MA100(D)", *(r[0] for r in _PRICE_MA_RULES)) if c in t.columns}
    for c in (price_names.get(col) for col in BO.LEVEL_COLS.values()):
        if c in t.columns: fmt[c] = "{:,.2f}"
    if _CAP_COL in t.columns: fmt[_CAP_COL] = "{:,.0f}"
    for c in (FAF.SCORE, FAF.PARTIAL):
        if c in t.columns: fmt[c] = "{:.2f}"
    if _PRICE_MA_DISTANCE in t.columns: fmt[_PRICE_MA_DISTANCE] = "{:+.2f}%"
    if "Thay đổi (%)" in t.columns: fmt["Thay đổi (%)"] = "{:+.2f}%"
    if "RS" in t.columns: fmt["RS"] = "{:.2f}"
    for c in (*SF.COLS.values(), *RF.COLS.values()):
        if c in t.columns: fmt[c] = "{:.0f}"
    sty = t.style.format(fmt, na_rep="—")
    # MIN_FILTER_TABLE_FINANCE_V1: style display copy, not screener data.
    if TH.is_dark():
        p = TH.palette()
        sty = sty.set_properties(**{'background-color': p['card'], 'color': p['txt']})
    ap = lambda x: x.map if hasattr(x, "map") else x.applymap
    if "Mã CK" in t.columns:
        sty = ap(sty)(lambda v: "font-weight:800", subset=["Mã CK"])
    tcolor = {"Tăng": "color:#0E8A6D;font-weight:700", "Giảm": "color:#C93A52;font-weight:700",
              "Lẫn lộn": "color:#B7791F;font-weight:600", "Chưa đủ dữ liệu": "color:#8A93A0"}
    if TH.is_dark():
        tcolor = {"Tăng": "color:"+p['green']+";font-weight:700", "Giảm": "color:"+p['red']+";font-weight:700",
                  "Lẫn lộn": "color:"+p['amber']+";font-weight:600", "Chưa đủ dữ liệu": "color:"+p['muted']}
    if trend_cols:
        sty = ap(sty)(lambda v: tcolor.get(v, ""), subset=trend_cols)
    if "Thay đổi (%)" in t.columns:
        sty = sty.apply(lambda r: PC.style_row(r, code="Mã CK", chg="Thay đổi (%)"), axis=1)
    p = TH.palette()
    def metric_color(v, baseline):
        try: x = float(v)
        except (TypeError, ValueError): return ""
        if not math.isfinite(x): return ""
        return "color:" + (p['green'] if x > baseline else p['red'] if x < baseline else p['muted']) + ";font-weight:650"
    def fa_color(v):
        try: x = float(v)
        except (TypeError, ValueError): return ""
        if not math.isfinite(x) or not 0 <= x <= 100: return ""
        colors = (p['green'], p['green'], '#82B8FF' if TH.is_dark() else '#2365B0', p['amber'], p['red'])
        idx = 0 if x >= 80 else 1 if x >= 65 else 2 if x >= 50 else 3 if x >= 30 else 4
        return "color:" + colors[idx] + ";font-weight:650"
    for c, baseline in ((_PRICE_MA_DISTANCE, 0), ("RS", 1)):
        if c in t.columns: sty = ap(sty)(lambda v, base=baseline: metric_color(v, base), subset=[c])
    if FAF.SCORE in t.columns: sty = ap(sty)(fa_color, subset=[FAF.SCORE])
    return sty


def _kq_columns_config():
    kwargs = {"width": "small"}
    if "pinned" in inspect.signature(st.column_config.TextColumn).parameters:
        kwargs["pinned"] = True
    return {"Mã CK": st.column_config.TextColumn(**kwargs),
            FAF.STATUS: st.column_config.TextColumn(help="Bank = ngân hàng. Giữ nguyên cảnh báo, độ phủ và EOD ước tính. Tải CSV để xem trạng thái đầy đủ.")}


def _kq_reset_page():
    st.session_state["kq_page"] = 1


# MIN_ACTION_CARDS_COMPACT_V2: the generic filter has a separate card renderer.
def _filter_card_body(code, industry, vn30_badge, cap_text, pb_text, roe_text, chips_html, strat_html, div_html, mtf_html):
    finance = (f'<div class="metrics-grid">'
               f'<div class="metric-item">Ngành: <b>{industry}{vn30_badge}</b></div>'
               f'<div class="metric-item">Vốn hóa: <b>{cap_text}</b></div>'
               f'<div class="metric-item">P/B: <b>{pb_text}</b></div>'
               f'<div class="metric-item">ROE: <b>{roe_text}</b></div></div>')
    ma = _ma_summary_html(code)
    chips = '<div class="tag-container">' + chips_html + '</div>'
    strategy = f'<div style="margin-bottom:12px">{strat_html}</div>' if strat_html else ''
    wy = div_html + _wy_note(code, True)
    action = _action_html(code, card_view=True)
    if not _compact_cards():
        return finance + ma + chips + strategy + wy + mtf_html + action
    main, detail = WB.compact_ma_parts(ma, action)
    return main + strategy + action + WB.compact_analysis(('Cấu trúc MA', detail), ('Chi tiết chỉ báo', chips), ('Wyckoff & Phân kỳ RSI', wy), ('Thông tin tài chính', finance), ('Phân tích đa khung', mtf_html))


# MIN_ACTIVE_FILTER_SUMMARY_V1
def _active_filter_summary(p, query="", term="Tất cả", term_applied=True):
    """Tóm tắt đúng các điều kiện đang áp dụng, không tính lại chỉ báo hay lọc dữ liệu."""
    items, warnings, result_items = [], [], []

    def number(value):
        return f"{float(value):,.2f}".rstrip("0").rstrip(".").translate(str.maketrans(",.", ".,"))

    mode = p.get("cap_mode", _CAP_ALL)
    lo, hi = p.get("cap_min", 0), p.get("cap_max", 0)
    if mode == _CAP_CUSTOM:
        if not _cap_range_valid(lo, hi):
            warnings.append("Khoảng vốn hóa không hợp lệ: không có mã khớp.")
        elif lo > 0 and hi > 0:
            items.append(f"Vốn hóa từ {number(lo)} đến {number(hi)} tỷ")
        elif lo > 0:
            items.append(f"Vốn hóa từ {number(lo)} tỷ trở lên")
        elif hi > 0:
            items.append(f"Vốn hóa tối đa {number(hi)} tỷ")
    elif mode == _CAP_GROUP:
        groups = p.get("cap_groups", [])
        if groups:
            items.append("Nhóm vốn hóa: " + " hoặc ".join(groups))
        else:
            warnings.append("Chưa chọn nhóm vốn hóa: không có mã khớp.")
    if p.get("min_cap", 0) > 0:
        items.append(f"Vốn hóa tối thiểu {number(p['min_cap'])} tỷ")
    ma = p.get("price_ma", ["MA200(D)"] if p.get("above200") else [])
    items.extend(f"Giá > {label}" for label in dict.fromkeys(ma))
    if BO.active(p):
        items.append(BO.labels(p))
    if SF.active(p):
        items.append(SF.labels(p))
    if RF.active(p):
        items.append(RF.labels(p))
    for key, threshold, label, unit in (
        ("min_fa", 0, "Điểm FA", "/100"),
        ("min_score", 0, "Score", "/10"),
        ("min_rs", 0.80, "RS vs VNI", ""),
        ("min_vol", 0, "Vol/Avg10", "x"),
        ("min_gtgd", 0, "GTGD TB20", " tỷ"),
        ("min_roe", 0, "ROE", "%"),
        ("min_rr", 0, "R:R vùng gom", ""),
    ):
        value = p.get(key, threshold)
        if value > threshold:
            items.append(f"{label} ≥ {number(value)}{unit}")
    if p.get("max_pb", 0) > 0:
        items.append(f"0 < P/B ≤ {number(p['max_pb'])}")
    for key, label in (("groups", "Ngành"), ("wy", "Wyckoff")):
        if p.get(key):
            items.append(label + ": " + " hoặc ".join(p[key]))
    for key, label, defaults in (
        ("alerts", "Cảnh báo / Tín hiệu", ALERT_OPTS),
        ("zones", "Zone", _FP_DEFAULTS["fp_zones"]),
    ):
        selected = p.get(key, defaults)
        if not selected:
            warnings.append(f"Chưa chọn {label}: không có mã khớp.")
        elif set(selected) != set(defaults):
            items.append(label + ": " + " hoặc ".join(selected))
    for key, label in (("align", "MA Alignment"), ("ma_trend", "Cấu trúc MA"), ("pos52", "Vị trí 52 tuần")):
        if p.get(key, "Tất cả") != "Tất cả":
            items.append(label + ": " + p[key])
    items.extend(p.get("flow", []))
    if p.get("search"):
        items.append("Mã chứa: " + p["search"])
    toks = [t for t in re.split(r"[,\s;]+", str(query or "").upper()) if t]
    if toks:
        result_items.append("Mã chứa: " + " hoặc ".join(dict.fromkeys(toks)))
    if term_applied and term in KQ_TERMS and KQ_TERMS[term]:
        result_items.append(f"Xu hướng {term.lower()}: TĂNG")
    return items, warnings, result_items


def _render_active_filter_summary(p, query="", term="Tất cả", term_applied=True):
    items, warnings, extra = _active_filter_summary(p, query, term, term_applied)
    esc = htmllib.escape
    def checks(values):
        return ('<div style="display:flex;flex-wrap:wrap;gap:3px 12px">' + ''.join(
            '<div style="flex:0 1 auto;min-width:0;max-width:100%;overflow-wrap:anywhere">'
            '<span style="color:var(--green,#159a80);font-weight:700">✓</span> '
            + esc(s) + '</div>' for s in values) + '</div>')
    html = ('<div style="background:var(--card2,transparent);color:var(--txt,inherit);border:1px solid var(--line,#64748b);'
            'border-radius:9px;padding:7px 10px;margin:0 0 4px;font-size:13px;line-height:1.4">'
            '<div style="font-weight:750;margin-bottom:5px">ĐIỀU KIỆN ĐANG LỌC</div>')
    if items:
        html += checks(items)
    elif not warnings:
        html += '<div style="color:var(--muted,inherit)">Không bật điều kiện lọc chính.</div>'
    for warning in warnings:
        html += '<div style="color:var(--red,#d14343);margin:3px 0">⚠ ' + esc(warning) + '</div>'
    if extra:
        html += '<div style="font-size:12px;margin:3px 0 0;color:var(--muted,inherit)">Lọc thêm trong kết quả</div>' + checks(extra)
    if items or extra:
        html += '<div style="font-size:12px;color:var(--muted,inherit);margin-top:5px">Kết hợp các điều kiện (AND); các lựa chọn ghi “hoặc” dùng OR.</div>'
    html += '</div>'
    st.markdown(html, unsafe_allow_html=True)


def _fp21_result(p):
    import hashlib
    from datetime import datetime, timezone, timedelta
    import bank_web_review as review
    ss = st.session_state
    rows, bank_error = FAF.bank_rows(st, review)
    bank_sig = hashlib.sha256(repr(rows).encode("utf-8")).hexdigest()
    key = (WY_KEY, E.ENGINE_VERSION, FAF.data_signature(os.path.dirname(__file__)), bank_sig, bank_error,
           datetime.now(timezone(timedelta(hours=7))).date().isoformat(), ss.get("_fp21_revision", 0), repr(p))
    if BO.active(p):
        key += ("breakout_levels_v25", BO.signature(raw))  # detect historical revisions, not just newest bar
    if SF.active(p) or RF.active(p):
        key += (SF.signature(raw),)
    cached = ss.get("_fp21_result")
    if cached is not None and cached[0] == key:
        return cached[1], cached[2]
    _ma_data = _cap_values(_price_ma_values(res_df, frames))
    _ma_data = FAF.enrich(_ma_data, frames["D"], _wb_meta_maps(WY_KEY)[1], latest_date, WY_KEY, st, VP)
    notes = [n for n in (fund_filter_note(_ma_data, p), _price_ma_missing_note(_ma_data, p["price_ma"])) if n]
    if bank_error:
        notes.append("BANK FA: cấu hình dữ liệu quý không hợp lệ.")
    fa_cache = ss.get("_min_fa_filter_cache_v1")
    if fa_cache and fa_cache[3]:
        notes.append(f"{fa_cache[3]} mã không đọc được điểm FA; không gán điểm giả.")
    f = apply_filters(_ma_data, p)
    if BO.active(p):
        breakout = BO.evaluate(raw, latest_date, p.get("break_high", BO.OFF), p.get("break_low", BO.OFF))
        notes.extend(BO.notes(f, breakout, p))
        f = BO.apply(f, breakout)
    if SF.active(p):
        f, streak_notes = SF.apply(f, SF.evaluate(raw, latest_date), p)
        notes.extend(streak_notes)
    if RF.active(p):
        f = RF.apply(f, RF.evaluate(raw, latest_date), p)
    f = f.sort_values("Score", ascending=False).drop_duplicates("Mã").reset_index(drop=True)
    ss["_fp21_result"] = (key, f, notes)
    return f, notes


# MIN_FILTER_UI_287: stock heatmap semantic colors
def _fp287_heat_style(state, pct, dark):
    # Presentation only: the price classifier, not a rounded percentage, chooses the state.
    colors = {
        "ceiling": ("#E28BF0", "#83249A", "192,76,209"),
        "up": ("#91E6AB", "#166534", "34,139,74"),
        "flat": ("#E7C45E", "#805B00", "198,151,37"),
        "down": ("#F4A0AC", "#A52840", "192,68,92"),
        "floor": ("#60D5EF", "#075E78", "25,150,183"),
        "unknown": ("#A7B5C9", "#52675E", "128,139,151"),
    }
    fg_dark, fg_light, rgb = colors.get(state, colors["unknown"])
    magnitude = min(abs(pct) / 7.0, 1.0) if pct is not None and math.isfinite(pct) else 0.0
    if state in ("up", "down", "ceiling", "floor"):
        alpha = (0.10 + 0.25 * magnitude) if dark else (0.08 + 0.20 * magnitude)
    else:
        alpha = 0.12 if dark else 0.10
    fg = fg_dark if dark else fg_light
    border = f"rgba({rgb},{0.72 if dark else 0.55:.2f})"
    return fg, f"rgba({rgb},{alpha:.3f})", border


def _fp287_heatmap(b):
    dark = TH.is_dark()
    legend = (("ceiling", "Trần"), ("up", "Tăng"), ("flat", "Tham chiếu"),
              ("down", "Giảm"), ("floor", "Sàn"), ("unknown", "Thiếu dữ liệu"))
    legend_html = []
    for state, label in legend:
        fg, bg, border = _fp287_heat_style(state, 4.0, dark)
        legend_html.append(f'<span style="display:inline-flex;align-items:center;gap:5px;color:{fg}"><span aria-hidden="true" style="width:10px;height:10px;border-radius:3px;background:{fg}"></span>{label}</span>')
    tiles = []
    for _, row in b.iterrows():
        code = str(row["Mã"])
        price = PC.display(code, row.get("Giá"), row.get("Chg_%"))
        state = price.state
        pct = PC.number(price.pct)
        if state not in ("ceiling", "up", "flat", "down", "floor", "unknown"):
            state = "unknown"
        fg, bg, border = _fp287_heat_style(state, pct, dark)
        text = f"{pct:+.2f}%" if pct is not None else "—"
        if state == "flat" and pct is not None and abs(pct) < 1e-8:
            text = "0.00%"
        estimated = state in ("ceiling", "floor") and not price.verified
        if estimated:
            text += "*"
        label = dict(legend)[state] + (" (ước tính)" if estimated else "")
        tip = htmllib.escape(f"{code}: {label} · {text}", quote=True)
        tiles.append(f'<div data-price-state="{state}" title="{tip}" style="background:var(--card2);background-image:linear-gradient({bg},{bg});border:1px solid {border};border-radius:5px;padding:8px;text-align:center;color:{fg};font-size:12px"><b>{htmllib.escape(code)}</b><div>{text}</div></div>')
    st.markdown(
        '<div style="margin:6px 0 8px;line-height:1.5;font-size:12px;color:var(--muted)">'
        'Mỗi ô một mã; kích thước bằng nhau, không theo vốn hóa. Màu theo trạng thái giá EOD; '
        'nền đậm hơn theo độ biến động. Dấu *: trần/sàn ước tính, chưa xác minh chính thức.</div>'
        '<div style="display:flex;flex-wrap:wrap;gap:6px 14px;margin:0 0 10px;font-size:12px">'
        + "".join(legend_html) + '</div>'
        '<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(78px,1fr));gap:5px">'
        + "".join(tiles) + '</div>', unsafe_allow_html=True)


# V3304 read-only adapter: same tested sector leader engine as the detailed module.
def _home_sector3304(raw, asof, n):
    import min_sector_v3160 as C
    import min_sector_leaders_v3163 as L
    from pathlib import Path
    directory = Path("data/company_directory.csv")
    if not directory.is_file():
        return None
    groups = L.research_groups(C.groups_for(WL.GROUPS), raw, pd.read_csv(directory))
    benchmark, _ = C.sector_benchmark(raw, None, Path("data/index_prices.csv"), asof)
    p, v = L.price_panels(raw, asof)
    if p.empty or pd.Timestamp(p.index[-1]).normalize() != pd.Timestamp(asof).normalize():
        return None
    leaders, details, extra = L.period_leaders(p, v, benchmark, groups, n)
    from investor_final_v3308 import attach_ranked
    return attach_ranked(leaders, details, extra)


# MIN_GLOBAL_UI_288: advanced stock heatmap
def _fp288_view(b, market=False, compact=False):
    import advanced_heatmap_ui2811 as HM
    key = "min3304_home_heatmap" if compact else ("min288_market" if market else "min288_screener")
    if market:
        if not compact:
            st.subheader("Bản đồ nhiệt cổ phiếu · EOD")
        st.caption("Phạm vi: rổ cổ phiếu đủ điều kiện của bộ quét, không phải toàn bộ mã niêm yết.")
    else:
        scope = st.segmented_control("Phạm vi bản đồ", ["Kết quả lọc", "Toàn bộ mã đủ điều kiện"],
                                     default="Kết quả lọc", key=key + "_scope") or "Kết quả lọc"
        if scope == "Toàn bộ mã đủ điều kiện":
            b = res_df
            st.caption("Chỉ mở rộng bản đồ nhiệt; bộ lọc, thống kê và CSV phía trên vẫn theo kết quả đã áp dụng.")
        else:
            st.caption("Chỉ hiển thị mã trong kết quả lọc, tìm kiếm và khung thời hạn hiện tại.")
    caps, funds = _wb_meta_maps(WY_KEY)
    rows = HM.prepare(b.to_dict("records"), latest_df.to_dict("records"), caps, funds, WL.GROUPS,
                      PC.display, fa_key=FAF.SCORE)
    HM.render(rows, TH.is_dark(), key, "Treemap" if market else "Nhóm ngành", _cap_open)


# MIN_GLOBAL_UI_2810: screener presentation
def _fp26_extra_view(b, p, mode):
    """Read-only views of the same filtered and searched result set."""
    import advanced_heatmap_ui2811 as HM
    if mode == "Cơ bản":
        t = kq_table(b, raw=True, p=p, full_status=True)
        cols = [c for c in ("Mã CK", "Giá", _CAP_COL, _CAP_GROUP_COL, FAF.SCORE, FAF.GRADE, FAF.STATUS) if c in t.columns]
        display = t[cols].copy()
        summary = HM.fa_summary(display.to_dict("records"), FAF.SCORE, FAF.GRADE, FAF.STATUS)
        st.markdown(HM.fa_summary_html(summary, TH.is_dark()), unsafe_allow_html=True)
        with st.expander("Phạm vi & trạng thái FA", expanded=False):
            st.write("Có điểm FA không đồng nghĩa đủ chỉ tiêu. Điểm tham khảo giữ nguyên trạng thái; không tính lại điểm hoặc xếp loại.")
            st.write(summary["statuses"])
        # Retain original column configuration except numeric display formatting in this tab.
        config = dict(_kq_columns_config())
        for name, fmt in (("Giá", "%.2f"), (FAF.SCORE, "%.2f"), (_CAP_COL, None)):
            if name in display.columns:
                if fmt is None:
                    config.pop(name, None)
                else:
                    config[name] = st.column_config.NumberColumn(name, format=fmt)
        st.dataframe(HM.fa_styler(display, FAF.SCORE, FAF.GRADE, _CAP_COL, TH.is_dark()),
                     hide_index=True, column_config=config, **_STRETCH_DF)
    elif mode == "Thống kê":
        rows = []
        for label, col in (("Ngắn hạn", "Trend_NganHan"), ("Trung hạn", "Trend_TrungHan"), ("Dài hạn", "Trend_DaiHan")):
            counts = b[col].value_counts() if col in b.columns else {}
            up, down, mixed = (int(counts.get(x, 0)) for x in ("TĂNG", "GIẢM", "LẪN LỘN"))
            rows.append({"Khung": label, "Tăng": up, "Giảm": down, "Lẫn lộn": mixed, "Chưa đủ dữ liệu": len(b)-up-down-mixed})
        st.markdown(HM.trend_html(rows, len(b), TH.is_dark()), unsafe_allow_html=True)
        st.markdown("<div style='padding:4px 0 12px;font-size:12px'>Thống kê các mã đang hiển thị, không phải toàn thị trường.</div>", unsafe_allow_html=True)
        st.dataframe(pd.DataFrame(rows), hide_index=True, **_STRETCH_DF)
    elif mode == "Bản đồ nhiệt":
        _fp288_view(b)


# MIN_FILTER_UI_27: only presentation and session-local layout preferences.
# MIN_FILTER_UI_272: presentation only
# MIN_FILTER_UI_273: presentation only
# MIN_FILTER_UI_274: normal-flow presentation
# MIN_FILTER_UI_276: scoped theme and layout
# MIN_FILTER_UI_281: native widget colors
def _fp27_css():
    st.markdown('<style>\n/* MIN_FILTER_UI_274: normal-flow layout; scope only to stock screener. */\n.stApp:has(.st-key-min-screener27) :is(.block-container,[data-testid="stMainBlockContainer"]){padding:3.1rem 1rem 1rem!important;}\n.stApp:has(.st-key-min-screener27) [data-testid="stMainBlockContainer"] :is(.stElementContainer,[data-testid="stElementContainer"]):has([data-testid="stMarkdownContainer"] > style):not(:has([data-testid="stMarkdownContainer"] > :not(style))){display:none!important;}\n.stApp:has(.st-key-min-screener27) [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"],\n.stApp:has(.st-key-min-screener27) [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"]{gap:.55rem!important;}\n.stApp:has(.st-key-min-screener27) .st-key-min272-brand-row{display:flex!important;flex-direction:column!important;gap:0!important;margin:0!important;}\n.stApp:has(.st-key-min-screener27) .st-key-min272-brand-row [data-testid="stHorizontalBlock"]{align-items:center!important;gap:.6rem!important;}\n.stApp:has(.st-key-min-screener27) .st-key-min272-brand-row .brand-hero{position:static!important;min-height:60px!important;height:auto!important;box-sizing:border-box;padding:8px 12px!important;margin:0!important;gap:10px!important;overflow:visible!important;align-items:center!important;flex-wrap:wrap!important;}\n.stApp:has(.st-key-min-screener27) .brand-av{width:40px!important;height:40px!important;border-width:2px!important;flex:none!important;box-sizing:border-box;}\n.stApp:has(.st-key-min-screener27) .brand-ttl{min-width:0!important;}\n.stApp:has(.st-key-min-screener27) .brand-ttl h1{font-size:17px!important;line-height:1.35!important;}\n.stApp:has(.st-key-min-screener27) .brand-ttl p{font-size:12px!important;line-height:1.45!important;margin:2px 0 0!important;}\n.stApp:has(.st-key-min-screener27) .st-key-min-theme-selector{margin:0!important;padding:0!important;min-width:0!important;}\n.stApp:has(.st-key-min-screener27) .brand-pill{display:none!important;}\n.stApp:has(.st-key-min-screener27) :is(.st-key-min274-eod-fresh,.st-key-min272-eod-caption){display:none!important;}\n.stApp:has(.st-key-min-screener27) .st-key-mega-nav{position:relative!important;top:auto!important;z-index:auto!important;margin:0!important;padding:0 .4rem!important;}\n.stApp:has(.st-key-min-screener27) .st-key-mega-nav [data-testid="stVerticalBlock"]{gap:.2rem!important;}\n.stApp:has(.st-key-min-screener27) .st-key-mega-nav :is(.st-key-nav-filter-groups,.st-key-nav-sub){margin:0!important;padding:0!important;border:0!important;}\n.stApp:has(.st-key-min-screener27) .st-key-mega-nav button{min-height:32px!important;padding:5px 9px!important;line-height:1.3!important;font-size:13px!important;}\n.st-key-min-screener27 [data-testid="stVerticalBlock"]{gap:.6rem!important;}\n.st-key-min-screener27 [data-testid="stHorizontalBlock"]{gap:.55rem!important;}\n.st-key-min-screener27 [data-testid="stCaptionContainer"] p{color:var(--txt)!important;opacity:.86!important;line-height:1.45!important;margin:0!important;}\n.st-key-min-screener27 .fp272-stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:7px;margin:0 0 8px!important;align-items:stretch;}\n.st-key-min-screener27 .kq-stat{height:auto!important;min-height:60px!important;box-sizing:border-box;display:flex;flex-direction:column;justify-content:center;gap:2px;padding:6px 9px!important;margin:0!important;overflow-wrap:anywhere;}\n.st-key-min-screener27 .kq-v{font-size:19px!important;line-height:1.2!important;margin:0!important;}\n.st-key-min-screener27 .kq-l,.st-key-min-screener27 .kq-s{font-size:11px!important;line-height:1.3!important;color:var(--txt)!important;opacity:.85;}\n.st-key-min-screener27 .fp272-summary{display:block;position:static;box-sizing:border-box;color:var(--txt)!important;background:var(--card2);border:1px solid var(--line);padding:6px 9px;border-radius:6px;font-size:12px;line-height:1.45;overflow-wrap:anywhere;margin:0 0 8px!important;}\n.st-key-min272-toolbar [data-testid="stHorizontalBlock"]{align-items:center!important;flex-wrap:wrap!important;gap:.45rem!important;}\n.st-key-min272-toolbar [data-testid="stColumn"]{min-width:100px!important;}\n.st-key-min272-toolbar [data-testid="stColumn"]:has([data-testid="stButtonGroup"]){min-width:280px!important;}\n.st-key-min272-toolbar :is(button,[data-baseweb="select"]){font-size:12px!important;}\n.st-key-min-screener27-filters [data-testid="stExpander"] summary{padding:7px 9px!important;min-height:32px!important;}\n.st-key-min-screener27-filter-body{max-height:min(58vh,650px);overflow-y:auto;overscroll-behavior:contain;}\n@media(min-width:1000px){\n .st-key-min-screener27-layout [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-min-screener27-filters){align-items:flex-start!important;}\n .st-key-min-screener27-layout [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.st-key-min-screener27-filters){flex:0 0 285px!important;width:285px!important;min-width:0!important;position:sticky;top:64px;align-self:flex-start;}\n .st-key-min-screener27-layout [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-min-screener27-filters) > [data-testid="stColumn"]:not(:has(.st-key-min-screener27-filters)){flex:1 1 0!important;min-width:0!important;width:auto!important;}\n}\n@media(max-width:999px){\n .st-key-min-screener27-layout [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-min-screener27-filters){flex-wrap:wrap!important;}\n .st-key-min-screener27-layout [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-min-screener27-filters) > [data-testid="stColumn"]{flex:1 1 100%!important;width:100%!important;position:static!important;}\n .st-key-min-screener27-filter-body{max-height:45vh;}\n}\n@media(max-width:800px){\n .stApp:has(.st-key-min-screener27) :is(.block-container,[data-testid="stMainBlockContainer"]){padding-left:.65rem!important;padding-right:.65rem!important;}\n .st-key-min-screener27 .fp272-stats{grid-template-columns:repeat(2,minmax(0,1fr));}\n .st-key-min272-toolbar [data-testid="stColumn"]{flex:1 1 140px!important;width:auto!important;}\n .st-key-min272-toolbar [data-testid="stColumn"]:has([data-testid="stButtonGroup"]){flex-basis:100%!important;min-width:0!important;}\n}\n.stApp:has(.st-key-min-screener27 .min273-focus-marker) :is(.st-key-min272-brand-row,.st-key-mega-nav){display:none!important;}\n.st-key-min-screener27:has(.min273-focus-marker) .st-key-min-screener27-layout [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.st-key-min-screener27-filters){top:8px!important;}\n.st-key-min-screener27 :is(.stElementContainer,[data-testid="stElementContainer"]):has(.min273-focus-marker){display:none!important;}\n\n/* MIN_FILTER_UI_275: keep normal-flow spacing, avoid globally hiding content. */\n.stApp:has(.st-key-min-screener27) [data-testid="stMainBlockContainer"]{padding-top:2.25rem!important;}\n.stApp:has(.st-key-min-screener27) .st-key-min272-brand-row{margin-bottom:8px!important;}\n.stApp:has(.st-key-min-screener27) .st-key-min272-brand-row [data-testid="stHorizontalBlock"]{align-items:center!important;}\n.stApp:has(.st-key-min-screener27) .st-key-min272-brand-row .brand-hero{min-height:64px!important;overflow:visible!important;}\n.stApp:has(.st-key-min-screener27) .st-key-mega-nav{margin:0 0 8px!important;}\n.st-key-min-screener27 .fp272-summary{margin:0 0 12px!important;}\n.st-key-min272-toolbar{margin-top:4px!important;margin-bottom:6px!important;}\n.st-key-min-screener27-layout{margin-top:8px!important;}\n.st-key-min-screener27 [data-testid="stCaptionContainer"] p{opacity:.95!important;}\n@media(min-width:1000px){\n .st-key-mega-nav [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-nav-filter-groups) > [data-testid="stColumn"]:has(.st-key-nav-filter-groups){flex:0 0 250px!important;width:250px!important;min-width:0!important;}\n .st-key-mega-nav [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-nav-filter-groups) > [data-testid="stColumn"]:has(.st-key-nav-sub){flex:1 1 0!important;min-width:0!important;width:auto!important;}\n}\n\n/* MIN_FILTER_UI_276: scoped, theme-neutral surfaces */\n.stApp:has(.st-key-min-screener27) :is(.block-container,[data-testid="stMainBlockContainer"]){padding:2rem 18px 1rem!important;max-width:none!important;box-sizing:border-box!important;}\n.stApp:has(.st-key-min-screener27 .min273-focus-marker) :is(.block-container,[data-testid="stMainBlockContainer"]){padding-top:2rem!important;}\n.stApp:has(.st-key-min-screener27) .st-key-min272-brand-row{margin-bottom:8px!important;}\n.stApp:has(.st-key-min-screener27) .st-key-mega-nav{margin-bottom:8px!important;}\n.st-key-min-screener27 .fp276-title{font-size:19px;font-weight:700;line-height:1.4;color:var(--txt);margin:0;}\n.st-key-min-screener27 [data-testid="stCaptionContainer"] p{color:var(--muted)!important;opacity:1!important;}\n.st-key-min-screener27 .fp272-summary{margin-bottom:9px!important;}\n.st-key-min-screener27 .st-key-fp21_apply button{background:#08785e!important;color:#fff!important;border:1px solid #08785e!important;font-weight:700!important;}\n.st-key-min-screener27 .st-key-fp21_apply button *{color:#fff!important;}\n.st-key-min-screener27 .st-key-fp21_apply button:hover{background:#08654f!important;}\n .st-key-min-screener27 :is(.stElementContainer,[data-testid="stElementContainer"]):has(.fp276-light){display:none!important;}\n/* A marker identifies the light theme, without changing session or native config. */\n.stApp:has(.fp276-light) :is([data-testid="stPopoverButton"],[data-testid="stDownloadButton"] button,[data-testid="stPopover"]>button){background:#edf3f0!important;color:#182d26!important;border:1px solid #a8bdb3!important;}\n.stApp:has(.fp276-light) :is([data-testid="stPopoverButton"],[data-testid="stDownloadButton"] button,[data-testid="stPopover"]>button) *{color:#182d26!important;}\n.stApp:has(.fp276-light) [data-testid="stExpander"] details{border:1px solid #cedbd5!important;border-radius:8px!important;background:#f9fcfa!important;}\nbody:has(.fp276-light) [data-testid="stPopoverBody"]{background:#fff!important;color:#182d26!important;}\nbody:has(.fp276-light) [data-testid="stPopoverBody"] :is(p,label,span){color:#182d26!important;}\n.st-key-min-screener27 .fp276-light-grid{max-width:100%;overflow:auto;border:1px solid #cedbd5;border-radius:8px;background:#fff;color:#182d26;}\n.st-key-min-screener27 .fp276-light-grid table{border-collapse:separate;border-spacing:0;width:max-content;min-width:100%;font-size:13px;font-variant-numeric:tabular-nums;}\n.st-key-min-screener27 .fp276-light-grid :is(th,td){padding:5px 9px;white-space:nowrap;border-bottom:1px solid #e0e8e4;border-right:1px solid #e0e8e4;line-height:1.35;box-sizing:border-box;text-align:left;}\n.st-key-min-screener27 .fp276-light-grid th{position:sticky;top:0;background:#edf3f0;color:#182d26;z-index:2;font-weight:650;}\n.st-key-min-screener27 .fp276-light-grid td{background:#fff;color:#182d26;}\n.st-key-min-screener27 .fp276-light-grid tr:nth-child(even) td{background:#f4f8f6;}\n.st-key-min-screener27 .fp276-light-grid .ticker{position:sticky;left:0;z-index:1;font-weight:700;}\n.st-key-min-screener27 .fp276-light-grid th.ticker{z-index:3;}\n.st-key-min-screener27 .fp276-light-grid .numeric{text-align:right;}\n@media(max-width:800px){.stApp:has(.st-key-min-screener27) :is(.block-container,[data-testid="stMainBlockContainer"]){padding-left:12px!important;padding-right:12px!important;}}\n.stApp:has(.st-key-min-screener27) .st-key-min276-price-legend{display:none!important;}</style>', unsafe_allow_html=True)


def page_filter():
    ss = st.session_state
    # Preserve widget state when views/columns disappear, within this browser session.
    keys = ("kq_view", "kq_show_ma", "kq_page", "fp26_result_mode", "fp27_compact", "fp26_show_controls", "kq_term", "kq_sort", "kq_search", "fp272_focus")
    remembered = ss.get("fp27_layout_memory", {})
    for key in keys:
        if key in ss:
            ss[key] = ss[key]
        elif key in remembered:
            ss[key] = remembered[key]
    if "fp27_hidden_widget" in ss:
        ss["fp27_hidden_widget"] = ss["fp27_hidden_widget"]
    with st.container(key="min-screener27"):
        _fp27_css()
        if not TH.is_dark():
            st.markdown('<span class="fp276-light" hidden></span>', unsafe_allow_html=True)
        top, opt, focus_opt = st.columns([3, 1.15, 1.15], gap="small")
        top.markdown(f'<div class="fp276-title">Bộ lọc cổ phiếu</div>', unsafe_allow_html=True)
        visible = opt.checkbox("Hiện bộ lọc", value=True, key="fp26_show_controls")
        focus = focus_opt.checkbox("Focus Mode", value=False, key="fp272_focus", help="Ẩn thương hiệu và menu; bỏ chọn để khôi phục.")
        if focus:
            st.markdown('<span class="min273-focus-marker" hidden></span>', unsafe_allow_html=True)
        quality = header(compact=True)
        st.markdown(f"<style>{WB.card_css(TH.is_dark())}</style>", unsafe_allow_html=True)
        with st.container(key="min-screener27-layout"):
            if visible:
                left, right = st.columns([1, 3.7], gap="small")
                with left:
                    with st.container(key="min-screener27-filters"):
                        _p = filter_panel()
                with right:
                    _fp26_results(_p, quality)
            else:
                _p = filter_panel(show_controls=False)
                _fp26_results(_p, quality)
    ss["fp27_layout_memory"] = {key: ss[key] for key in keys if key in ss}


# MIN_FILTER_UI_286: FA status last
def _fp27_column_order(columns, hidden):
    """Keep ticker first and visible FA status last; do not reorder source data."""
    order = (["Mã CK"] if "Mã CK" in columns else []) + [c for c in columns if c != "Mã CK" and c not in hidden]
    if "Trạng thái FA" in order:
        order.remove("Trạng thái FA")
        order.append("Trạng thái FA")
    return order


def _fp27_reset_columns():
    st.session_state["fp27_hidden_columns"] = []
    st.session_state.pop("fp27_hidden_widget", None)


def _fp27_table(styled, compact):
    ss = st.session_state
    cols = list(styled.data.columns)
    options = [c for c in cols if c != "Mã CK"]
    saved = ss.get("fp27_hidden_columns", [])
    # Option changes (e.g. MA toggle or new active filter) must not invalidate widget state.
    if ss.get("fp27_column_schema") != tuple(options) or "fp27_hidden_widget" not in ss:
        ss["fp27_hidden_widget"] = [c for c in saved if c in options]
        ss["fp27_column_schema"] = tuple(options)
    hidden = st.multiselect("Ẩn cột (mã CK luôn hiện)", options, key="fp27_hidden_widget", placeholder="Chọn cột cần ẩn")
    ss["fp27_hidden_columns"] = list(dict.fromkeys([c for c in saved if c not in options] + list(hidden)))
    order = _fp27_column_order(cols, hidden)
    config = dict(_kq_columns_config())
    if "Mã CK" in cols and "pinned" in inspect.signature(st.column_config.TextColumn).parameters:
        old = config.get("Mã CK")
        if isinstance(old, dict):
            config["Mã CK"] = dict(old, pinned=True)
        else:
            config["Mã CK"] = st.column_config.TextColumn("Mã CK", pinned=True, width="small")
    args = dict(hide_index=True, column_config=config, column_order=order, height=590 if compact else 490, **_STRETCH_DF)
    if "row_height" in inspect.signature(st.dataframe).parameters:
        args["row_height"] = 28 if compact else 38
    return args


def _fp276_render_table(styled, order, compact=True):
    """Render a light, scrollable display copy; never mutate data used for CSV or filtering."""
    from html import escape
    import re
    from numbers import Number
    data = styled.data
    cols = [c for c in order if c in data.columns]
    # Use pandas Styler's computed presentation when available; native table remains available.
    try:
        ctx = styled._compute().ctx
        formatters = styled._display_funcs
    except (AttributeError, TypeError, ValueError):
        ctx, formatters = {}, {}
    def cell_style(i, j):
        parts = []
        for prop, value in ctx.get((i, j), []):
            if prop == "color" and re.fullmatch(r"#[0-9a-fA-F]{6}", str(value)):
                # Darken low-contrast colors against white, preserving hue and semantics.
                rgb = [int(value[k:k+2], 16) for k in (1, 3, 5)]
                def luminance(ch):
                    x = ch / 255
                    return x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4
                while sum(w * luminance(c) for w, c in zip((.2126, .7152, .0722), rgb)) > .17:
                    rgb = [int(c * .88) for c in rgb]
                parts.append("color:#" + "".join(f"{c:02x}" for c in rgb))
            elif prop == "font-weight" and str(value) in ("bold", "600", "650", "700", "800", "900"):
                parts.append("font-weight:" + str(value))
        return ";".join(parts)
    indexes = [list(data.columns).index(c) for c in cols]
    head = "".join(f'<th scope="col" class="{"ticker" if c == "Mã CK" else ""}">{escape(str(c))}</th>' for c in cols)
    rows = []
    for i, row in enumerate(data.itertuples(index=False, name=None)):
        cells = []
        for c, j in zip(cols, indexes):
            val = row[j]
            fmt = formatters.get((i, j))
            try:
                label = fmt(val) if fmt else (f"{val:.2f}" if isinstance(val, float) else str(val))
            except (ValueError, TypeError):
                label = str(val)
            if val is None or str(label) in ("None", "nan", "NaN", "<NA>", "NaT"):
                label = "—"
            cls = "ticker" if c == "Mã CK" else "numeric" if isinstance(val, Number) else ""
            height = 28 if compact else 38
            cells.append(f'<td class="{cls}" style="height:{height}px;{cell_style(i,j)}">{escape(str(label))}</td>')
        rows.append("<tr>" + "".join(cells) + "</tr>")
    height = 590 if compact else 490
    return f'<div class="fp276-light-grid" role="region" aria-label="Bảng kết quả cổ phiếu" tabindex="0" style="max-height:{height}px"><table><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


def _fp276_dataframe(styled, args, compact=True, native=False):
    if TH.is_dark() or native:
        st.dataframe(styled, **args)
    else:
        st.markdown(_fp276_render_table(styled, args.get("column_order", list(styled.data.columns)), compact), unsafe_allow_html=True)


# MIN_FILTER_UI_282: presentation and read-only coverage
def _fp282_coverage_counts(universe, current, scan, selected, indexes, excluded):
    """Read-only set reconciliation. No inferred cause for an unexplained difference."""
    u, c, s, f, i, x = map(set, (universe, current, scan, selected, indexes, excluded))
    missing = u - s
    idx = missing & i
    no_bar = (missing - idx) - c
    research = (missing - idx - no_bar) & x
    other = missing - idx - no_bar - research
    return dict(universe=len(u), scan=len(s), selected=len(f), indexes=len(idx),
                no_bar=len(no_bar), research=len(research), other=len(other),
                outside=len(s-u), filtered=len(s-f))


def _fp282_show_coverage(f):
    def codes(frame):
        return {str(v).strip().upper() for v in frame["Mã"].dropna().unique() if str(v).strip()}
    try:
        data = _fp282_coverage_counts(codes(df), codes(df.loc[df["Ngày"] == latest_date]),
            codes(res_df), codes(f), {str(v).upper() for v in E.INDEX_CODES},
            set(globals().get("_RESEARCH_EXCLUDED", ())) - set(globals().get("_RESEARCH_HELD", ())))
    except (NameError, KeyError, AttributeError, TypeError, ValueError):
        st.caption("Chưa đủ thông tin để đối chiếu phạm vi mã của bộ quét.")
        return
    with st.container(key="min282-coverage"):
        st.caption(f"Kho dữ liệu: {data['universe']} mã · Rổ bộ quét: {data['scan']} mã · Sau điều kiện đã áp dụng: {data['selected']} mã.")
        st.caption(f"Ngoài rổ quét: chỉ số {data['indexes']} · không có nến phiên mới nhất {data['no_bar']} · danh sách loại trừ nghiên cứu {data['research']} · nguyên nhân chưa xác định {data['other']}.")
        if data['outside']:
            st.caption(f"Có {data['outside']} mã trong rổ quét nhưng ngoài kho đối chiếu; cần kiểm tra cache/nguồn dữ liệu.")
        if data['filtered']:
            st.caption(f"Có {data['filtered']} mã trong rổ quét không thuộc kết quả đã áp dụng (bao gồm các quy tắc mặc định nếu có).")


def _fp26_results(_p, quality):
    f, notes = _fp21_result(_p)
    ss = st.session_state
    # The slots are rendered in screen order; all filters still use the same kq_apply call.
    stats_slot = st.empty()
    with st.container(key="min272-toolbar"):
        t1, t2, t3, t4, t5 = st.columns([1.15, 2.1, 1.2, 1.1, .8], gap="small")
        t1.text_input("Tìm mã", placeholder="Tìm mã...", key="kq_search", label_visibility="collapsed", on_change=_kq_reset_page)
        with t2:
            st.segmented_control("Lọc theo thời hạn", list(KQ_TERMS), default="Tất cả", key="kq_term", label_visibility="collapsed", on_change=_kq_reset_page)
        t3.selectbox("Sắp xếp", KQ_SORTS, key="kq_sort", label_visibility="collapsed", on_change=_kq_reset_page)
    b = kq_apply(f, ss.get("kq_search", ""), ss.get("kq_term") or "Tất cả", ss.get("kq_sort", KQ_SORTS[0]), frames, DATA_KEY)
    _summary_term = ss.get("kq_term") or "Tất cả"
    cnt = lambda col: int((f[col] == "TĂNG").sum()) if col in f.columns else 0
    applied_items, filter_warnings, result_items = _active_filter_summary(
        _p, ss.get("kq_search", ""), _summary_term, KQ_TERMS.get(_summary_term) in f.columns)
    selected = [*applied_items, *result_items]
    cards = [kq_stat_card("Tổng số mã", f"{len(f)}", f"Đang hiển thị {len(b)} mã"),
             kq_stat_card("Ngắn hạn · Tăng", cnt("Trend_NganHan"), "MA10 > MA20", True),
             kq_stat_card("Trung hạn · Tăng", cnt("Trend_TrungHan"), "MA20 > MA50 > MA100", True),
             kq_stat_card("Dài hạn · Tăng", cnt("Trend_DaiHan"), "MA50 > MA100 > MA200", True)]
    summary = "Đang lọc: " + " · ".join(selected[:3]) + (f" · +{len(selected)-3} điều kiện" if len(selected)>3 else "") if selected else "Không bật điều kiện lọc đang áp dụng."
    if filter_warnings:
        summary += f" · {len(filter_warnings)} cảnh báo điều kiện"
    stats_slot.markdown('<div class="fp272-stats">' + ''.join(cards) + '</div><div class="fp272-summary">' + htmllib.escape(summary) + '</div>', unsafe_allow_html=True)
    with st.expander("Điều kiện đang lọc" + (f" · {len(quality)+len(notes)} lưu ý dữ liệu" if quality or notes else ""), expanded=False):
        _render_active_filter_summary(_p, ss.get("kq_search", ""), _summary_term, KQ_TERMS.get(_summary_term) in f.columns)
        st.caption('Màu tím/xanh lơ: trần/sàn chính thức hoặc ước tính từ EOD nếu thiếu giới hạn cùng ngày. Dấu *: ước tính, chưa xác minh giá tham chiếu chính thức.')
        _fp282_show_coverage(f)
        for note in quality + notes:
            st.caption(note)
    if f.empty:
        st.info("Không có mã nào thỏa bộ lọc hiện tại. Hãy nới lỏng một vài điều kiện.")
        return
    mode_col, view_col, page_col = st.columns([2.6, 1, 1.2], gap="small")
    with mode_col:
        result_mode = st.radio("Góc nhìn kết quả", ["Kết quả", "Thống kê", "Cơ bản", "Bản đồ nhiệt"], horizontal=True, key="fp26_result_mode", label_visibility="collapsed")
    if b.empty:
        st.info("Không có mã nào khớp tìm kiếm / bộ lọc thời hạn.")
        return
    with t5:
        st.download_button(f"CSV · {len(b)} mã", kq_table(b, show_ma=True, full_status=True, raw=True, p=_p).to_csv(index=False).encode("utf-8-sig"),
                           file_name=f"MIN_Trading_loc_{latest_date:%Y%m%d}.csv", mime="text/csv", key="kq_download_csv",
                           help="Xuất toàn bộ kết quả sau tìm mã và lọc thời hạn, gồm các MA và trạng thái FA đầy đủ.")
    if result_mode != "Kết quả":
        _fp26_extra_view(b, _p, result_mode)
        return
    with view_col:
        view = st.segmented_control("Kiểu hiển thị", ["Thẻ", "Bảng"], default="Bảng", key="kq_view", label_visibility="collapsed", on_change=_kq_reset_page) or "Bảng"
    per_page = KQ_PER_PAGE.get(view, 50)
    n_pages = max(1, math.ceil(len(b) / per_page))
    ss["kq_page"] = min(max(int(ss.get("kq_page", 1) or 1), 1), n_pages)
    if n_pages > 1:
        with page_col:
            st.number_input("Trang", min_value=1, max_value=n_pages, step=1, key="kq_page", label_visibility="collapsed")
    lo, hi = (ss["kq_page"] - 1) * per_page, min(ss["kq_page"] * per_page, len(b))
    with page_col:
        with st.container(key="min282-page-meta"):
            if n_pages == 1:
                st.caption(f"{len(b)} mã · 1/1")
            else:
                st.caption(f"{lo+1}–{hi} / {len(b)} · {ss['kq_page']}/{n_pages}")
    page_df = b.iloc[lo:hi]
    if view == "Bảng":
        with t4:
            with st.popover("Cột & mật độ", use_container_width=True):
                show_ma = st.toggle("Xem thêm MA", value=False, key="kq_show_ma", help="Hiện các MA ngày, tuần, tháng. Không đổi điều kiện lọc.")
                compact = st.toggle("Dòng thu gọn", value=True, key="fp27_compact")
                st.button("Khôi phục tất cả cột", key="fp27_reset_columns", on_click=_fp27_reset_columns)
                styled = kq_table(page_df, show_ma=show_ma, p=_p)
                args = _fp27_table(styled, compact)
                native = False
                if not TH.is_dark():
                    native = st.toggle("Bảng tương tác Streamlit", value=True, key="fp276_native_light", help="Bật để dùng công cụ sắp xếp theo cột, phóng to và sao chép của Streamlit.")
                st.caption("CSV luôn xuất đầy đủ dữ liệu. Bảng gốc có công cụ phóng to.")
        _fp276_dataframe(styled, args, compact, native)
        return
    _card_view_mode('filter')
    show_mtf = st.toggle("Hiện phân tích đa khung (D · W · M) và chiến lược trong từng thẻ", value=True, key="show_mtf")
    # Vốn hóa / P/B / ROE: dùng CHUNG nguồn với bộ lọc và các trang khác (_wb_meta_maps = stock_metadata + bảng xếp hạng ngành + nhập tay),
    # trước đây thẻ chỉ đọc stock_metadata.csv + fundamentals.csv nên thiếu P/B, ROE và lệch vốn hóa so với trang Chờ mua / bộ lọc.
    _cm, _fm = _wb_meta_maps(WY_KEY)
    cap_map = dict(_cm)
    fund_map = {k_: dict(v_) for k_, v_ in _fm.items()}      # bản sao: không sửa trực tiếp lên dữ liệu trong cache
    # Tên công ty sửa tay ở data/ten_cong_ty_tay.csv (ưu tiên hơn nguồn tự động)
    if os.path.exists("data/ten_cong_ty_tay.csv"):
        try:
            _nt = pd.read_csv("data/ten_cong_ty_tay.csv", dtype=str)
            for _c, _n in zip(_nt["Mã"].str.upper().str.strip(), _nt["Tên công ty"]):
                if isinstance(_n, str) and _n.strip():
                    fund_map.setdefault(_c, {})["Tên công ty"] = _n.strip()
        except Exception: pass
    for _w in FG.warnings():
        st.warning("Dữ liệu cơ bản: " + _w)
    if f.empty:
        st.info("Không có mã nào thỏa bộ lọc hiện tại. Hãy nới lỏng một vài điều kiện.")
        return
    try:     # trạng thái chờ mua / cảnh báo của từng mã -> tag ở góc phải thẻ
        _wb_map = _wb_table().set_index("Mã")[["Trạng thái", "Lý do"]].to_dict("index")
    except Exception:
        _wb_map = {}
    CHIP_ONLY_GOOD = False                        # True: chỉ chip xanh "Tốt"; False: đủ 3 màu Tốt/Xấu/Chưa rõ
    # Số thẻ trên một hàng: 3; nhưng chỉ có 1–2 mã trên trang (ví dụ tìm đúng 1 mã) thì thẻ giãn ra hết khung.
    per_row = min(len(page_df), 2)
    rows = [page_df.iloc[i:i + per_row] for i in range(0, len(page_df), per_row)]
    for chunk in rows:
        cols = st.columns(per_row)
        for col, (_, r) in zip(cols, chunk.iterrows()):
            code = str(r["Mã"])
            with col:
                states = _stock_indicators(code)
                forecast = _forecast(states) if states else "Chưa rõ xu hướng"
                up = "tăng" in forecast.lower(); down = "giảm" in forecast.lower()
                bg, fg = ("#DDF1EB", "#08785E") if up else (("#FCE4E8", "#C02645") if down else ("#EEF1F5", "#626B78"))
                if TH.is_dark():
                    bg, fg = ("var(--tag-green-bg)", "var(--tag-green-fg)") if up else (("var(--tag-red-bg)", "var(--red)") if down else ("var(--tag-gray-bg)", "var(--tag-gray-fg)"))
                groups = MEMBER.get(code, [])
                sectors = [g for g in groups if g != WL.VN30]
                industry = htmllib.escape(", ".join(sectors)) if sectors else "Khác / chưa phân loại"
                vn30_badge = " · VN30" if WL.VN30 in groups else ""
                cap = cap_map.get(code.upper())
                try: cap_text = f"{float(cap):,.0f} tỷ" if pd.notna(cap) else "Chưa có"
                except (TypeError, ValueError): cap_text = htmllib.escape(str(cap)) if cap is not None else "Chưa có"
                fd = fund_map.get(code.upper(), {})
                cname = fd.get("Tên công ty")
                name_text = htmllib.escape(cname.strip()) if isinstance(cname, str) and cname.strip() else "Chưa có tên công ty"
                def _fmt(v, f_):
                    try: return f_.format(float(v)) if pd.notna(v) else "Chưa có"
                    except (TypeError, ValueError): return "Chưa có"
                pb_text, roe_text = _fmt(fd.get("P/B"), "{:.2f}"), _fmt(fd.get("ROE"), "{:.1f}%")
                chg = r.get("Chg_%", np.nan)
                chg_text, price_color, chg_tip, chg_sub = swing_view(r)     # "Đã giảm X% từ đỉnh" / "Đã tăng X% từ đáy"
                if TH.is_dark():
                    price_color = {"#C02645": "var(--red)", "#08785E": "var(--green)", "#B45309": "var(--tag-amber-fg)", "#374151": "var(--muted)"}.get(price_color, price_color)
                if CHIP_ONLY_GOOD:     # chỉ hiện các chỉ báo "Tốt" (chip xanh); đặt False để hiện đủ Tốt/Xấu/Chưa rõ
                    good = [lb for lb, v in states.items() if v == "Tốt"]
                    chips_html = "".join(f'<span class="tag-chip">{htmllib.escape(lb)}</span>' for lb in good) \
                        or '<span class="muted">Chưa có chỉ báo Tốt</span>'
                else:
                    chips_html = "".join(_opportunity_filter_chip(lb, v) for lb, v in states.items())
                mtf_html, strat_html = mtf_block(mtf_cached(frames, code, DATA_KEY), code, parts=True) if show_mtf else ("", "")
                div_html = DV.html(divergence_cached(frames, code, DATA_KEY + "|" + E.ENGINE_VERSION + "|dv1"))
                lean_html = _lean_html(code)
                _wb = _wb_map.get(code)
                if _wb:
                    _tl, _tbg, _tfg = WB.status_tag(_wb["Trạng thái"], _wb["Lý do"])
                    status_html = (f'<div style="flex-shrink:0;margin-left:8px"><span class="badge-forecast" title="{htmllib.escape(str(_wb["Lý do"]))}" '
                                   f'style="background:{_tbg};color:{_tfg}">{htmllib.escape(_tl)}</span></div>')
                else:
                    status_html = ""
                filter_reason = ''
                if _wb and str(_wb.get("Lý do") or "").strip():
                    filter_reason = ('<div style="border:1px solid var(--line);border-radius:8px;padding:10px;margin:8px 0 12px;background:var(--card2)">'
                                     '<div style="font-size:12px;font-weight:800;color:var(--muted);margin-bottom:5px">LÝ DO TRẠNG THÁI</div>'
                                     + htmllib.escape(str(_wb["Lý do"])) + '</div>')
                html = (f'<div class="stock-card in-box">'
                        f'<div class="stock-header"><div><div class="stock-title"><span class="stock-code">{code}</span>'
                        f'<span class="badge-forecast" style="background:{bg};color:{fg}">{forecast}</span></div>'
                        f'<div class="stock-company" title="{name_text}" style="margin-top:6px">{name_text}</div>{lean_html}</div>{status_html}</div>'
                        f'<div class="price-box" style="flex-wrap:wrap"><span class="price-val" style="color:{_min_price_text_color(PC.display(code, r["Giá"], chg))}">{r["Giá"]:,.2f}</span>'
                        f'<span class="price-chg" style="color:{price_color}" title="{htmllib.escape(chg_tip)}">{chg_text}</span></div>'
                        + (f'<div class="muted" style="font-size:12px;margin:-4px 0 8px">{htmllib.escape(chg_sub).replace(chr(10), "<br>")}</div>' if chg_sub else "") +
                        filter_reason +
                        _filter_card_body(code, industry, vn30_badge, cap_text, pb_text, roe_text, chips_html, strat_html, div_html, mtf_html) + '</div>')
                with st.container(border=True):
                    st.markdown(_opportunity_card_html(html), unsafe_allow_html=True)
                    _fa = r.get(FAF.SCORE)
                    _fa85 = r.get(FAF.PARTIAL)
                    if pd.notna(_fa):
                        st.caption(f"FA: {float(_fa):.2f}/100 · {r.get(FAF.GRADE)} · {r.get(FAF.STATUS)}")
                    elif pd.notna(_fa85):
                        st.caption(f"FA tài chính: {float(_fa85):.2f}/85 · {r.get(FAF.STATUS)}")
                    else:
                        st.caption(f"FA: {r.get(FAF.STATUS, 'Chưa đánh giá')}")
                    _opportunity_score_panel(code, f"opp_filter_{code}")
                    if st.button("📊 Xem biểu đồ", key=f"chart_{code}", use_container_width=True):
                        st.session_state["selected_code"] = code
                        # các selectbox có key riêng giữ giá trị cũ -> đồng bộ luôn để mở đúng mã vừa bấm
                        for _k in ("mtf_code", "tab_code"):
                            st.session_state[_k] = code
                        NAV.goto("Cổ phiếu", "Biểu đồ")

# ------------------------------------------------------------------ TRANG: CỔ PHIẾU CHỜ MUA TRONG TUẦN
@st.cache_data(show_spinner="Đang nhận diện trạng thái chờ mua cho cả rổ...", max_entries=2)
def waiting_cached(_frames: dict, _screener: pd.DataFrame, key: str) -> pd.DataFrame:
    return WB.build_waiting_buy(_frames, _screener)


WB_CHIP = {WB.G1: "tag-green", WB.G2: "tag-amber", WB.G3: "tag-gray"}
WB_HELP = {WB.G1: "Ra quyết định giải ngân ngay: đã có tín hiệu mua hoặc đang test hỗ trợ với khối lượng cạn.",
           WB.G2: "Chuẩn bị sức mua và canh lệnh trong phiên.",
           WB.G3: "Danh sách quan sát cho các tuần tiếp theo."}
WB_PER_GROUP = 24


def _wb_table() -> pd.DataFrame:
    t = waiting_cached(frames, res_df, WY_KEY + "|" + E.ENGINE_VERSION + "|wb14|fund-exclude-v1")
    if "Danh sách" in t.columns and "Mã" in t.columns:
        return t.loc[~(t["Mã"].astype(str).str.upper().isin(_RESEARCH_EXCLUDED) & t["Danh sách"].isin(WB.BUY_GROUPS))].copy()
    return t  # Chờ mua và Mua ngay dùng chung một bộ tính vùng mua; tăng version để làm mới cache


def _meta_files_sig() -> str:
    """Dấu thời gian sửa file các nguồn P/B, ROE, Vốn hóa: đổi file nhập tay là cache tự làm mới (trước đây cache chỉ đổi khi có giá mới)."""
    sig = []
    for f in ("data/nhap_tay.csv", "data/xep_hang_nganh.csv", "data/fundamentals.csv", "data/stock_metadata.csv", "data/thong_tin_chung.csv", "data/shares_outstanding.csv", "data/company_directory.csv", "data/bds_fa_valuation_basis.csv", "data/bds_fa_inputs.csv", "data/ck_fa_inputs.csv", "data/eod_meta.json"):
        try:
            sig.append(str(int(os.path.getmtime(f))))
        except OSError:
            sig.append("0")
    return "-".join(sig)


def _wb_meta_maps(key: str) -> tuple[dict, dict]:
    return _wb_meta_maps_cached(f"{key}|{_meta_files_sig()}")


def _stock_master_caps(key: str):
    return _stock_master_caps_cached(f"{key}|{_meta_files_sig()}")


@st.cache_data(show_spinner=False, max_entries=2)
def _stock_master_caps_cached(key: str):
    from stock_master_v3154 import resolve_caps, canonical_shares
    _px = dict(zip(latest_df["Mã"].astype(str).str.upper(), pd.to_numeric(latest_df["Giá đóng cửa"], errors="coerce")))
    day = str(latest_date)[:10]
    def records(path):
        try:
            return pd.read_csv(path, dtype=str, encoding='utf-8-sig').to_dict('records')
        except (OSError, ValueError, UnicodeError):
            return []
    _xh = XH.load()
    canonical = {}
    if data_mode == MODE_EOD:
        try:
            import bds_fa_eod, ck_fa
            canonical = canonical_shares(_px, day, bds_fa_eod.load(), ck_fa.load())
        except (OSError, ValueError, TypeError, KeyError, OverflowError, ImportError):
            pass
    return resolve_caps(_px, day, metadata=records('data/stock_metadata.csv'), info=records(ST.INFO_PATH),
                        shares=records(ST.SHARES_PATH), ranking=_xh.to_dict('records') if _xh is not None else [],
                        manual=records('data/nhap_tay.csv'), canonical=canonical)


@st.cache_data(show_spinner=False, max_entries=2)
def _wb_meta_maps_cached(key: str) -> tuple[dict, dict]:
    """Shared master cap map for research, sector dashboard, screener and stock cards."""
    from stock_master_v3154 import cap_values
    cap_map = cap_values(_stock_master_caps_cached(key))
    fund_map = FG.load_fund_map()
    XH.apply_to_maps(fund_map, {})  # cap already resolved; preserve FA inputs
    apply_manual_overrides(fund_map, {})
    # MIN_COMPANY_DIRECTORY_FALLBACK_V2
    try:
        _directory = pd.read_csv(
            "data/company_directory.csv",
            dtype=str,
            keep_default_na=False,
            encoding="utf-8-sig"
        )
        _name_field = "T\u00ean c\u00f4ng ty"

        for _, _record in _directory.iterrows():
            _code = str(_record["symbol"]).strip().upper()
            _name = str(_record["company_name"]).strip()

            if not _code or not _name:
                continue

            _fd = fund_map.setdefault(_code, {})
            _old_name = _fd.get(_name_field)

            if (
                not isinstance(_old_name, str)
                or _old_name.strip().lower()
                in ("", "-", "nan", "none")
            ):
                _fd[_name_field] = _name

    except (OSError, ValueError, KeyError):
        pass

    return cap_map, fund_map


@st.cache_data(show_spinner=False, max_entries=2)
def _stock_master_identity_cached(day, codes, source_sig):
    from stock_catalog_v3153 import enriched_rows
    return {r['Mã']: r for r in enriched_rows(codes, day)}


def _stock_master_identity():
    from pathlib import Path
    root = Path('data')
    paths = [root/'price_limits_daily.csv', root/'xep_hang_nganh.csv', root/'security_listing_events.csv', Path('watchlist.py')]
    for folder in ('stock_catalog_v3153','security_master_daily','security_catalog_daily','security_catalog_fastconnect_daily'):
        paths.extend(sorted((root/folder).glob('*.json')))
    paths.extend(sorted((root/'hose_public_v3310'/'catalog').glob('*.json')))
    paths.append(Path('listing_transfer_20261228.py'))
    sig = tuple((str(p),os.path.getmtime(p)) for p in paths if p.is_file())
    codes = tuple(sorted(set(latest_df['Mã'].astype(str).str.upper()) | set(res_df['Mã'].astype(str).str.upper())))
    return _stock_master_identity_cached(str(latest_date)[:10], codes, sig)


def _wb_meta(code: str) -> dict:
    cap_map, fund_map = _wb_meta_maps(WY_KEY)
    groups = MEMBER.get(code, [])
    sectors = [g for g in groups if g != WL.VN30]
    identity = _stock_master_identity().get(code.upper(), {})
    fd = fund_map.get(code.upper(), {})
    def fmt(v, f_):
        try: return f_.format(float(v)) if pd.notna(v) else "Chưa có"
        except (TypeError, ValueError): return "Chưa có"
    return {"Tên": (str(fd["Tên công ty"]).strip() if isinstance(fd.get("Tên công ty"), str) else ""),
            "Ngành": identity.get("Ngành", ", ".join(sectors) if sectors else "Chưa phân loại"),
            "Sàn": identity.get("Sàn", "Chưa phân loại"),
            "Vốn hóa": fmt(cap_map.get(code.upper()), "{:,.0f} tỷ"),
            "P/B": fmt(fd.get("P/B"), "{:.2f}"), "ROE": fmt(fd.get("ROE"), "{:.1f}%"),
            "P/E": fmt(fd.get("P/E"), "{:.1f}"), "EPS": fmt(fd.get("EPS"), "{:,.0f}"),
            "BVPS": fmt(fd.get("Giá trị sổ sách"), "{:,.0f}"), "KLGD MA20": fmt(fd.get("KLGD MA20"), "{:,.0f}"),
            "Xếp hạng": (f"{int(fd['Xếp hạng'])} (TC {int(fd['Xếp hạng tài chính'])} · KD {int(fd['Xếp hạng kinh doanh'])}) · {fd.get('Bảng xếp hạng', '')}"
                         if pd.notna(fd.get("Xếp hạng")) and pd.notna(fd.get("Xếp hạng tài chính")) and pd.notna(fd.get("Xếp hạng kinh doanh")) else "")}


TOP_NGANH_N = 5       # ghi chú "TOP n NGÀNH" dưới Vốn hóa và ROE chỉ hiện khi mã nằm trong n mã đầu của ngành


def _cap_rank_note(code: str) -> str:
    """Dưới ô Vốn hóa của biểu đồ: hai dòng "TOP 1 NGÀNH CAO SU." / "Chiếm 89.7% vốn hóa toàn ngành." nếu vốn hóa của mã thuộc 5 mã lớn nhất ngành.
    Ngành = nhóm ngành trong watchlist.py (không tính VN30 / nhóm cũ). Mã thuộc nhiều ngành thì lấy ngành mà mã có thứ hạng cao nhất.
    Ngành phải có ít nhất 3 mã có vốn hóa. Tỷ trọng chỉ hiện khi MỌI mã trong ngành đều có số vốn hóa (thiếu số thì tỷ trọng sai nên bỏ)."""
    code = str(code).upper()
    cap_map, _ = _wb_meta_maps(WY_KEY)
    def cap_of(c):
        try:
            v = float(cap_map.get(str(c).upper()))
            return v if v > 0 else None
        except (TypeError, ValueError):
            return None
    mine = cap_of(code)
    if mine is None:
        return ""
    best = None                                   # (thứ hạng, tỷ trọng hoặc None, tên ngành)
    for sec in MEMBER.get(code, []):
        if sec in (WL.VN30, WL.OLD, "Họ Vingroup", "Họ Gelex") or sec not in WL.GROUPS:     # Họ Vingroup, Họ Gelex là nhóm tập đoàn, không phải ngành
            continue
        members = {str(x).upper() for x in WL.GROUPS[sec]} | {code}
        caps = {m: cap_of(m) for m in members}
        known = {m: v for m, v in caps.items() if v is not None}
        if len(known) < 3:                        # ngành chỉ 1-2 mã có số thì "TOP 1 NGÀNH" vô nghĩa
            continue
        rank = 1 + sum(1 for m, v in known.items() if m != code and v > mine)
        share = mine / sum(known.values()) * 100 if len(known) == len(members) else None
        if best is None or rank < best[0]:
            best = (rank, share, sec)
    if best is None or best[0] > TOP_NGANH_N:
        return ""
    txt = f"TOP {best[0]} NGÀNH {str(best[2]).upper()}."
    if best[1] is not None:
        txt += f"\nChiếm {best[1]:.1f}% vốn hóa toàn ngành."
    return txt


def _roe_rank_note(code: str) -> str:
    """Dưới ô ROE của biểu đồ: "TOP 1 NGÀNH" nếu ROE của mã thuộc 5 mã cao nhất ngành.
    Chỉ xếp hạng khi MỌI mã của ngành có trong app đều đã có ROE (thiếu số của vài mã thì thứ hạng không đáng tin, nên không ghi).
    Ngành phải có ít nhất 3 mã; không tính VN30 / nhóm cũ / Họ Vingroup / Họ Gelex. Mã thuộc nhiều ngành thì lấy ngành có thứ hạng cao nhất."""
    code = str(code).upper()
    _, fund_map = _wb_meta_maps(WY_KEY)
    def roe_of(c):
        try:
            v = float((fund_map.get(str(c).upper()) or {}).get("ROE"))
            return None if pd.isna(v) else v
        except (TypeError, ValueError):
            return None
    mine = roe_of(code)
    if mine is None:
        return ""
    universe = set(res_df["Mã"].astype(str).str.upper())
    best = None
    for sec in MEMBER.get(code, []):
        if sec in (WL.VN30, WL.OLD, "Họ Vingroup", "Họ Gelex") or sec not in WL.GROUPS:
            continue
        members = ({str(x).upper() for x in WL.GROUPS[sec]} & universe) | {code}
        vals = {m: roe_of(m) for m in members}
        if len(members) < 3 or any(v is None for v in vals.values()):
            continue
        rank = 1 + sum(1 for m, v in vals.items() if m != code and v > mine)
        if best is None or rank < best[0]:
            best = (rank, sec)
    if best is None or best[0] > TOP_NGANH_N:
        return ""
    return f"TOP {best[0]} NGÀNH"        # ngắn gọn để nằm gọn dưới ô ROE, không lấn sang ô Vốn hóa (tên ngành đã có ở ghi chú dưới Vốn hóa)


def _wb_ma_of(code: str) -> dict:
    """{20|50|200: (giá trị MA ngày, % giá đóng cửa so với MA)}; thiếu lịch sử thì bỏ qua."""
    g = df[df["Mã"].astype(str).str.upper() == str(code).upper()].sort_values("Ngày")
    c = pd.to_numeric(g["Giá đóng cửa"], errors="coerce").dropna()
    out = {}
    if c.empty:
        return out
    last = float(c.iloc[-1])
    for n in (20, 50, 200):
        if len(c) >= n and float(c.tail(n).mean()):
            m = float(c.tail(n).mean())
            out[n] = (m, (last / m - 1) * 100)
    return out


def _wb_scroll_to(code: str):
    """Cuộn tới thẻ của mã (sau khi bấm "Xem thêm" ở dạng Bảng) và viền sáng 4 giây."""
    import streamlit.components.v1 as components
    components.html("""<script>
const code=%s;let tries=0;
function go(){const d=window.parent.document;
 const el=[...d.querySelectorAll('[class*="st-key-wbcard-"]')].find(e=>[...e.classList].some(c=>c.startsWith('st-key-wbcard-')&&c.endsWith('-'+code)));
 if(el){el.scrollIntoView({behavior:'smooth',block:'center'});el.classList.add('wb-focus');setTimeout(()=>el.classList.remove('wb-focus'),4000);}
 else if(tries++<24)setTimeout(go,250);}
go();</script>""" % json.dumps(code), height=0)


# MIN_OPPORTUNITY_CARDS_V1: reuse the existing score panel without changing trade cards.
# MIN_CARD_RENDER_HOTFIX_V1: isolate raw HTML blocks for Markdown rendering.
def _opportunity_card_html(content):
    css = '<style>\n.min-opportunity-card .ma-overview .ma-pill.ma-positive{background:var(--tag-green-bg);color:var(--tag-green-fg)}\n.min-opportunity-card .ma-overview .ma-pill.ma-negative{background:var(--tag-red-bg);color:var(--red)}\n.min-opportunity-card .ma-overview .ma-pill.ma-caution{background:var(--tag-amber-bg);color:var(--tag-amber-fg)}\n.min-opportunity-card .ma-overview .ma-pill.ma-neutral{background:var(--tag-gray-bg);color:var(--tag-gray-fg)}\n.stApp .min-opportunity-card .wb-px small{color:inherit!important}\n.min-opportunity-card .min-opp-details{overflow-wrap:anywhere}\n</style>' if TH.is_dark() else ''
    if _compact_cards():
        css += ('\n\n' if css else '') + '<style>' + '\n.min-v2 .wb-head{margin-bottom:8px;gap:7px}\n.min-v2 .wb-name{margin:0 0 7px;line-height:1.35}\n.min-v2 .wb-id{gap:5px}\n.min-v2 .wb-badge{padding:4px 8px}\n.min-v2 .wb-badge.buy{font-size:18px;padding:5px 9px}\n.min-v2 .ma-summary{gap:5px!important;margin:5px 0!important}\n.min-v2 .ma-item{padding:6px!important}\n.min-v2 .ma-label,.min-v2 .ma-value,.min-v2 .ma-state{margin:0!important;line-height:1.35!important}\n.min-v2 .lean-line{margin:4px 0!important}\n.min-v2 .min-opp-details{margin:4px 0!important;padding-top:5px!important}\n.min-v2 .min-v2-section{margin:8px 0;padding-top:6px;border-top:1px solid var(--line)}\n.min-v2 .min-v2-label{display:block;color:var(--muted);font-size:12px;margin-bottom:4px}\n.min-v2 .min-v2-stats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:5px;margin:5px 0}\n.min-v2 .min-v2-stats>div{background:var(--card2);border-radius:7px;padding:6px;min-width:0;overflow-wrap:break-word}\n.min-v2 .min-v2-stats span{display:block;color:var(--muted);font-size:11px;line-height:1.3}\n.min-v2 .min-v2-stats b{font-size:14px;line-height:1.4}\n.min-v2 .min-v2-sources{font-size:12px;line-height:1.4;color:var(--muted);margin:4px 0}\n.min-v2 .min-v2-reason{font-size:12.5px;line-height:1.45;color:var(--txt);padding:4px 7px;margin:5px 0;background:var(--card2);border-radius:5px}\n[class*="st-key-wbcard-"]:has(.min-v2){padding:12px 12px 10px;gap:8px!important}\n' + '</style>'
        return (css + '\n\n' if css else '') + '<div class="min-opportunity-card min-v2">' + content + '</div>'
    return (css + '\n\n' if css else '') + '<div class="min-opportunity-card">' + content + '</div>'


def _opportunity_filter_chip(label, state):
    content = _status_chip(label, state)
    if TH.is_dark():
        for old, new in (("#DDF1EB", "var(--tag-green-bg)"), ("#08785E", "var(--tag-green-fg)"),
                         ("#FCE4E8", "var(--tag-red-bg)"), ("#C02645", "var(--red)"),
                         ("#EEF1F5", "var(--tag-gray-bg)"), ("#626B78", "var(--tag-gray-fg)")):
            content = content.replace(old, new)
    return content


def _opportunity_score_panel(code, key):
    if st.checkbox("Xem điểm FA / TA", key=key + "_show_scores",
                   help="Điểm tham khảo Trung hạn/Dài hạn, dùng chung với Biểu đồ và VIP. Không phải điều kiện kích hoạt tín hiệu."):
        from vip_score_bridge import render_vip_scores
        render_vip_scores(code, frames["D"], res_df, _wb_meta_maps(WY_KEY)[1], latest_date,
                          key=key + "_scores", mode="stock")


def _wb_card(r, group, *, opportunity_kind="wait"):
    gi = WB.BUY_GROUPS.index(group)
    with st.container(key=f"wbcard-{gi}-{r['Mã']}"):
        div_html = DV.html(divergence_cached(frames, str(r["Mã"]), DATA_KEY + "|" + E.ENGINE_VERSION + "|dv1"))
        st.markdown(_opportunity_card_html(WB.card_html(r, group, _wb_meta(str(r["Mã"])), div_html, _ma_summary_html(str(r["Mã"])), _wy_note(r["Mã"]), _lean_html(r["Mã"]), _min_trading(), "", _action_html(r["Mã"], card_view=True), opportunity_kind=opportunity_kind, compact=_compact_cards())), unsafe_allow_html=True)
        _opportunity_score_panel(str(r["Mã"]), f"opp_{opportunity_kind}_{gi}_{r['Mã']}")
        if st.button("📊 Xem biểu đồ", key=f"wb_{group}_{r['Mã']}", use_container_width=True):
            st.session_state["selected_code"] = r["Mã"]
            for _k in ("mtf_code", "tab_code"):
                st.session_state[_k] = r["Mã"]
            NAV.goto("Cổ phiếu", "Biểu đồ")


# ------------------------------------------------------------------ THẺ DÙNG CHUNG CHO CÁC TRANG DANH SÁCH
# Tăng mạnh / Giảm mạnh / Đang phục hồi / Danh sách cảnh báo / Bán - Chốt lời dùng đúng thẻ của Chờ mua, Mua ngay, Watchlist
# (waiting_buy.card_html + nút "Xem biểu đồ", lưới 3 cột, ô lọc, "Hiện tất cả"). Chỉ khác nhãn huy hiệu và một dòng ghi chú.
TONE_UI = {      # tone -> (nhãn trên huy hiệu, màu huy hiệu g/a/r/v/n, gợi ý hành động)
    "sell":    ("BÁN", "r", "Đang có lãi: chốt lời. Đang lỗ: cân nhắc cắt lỗ hoặc hạ tỷ trọng."),
    "tp":      ("CHỐT LỜI", "a", "Đang có lãi: chốt lời. Đang lỗ: cân nhắc cắt lỗ hoặc hạ tỷ trọng."),
    "risk":    ("THEO DÕI SUY YẾU", "r", sell_card.TONES["risk"]["hint"]),
    "over":    ("KHÔNG MUA ĐUỔI", "a", sell_card.TONES["over"]["hint"]),
    "surge":   ("TĂNG MẠNH", "g", sell_card.TONES["surge"]["hint"]),
    "plunge":  ("GIẢM MẠNH", "r", sell_card.TONES["plunge"]["hint"]),
    "recover": ("ĐANG PHỤC HỒI", "v", sell_card.TONES["recover"]["hint"]),
    "dry":     ("CẠN CUNG", "c", sell_card.TONES["dry"]["hint"]),
}


def _open_chart_of(code: str):
    st.session_state["selected_code"] = code
    for _k in ("mtf_code", "tab_code"):
        st.session_state[_k] = code
    NAV.goto("Cổ phiếu", "Biểu đồ")


# MIN_TRADE_CARD_FOCUS_V1: shared FA/TA panel, loaded only on explicit request.
def _trade_score_panel(code, key):
    if st.checkbox("Xem điểm FA / TA", key=key + "_show_scores"):
        from vip_score_bridge import render_vip_scores
        st.caption("Điểm theo khung Trung hạn/Dài hạn, dùng chung với Biểu đồ và VIP. Không phải điều kiện của tín hiệu T+2 hay Bán/Chốt lời.")
        render_vip_scores(code, frames["D"], res_df, _wb_meta_maps(WY_KEY)[1], latest_date, key=key + "_scores", mode="stock")


def _tone_card(r, tone: str, key: str):
    """Một thẻ ở các trang danh sách. tone = sell (tự tách BÁN / CHỐT LỜI theo cột 'Hành động bán'), tp, risk, over, surge, plunge, recover."""
    r = r.copy()
    code = str(r["Mã"])
    if tone == "sell" and str(r.get("Hành động bán")) == "CHỐT LỜI":
        tone = "tp"
    label, badge, hint = TONE_UI[tone]
    r["Trạng thái"] = label
    r["Lý do"] = re.sub(r"^\s*(BÁN|CHỐT LỜI)\s*:\s*", "", str(r.get("Lý do") or ""), flags=re.I)      # nhãn huy hiệu đã nói rõ, bỏ tiền tố
    if tone == "plunge":
        v, fmt = r.get("Giảm từ đỉnh %"), "Đã giảm {:.0f}% từ đỉnh"
    elif tone == "surge":
        v, fmt = r.get("Tăng từ đáy hiện tại %"), "Đã tăng {:.0f}% từ đáy"
    else:
        v, fmt = r.get("Tăng từ đáy %"), "Đã tăng {:.0f}% từ đáy"
    gain = fmt.format(float(v)) + ". " if v is not None and pd.notna(v) else ""
    if tone == "dry":      # thay dòng "Đã tăng ... từ đáy" bằng khối lượng phiên cuối và các nguồn báo cạn cung
        vr_ = r.get("Vol / MA20 Vol")
        gain = (f"Khối lượng phiên cuối = {float(vr_):.2f} lần MA20 Vol. " if vr_ is not None and pd.notna(vr_) else "") \
            + "Nguồn: " + " · ".join(r.get("Nguồn cạn cung") or []) + ". "
    ctx = f'<div class="wb-sub" style="margin:-4px 0 12px">{htmllib.escape(gain + hint)}</div>'
    with st.container(key=f"wbcard-{tone}-{code}"):          # tiền tố wbcard- để ăn CSS thẻ và cuộn tới thẻ (_wb_scroll_to)
        div_html = DV.html(divergence_cached(frames, code, DATA_KEY + "|" + E.ENGINE_VERSION + "|dv1"))
        focus = key == "sell" and tone in ("sell", "tp")
        if focus:
            content = WB.card_html(r, badge, _wb_meta(code), div_html, _ma_summary_html(code), _wy_note(code), _lean_html(code),
                                   _min_trading(), ctx, _action_html(code, card_view=True), sell_focus=focus, compact=_compact_cards())
            st.markdown(_opportunity_card_html(content) if _compact_cards() else content, unsafe_allow_html=True)
            _trade_score_panel(code, f"trade_sell_{code}")
        else:
            if tone == "dry":
                sources = r.get("Nguồn cạn cung") or []
                ctx = f'<div class="wb-sub" style="margin:0 0 10px"><b>{len(sources)} nguồn xác nhận</b></div>' + ctx
            content = WB.card_html(r, badge, _wb_meta(code), div_html, _ma_summary_html(code), _wy_note(code), _lean_html(code),
                                   _min_trading(), ctx, _action_html(code, card_view=True), opportunity_kind=tone, compact=_compact_cards())
            st.markdown(_opportunity_card_html(content), unsafe_allow_html=True)
            _opportunity_score_panel(code, f"opp_{key}_{tone}_{code}")
        if st.button("📊 Xem biểu đồ", key=f"{key}_chart_{code}", use_container_width=True):
            _open_chart_of(code)


def _tone_limit(d: pd.DataFrame, key: str) -> pd.DataFrame:
    """Giống Mua ngay: hiện WB_PER_GROUP thẻ đầu, tick 'Hiện tất cả' để xem hết."""
    show_all = len(d) > WB_PER_GROUP and st.checkbox(f"Hiện tất cả {len(d)} mã", key=f"{key}_all")
    return d if show_all else d.head(WB_PER_GROUP)


def _tone_grid(shown: pd.DataFrame, total: int, tone, key: str):
    cols = st.columns(3)
    for i, (_, r) in enumerate(shown.iterrows()):
        with cols[i % 3]:
            _tone_card(r, tone(r) if callable(tone) else tone, key)
    if total > len(shown):
        st.caption(f"Đang hiển thị {len(shown)}/{total} mã có thứ tự ưu tiên cao nhất.")


def _tone_filters(d: pd.DataFrame, key: str) -> pd.DataFrame:
    """Ô Tìm mã + Nhóm ngành, cùng bố cục với Mua ngay."""
    f1, f2 = st.columns([1.2, 3])
    q = f1.text_input("Tìm mã", "", key=f"{key}_q", placeholder="🔍 Tìm mã...").upper().strip()
    inds = f2.multiselect("Nhóm ngành", sorted({x.strip() for t_ in d["Nhóm"] for x in str(t_).split(",") if x.strip()}),
                          key=f"{key}_ind", placeholder="Tất cả nhóm")
    if q:
        d = d[d["Mã"].astype(str).str.contains(q, regex=False)]
    if inds:
        d = d[d["Nhóm"].apply(lambda t_: any(i in [x.strip() for x in str(t_).split(",")] for i in inds))]
    return d


def _chip(code, color: str, linked) -> str:
    """Mã trong 'Danh sách tổng hợp': bấm để cuộn tới thẻ (chỉ khi thẻ đang hiển thị)."""
    c = htmllib.escape(str(code))
    if linked is not None and str(code) not in linked:
        return f'<span style="color:{color};font-weight:600;opacity:.7">{c}</span>'
    return (f'<a class="sc-jump" href="#sc-{c}" data-code="{c}" '
            f'style="color:{color};font-weight:600;text-decoration:none;cursor:pointer">{c}</a>')


def _chip_box(sub: str, chips: str) -> str:
    return (f'<div style="margin:6px 0 14px;padding:12px 14px;border:1px solid var(--line);border-radius:8px;background:var(--card);'
            f'line-height:1.9;font-size:15px"><div style="font-size:12px;color:var(--muted);margin-bottom:4px">{sub}</div>{chips}</div>')


def _wb_filters(d: pd.DataFrame, states: list[str]) -> pd.DataFrame:
    c1, c2, c3 = st.columns([1.2, 2, 2])
    q = c1.text_input("Tìm mã", "", key="wb_q", placeholder="🔍 Tìm mã...").upper().strip()
    inds = c2.multiselect("Nhóm ngành", sorted({x.strip() for t in d["Nhóm"] for x in str(t).split(",")}),
                          key="wb_ind", placeholder="Tất cả nhóm")
    sts = c3.multiselect("Trạng thái", states, key="wb_st", placeholder="Tất cả trạng thái")
    if q:
        d = d[d["Mã"].str.contains(q, regex=False)]
    if inds:
        d = d[d["Nhóm"].apply(lambda t: any(i in [x.strip() for x in str(t).split(",")] for i in inds))]
    if sts:
        d = d[d["Trạng thái"].isin(sts)]
    return d


def page_wait_buy():
    st.title("🛒 Chờ mua")
    header()
    _card_view_mode('wait')

    if _MARKET_EOD_STALE:
        st.warning(
            "T\u1ea1m ng\u1eebng t\u00edn hi\u1ec7u mua. "
            "C\u1ea7n c\u1eadp nh\u1eadt EOD phi\u00ean m\u1edbi."
        )
        return
    st.caption("Danh sách theo dõi & khuyến nghị cho các cơ hội mua trong tuần. Độc lập với mục Lọc tất cả CP và Backtest. "
               "Chỉ gồm mã có xu hướng đủ khỏe; mã đang phục hồi nằm ở mục **Đang phục hồi**; mã tăng quá đà, suy yếu hoặc không có điểm mua nằm ở mục **Danh sách cảnh báo**.")
    st.markdown(f"<style>{WB.card_css(TH.is_dark())}</style>", unsafe_allow_html=True)
    # MIN_T2_WAIT_CONFIRM_V1: a separate T+2 watchlist, not a long-horizon buy state.
    try:
        _, t2_wait = _t2_opportunities_cached(
            frames["D"], latest_date, WY_KEY + "|" + E.ENGINE_VERSION + "|t2opportunities2-fund-exclude-v1")
    except Exception as exc:
        st.warning("CHỜ MUA Trading T+2 chưa khả dụng: " + type(exc).__name__)
        t2_wait = pd.DataFrame(columns=T2BUY.WAIT_COLUMNS)
    t2_wait = t2_wait.copy()
    t2_wait["Nhóm"] = t2_wait["Mã"].map(lambda code: ", ".join(MEMBER.get(str(code), [])) or "Khác")
    st.subheader(f"⏳ CHỜ MUA · CHỈ TRADING T+2 ({len(t2_wait)} mã)")
    st.caption("Chỉ Trading T+2, KHÔNG nắm giữ dài hạn. Các tín hiệu còn hiệu lực nhưng "
               "vướng kháng cự gần hoặc thiếu xác nhận nến/khối lượng. Không tự động mua; "
               "chỉ nâng lên MUA NGAY sau khi vượt điều kiện và tính lại R:R tại EOD mới.")
    if t2_wait.empty:
        st.caption("Hiện chưa có tín hiệu T+2 hợp lệ đang chờ xác nhận.")
    else:
        filt1, filt2 = st.columns([1.2, 3])
        q_t2 = filt1.text_input("Tìm mã Trading T+2", "", key="t2wait_q").upper().strip()
        sectors = filt2.multiselect("Nhóm ngành Trading T+2",
            sorted({name.strip() for text in t2_wait["Nhóm"] for name in str(text).split(",") if name.strip()}),
            key="t2wait_ind")
        if q_t2:
            t2_wait = t2_wait[t2_wait["Mã"].astype(str).str.contains(q_t2, regex=False)]
        if sectors:
            t2_wait = t2_wait[t2_wait["Nhóm"].apply(
                lambda text: any(name in [p.strip() for p in str(text).split(",")] for name in sectors))]
        if not t2_wait.empty:
            _t2_opportunity_cards(t2_wait, waiting=True, score_panel=_trade_score_panel)
        else:
            st.caption("Không có mã T+2 phù hợp bộ lọc.")
    st.divider()
    t = _wb_table()
    _now = set(_buy_now_table(t)["Mã"])      # mã "Vào được ngay" đã nằm ở mục Mua ngay, không lặp lại ở Chờ mua
    buy = t[t["Danh sách"].isin(WB.BUY_GROUPS) & ~t["Mã"].isin(_now)]
    if _now:
        st.caption(f"{len(_now)} mã đang ở trạng thái **✔ Vào được ngay** đã chuyển sang mục **Mua ngay**, không hiển thị ở đây.")
    m = st.columns(4)
    m[0].metric("TỔNG SỐ MÃ CHỜ MUA", f"{len(buy)} mã")
    for col, grp in zip(m[1:], WB.BUY_GROUPS):
        col.metric(grp.upper(), int((buy["Danh sách"] == grp).sum()))
    with st.expander("ℹ️ Quy tắc phân loại 9 trạng thái"):
        st.markdown(
            "- **Điểm mua đã xác nhận**: *Đã có tín hiệu mua* (thuật toán chính phát tín hiệu trong "
            f"{WB.CFG['buy_lookback']} phiên, giá chưa cao hơn {WB.CFG['buy_max_chase']:.0f}% so với giá phát tín hiệu) · "
            f"*Điểm mua đẹp* (uptrend, giá test EMA20 / MA50 / MA10-20 tuần / đáy nền trong {WB.CFG['support_touch']:.0f}%, "
            f"Vol 5 phiên ≤ {WB.CFG['dry_vol']:.1f} lần MA20 Vol, R:R ≥ {WB.CFG['min_rr']:.0f}; hoặc **bất kỳ mã nào ở nhóm Sắp có điểm mua / Theo dõi thêm** mà giá đã vào vùng mua "
            f"và RSI có phân kỳ ẩn tăng \"Xác nhận tiếp diễn\" thì tự nâng lên *Điểm mua đẹp*. Ngược lại, mã có phân kỳ RSI xấu (giảm) còn hiệu lực ở khung Ngày/Tuần không được nâng, và mã đang là *Điểm mua đẹp* / *Đã có tín hiệu mua* sẽ hạ xuống *Theo dõi điểm mua*).\n"
            "- **Sắp có điểm mua**: *Theo dõi điểm mua* (uptrend, điều chỉnh lành mạnh) · *Gần vùng mua, cần thêm xác nhận* "
            "(sát kháng cự / hỗ trợ, cần 1 phiên bứt phá hoặc đảo chiều) · *Chớm tăng giá* (dòng tiền sớm, chưa bứt nền) · "
            "*Tích lũy / Siết nền giá* (biên độ hẹp, Vol cạn, MA hội tụ).\n"
            "- **Theo dõi thêm**: *Có dấu hiệu cải thiện* (đáy sau cao hơn đáy trước) · *Chờ xác nhận* (mô hình đảo chiều chưa được MA/thanh khoản xác nhận) · "
            "*Chỉ đưa vào khi xu hướng không quá yếu* (điều kiện biên, có dòng tiền hỗ trợ).\n\n"
            "Hệ thống dùng EMA10/EMA20/MA50 ngày + MA10/MA20 tuần, Vol so với MA20 Vol, biên độ nền 5-10 phiên và hỗ trợ/kháng cự gần nhất. "
            "Ngưỡng nằm trong `CFG` của `waiting_buy.py`. Chỉ phục vụ nghiên cứu, không phải khuyến nghị đầu tư.")
    if buy.empty:
        st.info("Hiện chưa có mã nào đạt điều kiện chờ mua.")
        return
    buy = _wb_filters(buy, [s for g_ in WB.BUY_GROUPS for s in WB.STATES_BY_GROUP[g_]])
    focus = st.session_state.pop("wb_focus", None)   # mã vừa bấm "Xem thêm" ở dạng Bảng
    st.session_state.setdefault("wb_view", "Thẻ")
    view = st.segmented_control("Kiểu hiển thị", ["Thẻ", "Bảng"], key="wb_view") or "Thẻ"
    for grp in WB.BUY_GROUPS:
        d = WB.sort_group(buy[buy["Danh sách"] == grp], grp)
        st.divider()
        st.subheader(f"{grp} ({len(d)})")
        st.caption(WB_HELP[grp])
        if d.empty:
            st.caption("Không có mã nào.")
            continue
        if view == "Bảng":
            _sec = lambda c_: ", ".join(g_ for g_ in MEMBER.get(c_, []) if g_ != WL.VN30) or "Khác"
            st.markdown(WB.table_html(d, grp, _sec, _wb_ma_of), unsafe_allow_html=True)
            st.caption("Giá, vùng mua, cắt lỗ, mục tiêu tính theo ATR (đơn vị nghìn đồng), % so với giá vào. "
                       "Chỉ phục vụ nghiên cứu, không phải khuyến nghị đầu tư.")
            continue
        _codes = list(d["Mã"])
        need_all = bool(focus) and focus in _codes and _codes.index(focus) >= WB_PER_GROUP   # mã cần xem nằm ngoài 24 thẻ đầu
        show_all = need_all or (len(d) > WB_PER_GROUP and st.checkbox(f"Hiện tất cả {len(d)} mã", key=f"wb_all_{grp}"))
        cols = st.columns(3)
        for i, (_, r) in enumerate(d.head(len(d) if show_all else WB_PER_GROUP).iterrows()):
            with cols[i % 3]:
                _wb_card(r, grp)
        if len(d) > WB_PER_GROUP and not show_all:
            st.caption(f"Đang hiển thị {WB_PER_GROUP}/{len(d)} mã có thứ tự ưu tiên cao nhất.")
    if focus and view == "Thẻ":
        _wb_scroll_to(focus)


def _buy_now_table(t: pd.DataFrame) -> pd.DataFrame:
    """Mua ngay chỉ là bộ lọc trên bảng Chờ mua; tuyệt đối không tự tính lại vùng mua.
    Giữ nguyên Vùng mua từ/đến, Giá vào, Stop Loss và mục tiêu đã tính bởi waiting_buy.py.
    Chỉ lấy mã có hành động Vào ngay và không có tín hiệu BÁN / CHỐT LỜI."""
    d = t[t["Danh sách"].isin(WB.BUY_GROUPS) & (t["Hành động"] == "Vào ngay") & t["Vùng mua từ"].notna()].copy()
    d = _research_filter(d)
    if "Hành động bán" in d.columns:
        d = d[~d["Hành động bán"].isin(["BÁN", "CHỐT LỜI"])]
    return WB.sort_group(d, WB.G1)


# MIN_T2_WAIT_CONFIRM_V1: shared data cache for TWO pages (one T+2 full market scan).
@st.cache_data(show_spinner="Đang phân loại MUA NGAY / CHỜ MUA T+2 theo EOD...", max_entries=2)
def _t2_opportunities_cached(_daily: pd.DataFrame, _asof, key: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    # Key includes actual latest-bar digest; _daily not hashed to avoid rehashing all OHLCV.
    import min_t2_disk_cache as T2DISK
    prepared = T2DISK.load(_daily, _asof)
    if prepared is None:
        buy, wait = T2BUY.candidates_both(_daily, _asof)
    else:
        buy, wait = prepared
    return _research_filter(buy), _research_filter(wait)


def _t2_opportunity_cards(data: pd.DataFrame, waiting: bool, score_panel=None) -> None:
    """MIN_T2_COMPACT_CARDS_V1: compact presentation only; EOD signals unchanged.

    WAIT prioritizes the nearest unbroken resistance and its R:R; distant TP1
    is only a secondary reference. Detailed notes remain available collapsed.
    BUY uses the same data but emphasizes the actionable stop and target.
    """
    if data.empty:
        return
    key = "t2_wait_show_all" if waiting else "t2_buy_show_all"
    limit = 18
    show_all = len(data) <= limit or st.checkbox(f"Hiện tất cả {len(data)} mã T+2", key=key)
    shown = data if show_all else data.head(limit)
    cols = st.columns(3)
    for i, (_, item) in enumerate(shown.iterrows()):
        with cols[i % 3]:
            with st.container(border=True):
                code = str(item["Mã"])
                if waiting:
                    st.markdown(f"**:orange[{code} · ⏳ CHỜ XÁC NHẬN T+2]**")
                else:
                    st.markdown(f"**:green[{code} · ⚡ MUA NGAY T+2]**")
                st.caption(f"{item['Tín hiệu']} · {item['Tuổi']} · Chỉ Trading T+2, KHÔNG nắm giữ dài hạn")
                price = float(item["Giá EOD"])
                stop = float(item["Cắt lỗ T+2"])
                tp1 = float(item["TP1 T+2"])
                upside = float(item["Dư địa TP1 %"])
                risk = float(item["Rủi ro SL %"])
                rr_tp = float(item["R:R EOD"])
                left, right = st.columns(2)
                left.metric("Giá EOD", f"{price:.2f}")
                if waiting:
                    near = item.get("Cản cần vượt", float("nan"))
                    rr_near = item.get("R:R đến cản", float("nan"))
                    if pd.notna(near):
                        right.metric("Cản cần vượt", f"{float(near):.2f}")
                        if pd.notna(rr_near):
                            gap = (float(near) / price - 1) * 100 if price > 0 else float("nan")
                            st.caption(f"**R:R đến cản: {float(rr_near):.2f}** · Dư địa đến cản: +{gap:.2f}%")
                    else:
                        right.metric("Trạng thái", "Chờ xác nhận")
                    st.markdown("**Điều kiện kích hoạt**")
                    st.caption(str(item.get("Điều kiện kích hoạt", "Chờ tín hiệu xác nhận từ EOD")))
                    st.caption(f"Stoploss T+2 **{stop:.2f}** (−{risk:.1f}%) · TP1 **{tp1:.2f}** (+{upside:.1f}%)")
                    st.caption(f"R:R đến TP1 **{rr_tp:.2f}** (chỉ tham khảo khi chưa vượt cản)")
                else:
                    right.metric("TP1 T+2", f"{tp1:.2f}", f"R:R {rr_tp:.2f}")
                    st.caption(f"Stoploss T+2 **{stop:.2f}** (−{risk:.1f}%) · Dư địa TP1 +{upside:.1f}%")
                tp2 = item.get("TP2 T+2", float("nan"))
                parts = []
                if pd.notna(tp2):
                    parts.append(f"TP2 {float(tp2):.2f}")
                vr = item.get("Vol/TB20 EOD", float("nan"))
                if pd.notna(vr):
                    parts.append(f"Vol/TB20 {float(vr):.2f}x")
                pos = item.get("Position EOD %", float("nan"))
                if pd.notna(pos):
                    parts.append(f"Position {float(pos):.0f}%")
                if parts:
                    st.caption(" · ".join(parts))
                # No repeated lengthy 'Cản gần' warning on the card itself;
                # every original note is preserved, available on demand.
                memo = str(item.get("Ghi chú", "") or "").strip()
                if memo:
                    with st.expander("Chi tiết tín hiệu T+2", expanded=False):
                        st.caption(memo)
                if score_panel is not None:
                    score_panel(code, f"trade_t2_{'wait' if waiting else 'buy'}_{code}")
    if len(data) > len(shown):
        st.caption(f"Đang hiển thị {len(shown)}/{len(data)} mã Trading T+2.")

def page_buy_now():
    st.title("⚡ Mua ngay")
    header()
    _card_view_mode('buy')

    if _MARKET_EOD_STALE:
        st.warning(
            "T\u1ea1m ng\u1eebng t\u00edn hi\u1ec7u mua. "
            "C\u1ea7n c\u1eadp nh\u1eadt EOD phi\u00ean m\u1edbi."
        )
        return
    st.caption("Tín hiệu theo giá EOD cuối phiên, KHÔNG phải báo giá realtime. Gồm mã đã xác nhận mua trong vùng tối ưu, "
               "hoặc mã ngoài vùng tối ưu nhưng TP1 còn ≥10%, R:R tại EOD ≥2,5, rủi ro ≤8%, có xác nhận kỹ thuật ngày/tuần "
               "và đủ thanh khoản. Mã có tín hiệu BÁN / CHỐT LỜI, phân kỳ RSI xấu hoặc cản gần không đạt bị loại. "
               "Giá khớp phiên tiếp theo có thể khác EOD; phải đánh giá lại trước khi mua. Chỉ phục vụ nghiên cứu.")
    st.markdown(f"<style>{WB.card_css(TH.is_dark())}</style>", unsafe_allow_html=True)
    d = _buy_now_table(_wb_table())
    try:
        t2, _t2_pending = _t2_opportunities_cached(frames["D"], latest_date,
                WY_KEY + "|" + E.ENGINE_VERSION + "|t2opportunities2-fund-exclude-v1")
    except Exception as _t2_error:
        st.warning("Bộ lọc MUA NGAY Trading T+2 chưa khả dụng: " + type(_t2_error).__name__)
        t2 = pd.DataFrame(columns=T2BUY.COLUMNS)
    t2 = t2.copy()
    t2["Nhóm"] = t2["Mã"].map(lambda c_: ", ".join(MEMBER.get(str(c_), [])) or "Khác")
    m = st.columns(4)
    _eod = d["Vào theo EOD"].fillna(False).astype(bool) if "Vào theo EOD" in d else pd.Series(False, index=d.index)
    m[0].metric("MÃ CÓ THỂ VÀO NGAY", f"{len(set(d['Mã']) | set(t2['Mã']))} mã")
    m[1].metric("MUA THEO VÙNG", f"{int((~_eod).sum())} mã")
    m[2].metric("MUA THEO GIÁ EOD", f"{int(_eod.sum())} mã")
    m[3].metric("CHỈ TRADING T+2", f"{len(t2)} mã")
    if d.empty and t2.empty:
        st.info("Hiện chưa có mã nào ở trạng thái Mua ngay. Xem mục **Chờ mua** để theo dõi các mã sắp có điểm mua.")
        return
    f1, f2 = st.columns([1.2, 3])
    q = f1.text_input("Tìm mã", "", key="bn_q", placeholder="🔍 Tìm mã...").upper().strip()
    inds = f2.multiselect("Nhóm ngành", sorted({x.strip() for t_ in list(d["Nhóm"]) + list(t2["Nhóm"]) for x in str(t_).split(",") if x.strip()}),
                          key="bn_ind", placeholder="Tất cả nhóm")
    if q:
        d = d[d["Mã"].astype(str).str.contains(q, regex=False)]
        t2 = t2[t2["Mã"].astype(str).str.contains(q, regex=False)]
    if inds:
        d = d[d["Nhóm"].apply(lambda t_: any(i in [x.strip() for x in str(t_).split(",")] for i in inds))]
        t2 = t2[t2["Nhóm"].apply(lambda t_: any(i in [x.strip() for x in str(t_).split(",")] for i in inds))]
    if d.empty and t2.empty:
        st.info("Không có mã nào phù hợp bộ lọc.")
        return
    # Only EOD-confirmed T+2 buys remain here; blocked nearby resistance moves to CHỜ MUA.
    if not t2.empty:
        st.subheader(f"⚡ MUA NGAY · CHỈ TRADING T+2 ({len(t2)} mã)")
        st.caption("KHÔNG nắm giữ dài hạn. Dùng stoploss/TP động/R:R riêng của Trading T+2. "
                   "Không có kháng cự kỹ thuật chưa vượt trong vùng 3% tại EOD. "
                   "Giá khớp phiên tiếp theo có thể khác EOD.")
        _t2_opportunity_cards(t2, waiting=False, score_panel=_trade_score_panel)
    if d.empty:
        return
    show_all = len(d) > WB_PER_GROUP and st.checkbox(f"Hiện tất cả {len(d)} mã", key="bn_all")
    cols = st.columns(3)
    for i, (_, r) in enumerate(d.head(len(d) if show_all else WB_PER_GROUP).iterrows()):
        with cols[i % 3]:
            if r["Trạng thái"] in (WB.BUY_SIGNAL, WB.GOOD_ENTRY) or bool(r.get("Vào theo EOD", False)):  # nhãn trên thẻ Mua ngay: "MUA"
                r = r.copy()
                r["Trạng thái"] = "MUA"
            _wb_card(r, str(r["Danh sách"]), opportunity_kind="buy")
    if len(d) > WB_PER_GROUP and not show_all:
        st.caption(f"Đang hiển thị {WB_PER_GROUP}/{len(d)} mã có thứ tự ưu tiên cao nhất.")
    _rt_focus_scroll()


def page_sector_ranking(mode: str = "rank"):
    """Ngành > Xếp hạng cổ phiếu (mode="rank"): bảng xếp hạng cơ bản ngành, bảng RS kèm P/E, P/B, ROE, bốn góc nhìn dạng thẻ MUA / CHỜ MUA.
    Ngành > Vị thế cổ phiếu ngành (mode="profit"): doanh thu và lợi nhuận của các cổ phiếu trong ngành."""
    header()
    st.markdown(f"<style>{WB.card_css(TH.is_dark())}</style>", unsafe_allow_html=True)
    t = _wb_table()
    _now = set(_buy_now_table(t)["Mã"])      # cùng quy tắc nhãn MUA như mục Mua ngay
    _, fund_map = _wb_meta_maps(WY_KEY)

    def _card(r, ctx_html, vi):
        r = r.copy()
        if r["Mã"] in _now and r["Trạng thái"] in (WB.BUY_SIGNAL, WB.GOOD_ENTRY):
            r["Trạng thái"] = "MUA"
        code = str(r["Mã"])
        with st.container(key=f"wbcard-sr{vi}-{code}"):
            div_html = DV.html(divergence_cached(frames, code, DATA_KEY + "|" + E.ENGINE_VERSION + "|dv1"))
            st.markdown(WB.card_html(r, str(r["Danh sách"]), _wb_meta(code), div_html, _ma_summary_html(code),
                                     _wy_note(code), _lean_html(code), _min_trading(), ctx_html, _action_html(code)), unsafe_allow_html=True)
            if st.button("📊 Xem biểu đồ", key=f"sr_chart_{vi}_{code}", use_container_width=True):
                st.session_state["selected_code"] = code
                for _k in ("mtf_code", "tab_code"):
                    st.session_state[_k] = code
                NAV.goto("Cổ phiếu", "Biểu đồ")

    SR.render(raw, DATA_KEY, res_df, t, WL.GROUPS, fund_map, _card, mkt, mode=mode)
    if mode == "rank":
        XH.render_section(st.session_state.get("sr_sector"), frames["D"], latest_date)   # bảng xếp hạng cơ bản của ngành đang chọn (Ngân hàng, Hàng công nghiệp...), nếu có số liệu


def _wl_card(r, u, ver):
    """Thẻ Watchlist: cùng thẻ với mục Chờ mua (+ khối Vị thế của tôi, nút Xem biểu đồ / Bỏ theo dõi)."""
    code = str(r["Mã"])
    with st.container(key=f"wbcard-wl-{code}"):          # tiền tố wbcard- để ăn CSS thẻ của waiting_buy
        div_html = DV.html(divergence_cached(frames, code, DATA_KEY + "|" + E.ENGINE_VERSION + "|dv1"))
        st.markdown(_opportunity_card_html(WB.card_html(r, str(r["Danh sách"]), _wb_meta(code), div_html, _ma_summary_html(code), _wy_note(code), _lean_html(code), _min_trading(), "", _action_html(code, card_view=True), opportunity_kind="watch", compact=_compact_cards())), unsafe_allow_html=True)
        pos = MW.position_html(u, r["Giá"])
        if pos:
            st.markdown(pos, unsafe_allow_html=True)
        _opportunity_score_panel(code, f"opp_watch_{code}")
        b1, b2 = st.columns([3, 2])
        if b1.button("📊 Xem biểu đồ", key=f"wl_chart_{code}", use_container_width=True):
            st.session_state["selected_code"] = code
            for _k in ("mtf_code", "tab_code"):
                st.session_state[_k] = code
            NAV.goto("Cổ phiếu", "Biểu đồ")
        if b2.button("🗑 Bỏ theo dõi", key=f"wl_rm_{code}", use_container_width=True):
            MW.remove_code(code)
            st.session_state["wl_ver"] = ver + 1
            st.rerun()


def page_watchlist():
    st.title("⭐ Watchlist")
    header()
    _card_view_mode('watch')
    st.markdown(f"<style>{WB.card_css(TH.is_dark())}</style>", unsafe_allow_html=True)

    def _open_chart(code: str):
        st.session_state["selected_code"] = code
        for _k in ("mtf_code", "tab_code"):
            st.session_state[_k] = code
        NAV.goto("Cổ phiếu", "Biểu đồ")

    # MIN_WATCHLIST_T2_TABLE_V1: read-only Watchlist grid, exact EOD/T+2 source.
    MW.render(_wb_table(), res_df, _open_chart, _wl_card, daily=frames["D"], asof=latest_date, eod_key=DATA_KEY)
    _rt_focus_scroll()


def page_vip_picks():
    st.title("🔥 Khuyến nghị khách hàng")
    header()

    def _open_filter():
        NAV.goto("Bộ lọc & Backtest", "Lọc tất cả CP")

    def _meta(code: str):
        m = _wb_meta(code)
        sec = str(m.get("Ngành", ""))
        return m.get("Tên", ""), ("" if sec.startswith("Khác") else sec.split(",")[0].strip())

    cap_map, fund_map = _wb_meta_maps(WY_KEY)
    VP.render(res_df, frames["D"], _wb_table(), fund_map, _meta, _action_ctx, _open_chart_of, _open_filter)


def page_my_portfolio():
    st.title("💼 Cổ phiếu của tôi")
    header()

    def _open_chart(code: str):
        st.session_state["selected_code"] = code
        for _k in ("mtf_code", "tab_code"):
            st.session_state[_k] = code
        NAV.goto("Cổ phiếu", "Biểu đồ")

    cap_map, fund_map = _wb_meta_maps(WY_KEY)
    MP.render(_wb_table(), res_df, _open_chart, latest_date, fund_map=fund_map, frames_d=frames["D"], ctx_fn=_action_ctx)


def page_realtime_filter():
    """Bộ lọc Realtime: chọn ngành / mã -> sơ đồ tư duy: mã đang nằm ở mục nào, ý chính của mục, và nhánh cơ bản."""
    st.title("🧭 Bộ lọc Realtime")
    header()
    t = _wb_table()
    cap_map, fund_map = _wb_meta_maps(WY_KEY)
    now = set(_buy_now_table(t)["Mã"])
    vol = res_df.set_index("Mã")["Vol/Avg10"] if "Vol/Avg10" in res_df.columns else None
    try:
        _wl_df = MW.load()
        wl = set(_wl_df["Mã"].astype(str).str.upper())
        wl_pos = _wl_df.set_index("Mã").to_dict("index")
    except Exception:
        wl, wl_pos = set(), {}

    def _open_chart(code: str):
        st.session_state["selected_code"] = code
        for _k in ("mtf_code", "tab_code"):
            st.session_state[_k] = code
        NAV.goto("Cổ phiếu", "Biểu đồ")

    def _mtf(code: str):
        try:
            A = {t_: analyze_cached(frames, code, t_, DATA_KEY) for t_ in ("M", "W", "D")}
            return E.mtf_conclusion(A), A
        except Exception:
            return None, None

    SM.render(t, cap_map, fund_map, now, wl, vol, _open_chart, _mtf, lambda c_: WY_TABLE.get(str(c_)), wl_pos, _action_html,
              {str(r_["Mã"]): r_["Nguồn cạn cung"] for _, r_ in _dry_table().iterrows()})


def _move_page(kind: str):
    """Tăng mạnh / Giảm mạnh. Hai chế độ: biến động trong phiên cuối, hoặc so với đáy (tăng) / đỉnh (giảm) trong 120 phiên."""
    up = kind == "surge"
    st.title("🚀 Tăng mạnh" if up else "💥 Giảm mạnh")
    header()
    _card_view_mode(kind)
    lbl_ses = "Tăng trong phiên" if up else "Giảm trong phiên"
    lbl_leg = "Tăng từ đáy" if up else "Giảm từ đỉnh"
    st.session_state.setdefault(f"mv_mode_{kind}", lbl_ses)
    mode = st.segmented_control("Chế độ", [lbl_ses, lbl_leg], key=f"mv_mode_{kind}",
                                label_visibility="collapsed") or lbl_ses
    by_leg = mode == lbl_leg
    if by_leg:
        st.caption(("Các mã đã **tăng mạnh từ đáy** thấp nhất 120 phiên tới giá hiện tại, xếp theo % tăng giảm dần. "
                    "Đã chạy xa nên **không mua đuổi**: chờ nhịp lùi về hỗ trợ, hoặc xem trạng thái ở mục **Chờ mua** / **Bán / Chốt lời**. "
                    if up else
                    "Các mã đã **giảm mạnh từ đỉnh** cao nhất 120 phiên tới giá hiện tại, xếp theo % giảm sâu nhất trước. "
                    "Chưa nên bắt đáy sớm: chờ giá dừng giảm và lấy lại hỗ trợ; mã có dấu hiệu tích lũy nằm ở mục **Đang phục hồi**. ")
                   + "Chỉ phục vụ nghiên cứu, không phải khuyến nghị đầu tư.")
    else:
        st.caption(("Các mã **tăng mạnh** ở phiên cuối, xếp theo % tăng giảm dần. " if up else
                    "Các mã **giảm mạnh** ở phiên cuối, xếp theo % giảm sâu nhất trước. ") +
                   "Nên kết hợp với khối lượng và trạng thái ở mục **Chờ mua**; chỉ phục vụ nghiên cứu, không phải khuyến nghị đầu tư.")
    t = _wb_table().copy()
    col = ("Tăng từ đáy hiện tại %" if up else "Giảm từ đỉnh %") if by_leg else "Chg %"
    t = t[t[col].notna()]
    vol = res_df.set_index("Mã")["Vol/Avg10"] if "Vol/Avg10" in res_df.columns else None
    t["Vol/Avg10"] = t["Mã"].map(vol) if vol is not None else np.nan
    c1, c2, c3 = st.columns([1.6, 1.2, 3])
    if by_leg:
        _def, _lo, _hi, _step = (30, 15, 100, 5) if up else (20, 10, 80, 5)
        _opts = [20, 30, 50] if up else [15, 20, 30]
        _k = f"mv_thr_leg_{kind}"
        st.session_state.setdefault(_k, _def)
        qc = st.columns(len(_opts) + 1)
        qc[0].caption("Chọn nhanh")
        for qcol, o in zip(qc[1:], _opts):
            if qcol.button(f"{o}%", key=f"mv_q_{kind}_{o}", use_container_width=True):
                st.session_state[_k] = o
        thr = c1.slider("Ngưỡng %", _lo, _hi, step=_step, key=_k)
    else:
        thr = c1.slider("Ngưỡng % thay đổi giá", 1.0, 15.0, 4.0, 0.5, key=f"mv_thr_{kind}")
    vmin = c2.selectbox("Khối lượng", ["Tất cả", "≥ 1.0× TB10", "≥ 1.5× TB10", "≥ 2.0× TB10"],
                        index=0 if by_leg else 1, key=f"mv_vol_{kind}_{int(by_leg)}")
    d = t[t[col] >= thr] if (up or by_leg) else t[t[col] <= -thr]
    if vmin != "Tất cả":
        d = d[d["Vol/Avg10"] >= float(vmin.split("≥ ")[1].split("×")[0])]
    inds = c3.multiselect("Nhóm ngành", sorted({x.strip() for t_ in d["Nhóm"] for x in str(t_).split(",") if x.strip()}),
                          key=f"mv_ind_{kind}", placeholder="Tất cả nhóm")
    q = st.text_input("Tìm mã", "", key=f"mv_q_{kind}", placeholder="🔍 Tìm mã...").upper().strip()
    if q:
        d = d[d["Mã"].astype(str).str.contains(q, regex=False)]
    if inds:
        d = d[d["Nhóm"].apply(lambda t_: any(i in [x.strip() for x in str(t_).split(",")] for i in inds))]
    d = d.sort_values(col, ascending=(not up and not by_leg))
    if by_leg and not up:
        d = d.sort_values(col, ascending=False)
    st.metric("Tổng số mã", len(d))
    if d.empty:
        st.info("Không có mã nào đạt ngưỡng.")
        return
    _, _fm = _wb_meta_maps(WY_KEY)
    _ma = {c_: _wb_ma_of(c_) for c_ in d["Mã"]}
    d = d.assign(**{"MA20": d["Mã"].map(lambda c_: _ma[c_].get(20, (None, None))[0]),
                    "MA20 %": d["Mã"].map(lambda c_: _ma[c_].get(20, (None, None))[1]),
                    "MA50": d["Mã"].map(lambda c_: _ma[c_].get(50, (None, None))[0]),
                    "MA50 %": d["Mã"].map(lambda c_: _ma[c_].get(50, (None, None))[1])})

    def _why(r):
        v = r.get("Vol/Avg10")
        vt = f", khối lượng {float(v):.1f} lần trung bình 10 phiên" if pd.notna(v) else ""
        if by_leg:
            head = (f'Giá hiện tại đã tăng {float(r[col]):.0f}% so với đáy 120 phiên' if up
                    else f'Giá hiện tại đã giảm {float(r[col]):.0f}% so với đỉnh 120 phiên')
            return f'{head}; phiên gần nhất {float(r["Chg %"]):+.2f}%{vt}. Trạng thái hiện tại: {r["Danh sách"]}' if pd.notna(r["Chg %"]) \
                else f'{head}{vt}. Trạng thái hiện tại: {r["Danh sách"]}'
        return f'{"Tăng" if up else "Giảm"} {abs(float(r["Chg %"])):.2f}% trong phiên gần nhất{vt}. Trạng thái hiện tại: {r["Danh sách"]}'
    d = d.assign(**{"Lý do": d.apply(_why, axis=1)})
    st.markdown(f"<style>{WB.card_css(TH.is_dark())}</style>", unsafe_allow_html=True)
    shown = _tone_limit(d, f"mv_{kind}_{int(by_leg)}")
    _sc = set(shown["Mã"].astype(str))
    _chips = ", ".join(_chip(c_, "var(--green)" if up else "var(--red)", _sc) for c_ in d["Mã"])
    if not up:      # Giảm mạnh: chia danh sách theo cấu trúc Wyckoff (khung Ngày), bấm mã cuộn xuống thẻ bên dưới
        _chips = sell_card.chips_by_structure(list(d["Mã"]), WY_TABLE, "var(--red)", linked=_sc)
        _sub = (f'Danh sách tổng hợp ({len(d)} mã) · chia theo cấu trúc Wyckoff khung Ngày: Tích lũy, Đi ngang, Phân phối, Chưa rõ cấu trúc. '
                'Bấm vào mã để xuống thẻ bên dưới')
    else:
        _sub = f'Danh sách tổng hợp ({len(d)} mã)'
    st.markdown(_chip_box(_sub, _chips), unsafe_allow_html=True)
    _tone_grid(shown, len(d), kind, f"mv_{kind}")
    _sell_jump_js()
    _rt_focus_scroll()
    with st.expander("Xem dạng bảng"):
        st.dataframe(d[["Mã", "Giá", "Chg %", col, "Vol/Avg10", "Score", "RS20", "Nhóm", "Danh sách"]].loc[:, lambda x: ~x.columns.duplicated()]
                     .reset_index(drop=True), hide_index=True,
                     column_config={"Giá": st.column_config.NumberColumn(format="%.2f"),
                                    "Chg %": st.column_config.NumberColumn(format="%.2f"),
                                    col: st.column_config.NumberColumn(format="%.1f"),
                                    "Vol/Avg10": st.column_config.NumberColumn("Vol / TB10", format="%.2f"),
                                    "Score": st.column_config.NumberColumn(format="%.1f"),
                                    "RS20": st.column_config.NumberColumn("RS vs VNI", format="%.2f")},
                     **_STRETCH_DF)


def page_surge():
    _move_page("surge")


def page_plunge():
    _move_page("plunge")


def _dry_table() -> pd.DataFrame:
    """Bảng Cạn cung (dry_supply.py): gộp mọi mục đang nói mã cạn cung; dùng chung cho trang Cạn cung và Bộ lọc Realtime."""
    t = _wb_table()
    now = set(_buy_now_table(t)["Mã"])
    return DS.build(res_df, t, WY_TABLE, df, now)


def _lean_of(codes) -> dict:
    """{mã: +1 / -1 / 0}: dự báo nghiêng tăng / giảm của biểu đồ khung Ngày (cùng phép tính với _lean_html)."""
    out = {}
    for c_ in codes:
        try:
            a = analyze_cached(frames, str(c_), "D", DATA_KEY)
            out[str(c_)] = int(a.get("dir", 0)) if a.get("enough") else 0
        except Exception:
            out[str(c_)] = 0
    return out


def page_dry_supply():
    st.title("🧊 Cạn cung")
    header()
    _card_view_mode('dry')
    st.caption("Các mã mà **bất kỳ mục nào của app** đang ghi là cạn cung / khối lượng cạn, gộp vào một danh sách: cờ **Cạn cung** ở Lọc tất cả CP, "
               "trạng thái **Điểm mua đẹp** và **Tích lũy / Siết nền giá** ở Chờ mua / Mua ngay, và sự kiện **Spring / Test / LPS volume thấp** của Wyckoff (tích lũy Pha C/D). "
               "Mã được nhiều nguồn cùng báo xếp trước. Cạn cung chỉ cho biết lực bán đã yếu, chưa phải tín hiệu mua: xem vùng mua và cắt lỗ ở mục **Chờ mua**. "
               "Chỉ phục vụ nghiên cứu, không phải khuyến nghị đầu tư.")
    st.markdown(f"<style>{WB.card_css(TH.is_dark())}</style>", unsafe_allow_html=True)
    d = _dry_table()
    m = st.columns(5)
    m[0].metric("Tổng số mã", len(d))
    for col, src in zip(m[1:], DS.SOURCES):
        col.metric(src, int(d["Nguồn cạn cung"].map(lambda L, s=src: s in L).sum()) if not d.empty else 0, help=DS.SRC_HELP[src])
    if d.empty:
        st.info("Hiện chưa có mã nào cạn cung.")
        return
    d = _tone_filters(d, "dry")
    srcs = st.multiselect("Nguồn", list(DS.SOURCES), key="dry_src", placeholder="Tất cả nguồn")
    if srcs:
        d = d[d["Nguồn cạn cung"].apply(lambda L: any(s in L for s in srcs))]
    if d.empty:
        st.info("Không có mã nào phù hợp bộ lọc.")
        return
    shown = _tone_limit(d, "dry")
    _sc = set(shown["Mã"].astype(str))
    _dry_lean = _lean_of(d["Mã"])
    _dry_colors = {1: "var(--green)", -1: "var(--red)", 0: "var(--muted)"}
    st.markdown(_chip_box(f"Danh sách tổng hợp ({len(d)} mã) · chia theo dự báo nghiêng tăng / nghiêng giảm (khung Ngày) · bấm vào mã để xuống thẻ bên dưới",
                          DS.chips_html(d, lambda c_: _chip(c_, _dry_colors.get(_dry_lean.get(str(c_), 0), "var(--muted)"), _sc), _dry_lean)), unsafe_allow_html=True)
    _tone_grid(shown, len(d), "dry", "dry")
    _sell_jump_js()
    _rt_focus_scroll()
    with st.expander("Xem dạng bảng"):
        st.dataframe(d.assign(**{"Nguồn": d["Nguồn cạn cung"].map(" · ".join)})[["Mã", "Giá", "Chg %", "Vol / MA20 Vol", "Số nguồn", "Nguồn", "Score", "RS20", "Nhóm", "Danh sách"]]
                     .reset_index(drop=True), hide_index=True,
                     column_config={"Giá": st.column_config.NumberColumn(format="%.2f"),
                                    "Chg %": st.column_config.NumberColumn(format="%.2f"),
                                    "Vol / MA20 Vol": st.column_config.NumberColumn(format="%.2f"),
                                    "Score": st.column_config.NumberColumn(format="%.1f"),
                                    "RS20": st.column_config.NumberColumn("RS vs VNI", format="%.2f")},
                     **_STRETCH_DF)


def page_recovering():
    st.title("🌱 Đang phục hồi")
    header()
    _card_view_mode('recover')
    st.caption("Các mã KHÔNG nằm trong **Chờ mua**: đang hồi phục hoặc có dấu hiệu tích lũy sau nhịp giảm. "
               "Chỉ chuyển sang tab Chờ mua khi vượt MA50 / kháng cự (xác nhận xu hướng). "
               "Mã có thêm tín hiệu **BÁN / CHỐT LỜI** vẫn hiện ở đây và đồng thời ở mục **Bán / Chốt lời**.")
    t = _wb_table()
    d = t[t["Danh sách"] == WB.L_RECOVER].sort_values("Score", ascending=False)
    st.metric("Tổng số mã", len(d))
    if d.empty:
        st.info("Không có mã nào.")
        return
    _, _fm = _wb_meta_maps(WY_KEY)
    _ma = {c_: _wb_ma_of(c_) for c_ in d["Mã"]}
    d = d.assign(**{"MA20": d["Mã"].map(lambda c_: _ma[c_].get(20, (None, None))[0]),
                    "MA20 %": d["Mã"].map(lambda c_: _ma[c_].get(20, (None, None))[1]),
                    "MA50": d["Mã"].map(lambda c_: _ma[c_].get(50, (None, None))[0]),
                    "MA50 %": d["Mã"].map(lambda c_: _ma[c_].get(50, (None, None))[1])})
    st.markdown(f"<style>{WB.card_css(TH.is_dark())}</style>", unsafe_allow_html=True)      # CSS thẻ (wb-*)
    d = _tone_filters(d, "rc")
    if d.empty:
        st.info("Không có mã nào phù hợp bộ lọc.")
        return
    shown = _tone_limit(d, "rc")
    _tone_grid(shown, len(d), "recover", "rc")
    _rt_focus_scroll()
    with st.expander("Xem dạng bảng"):
        st.dataframe(d[["Mã", "Giá", "MA20", "MA50", "Score", "RS20", "Nhóm", "Lý do"]].reset_index(drop=True), hide_index=True,
                     column_config={"Giá": st.column_config.NumberColumn(format="%.2f"),
                                    "MA20": st.column_config.NumberColumn(format="%.2f"),
                                    "MA50": st.column_config.NumberColumn(format="%.2f"),
                                    "Score": st.column_config.NumberColumn(format="%.1f"),
                                    "RS20": st.column_config.NumberColumn("RS vs VNI", format="%.2f")},
                     **_STRETCH_DF)


def page_alert_lists():
    # MIN_ALERT_CLARITY_V2: title clarifies stock-level monitoring; classification unchanged.
    st.title("⚠️ Cảnh báo xu hướng cổ phiếu")
    header()
    _card_view_mode('alert')
    st.caption("Các mã KHÔNG nằm trong **Chờ mua**: xu hướng suy yếu, tăng quá đà. Mã đang phục hồi có mục riêng **Đang phục hồi**. "
               "Mã có thêm tín hiệu **BÁN / CHỐT LỜI** vẫn hiện ở đây và đồng thời ở mục **Bán / Chốt lời**.")
    t_all = t = _wb_table()      # một mã có thể nằm ở nhiều mục: mã có tín hiệu BÁN / CHỐT LỜI vẫn hiện ở đây nếu Danh sách của nó là cảnh báo
    lists = [(WB.L_RISK, "Xu hướng suy yếu", "Xu hướng suy yếu, chưa có tín hiệu bán: không mua mới, theo dõi sát."),
             (WB.L_OVERBOUGHT, "Tăng quá đà", "Cảnh báo không mua đuổi (Overbought).")]
    st.markdown(f"<style>{WB.card_css(TH.is_dark())}</style>", unsafe_allow_html=True)
    _TONE_OF = {WB.L_RISK: "risk", WB.L_OVERBOUGHT: "over"}
    _CHIP_COL = {WB.L_RISK: "var(--txt2)", WB.L_OVERBOUGHT: "#F5B942"}
    for tab, (key, title, note) in zip(st.tabs([f"{ttl} ({int((t['Danh sách'] == k).sum())})" for k, ttl, _ in lists]), lists):
        with tab:
            st.caption(note)
            d = t[t["Danh sách"] == key].sort_values("Score", ascending=False)
            if d.empty:
                st.info("Không có mã nào.")
                continue
            d = _tone_filters(d, f"alert_{key}")      # bộ lọc nằm ngay trên Danh sách tổng hợp (mỗi tab có bộ lọc riêng)
            if d.empty:
                st.info("Không có mã nào khớp bộ lọc.")
                continue
            shown = _tone_limit(d, f"alert_{key}")
            _sc = set(shown["Mã"].astype(str))
            _chips = ", ".join(_chip(c_, _CHIP_COL[key], _sc) for c_ in d["Mã"])
            st.markdown(_chip_box(f"Danh sách tổng hợp ({len(d)} mã)", _chips), unsafe_allow_html=True)
            _tone_grid(shown, len(d), _TONE_OF[key], f"alert_{key}")
            _sell_jump_js()
            with st.expander("Xem dạng bảng"):
                st.dataframe(d[["Mã", "Giá", "Score", "RS20", "Nhóm", "Lý do"]].reset_index(drop=True), hide_index=True,
                             column_config={"Giá": st.column_config.NumberColumn(format="%.2f"),
                                            "Score": st.column_config.NumberColumn(format="%.1f"),
                                            "RS20": st.column_config.NumberColumn("RS vs VNI", format="%.2f")},
                             **_STRETCH_DF)
    _rt_focus_scroll()
    st.caption(f"{int((t_all['Danh sách'] == WB.L_NONE).sum())} mã thuộc nhóm “Không có điểm mua / Bắt buộc đứng ngoài” đã bị loại khỏi mọi danh sách cơ hội.")


def _sell_jump_js():
    """Bấm mã ở Danh sách tổng hợp -> cuộn mượt tới thẻ của mã đó và viền sáng 2 giây (không tải lại trang)."""
    import streamlit.components.v1 as components
    components.html("""<script>
const d=window.parent.document;
if(!d.__scJump2){d.__scJump2=true;
 d.addEventListener('click',function(e){
  const a=e.target.closest&&e.target.closest('a.sc-jump');if(!a)return;
  e.preventDefault();
  const code=a.dataset.code;
  const el=[...d.querySelectorAll('[class*="st-key-wbcard-"]')].find(x=>[...x.classList].some(c=>c.startsWith('st-key-wbcard-')&&c.endsWith('-'+code)));
  if(!el)return;
  el.scrollIntoView({behavior:'smooth',block:'center'});
  el.classList.add('wb-focus');setTimeout(()=>el.classList.remove('wb-focus'),2000);
 });}
</script>""", height=0)


def page_sell_list():
    st.title("🔴 Bán / Chốt lời")
    header()
    _card_view_mode('sell')
    st.caption("Các mã đang có tín hiệu **BÁN** hoặc **CHỐT LỜI** theo nến cuối phiên mới nhất. "
               "**CHỐT LỜI**: đã có lãi lớn từ đáy (từ 20%), giá còn trên MA50 nhưng đà đang yếu đi hoặc đã tăng từ 50% từ đáy. "
               "**BÁN**: có tín hiệu bán và xu hướng đã yếu (dưới MA50, nến xả mạnh, rơi nhanh). "
               "Mã đã giảm từ 20% so với đỉnh không nằm ở đây vì bán lúc này đã quá muộn.")
    t = _wb_table()
    if "Hành động bán" not in t.columns:
        st.info("Chưa có dữ liệu tín hiệu bán. Hãy tải lại trang.")
        return
    d = t[t["Hành động bán"].isin(["BÁN", "CHỐT LỜI"])]
    n_sell, n_tp = int((d["Hành động bán"] == "BÁN").sum()), int((d["Hành động bán"] == "CHỐT LỜI").sum())
    st.markdown(   # flex 1 hàng ngang, không bị Streamlit xếp chồng trên điện thoại (st.columns tự xuống dòng ở màn hẹp)
        "<style>.sell-m{display:flex;flex-wrap:nowrap;gap:10px;margin:4px 0 12px}"
        ".sell-m>div{flex:1 1 0;min-width:0}"
        ".sell-m .k{font-size:13px;color:var(--muted);white-space:nowrap}"
        ".sell-m .v{font-size:clamp(24px,7vw,36px);font-weight:400;line-height:1.2;color:var(--txt2)}</style>"
        f'<div class="sell-m"><div><div class="k">Tổng số mã</div><div class="v">{len(d)}</div></div>'
        f'<div><div class="k">BÁN</div><div class="v">{n_sell}</div></div>'
        f'<div><div class="k">CHỐT LỜI</div><div class="v">{n_tp}</div></div></div>', unsafe_allow_html=True)
    pick = st.segmented_control("Lọc", ["Tất cả", "BÁN", "CHỐT LỜI"], default="Tất cả", key="sell_list_filter",
                                label_visibility="collapsed") or "Tất cả"
    if pick != "Tất cả":
        d = d[d["Hành động bán"] == pick]
    f1, f2 = st.columns([1.2, 3])
    q = f1.text_input("Tìm mã", "", key="sell_q", placeholder="🔍 Tìm mã...").upper().strip()
    inds = f2.multiselect("Nhóm ngành", sorted({x.strip() for t_ in d["Nhóm"] for x in str(t_).split(",") if x.strip()}),
                          key="sell_ind", placeholder="Tất cả nhóm")
    if q:
        d = d[d["Mã"].astype(str).str.contains(q, regex=False)]
    if inds:
        d = d[d["Nhóm"].apply(lambda t_: any(i in [x.strip() for x in str(t_).split(",")] for i in inds))]
    if d.empty:
        st.info("Không có mã nào.")
        return
    d = (d.assign(_o=d["Hành động bán"].map({"BÁN": 0, "CHỐT LỜI": 1})).sort_values(["_o", "Score"], ascending=[True, False])
          .drop(columns="_o"))
    st.markdown(f"<style>{WB.card_css(TH.is_dark())}</style>", unsafe_allow_html=True)
    shown = _tone_limit(d, "sell")
    _sc = set(shown["Mã"].astype(str))
    _chips = ", ".join(_chip(c_, "var(--red)" if a_ == "BÁN" else "#F5B942", _sc) for c_, a_ in zip(d["Mã"], d["Hành động bán"]))
    st.markdown(_chip_box('Danh sách tổng hợp ({} mã) · <span style="color:var(--red)">BÁN</span> · '
                          '<span style="color:#F5B942">CHỐT LỜI</span>'.format(len(d)), _chips), unsafe_allow_html=True)
    _tone_grid(shown, len(d), "sell", "sell")
    _sell_jump_js()
    _rt_focus_scroll()
    with st.expander("Xem dạng bảng"):
        st.dataframe(d[["Mã", "Hành động bán", "Giá", "Chg %", "Score", "RS20", "Nhóm", "Lý do"]].rename(columns={"Hành động bán": "Tín hiệu"})
                     .reset_index(drop=True), hide_index=True,
                     column_config={"Giá": st.column_config.NumberColumn(format="%.2f"),
                                    "Chg %": st.column_config.NumberColumn(format="%.2f"),
                                    "Score": st.column_config.NumberColumn(format="%.1f"),
                                    "RS20": st.column_config.NumberColumn("RS vs VNI", format="%.2f")},
                     **_STRETCH_DF)


# ------------------------------------------------------------------ HTML CARDS
def fp(x):
    """Giá giao dịch hiển thị 1 chữ số thập phân; không đổi giá trị tính toán."""
    try:
        value = round(float(x), 1)
        return f"{value:,.1f}"
    except (TypeError, ValueError):
        return "—"


def card(title, inner):
    return f'<div class="card"><div class="ct">{title}</div>{inner}</div>'


def row(label, value):
    return f'<div class="row"><span>{label}</span><b>{value}</b></div>'


def tag(text, kind):
    return f'<span class="tag tag-{kind}">{text}</span>'


def dir_kind(d):
    return "green" if d > 0 else "red" if d < 0 else "gray"


def _mtf_price_html(price, chg, code="") -> str:
    if PC.number(price) is None:
        return ""
    x = PC.display(code, price, chg)
    return (f'<div class="mtf-px" style="color:{_min_price_text_color(x)}"><b>{float(price):,.2f}</b>'
            + (f"<span>{x.change_text}</span>" if x.change_text else "") + "</div>")



def _technical_horizon_html(A, show_frames=True, show_ma=True):
    """Source-shared MA states plus existing engine D/W/M directions; display only.

    MA = ma_structure_view.trend_state (daily), D/W/M = engine scores.
    No change to mtf_conclusion, screening, backtesting, or trading decisions.
    """
    d = (A.get("D") or {}).get("g") if isinstance(A, dict) else None
    row_ = d.iloc[-1] if d is not None and not getattr(d, "empty", True) else {}
    names = ("Ngắn hạn", "Trung hạn", "Dài hạn")
    ma_states = [(name, MAV.trend_state(row_, name)) for name in names]

    def _group(items):
        parts = []
        for label_, value_ in items:
            val_ = str(value_)
            col_ = ("#43d6a1" if val_ in ("TĂNG", "Nghiêng tăng") else
                    "#f38a96" if val_ in ("GIẢM", "Nghiêng giảm") else "#dfba76")
            parts.append("<div style='min-width:0;border:1px solid #29384d;border-radius:8px;"
                         "padding:7px 4px;text-align:center'>"
                         f"<div style='font-size:10px;color:#8fa1b8'>{htmllib.escape(label_)}</div>"
                         f"<div style='font-size:11px;font-weight:750;color:{col_};margin-top:4px;"
                         f"overflow-wrap:anywhere'>{htmllib.escape(val_)}</div></div>")
        return ("<div style='display:grid;grid-template-columns:repeat(3,minmax(0,1fr));"
                "gap:6px;margin:7px 0'>" + "".join(parts) + "</div>")

    out_ = ["<div style='font-size:12px;color:#c7d4e5;font-weight:800;"
            "margin-top:10px'>CẤU TRÚC MA · NẾN NGÀY</div>", _group(ma_states)]
    if not show_ma:
        out_ = []
    if show_frames:
        directions_ = []
        for tf_, label_ in (("D", "Ngày (D)"), ("W", "Tuần (W)"), ("M", "Tháng (M)")):
            a_ = (A.get(tf_) or {}) if isinstance(A, dict) else {}
            direction_ = a_.get("dir")
            value_ = ("Nghiêng tăng" if direction_ == 1 else
                      "Nghiêng giảm" if direction_ == -1 else
                      "Đi ngang" if direction_ == 0 else "Chưa đủ dữ liệu")
            if not a_.get("enough"):
                value_ = "Chưa đủ dữ liệu"
            directions_.append((label_, value_))
        out_.extend(("<div style='font-size:12px;color:#c7d4e5;font-weight:800;"
                     "margin-top:11px'>XU HƯỚNG ĐA CHỈ BÁO D/W/M</div>",
                     _group(directions_)))
    else:
        out_.append("<div class='muted'>MA10/20 · MA20/50/100 · MA50/100/200;"
                    " không phải tín hiệu mua/bán.</div>")
    return "".join(out_)


def mtf_card(conc, A, code="", price=None, chg=None):
    code_html = f'<div class="mtf-code">{htmllib.escape(str(code))}</div>' if code else ""
    if code_html:       # giá hiện tại nằm cạnh mã
        code_html = f'<div class="mtf-right">{code_html}{_mtf_price_html(price, chg, code)}</div>'
    if conc is None:
        return card("Kết luận kỹ thuật · D/W/M", f'<div class="mtf-top"><div class="muted">Chưa đủ dữ liệu ở cả 3 khung để kết luận.</div>{code_html}</div>')
    k = conc["kind"]
    # Tên mã nằm bên phải, cao bằng 2 hàng: tiêu đề "Kết luận đa khung" + kết luận (ƯU TIÊN MUA...)
    html = [f'<div class="mtf-top"><div><div class="ct">Kết luận kỹ thuật · D/W/M</div><div class="big c-{k}" style="margin-bottom:0">{conc["verdict"]}</div></div>{code_html}</div>',
            f'<div class="muted" style="margin-top:6px">{conc["text"]}</div>',
            f'<div class="box">Nếu nến đóng ngay lúc này: <b class="c-{k}">{conc["verdict"]}</b></div>',
            row("Điểm đa khung (-100 đến +100)", f'{conc["score"]:+.0f}'), _technical_horizon_html(A, show_frames=False), "<hr style='margin:8px 0'>"]
    for t in ("M", "W", "D"):
        a = A[t]
        head = f'<span><b>{E.TF_NAME[t]}</b> · <span class="muted">{E.TF_ROLE[t]}</span></span>'
        if a["enough"]:
            lab = "Tăng" if a["dir"] > 0 else "Giảm" if a["dir"] < 0 else "Ngang"
            right = f'{abs(a["bias"]):.0f}/100' + (" ⚠" if a["partial"] else " ✓")
            html.append(f'<div class="row">{head}<span>{tag(lab, dir_kind(a["dir"]))} &nbsp;<b>{right}</b></span></div>')
        else:
            html.append(f'<div class="row">{head}<span class="muted">thiếu dữ liệu ({a["n"]} nến)</span></div>')
    html.append('<div class="muted" style="margin-top:8px">Quy tắc: khung lớn (Tháng, Tuần) quyết định hướng đi, khung Ngày '
                'chọn điểm vào. Hai khung lớn cùng giảm thì không mua; khung lớn ngược nhau thì CHỜ. ⚠ = chưa đủ nến '
                'cho Ichimoku/EMA200 nên các chỉ báo đó chưa được tính điểm. Đây là xác suất, không phải chắc chắn: '
                'luôn đặt cắt lỗ.</div>')
    return f'<div class="card" id="mtf-conclusion">{"".join(html)}</div>'


def rsi_card(a, tf, code, *, compact=False):
    """Thẻ Phân tích RSI: giá trị RSI(14) khung đang xem + phân kỳ RSI/giá khung M, W và D (cùng quy tắc thẻ ở mục Lọc tất cả CP)."""
    rsi = DV.rsi14(a["g"]["Giá đóng cửa"]).dropna()
    if rsi.empty:
        head = '<div class="muted">Chưa đủ dữ liệu để tính RSI(14).</div>'
    else:
        v, prev = float(rsi.iloc[-1]), float(rsi.iloc[-2]) if len(rsi) > 1 else float("nan")
        zone, kind = (("Quá mua (≥ 70)", "red") if v >= 70 else ("Quá bán (≤ 30)", "green") if v <= 30
                      else ("Vùng mạnh (50-70)", "green") if v >= 50 else ("Vùng yếu (30-50)", "amber"))
        slope = "" if pd.isna(prev) else (" · đang tăng" if v > prev else " · đang giảm" if v < prev else "")
        head = row(f"RSI(14) khung {E.TF_NAME[tf]}", f"<b>{v:.1f}</b>") + f'<div style="margin:6px 0 4px">{tag(zone, kind)}{slope}</div>'
    sigs = divergence_cached(frames, code, DATA_KEY + "|" + E.ENGINE_VERSION + "|dv1")
    body = (DV.html(sigs) if sigs else
            '<div class="muted" style="margin-top:6px">Chưa có tín hiệu phân kỳ RSI còn hiệu lực ở khung Tháng, Tuần và Ngày (khung Tháng cần khoảng 31 nến tháng trở lên).</div>')
    note = ('<div class="muted" style="margin-top:8px">Quy tắc: RSI(14) Wilder; so 2 đỉnh / 2 đáy giá gần nhất (pivot) với RSI tại đúng nến đó. '
            'Phân kỳ thường (giá HH/RSI LH, giá LL/RSI HL) và phóng đại (2 đỉnh/đáy bằng nhau) là cảnh báo đảo chiều; '
            'phân kỳ ẩn (giá HL/RSI LL, giá LH/RSI HH) là xác nhận tiếp diễn. Tín hiệu hết hạn khi giá vượt đỉnh / thủng đáy của pivot sau; '
            'pivot cần vài nến để xác nhận nên luôn trễ. Hiển thị cả khung M, W và D; chỉ để tham khảo, không phải khuyến nghị đầu tư.</div>')
    if compact:
        import stock_compact_v3021 as SC
        return SC.box("Phân tích RSI", head + body + SC.method("Phương pháp phân kỳ RSI", note))
    return card("Phân tích RSI", head + body + note)


def _setup_bt():
    """Số liệu backtest cho thẻ setup: đọc từ data/setup_stats.csv (do backtest_setups.py ghi), chưa có file thì dùng số cũ."""
    return BV.load_setup_bt()


def setup_card(g_day):
    """Thẻ Phân loại trạng thái (khung Ngày): trạng thái giá, điểm vào, cắt lỗ, mục tiêu. Logic ở setups.py."""
    p = SU.plan(g_day)
    if p is None:
        return card("Phân loại trạng thái · khung Ngày", '<div class="muted">Chưa đủ dữ liệu (cần từ 130 phiên để tính Kijun 129).</div>')
    s_ = p["state"]
    head = tag(p["label"], p["tag"]) + (f' <span class="muted">báo cách đây {p["bars_ago"]} phiên</span>' if p["bars_ago"] else "")
    html = [head, f'<div class="muted" style="margin-top:8px">{p["text"]}</div>']
    _rb = p.get("rebound")
    if _rb:
        html.append(f'<div style="margin-top:8px">{tag(_rb["title"], _rb["tone"])}</div><div class="muted" style="margin-top:6px">{_rb["text"]}</div>')
        _rr = [row(f'{l["label"]} · {l["prob"]}% lần chạm', f'<span class="c-green">{fp(l["price"])}</span> <span class="muted">{l["pct"]:+.1f}%</span>') for l in _rb["levels"]]
        _rr.append(row("Đỉnh 250 phiên → đáy 60 phiên", f'{fp(_rb["peak"])} → {fp(_rb["trough"])}'))
        html.append('<div class="box">' + "".join(_rr) + "</div>")
    box = []
    if p["entry"] is not None:
        lab = {"WATCH": "Giá kích hoạt (chờ vượt)", "TREND": "Giá hiện tại"}.get(s_, "Đỉnh nền vừa vượt")
        risk = (p["entry"] - p["stop"]) / p["entry"] * 100
        box += [row(lab, f'<b>{fp(p["entry"])}</b>'),
                row("Cắt lỗ", f'<span class="c-red">{fp(p["stop"])}</span> <span class="muted">−{risk:.1f}%</span>'),
]
        _tg = p.get("targets")
        if _tg:
            for _n, _v in _tg["levels"]:
                box.append(row(_n, f'<span class="c-green">{fp(_v)}</span> <span class="muted">+{(_v / p["close"] - 1) * 100:.1f}%</span>'))
        if p["st_line"] and p["st_up"]:
            box.append(row("Thoát khi đóng cửa dưới Supertrend", fp(p["st_line"])))
        if _tg:
            _msg = {"A": "Giá còn dưới cả Tenkan và Kijun: mốc này là cản gần nhất; vào lệnh ở vùng này chưa có lợi thế trong backtest.",
                    "B": "Giá đang giữa Tenkan và Kijun: đường trên là kháng cự; vào lệnh ở vùng này chưa có lợi thế trong backtest.",
                    "C1": "Giá trên cả hai đường nhưng còn đỉnh cũ chưa vượt: đỉnh đó là cản gần nhất.",
                    "C2": "Giá đã tạo đỉnh mới nên không còn đỉnh cũ làm mốc: dùng mục tiêu theo rủi ro (2R, 3R)."}[_tg["case"]]
            html.append(f'<div class="muted" style="margin-top:6px"><b>Mục tiêu · {_tg["case_name"]}.</b> {_msg} '
                        f'Trong backtest giá chạm mốc này trong 40 phiên khoảng {_tg["prob"]}% số lần, nhưng mốc chỉ cách giá vài % trong khi cắt lỗ xa hơn, '
                        'nên chốt hết ở đó không có lãi; chốt một nửa còn làm giảm lãi trung bình (+1,4% so với +2,6% khi kéo theo Supertrend). '
                        'Coi đây là mốc cản để tự quyết chốt bớt; cách thoát chính vẫn là đóng cửa dưới Supertrend.</div>')
        if p.get("below_entry"):
            html.append(f'<div class="muted" style="margin-top:6px;color:#F5B942">Giá hiện tại đang dưới điểm vào {abs(p["ext"]) * 100:.1f}%: chưa mua, chờ đóng cửa lấy lại trên {fp(p["entry"])}.</div>')
        if s_ in ("BOTTOM", "BASE_HL", "BREAKOUT") and p["ext"] is not None and p["ext"] > 0.05:
            html.append(f'<div class="muted" style="margin-top:6px;color:#F5B942">Giá hiện tại đã cao hơn điểm vào {p["ext"] * 100:.1f}%: đã chạy xa, tránh đuổi; chờ nhịp lùi về gần đỉnh nền.</div>')
    elif s_ == "RANGE":
        box += [row("Kháng cự (đường trên)", f'<span class="c-red">{fp(p["res"])}</span>'),
                row("Hỗ trợ (đường dưới)", f'<span class="c-green">{fp(p["sup"])}</span>')]
    box += [row("Tenkan 65 / Kijun 129", f'{fp(p["tenkan"])} / {fp(p["kijun"])}'),
            row("Mây Kumo (9-17-26)", f'{fp(p["cloud_bot"])} – {fp(p["cloud_top"])}'),
            row("RSI(14)", f'{p["rsi"]:.0f}')]
    html.append('<div class="box">' + "".join(box) + "</div>")
    html.append(f'<div class="muted" style="margin-top:6px">{tag("Động lượng RSI", p["rsi_kind"])} {p["rsi_note"]}</div>')
    _mc = p.get("macd")
    if _mc:
        _lab = {"confirmed": "MACD xác nhận", "unconfirmed": "MACD chưa xác nhận"}.get(_mc["kind"], "Động lượng MACD")
        html.append(f'<div class="muted" style="margin-top:6px">{tag(_lab, _mc["tone"])} {_mc["note"]}</div>')
    if p["div_note"]:
        html.append(f'<div class="muted" style="margin-top:6px">{tag("Phân kỳ tăng", "green" if p["div"]["state"] == "confirmed" else "amber")} {p["div_note"]}</div>')
    _bt = _setup_bt()
    if s_ in _bt["bt"]:
        n, rt, w, rr = _bt["bt"][s_]
        bn, brt, bw, brr = _bt["base"]
        _m = _bt["meta"]
        _scope = (f'{_m.get("số mã", "")} mã, {str(_m.get("dữ liệu từ", ""))[:4]}-{str(_m.get("dữ liệu đến", ""))[:4]}' if _bt["src"] == "file" else "147 mã, 2019-2026")
        _txt = (f'Backtest kiểu này ({n:,} lệnh, {_scope}, đã trừ phí, thuế, trượt giá, T+2): '
                f'lãi trung bình {rt:+.1f}%/lệnh, thắng {w:.0f}%, {rr:+.2f}R/lệnh. Vào ngẫu nhiên với cùng cách thoát: {brt:+.1f}%, thắng {bw:.0f}%, {brr:+.2f}R. ')
        _o = _bt["oos"].get(s_)
        if _o:
            _txt += (f'Ngoài mẫu (từ {_m.get("ngày tách IS/OOS", "")}): {_o[1]:+.1f}%/lệnh, {_o[3]:+.2f}R, {_o[0]:,} lệnh. ')
        if _bt["src"] == "file" and not _bt["sig"].get(s_):
            _txt += 'Chưa hơn mức vào ngẫu nhiên một cách có ý nghĩa thống kê. '
        _ng = _bt["neg_years"].get(s_)
        _txt += ('Tỷ lệ thắng chỉ khoảng một phần ba; lợi nhuận đến từ vài lệnh lớn' if w < 45 else 'Lợi nhuận phụ thuộc vào một số lệnh lớn')
        _txt += (f', và kết quả âm ở các năm {", ".join(map(str, _ng))}. ' if _ng else '. ' if _bt["src"] == "file" else ', và kết quả âm ở các năm 2019, 2022, 2024, 2026. ')
        _txt += 'Chia nhỏ vốn, luôn đặt cắt lỗ; đây là công cụ lọc, không phải lệnh chắc thắng. Chi tiết ở Bộ lọc &amp; Backtest › Backtest chiến lược.'
        html.append(f'<div class="muted" style="margin-top:8px">{_txt}</div>')
    elif s_ == "WEAK":
        _w = _bt["bt"].get("WEAK")
        html.append('<div class="muted" style="margin-top:6px">Trạng thái yếu nhất trong backtest: '
                    + (f'{_w[1]:+.1f}%/lệnh, {_w[3]:+.2f}R' if _w else '+0,8%/lệnh, 0,06R') + ', thấp hơn nhiều so với vào ngẫu nhiên.</div>')
    elif s_ == "RANGE":
        html.append('<div class="muted" style="margin-top:6px">Mua sát hỗ trợ giữa Tenkan và Kijun cho kỳ vọng gần 0 và 50% lần bị quét cắt lỗ trong 10 phiên; '
                    'vượt đường trên kèm khối lượng mới có lợi thế (+2,3% sau 20 phiên so với mức nền +1,7%).</div>')
    html.append('<div class="muted" style="margin-top:6px">Cắt lỗ = mức thấp hơn giữa giá vào − 2 ATR và đáy nền − 1% (kẹp trong 3–12% rủi ro); với Xu hướng tăng lấy thêm đường Supertrend nếu chặt hơn.</div>')
    return card("Phân loại trạng thái · khung Ngày", "".join(html))


def forecast_card(a, tf, *, compact=False):
    d, bias, total, fc = a["dir"], a["bias"], a["total"], a["fc"]
    last_ts = a["g"]["Ngày"].iat[-1]
    word = "nghiêng tăng" if d > 0 else "nghiêng giảm" if d < 0 else "đi ngang / chưa rõ"
    k = dir_kind(d)
    html = [f'<div class="row"><div class="big c-{k}">Dự báo: {word}</div>'
            f'<span class="muted">sau {E.TF_UNIT[tf]} {last_ts:%d/%m/%Y}</span></div>',
            f'<div class="bar"><div class="bg-{k}" style="width:{min(abs(bias), 100):.0f}%"></div></div>',
            f'<div class="muted">{abs(bias):.0f}/100 độ nghiêng của chỉ báo</div>']
    if fc:
        lbl = "Mục tiêu" if d > 0 else "Mục tiêu (kịch bản giảm)"
        html.append('<div class="box">'
                    + row("Vùng vào dự kiến", f'{fp(min(fc["lo"], fc["hi"]))}-{fp(max(fc["lo"], fc["hi"]))}')
                    + row(f"{lbl} 1", f'<span class="c-green">{fp(fc["t1"])}</span> <span class="muted">R:R 1:2</span>')
                    + row(f"{lbl} 2", f'<span class="c-green">{fp(fc["t2"])}</span> <span class="muted">R:R 1:3</span>')
                    + row("Cắt lỗ nếu sai", f'<span class="c-red">{fp(fc["sl"])}</span> <span class="muted">{fc["sl_pct"]:.2f}%</span>')
                    + "</div>")
        html.append(f'<div class="muted">Kịch bản cho khoảng {E.HORIZON} {E.TF_UNIT[tf]} tới. Đây là ước tính từ trạng thái hiện tại '
                    'của các chỉ báo (cắt lỗ = 1,5 ATR), chưa phải kết quả đã xảy ra; giá có thể đi ngược dự báo nên luôn cần cắt lỗ.</div>')
    else:
        html.append('<div class="box">Độ nghiêng dưới ngưỡng ±1.0: chưa có lợi thế rõ ràng, nên đứng ngoài và chờ.</div>')
    _detail_start = len(html)
    html.append('<div class="ct" style="margin-top:12px">Các chỉ báo đang nghiêng thế nào</div>')
    for name, s, mx, txt in a["items"]:
        ck = "green" if s > 0.04 else "red" if s < -0.04 else "gray"
        val = f"{s:+.1f}" if abs(s) > 0.04 else "0.0"
        html.append(f'<div class="item"><span class="chip chip-{ck}">{val}</span><b>{name}</b>'
                    f'<div class="muted" style="margin-left:50px">{txt}</div></div>')
    html.append(row("Tổng độ nghiêng", f'<span class="c-{k}">{total:+.1f} / {E.MAX_SCORE}</span>'))
    if compact:
        import stock_compact_v3021 as SC
        return SC.box("Dự báo", "".join(html[:_detail_start]) + SC.method("Chi tiết độ nghiêng từng chỉ báo", "".join(html[_detail_start:])))
    return card("Dự báo", "".join(html))


def backtest_card(a, tf, code, include_short, *, compact=False, stats=None):
    s = stats if compact else E.backtest_stats(a["trades"], a["n"], include_short)
    title = f"Backtest {code} khung {E.TF_NAME[tf]}"
    if s is None:
        return card(title, '<div class="muted">Chưa có lệnh mô phỏng nào đã đóng ở khung này.</div>')
    enough = s["n"] >= 20
    rec_ok = pd.notna(s["rec_exp"]) and s["rec_exp"] > 0
    if not enough:
        badge = tag("Chưa đủ lệnh để kết luận (cần ≥ 20)", "gray")
    elif s["exp"] > 0 and rec_ok:
        badge = tag("Kỳ vọng dương, đáng để theo dõi", "green")
    elif s["exp"] > 0:
        badge = tag("Kỳ vọng dương nhưng phần mới nhất chưa xác nhận", "amber")
    else:
        badge = tag("Kỳ vọng âm, không nên theo", "red")
    pf = "∞" if s["pf"] == float("inf") else f'{s["pf"]:.2f}'
    cnt = f'{s["n"]} (mua {s["buy"]}' + (f', bán {s["sell"]})' if include_short else ")")
    rec = f'{s["rec_n"]} lệnh, {s["rec_exp"]:+.2f}R' if s["rec_n"] else "chưa có lệnh"
    ideal = E.backtest_stats(a.get("trades_ideal", pd.DataFrame()), a["n"], include_short) if "trades_ideal" in a else None
    extra = []
    if ideal is not None:
        extra.append(row("Kỳ vọng lý tưởng (không phí, không T+2)", f'{ideal["exp"]:+.2f}R'))
        extra.append(row("Chênh lệch do thực tế giao dịch", f'{s["exp"] - ideal["exp"]:+.2f}R'))
    if s.get("skipped"):
        extra.append(row("Tín hiệu không mua được (khóa trần)", f'{s["skipped"]}'))
    html = [badge, '<div style="height:6px"></div>', row("Số lệnh", cnt), row("Tỷ lệ thắng", f'{s["win"]:.0f}%'),
            row("Kỳ vọng mỗi lệnh", f'{s["exp"]:+.2f}R'), row("Profit factor", pf),
            row("Sụt giảm tối đa", f'{s["mdd"]:.1f}R'), row("30% dữ liệu mới nhất", rec), *extra,
            '<div class="muted" style="margin-top:6px">Kỳ vọng = tỷ lệ thắng × lãi trung bình − tỷ lệ thua × lỗ trung bình, '
            'tính theo R (1R = mức rủi ro mỗi lệnh). Thắng nhiều chưa chắc có lời. Cần từ 20 lệnh trở lên và kỳ vọng '
            'dương ở cả phần dữ liệu mới nhất mới đáng tin. Tín hiệu Mua theo giá + khối lượng; vào ở giá mở cửa phiên kế tiếp, cắt lỗ 1,5 ATR, chốt 2R, giữ tối đa '
            '20 nến. Đã tính phí môi giới 0,15%/chiều, thuế bán 0,1%, trượt giá 0,1%/chiều, bước giá, T+2 (khung Ngày), gap qua cắt lỗ và phiên khóa trần/sàn '
            '(chỉnh ở BT_COST trong engine.py). Chưa tính thanh khoản thực tế và thiên lệch sống sót của rổ mã.' + ('' if include_short else ' Chỉ tính lệnh Mua (thị trường VN không bán khống).') + '</div>']
    if compact:
        import stock_compact_v3021 as SC
        method = '<details class="min321-method"><summary>Phương pháp, chi phí và giới hạn Backtest</summary>' + html[-1] + '</details>'
        return SC.box(title, badge + SC.backtest_tiles(s) + row("Cơ cấu lệnh", cnt)
                      + row("30% dữ liệu mới nhất", rec) + "".join(extra) + method)
    return card(title, "".join(html))


def elliott_card(a):
    e = a["elliott"]
    return card("Sóng Elliott", tag(e["title"], e["tag"]) + f'<div class="muted" style="margin-top:8px">{e["text"]}</div>')


def wyckoff_card(a, *, compact=False):
    w = a.get("wy")
    if not w:
        return card("Phân tích Wyckoff", '<div class="muted">Chưa thấy vùng đi ngang đủ rõ (tối thiểu 30 nến trong khung biên độ không quá 10%, chạm cả hai biên từ 2 lần). '
                                         'Giá đang ở trạng thái xu hướng hoặc biên quá rộng.</div>').replace('<div class="card">', '<div class="card" id="wyckoff-detail">', 1)
    k = {"buy": "green", "sell": "red"}.get(w["lean"], "gray")
    head = tag(WYK.label(w), k) + f' <span class="muted">khớp mẫu {w["score"]}%</span>'
    html = [head, f'<div class="muted" style="margin-top:8px">{w["summary"]}</div>']
    if w["kind"] != "unk" or w["trigger"]:
        html.append('<div class="box">' + row("Biên trên / dưới", f'{fp(w["tr"]["top"])} / {fp(w["tr"]["bot"])}')
                    + row("Số nến đi ngang · biên độ", f'{w["tr"]["L"]} nến · {(w["tr"]["top"] / w["tr"]["bot"] - 1) * 100:.1f}%')
                    + row(w["trigger"]["txt"], f'<b>{fp(w["trigger"]["p"])}</b>')
                    + row(w["inval"]["txt"], f'<b>{fp(w["inval"]["p"])}</b>') + "</div>")
    for e in sorted(w["events"], key=lambda x: -x["i"]):
        html.append(f'<div class="item"><span class="chip chip-{k}">{e["label"]}</span><b>{e["date"]:%d/%m/%Y}</b> · {fp(e["p"])}'
                    f'<div class="muted" style="margin-left:50px">{e["txt"]}</div></div>')
    if w["notes"]:
        html.append(f'<div class="muted" style="margin-top:6px">{" ".join(w["notes"])}</div>')
    html.append('<div class="muted" style="margin-top:6px">Wyckoff đọc cấu trúc giá và volume nên mang tính chủ quan. Vùng đi ngang chỉ tính khi biên độ không quá 10%; phiên đóng cửa vượt khung rồi quay lại khung cũ được ghi là breakout giả. '
                'Vùng còn cần biên chạm nhiều lần và giá cắt đường giữa nhiều lần; sự kiện dò theo volume và biên độ nến. Máy có thể gắn nhãn khác cách bạn đọc, '
                'và vẫn có thể thấy "cấu trúc" ngay trên dữ liệu ngẫu nhiên, nên chỉ dùng để quan sát cùng các chỉ báo khác, không tính vào điểm tín hiệu và backtest.</div>')
    if compact:
        import stock_compact_v3021 as SC
        html[-1] = SC.method("Phương pháp và giới hạn Wyckoff", html[-1])
    return card("Phân tích Wyckoff", "".join(html)).replace('<div class="card">', '<div class="card" id="wyckoff-detail">', 1)


def zones_card(a):
    if not a["zones"]:
        return card("Vùng giá gần nhất", '<div class="muted">Chưa xác định được vùng hỗ trợ/kháng cự.</div>')
    html = []
    for z in a["zones"]:
        cls = "c-red" if z["kind"] == "Kháng cự" else "c-green"
        html.append(f'<div class="row"><span class="{cls}">{z["kind"]} ({z["n"]} lần chạm)</span>'
                    f'<b>{fp(z["lo"])}-{fp(z["hi"])}</b></div>')
    return card("Vùng giá gần nhất", "".join(html))


def signals_card(a, include_short):
    t = a["trades"]
    if t.empty:
        return card("Tín hiệu gần đây", '<div class="muted">Chưa có cảnh báo Mua/Bán nào ở khung này.</div>')
    html = []
    for _, r in t.tail(8).iloc[::-1].iterrows():
        buy = r["dir"] == 1
        ref = "" if (buy or include_short) else ' <span class="muted">(tham khảo)</span>'
        val = '<span class="muted">không mua được (khóa trần)</span>' if bool(r.get("skip", False)) else '<span class="muted">đang mở</span>' if r["open"] else (
            f'<span class="{"c-green" if r["R"] > 0 else "c-red"}">{r["R"]:+.2f}R</span>')
        html.append(f'<div class="row"><span class="{"c-green" if buy else "c-red"}"><b>{"Mua" if buy else "Bán"}</b> '
                    f'{r["Ngày"]:%d/%m/%Y}{ref}<br><span class="muted">{E.PV_LABEL.get(r["code"], "")}</span></span>'
                    f'<b>{val}</b></div>')
    html.append('<div class="muted" style="margin-top:6px">Mua/Bán theo giá + khối lượng. "Bán" là tín hiệu thoát/tránh mua; '
                'kết quả R của lệnh Bán chỉ là mô phỏng bán khống.</div>')
    return card("Tín hiệu gần đây", "".join(html))


def alert_banner(a, tf):
    now, prev = a["pv_now"], a["pv_prev"]
    unit = E.TF_UNIT[tf]
    if now:
        msg = f'**{"🟢 CẢNH BÁO MUA" if now["side"] > 0 else "🔴 CẢNH BÁO BÁN"}** ({E.PV_LABEL[now["code"]]}) · {now["text"]}'
        (st.success if now["side"] > 0 else st.error)(msg)
    else:
        extra = ""
        if prev:
            extra = (f' Cảnh báo gần nhất: **{"Mua" if prev["side"] > 0 else "Bán"}** ngày {prev["date"]:%d/%m/%Y} '
                     f'({prev["ago"]} {unit} trước): {E.PV_LABEL[prev["code"]]}.')
        st.info(f"Chưa có cảnh báo Mua/Bán ở {unit} mới nhất.{extra}")


# ------------------------------------------------------------------ BIỂU ĐỒ
def future_date(last, tf, k):
    if tf == "1H":
        # Chart coordinates for projected Kumo ONLY, never fabricated OHLCV.
        stamp = pd.Timestamp(last)
        slots = (9, 10, 11, 13, 14)
        for _ in range(max(0, int(k))):
            next_hour = next((h for h in slots if h > stamp.hour), None)
            if next_hour is None:
                stamp = stamp.normalize() + pd.offsets.BDay(1) + pd.Timedelta(hours=9)
            else:
                stamp = stamp.normalize() + pd.Timedelta(hours=next_hour)
        return stamp
    if tf == "D":
        return last + pd.offsets.BDay(k)
    return last + (pd.Timedelta(weeks=k) if tf == "W" else pd.DateOffset(months=k))


# Chiều cao biểu đồ trang Cổ phiếu (máy tính): nền + mỗi khung chỉ báo phụ. Trước đây 540 + 180/khung nên khi bật nhiều chỉ báo biểu đồ cao hơn màn hình.
# Muốn nhỏ/lớn hơn thì chỉnh 2 số này (Livestream dùng height_px riêng nên không bị ảnh hưởng).
STOCK_CHART_BASE = 420
STOCK_CHART_PER_SUB = 100
VOL_PANEL_W = 0.95          # độ cao khung Khối lượng so với các chỉ báo khác (1.0 = bằng nhau; trước đây 0.6 nên hơi hẹp)
DATE_GAP_PX = 16       # khe (px) giữa biểu đồ nến và khung bên dưới (khối lượng, MACD...). Nhãn ngày chỉ hiện ở đáy cùng nên khe này chỉ còn là khoảng cách giữa các khung
# Định dạng nhãn trục ngày chỉ dùng mã số (không cần ngôn ngữ), Plotly tự chọn theo bước chia khi zoom:
# ngày/tuần -> 24/10 · mỗi tháng -> Tháng 10 · mỗi 2-11 tháng -> T10/2026 · từ 1 năm -> 2026
DATE_TICK_STOPS = [
    dict(dtickrange=[None, 2500000000], value="%-d/%-m"),
    dict(dtickrange=[2500000000, 2700000000], value="Tháng %-m"),
    dict(dtickrange=[2700000000, 31000000000], value="T%-m/%Y"),
    dict(dtickrange=[31000000000, None], value="%Y"),
]

PX_UP, PX_DOWN, PX_FLAT = "#16A34A", "#F23645", "#F5C84C"     # giá tăng xanh / giảm đỏ / không đổi vàng


def _price_change(code: str) -> dict:
    """Shared session colors; official reference when available."""
    try:
        g = df[df["Mã"].astype(str).str.upper() == str(code).upper()].sort_values("Ngày")
        r = g.iloc[-1]
        x = PC.display(code, r["Giá đóng cửa"], r.get("Chg_%"), day=r["Ngày"])
        return {"px_color": _min_price_text_color(x), "px_chg": x.change_text}
    except (IndexError, KeyError, TypeError, ValueError):
        return {}


def _chart_name(code: str) -> str:
    """Tên công ty (data/fundamentals.csv, sửa tay ở nhap_tay.csv / ten_cong_ty_tay.csv); chỉ số thì ghi tên chỉ số."""
    if str(code).upper() in E.INDEX_CODES:
        return "Chỉ số VN-Index"
    try:
        name = _wb_meta(str(code)).get("Tên", "") or ""
    except Exception:  # noqa: BLE001
        return ""
    # "Công ty cổ phần" (không phân biệt hoa/thường) -> "CTCP"
    return re.sub(r"công\s+ty\s+cổ\s+phần", "CTCP", str(name), flags=re.IGNORECASE)


def _ohlc_header(code: str, tf: str, g: pd.DataFrame) -> str:
    """Dòng nhỏ dưới tên công ty: khung + O/H/L/C và thay đổi của nến cuối, kiểu TradingView (tên công ty vẽ riêng, cỡ chữ bằng giá)."""
    if g is None or len(g) == 0:
        return ""
    r = g.iloc[-1]
    prev = float(g["Giá đóng cửa"].iloc[-2]) if len(g) > 1 else float("nan")
    o, h, l_, c = (float(r[k]) for k in ("Giá mở cửa", "Giá cao nhất", "Giá thấp nhất", "Giá đóng cửa"))
    x = PC.display(code, c, r.get("Chg_%") if tf == "D" else None, day=r["Ngày"], prev=prev if tf != "D" else None, session=tf == "D")
    col = _min_price_text_color(x)
    head = f'<span style="color:#8B95A5;font-size:12px">{ {"D": "1D", "W": "1W", "M": "1M"}.get(tf, tf) }</span>'
    pct = r.get("Chg_%", float("nan")) if tf == "D" else ((c / prev - 1) * 100 if pd.notna(prev) and prev else float("nan"))
    chg = ""
    if x.pct is not None:
        chg = f' {x.delta:+,.2f} ({f"{x.pct:+.2f}".replace(".", ",")}%)'
    ohlc = f'<span style="color:{col};font-size:12px">  O{o:,.2f} H{h:,.2f} L{l_:,.2f} C{c:,.2f}{chg}{" *" if x.estimated else ""}</span>'
    return head + ohlc


_CODE_PX = {"I": 16, "J": 22, "L": 26, "M": 40, "W": 46, "Q": 34, "G": 32, "O": 33, "D": 32, "N": 32, "H": 32, "U": 31, "V": 30,
            "A": 31, "C": 29, "B": 28, "S": 27, "R": 28, "E": 25, "F": 24, "P": 27, "T": 25, "K": 30, "X": 29, "Y": 29, "Z": 26}


def _code_px(code: str) -> int:
    """Chiều ngang ước lượng (px) của chữ mã ở cỡ 56 đậm, để đặt giá ngay bên phải mã."""
    return int(sum(_CODE_PX.get(ch, 28) for ch in str(code).upper()))


def _brand_tag() -> str:
    """Dòng thương hiệu trên biểu đồ: TRẠM TÍN HIỆU | MIN CHỨNG KHOÁN (tên lấy từ brand.py)."""
    return (f'<b style="color:{TH.palette()["txt"]}">{BR.TITLE.upper()}</b> <span style="color:#6B7686">|</span> '
            f'<b style="color:#E8C47C">{BR.BRAND.upper()}</b>')


def _ma_row_html(code, split=False, localized=False) -> str:
    """MA20/MA50 ngày, tuần, tháng và MA200 ngày từ toàn lịch sử; gồm nến kỳ đang chạy."""
    parts = []
    for col, tf_, nm, color in (("MA20", "D", "MA20(D)", "#F5A623"), ("MA20", "W", "MA20(W)", "#FF7A1A"),
                                ("MA20", "M", "MA20(M)", "#E0B565"),
                                ("MA50", "D", "MA50(D)", "#3B82F6"), ("MA50", "W", "MA50(W)", "#A78BFA"),
                                ("MA50", "M", "MA50(M)", "#D946EF"),
                                ("MA200", "D", "MA200(D)", "#94A3B8")):
        v = float("nan")
        try:
            f_ = frames[tf_]
            if tf_ == "M":
                n = int(col[2:])
                rows = f_.loc[f_["Mã"] == code, ["Ngày", col]].sort_values("Ngày").tail(n)
                months = [d.year * 12 + d.month for d in pd.to_datetime(rows["Ngày"], errors="raise")]
                # Không tính MA qua tháng bị thiếu hoặc tháng trùng lặp.
                if len(months) == n and all(b - a == 1 for a, b in zip(months, months[1:])):
                    v = pd.to_numeric(rows[col], errors="coerce").iloc[-1]
            else:
                v = pd.to_numeric(f_.loc[f_["Mã"] == code, col], errors="coerce").iloc[-1]
        except Exception:  # noqa: BLE001
            v = float("nan")
        value = "-" if pd.isna(v) or not float("-inf") < v < float("inf") else f"{v:,.2f}"
        if localized:
            value = "—" if value == "-" else value.translate(str.maketrans(",.", ".,"))
        parts.append(f'<span style="color:{color}">{nm}</span>&nbsp;<b style="color:{TH.palette()["txt"]}">{value}</b>')
    sep = " &nbsp; "
    return sep.join(parts[:3]) + "<br>" + sep.join(parts[3:]) if split else sep.join(parts)


def make_chart(a, code, tf, layers, metrics=None, mobile=False, bars=None, drag="pan", name_suffix="",
               height_px=None, hide_legend=False, title_text=None, code_w=0.20, hdr_right=False, sub_hdr_right=None):
    """name_suffix: chuỗi nối vào cuối tên công ty ở đầu biểu đồ (Livestream ghi " - D").
    height_px: chiều cao nền (px) thay cho mặc định, mỗi khung chỉ báo phụ thứ 2 trở đi cộng thêm 100px (Livestream dùng để hai biểu đồ vừa một màn hình).
    hide_legend: ẩn dòng chú giải các đường (và thu gọn khoảng trống phía trên).
    sub_hdr_right: chỉ đổi vị trí dòng giá trị các khung chỉ báo phụ (True = góc dưới bên phải, False = góc trên trái); None = theo hdr_right. Trang Cổ phiếu dùng True.
    hdr_right: dòng giá trị của các khung chỉ báo phụ (VOL / MA20, MACD, RSI...) đặt ở góc dưới bên phải khung thay vì góc trên trái (Livestream).
    code_w: phần bề ngang (0-1) dành cho mã + giá ở đầu biểu đồ; tên công ty, O/H/L/C và các chỉ số bắt đầu từ mốc này (cột hẹp như Livestream cần số lớn hơn).
    title_text: không có metrics thì thay dòng thương hiệu TRẠM TÍN HIỆU | MIN TRADING bằng chữ này (Livestream ghi KHUNG TUẦN)."""
    g = a["g"]
    t = g.tail(bars or BARS_SHOWN[tf])
    x = t["Ngày"]
    subs = [s for s in ("Khối lượng", "VNINDEX", "RS vs VNINDEX", "MACD", "RSI", "StochRSI") if s in layers]
    if str(code).upper() in E.INDEX_CODES:
        subs = [s for s in subs if s not in ("VNINDEX", "RS vs VNINDEX")]   # đang xem chính VNINDEX thì không cần 2 khung này
    elif len(mkt) == 0:
        subs = [s for s in subs if s != "RS vs VNINDEX"]
    _w = [VOL_PANEL_W if s == "Khối lượng" else 1.0 for s in subs]          # khung khối lượng thấp hơn các chỉ báo khác
    heights = [0.56] + [0.44 * w_ / sum(_w) for w_ in _w] if subs else [1.0]
    height = (440 + 140 * len(subs)) if mobile else (STOCK_CHART_BASE + STOCK_CHART_PER_SUB * len(subs))    # điện thoại: thấp hơn để dễ vuốt qua biểu đồ
    if height_px:
        height = height_px + 100 * max(0, len(subs) - 1)
    # khe giữa các khung cố định theo px (không theo %) để luôn đủ chỗ cho dải nhãn ngày dưới biểu đồ nến
    fig = make_subplots(rows=1 + len(subs), cols=1, shared_xaxes=True, vertical_spacing=DATE_GAP_PX / height, row_heights=heights)
    # hộp thông tin khi rê chuột vào nến: "T6, 24/10/2026" + Mở / Cao / Thấp / Đóng (giống biểu đồ VNINDEX)
    _kl = pd.to_numeric(t["Khối lượng khớp lệnh"], errors="coerce").to_numpy()
    _tip = [f"<b>{pd.Timestamp(d_).strftime('%d/%m/%Y %H:%M') if tf == '1H' else VV._cross_label(pd.Timestamp(d_), tf)}</b><br>Mở {o_:,.2f} · Cao {h_:,.2f}<br>Thấp {l_:,.2f} · Đóng {c_:,.2f}<br>" + (f"KL {v_ / 1e6:,.2f} triệu cp" if pd.notna(v_) else "KL chưa có dữ liệu")
            for d_, o_, h_, l_, c_, v_ in zip(x, t["Giá mở cửa"], t["Giá cao nhất"], t["Giá thấp nhất"], t["Giá đóng cửa"], _kl)]

    fig.add_trace(go.Candlestick(x=x, open=t["Giá mở cửa"], high=t["Giá cao nhất"], low=t["Giá thấp nhất"],
                                 close=t["Giá đóng cửa"], name=code, whiskerwidth=0, text=_tip, hoverinfo="text",
                                 increasing=dict(line=dict(color=CANDLE_UP, width=1), fillcolor=CANDLE_UP),
                                 decreasing=dict(line=dict(color=CANDLE_DN, width=1), fillcolor=CANDLE_DN)), row=1, col=1)    
    def line(col, name, color, w=1.2, dash=None):
        return go.Scatter(x=x, y=t[col], name=name, line=dict(width=w, color=color, dash=dash))

    if "MA20" in layers:              # ĐƯỜNG MA20 (trung bình giá đóng cửa 20 nến của khung đang xem); khác lớp MA_LAYER chỉ hiện giá trị. Dùng chung cho trang Cổ phiếu và Livestream
        fig.add_trace(line("MA20", "MA20", MA20_COLOR, 1.6), row=1, col=1)
    if "EMA 50/200" in layers:
        fig.add_trace(line("EMA50", "EMA50", "#8B5CF6"), row=1, col=1)
        fig.add_trace(line("EMA200", "EMA200", "#6B7280"), row=1, col=1)
    if "Dual Ichimoku" in layers:      # bộ 1 (9-26-52) chỉ mây, bộ 2 (65-129) chỉ Tenkan và Kijun; chi tiết ở ichimoku_dual.py
        _last = pd.Timestamp(g["Ngày"].iloc[-1])
        for _tr in IDU.traces(g, len(t), lambda k_: future_date(_last, tf, k_)):
            fig.add_trace(_tr, row=1, col=1)
        _cloud_end = IDU.cloud_end(g, lambda k_: future_date(_last, tf, k_))
    if "Bollinger" in layers:
        fig.add_trace(go.Scatter(x=x, y=t["BB_up"], line=dict(width=0.8, color="rgba(59,130,246,.7)"),
                                 name="Bollinger", legendgroup="bb"), row=1, col=1)
        fig.add_trace(go.Scatter(x=x, y=t["BB_lo"], line=dict(width=0.8, color="rgba(59,130,246,.7)"), fill="tonexty",
                                 fillcolor="rgba(59,130,246,0.06)", showlegend=False, legendgroup="bb"), row=1, col=1)
        fig.add_trace(line("BB_mid", "BB giữa", "rgba(59,130,246,.6)", 0.8, "dot"), row=1, col=1)

    enough = a["enough"]
    fc = a["fc"] if enough and "Dự báo" in layers else None
    fx = future_date(x.iloc[-1], tf, E.HORIZON)
    ys = [t["Giá thấp nhất"].min(), t["Giá cao nhất"].max()]

    if enough and "Vùng giá" in layers:
        for z in a["zones"]:
            red = z["kind"] == "Kháng cự"
            fig.add_hrect(y0=z["lo"], y1=z["hi"], row=1, col=1, line_width=0,
                          fillcolor="rgba(242,54,69,.10)" if red else "rgba(22,163,74,.12)",
                          annotation_text=f'{z["kind"]} {z["n"]}x', annotation_position="top left",
                          annotation_font=dict(size=9, color="#F23645" if red else "#16A34A"))
    if enough and "Elliott" in layers and a["elliott"]["points"]:
        pts = a["elliott"]["points"]
        fig.add_trace(go.Scatter(x=[g["Ngày"].iat[i] for i, _, _ in pts], y=[p for _, p, _ in pts],
                                 mode="lines+markers+text", text=[w for _, _, w in pts], textposition="top center",
                                 line=dict(width=1.5, color="#7C3AED"), name="Elliott"), row=1, col=1)
    wy = a.get("wy") if enough and "Wyckoff" in layers else None
    if wy and wy["tr"]["e_date"] >= x.iloc[0]:
        tr_ = wy["tr"]
        wc = {"acc": "22,163,74", "dist": "242,54,69"}.get(wy["kind"], "107,114,128")
        xs0 = max(tr_["s_date"], x.iloc[0])
        fig.add_shape(type="rect", x0=xs0, x1=tr_["e_date"], y0=tr_["bot"], y1=tr_["top"], row=1, col=1,
                      line=dict(width=1.3, color=f"rgb({wc})"), fillcolor=f"rgba({wc},0.07)", layer="below")
        for y_, dash_ in ((tr_["top"], "dash"), (tr_["bot"], "dash"), (tr_["mid"], "dot")):
            fig.add_trace(go.Scatter(x=[tr_["e_date"], fx], y=[y_, y_], mode="lines", showlegend=False, hoverinfo="skip",
                                     line=dict(width=1, dash=dash_, color=f"rgba({wc},0.7)")), row=1, col=1)
        fig.add_annotation(x=xs0, y=tr_["top"], text=f"Wyckoff · {WYK.label(wy)}", showarrow=False, xanchor="left",
                           yanchor="bottom", font=dict(size=11, color=f"rgb({wc})"), row=1, col=1)
        evs = [e for e in wy["events"] if e["date"] >= x.iloc[0]]
        if evs:
            fig.add_trace(go.Scatter(x=[e["date"] for e in evs], y=[e["p"] for e in evs], mode="markers+text", name="Wyckoff",
                                     text=[e["label"] for e in evs],
                                     textposition=["bottom center" if e["pos"] == "lo" else "top center" for e in evs],
                                     textfont=dict(size=10, color=f"rgb({wc})"),
                                     marker=dict(symbol="diamond", size=8, color=f"rgb({wc})"),
                                     hovertext=[f'{e["label"]}: {e["txt"]}' for e in evs], hoverinfo="text+x"), row=1, col=1)
    if "Tín hiệu quá khứ" in layers:
        for d, sym, color, col, off, nm in ((1, "triangle-up", "#16A34A", "Giá thấp nhất", 0.985, "Mua T+"),
                                            (-1, "triangle-down", "#F23645", "Giá cao nhất", 1.015, "Bán T+")):
            s_ = t[t["PV_signal"] == d]
            if not s_.empty:
                fig.add_trace(go.Scatter(x=s_["Ngày"], y=s_[col] * off, mode="markers+text", name=nm,
                                         marker=dict(symbol=sym, size=11, color=color),
                                         text=[nm] * len(s_), textposition="bottom center" if d > 0 else "top center",   # chữ ngay cạnh mũi tên: Mua T+ ở dưới, Bán T+ ở trên
                                         textfont=dict(size=11, color=color),
                                         hovertext=[f"{nm}: {E.PV_LABEL[c]}<br>Vol {v:.1f}x MA10"
                                                    for c, v in zip(s_["PV_code"], s_["Vol_vs_MA10"])],
                                         hoverinfo="text+x"), row=1, col=1)
    if fc:
        lx, col_ = x.iloc[-1], ("#F23645" if fc["dir"] < 0 else "#16A34A")
        for name, y, color, dash in (("Vào lệnh", fc["entry"], "#6B7280", "dot"), ("Cắt lỗ", fc["sl"], "#F23645", "dash"),
                                     ("Mục tiêu 1", fc["t1"], "#16A34A", "dash"), ("Mục tiêu 2", fc["t2"], "#16A34A", "dot")):
            fig.add_trace(go.Scatter(x=[lx, fx], y=[y, y], mode="lines+text", text=["", f"{name} {y:,.2f}"],
                                     textposition="top left", textfont=dict(size=9, color=color),
                                     line=dict(width=1, dash=dash, color=color), showlegend=False, hoverinfo="skip"),
                          row=1, col=1)
            ys.append(y)
        fig.add_annotation(x=fx, y=fc["t1"], ax=lx, ay=fc["entry"], axref="x", ayref="y", xref="x", yref="y",
                           showarrow=True, arrowhead=3, arrowwidth=2, arrowcolor=col_, text="")
        # Nhãn đặt ở vùng trống bên phải nến cuối, ngay cạnh mũi tên (dưới mũi tên khi tăng, trên mũi tên khi giảm), 2 dòng cho hẹp, không đè lên nến
        _up = fc["dir"] > 0
        fig.add_annotation(x=lx + (fx - lx) * 0.55, y=fc["entry"] + (fc["t1"] - fc["entry"]) * 0.55, xref="x", yref="y",
                           xanchor="center", yanchor="top" if _up else "bottom", yshift=-10 if _up else 10, showarrow=False,
                           text="Dự báo<br>" + ("tăng" if _up else "giảm"), font=dict(size=11, color="#fff"), bgcolor=col_, borderpad=3)

    # Hull Suite + Supertrend vẽ SAU các lớp giá khác để nằm trên cùng, không bị mây / vùng giá che; tính trên toàn bộ lịch sử rồi cắt phần hiển thị
    if "Hull Suite" in layers:
        for _tr in HUL.traces(x, HUL.compute(g).iloc[-len(t):]):
            fig.add_trace(_tr, row=1, col=1)
    if "Supertrend" in layers:
        _stv = SPT.compute(g).iloc[-len(t):]
        for _tr in SPT.traces(x, _stv):
            fig.add_trace(_tr, row=1, col=1)
        for _an in SPT.annotations(x, _stv):
            fig.add_annotation(**_an, row=1, col=1)

    r = 2
    if "Khối lượng" in subs:
        vol_all = pd.to_numeric(g["Khối lượng khớp lệnh"], errors="coerce")
        vol_ma20 = vol_all.rolling(20, min_periods=1).mean().loc[t.index]     # MA20 tính trên toàn lịch sử rồi cắt theo vùng hiển thị
        vol = vol_all.loc[t.index]
        up_ = (t["Giá đóng cửa"] >= t["Giá mở cửa"]).to_numpy()
        fig.add_trace(go.Bar(x=x, y=vol, name="Khối lượng", showlegend=False,
                             marker_color=np.where(up_, "rgba(22,163,74,.5)", "rgba(242,54,69,.5)")), row=r, col=1)
        fig.add_trace(go.Scatter(x=x, y=vol_ma20, name="MA20 KL", line=dict(width=1.4, color="#F59E0B")), row=r, col=1)
        fig.update_yaxes(title_text="Khối lượng · MA20", title_font_size=10, row=r, col=1)
        r += 1
    if "VNINDEX" in subs:
        _fi = frames[tf]
        _vi = _fi[_fi["Mã"].astype(str).str.upper().isin(E.INDEX_CODES)]
        _vi = _vi[(_vi["Ngày"] >= x.iloc[0]) & (_vi["Ngày"] <= x.iloc[-1])]
        if len(_vi):
            _vtip = [f"<b>VNINDEX · {VV._cross_label(pd.Timestamp(d_), tf)}</b><br>Mở {o_:,.2f} · Cao {h_:,.2f}<br>Thấp {l_:,.2f} · Đóng {c_:,.2f}"
                     for d_, o_, h_, l_, c_ in zip(_vi["Ngày"], _vi["Giá mở cửa"], _vi["Giá cao nhất"], _vi["Giá thấp nhất"], _vi["Giá đóng cửa"])]
            fig.add_trace(go.Candlestick(x=_vi["Ngày"], open=_vi["Giá mở cửa"], high=_vi["Giá cao nhất"], low=_vi["Giá thấp nhất"],
                                         close=_vi["Giá đóng cửa"], name="VNINDEX", whiskerwidth=0, text=_vtip, hoverinfo="text", showlegend=False,
                                         increasing=dict(line=dict(color=CANDLE_UP, width=1), fillcolor=CANDLE_UP),
                                         decreasing=dict(line=dict(color=CANDLE_DN, width=1), fillcolor=CANDLE_DN)), row=r, col=1)
            _vc = _vi["Giá đóng cửa"]
            _vlast = float(_vc.iloc[-1])
            _vchg = (_vlast / float(_vc.iloc[-2]) - 1) * 100 if len(_vc) > 1 else 0.0
        else:
            _vlast = _vchg = float("nan")
        fig.update_yaxes(title_text="VNINDEX", title_font_size=10, row=r, col=1)
        r += 1
    if "RS vs VNINDEX" in subs:
        # RS = giá mã / VNINDEX, tính trên toàn lịch sử rồi chuẩn hoá về 100 tại nến đầu vùng hiển thị; MA20 để lọc nhiễu
        _dates = pd.DatetimeIndex(g["Ngày"])
        _m = mkt.copy(); _m.index = pd.DatetimeIndex(_m.index)
        _m = _m[~_m.index.duplicated(keep="last")].sort_index()
        _mk = _m.reindex(_m.index.union(_dates)).ffill().reindex(_dates).to_numpy()      # tuần/tháng: lấy VNINDEX tại ngày của nến
        rs_all = pd.Series(g["Giá đóng cửa"].to_numpy() / _mk, index=g.index)
        rs_ma = rs_all.rolling(20, min_periods=5).mean().loc[t.index]
        rs_t = rs_all.loc[t.index]
        _base = rs_t.dropna().iloc[0] if rs_t.notna().any() else 1.0
        rs_t, rs_ma = rs_t / _base * 100, rs_ma / _base * 100
        _above = (rs_t >= rs_ma).to_numpy()
        fig.add_hline(y=100, line_dash="dot", line_color="#9CA3AF", line_width=1, row=r, col=1)
        fig.add_trace(go.Scatter(x=x, y=rs_t, name="RS vs VNINDEX", line=dict(width=1.6, color="#16A34A" if _above[-1] else "#F23645"),
                                 hovertemplate="RS %{y:.1f}<extra></extra>"), row=r, col=1)
        fig.add_trace(go.Scatter(x=x, y=rs_ma, name="MA20 RS", line=dict(width=1.2, color="#F59E0B"),
                                 hovertemplate="MA20 RS %{y:.1f}<extra></extra>"), row=r, col=1)
        fig.update_yaxes(title_text="RS vs VNINDEX", title_font_size=10, row=r, col=1)
        r += 1
    if "MACD" in subs:
        fig.add_trace(go.Bar(x=x, y=t["MACD_hist"], name="Hist", showlegend=False,
                             marker_color=np.where(t["MACD_hist"] >= 0, "#16A34A", "#F23645")), row=r, col=1)
        fig.add_trace(line("MACD", "MACD", "#3B82F6", 1), row=r, col=1)
        fig.add_trace(line("MACD_sig", "Tín hiệu", "#F59E0B", 1), row=r, col=1)
        fig.update_yaxes(title_text="MACD 12-26-9", title_font_size=10, row=r, col=1)
        r += 1
    if "RSI" in subs:
        rsi_t = DV.rsi14(g["Giá đóng cửa"]).loc[t.index]            # RSI(14) Wilder, cùng công thức với phân tích phân kỳ
        fig.add_hrect(y0=30, y1=70, row=r, col=1, line_width=0, fillcolor="rgba(120,130,150,.08)")
        fig.add_trace(go.Scatter(x=x, y=rsi_t, name="RSI(14)", line=dict(width=1.4, color="#8B5CF6")), row=r, col=1)
        for y in (30, 70):
            fig.add_hline(y=y, line_dash="dot", line_color="#9CA3AF", line_width=1, row=r, col=1)
        # nối 2 pivot của tín hiệu phân kỳ (cùng quy tắc thẻ Phân tích RSI) trên RSI và trên giá
        if tf in ("D", "W", "M"):
            for s_ in DV.detect(g, tf):
                if pd.Timestamp(s_["d2"]) < x.iloc[0]:
                    continue
                cl_ = "#16A34A" if s_["dir"] == "up" else "#F23645"
                fig.add_trace(go.Scatter(x=[s_["d1"], s_["d2"]], y=[s_["r1"], s_["r2"]], mode="lines+markers", showlegend=False,
                                         line=dict(width=1.6, color=cl_), marker=dict(size=6, color=cl_),
                                         hovertext=s_["name"], hoverinfo="text"), row=r, col=1)
                fig.add_trace(go.Scatter(x=[s_["d1"], s_["d2"]], y=[s_["p1"], s_["p2"]], mode="lines+markers", showlegend=False,
                                         line=dict(width=1.4, dash="dot", color=cl_), marker=dict(size=5, color=cl_),
                                         hovertext=s_["name"], hoverinfo="text"), row=1, col=1)
        fig.update_yaxes(title_text="RSI 14", title_font_size=10, range=[0, 100], row=r, col=1)
        r += 1
    if "StochRSI" in subs:
        fig.add_trace(line("SRSI_K", "%K", "#F59E0B", 1), row=r, col=1)
        fig.add_trace(line("SRSI_D", "%D", "#3B82F6", 1), row=r, col=1)
        for y in (20, 80):
            fig.add_hline(y=y, line_dash="dot", line_color="#9CA3AF", line_width=1, row=r, col=1)
        fig.update_yaxes(title_text="StochRSI", title_font_size=10, row=r, col=1)

    pad = (max(ys) - min(ys)) * 0.04
    fig.update_yaxes(range=[min(ys) - pad, max(ys) + pad], row=1, col=1)

    # ---- Cột giá / chỉ số nằm bên PHẢI, thẻ giá hiện tại và giá trị mới nhất của từng khung chỉ báo (kiểu Finpath)
    fig.update_yaxes(side="right", title_text=None)
    last_c = float(t["Giá đóng cửa"].iloc[-1])
    prev_c = float(t["Giá đóng cửa"].iloc[-2]) if len(t) > 1 else last_c
    tag_col = "#16A34A" if last_c >= prev_c else "#F23645"
    fig.add_hline(y=last_c, line_dash="dot", line_color=tag_col, line_width=1, row=1, col=1)
    fig.add_annotation(xref="paper", yref="y", x=1, y=last_c, xanchor="left", yanchor="middle", showarrow=False,
                       text=f"<b>{last_c:,.2f}</b>", font=dict(size=11, color="#FFFFFF"), bgcolor=tag_col, borderpad=3)

    def _fv(v):                                   # 8.97M / 125K / 950
        return "-" if pd.isna(v) else (f"{v / 1e6:,.2f}M" if abs(v) >= 1e6 else f"{v / 1e3:,.1f}K" if abs(v) >= 1e4 else f"{v:,.0f}")

    def _hdr(sub, html_):                         # dòng giá trị ở góc trên trái của khung chỉ báo (hdr_right: góc dưới bên phải)
        if sub in subs:
            dom = fig.get_subplot(2 + subs.index(sub), 1).yaxis.domain
            if sub_hdr_right and not hdr_right:       # trang Cổ phiếu: góc trên phải, cách mép khung, nền mờ để không dính/đè lên đường giá
                fig.add_annotation(xref="paper", yref="paper", x=0.985, y=dom[1], xanchor="right", yanchor="top", yshift=-8, showarrow=False,
                                   align="right", text=html_, font=dict(size=11, color=TH.palette()["muted"]),
                                   bgcolor="rgba(14,27,23,0.78)", borderpad=4)
            elif (hdr_right if sub_hdr_right is None else sub_hdr_right):
                fig.add_annotation(xref="paper", yref="paper", x=0.996, y=dom[0], xanchor="right", yanchor="bottom", yshift=4, showarrow=False,
                                   align="right", text=html_, font=dict(size=11, color=TH.palette()["muted"]))
            else:
                fig.add_annotation(xref="paper", yref="paper", x=0.004, y=dom[1], xanchor="left", yanchor="top", showarrow=False,
                                   align="left", text=html_, font=dict(size=11, color=TH.palette()["muted"]))
    lr = t.iloc[-1]
    if "Khối lượng" in subs:
        _hdr("Khối lượng", f'VOL: <b style="color:#CBD2DC">{_fv(vol.iloc[-1])}</b>  MA20: <span style="color:#F59E0B">{_fv(vol_ma20.iloc[-1])}</span>')
    if "VNINDEX" in subs:
        _vcol = "#16A34A" if _vchg >= 0 else "#F23645"
        _hdr("VNINDEX", f'<b style="color:#CBD2DC">VNINDEX</b>  <b style="color:#CBD2DC">{_vlast:,.2f}</b>  <span style="color:{_vcol}">{_vchg:+.2f}%</span>' if _vlast == _vlast
             else "VNINDEX: chưa có dữ liệu trong vùng đang xem")
    if "RS vs VNINDEX" in subs:
        from stock_foundation_v310 import rs_description
        _st = rs_description(rs_t.iloc[-1], rs_ma.iloc[-1])
        _hdr("RS vs VNINDEX", f'RS = <b style="color:#CBD2DC">{rs_t.iloc[-1]:.1f}</b> | MA20 = <span style="color:#F59E0B">{rs_ma.iloc[-1]:.1f}</span>  {_st}')
    if "MACD" in subs:
        _hdr("MACD", f'MACD(12,26,9)<br>DIF: <span style="color:#3B82F6">{lr["MACD"]:.2f}</span>  '
                     f'DEA: <span style="color:#F59E0B">{lr["MACD_sig"]:.2f}</span>  MACD: <b style="color:#CBD2DC">{lr["MACD_hist"]:.2f}</b>')
    if "RSI" in subs:
        _hdr("RSI", f'RSI(14): <b style="color:#8B5CF6">{rsi_t.iloc[-1]:.2f}</b>')
    if "StochRSI" in subs:
        _hdr("StochRSI", f'StochRSI  %K: <span style="color:#F59E0B">{lr["SRSI_K"]:.1f}</span>  %D: <span style="color:#3B82F6">{lr["SRSI_D"]:.1f}</span>')
    if "Dual Ichimoku" in layers:                  # kéo trục tới hết phần mây tương lai (25 nến) như TradingView, không cắt cụt ở nến dự báo
        fx = max(fx, _cloud_end)
    fig.update_xaxes(range=[x.iloc[0], fx], rangeslider_visible=False)
    if tf == "D":
        fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"])])
    elif tf == "1H":
        # Hide nights/lunch/weekends on the chart axis, NOT in the data.
        fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"]),
                                      dict(bounds=[15, 9], pattern="hour"),
                                      dict(bounds=[11.5, 13], pattern="hour")])
    fig.update_xaxes(hoverformat="%d/%m/%Y %H:%M" if tf == "1H" else "%d/%m/%Y")
    if tf == "1H":
        fig.update_xaxes(tickformat="%H:%M\n%d/%m", tickangle=0,
                         ticks="outside", ticklen=4, tickfont=dict(size=11))
    else:
        fig.update_xaxes(tickformatstops=DATE_TICK_STOPS, tickangle=0,
                         ticks="outside", ticklen=4, tickfont=dict(size=11))
    if not subs:
        fig.update_xaxes(showticklabels=True, row=1, col=1)       # có khung chỉ báo phía dưới (Khối lượng...) thì nhãn ngày chỉ nằm ở đáy cùng, không lặp giữa các khung
    if metrics:
        # Bên trái: MÃ + GIÁ cạnh nhau (bỏ nhãn "Giá"), dòng phụ của giá nằm dưới mã. Bên phải mã: tên công ty (cỡ chữ bằng giá, hiện
        # đủ, tự xuống dòng) rồi O/H/L/C. Các chỉ số còn lại nằm ngay trên biểu đồ.
        import textwrap
        price_m = next((m for m in metrics if m["label"] == "Giá"), None)
        others = [m for m in metrics if m is not price_m]
        NAME_PX, NAME_LH = 21, 27                       # cỡ chữ tên; 27px mỗi dòng (đầu biểu đồ thu nhỏ để vùng vẽ rộng, cao hơn)
        NAME_WRAP = 105                                 # tên công ty hiện trên 1 hàng ngang (tên dài nhất ~63 ký tự); chỉ xuống dòng khi dài bất thường
        _nm = _chart_name(code) or ""
        name_lines = textwrap.wrap(_nm + name_suffix if _nm else "", NAME_WRAP)
        top, bot = 150, 10
        # Khối MÃ + GIÁ nâng lên để mép trên chữ mã ngang mép trên dòng tên công ty (đo từ ảnh thực tế: mã cao hơn ~33px so với vị trí cũ,
        # nằm ngang hàng đáy chỉ số); tên nhiều dòng thì mã nâng thêm theo để vẫn thẳng hàng với dòng tên đầu tiên.
        _dy = 26 + NAME_LH * (max(1, len(name_lines)) - 1)
        if price_m:
            # Mốc bắt đầu của tên công ty / chỉ số phải nằm sau hết chữ giá (mã dài + giá nhiều chữ số thì lấn sang tên); ước lượng theo px.
            # Giả định bề ngang vùng vẽ: ~850px ở trang Cổ phiếu, ~700px ở Livestream (cột hẹp hơn). Mã ngắn thì giữ nguyên code_w đã truyền vào.
            _need_px = int(_code_px(code) * 0.8) + 26 + sum(8 if ch_ in ".," else 16 for ch_ in str(price_m["value"])) + 26
            code_w = max(code_w, min(0.40, _need_px / (700 if hdr_right else 850)))
        step = (1 - code_w) / max(1, len(others))
        fig.add_annotation(xref="paper", yref="paper", x=0, y=1, xanchor="left", yanchor="bottom", yshift=27 + _dy, showarrow=False,
                           text=f"<b>{htmllib.escape(str(code))}</b>", font=dict(size=45))
        if price_m:
            _pc = price_m.get("px_color", "#E6EDF3")
            fig.add_annotation(xref="paper", yref="paper", x=0, y=1, xanchor="left", yanchor="bottom", xshift=int(_code_px(code) * 0.8) + 26,
                               yshift=46 + _dy, showarrow=False, text=f'<b>{price_m["value"]}</b>', font=dict(size=27, color=_pc),
                               hovertext=price_m.get("tip"))
            if price_m.get("px_chg"):
                fig.add_annotation(xref="paper", yref="paper", x=0, y=1, xanchor="left", yanchor="bottom", xshift=int(_code_px(code) * 0.8) + 28,
                                   yshift=32 + _dy, showarrow=False, text=price_m["px_chg"], font=dict(size=11, color=_pc))
            if price_m.get("sub"):
                fig.add_annotation(xref="paper", yref="paper", x=0, y=1, xanchor="left", yanchor="top", yshift=26 + _dy, showarrow=False,
                                   align="left", text="<br>".join(textwrap.wrap(str(price_m["sub"]), 36)),
                                   font=dict(size=10, color=price_m.get("color", "#8B95A5")), hovertext=price_m.get("tip"))
        # Mỗi chỉ số = 3 chú thích riêng (nhãn / giá trị / dòng phụ) xếp bằng yshift (px) để không đè nhau khi khác cỡ chữ
        for i, m in enumerate(others):
            base = dict(xref="paper", yref="paper", x=code_w + i * step, y=1, xanchor="left", showarrow=False, align="left")
            fig.add_annotation(**base, yanchor="bottom", yshift=50, text=m["label"], font=dict(size=10, color=TH.palette()["muted"]),
                               hovertext=m.get("tip"))
            fig.add_annotation(**base, yanchor="bottom", yshift=29, text=f'<b>{m["value"]}</b>', font=dict(size=18),
                               hovertext=m.get("tip"))
            if m.get("sub"):
                fig.add_annotation(**base, yanchor="top", yshift=27, text="<br>".join("<br>".join(textwrap.wrap(_ln, 34)) for _ln in str(m["sub"]).split("\n")),
                                   font=dict(size=10, color=m.get("color", "#8B95A5")), hovertext=m.get("tip"))
        # Chồng từ dưới lên: chỉ số -> O/H/L/C (70) -> tên công ty (86, mỗi dòng 27px) -> dòng thương hiệu
        # Mã chưa có tên công ty (vd. mã mới thêm): vẫn chừa chỗ cho 1 dòng tên, nếu không dòng thương hiệu tụt xuống đè lên mã và giá
        brand_y = 86 + NAME_LH * max(1, len(name_lines)) + 4
        _ma_row = _ma_row_html(code, split=hdr_right) if MA_LAYER in layers else ""
        if _ma_row and a.get("ma_values_source") == "EOD":
            _ma_row = '<span style="color:#8fa1b8">MA D/W/M · EOD</span>&nbsp;&nbsp;' + _ma_row
        # Dòng MA nằm sát mép trên biểu đồ; cụm chỉ số phía trên được nâng lên đúng bằng chiều cao các dòng ghi chú dưới chỉ số (TOP n NGÀNH...),
        # nên mã không có ghi chú thì dòng MA nằm sát ngay dưới hàng chỉ số, không chừa khoảng trống thừa.
        _sub_lines = max([sum(len(textwrap.wrap(_l, 34)) or 1 for _l in str(m_["sub"]).split("\n")) for m_ in others if m_.get("sub")] or [0])
        _ex = (13 * _sub_lines + (16 if "<br>" in _ma_row else 0)) if _ma_row else 0
        top = brand_y + 32 + _ex + (0 if hide_legend else 60)       # lề trên = phần đầu biểu đồ (+ dòng chú giải các đường nếu hiện)
        # Vùng vẽ (nến + các khung chỉ báo) = chiều cao nền - 240 như trước, cộng thêm HDR_GAIN px nhờ phần chữ đầu biểu đồ đã thu nhỏ;
        # chiều cao tổng của hình = vùng vẽ + lề trên + lề dưới, nên vùng vẽ luôn cao hơn trước dù tên công ty xuống dòng hay không.
        HDR_GAIN = 70
        ph = (height - 240) + HDR_GAIN
        height = ph + top + bot
        fig.add_annotation(xref="paper", yref="paper", x=0, y=1, xanchor="left", yanchor="bottom", yshift=brand_y, showarrow=False,
                           text=_brand_tag(), font=dict(size=18))
        if name_lines:
            fig.add_annotation(xref="paper", yref="paper", x=code_w, y=1, xanchor="left", yanchor="bottom", yshift=86, showarrow=False,
                               align="left", text="<br>".join(htmllib.escape(x_) for x_ in name_lines),
                               font=dict(size=NAME_PX, color=TH.palette()["txt"]))
        fig.add_annotation(xref="paper", yref="paper", x=code_w, y=1, xanchor="left", yanchor="bottom", yshift=70, showarrow=False,
                           align="left", text=_ohlc_header(code, tf, g))
        if _ma_row:
            for _an in fig.layout.annotations:           # đẩy cụm chỉ số phía trên lên _ex px, nhường chỗ cho dòng MA sát mép trên biểu đồ
                if _an.xref == "paper" and _an.yref == "paper" and _an.y == 1:
                    _an.yshift = (_an.yshift or 0) + _ex
            fig.add_annotation(xref="paper", yref="paper", x=code_w, y=1, xanchor="left", yanchor="bottom", yshift=4, showarrow=False,
                               align="left", text=_ma_row, font=dict(size=12))
        fig.update_layout(height=height, template=TH.plotly_template(), margin=dict(l=10, r=62, t=top, b=bot),
                          legend=dict(orientation="h", yanchor="bottom", y=1 + (brand_y + 34 + _ex) / ph, font=dict(size=10)))
    elif mobile:
        # điện thoại: chú thích xuống dưới đáy biểu đồ (nhiều dòng cũng không đè lên chỉ số / thanh công cụ)
        fig.update_layout(height=height, template=TH.plotly_template(), margin=dict(l=10, r=54, t=20, b=130),
                          legend=dict(orientation="h", yanchor="top", y=-0.035, font=dict(size=10)))
    else:
        _title = (f'<b style="color:{TH.palette()["txt"]}">{htmllib.escape(title_text)}</b>' if title_text else _brand_tag())
        fig.add_annotation(xref="paper", yref="paper", x=0, y=1, xanchor="left", yanchor="bottom", yshift=(12 if hide_legend else 58), showarrow=False,
                           text=_title, font=dict(size=22))
        fig.update_layout(height=height, template=TH.plotly_template(), margin=dict(l=10, r=62, t=(50 if hide_legend else 96), b=10),
                          legend=dict(orientation="h", y=1.04, font=dict(size=10)))
    TH.style_fig(fig)
    fig.update_layout(legend=dict(font=dict(color=TH.palette()["txt"])))
    if TH.is_dark():
        fig.update_layout(paper_bgcolor="#181D28", plot_bgcolor="#181D28")
        fig.update_xaxes(gridcolor="#303B4D")
        fig.update_yaxes(gridcolor="#303B4D")
    fig.update_layout(meta=dict(vn_code=str(code), vn_tf=tf))      # draw_tools.py dựa vào đây để gắn thanh vẽ đúng biểu đồ (Livestream có cả Ngày và Tuần)
    if hide_legend:
        fig.update_layout(showlegend=False)
    _tags = []                                              # nhãn giá ở cột giá bên phải: (giá, màu nền, màu chữ)
    if "Dual Ichimoku" in layers:
        _tags += IDU.price_tags(g, len(t), lambda k_: future_date(_last, tf, k_))      # Tenkan / Kijun / Span B / Lead 1
    if "MA20" in layers:
        _m20 = pd.to_numeric(t["MA20"], errors="coerce").dropna()
        if len(_m20):
            _tags.append((float(_m20.iloc[-1]), MA20_COLOR, "#FFFFFF"))               # giá MA20 ở nến cuối
    if _tags:
        # Các nhãn tự đẩy lệch (px) để nhãn gần giá nhau không đè lên nhau và không đè nhãn giá hiện tại
        _yr = fig.layout.yaxis.range
        _ph = (fig.layout.height - fig.layout.margin.t - fig.layout.margin.b) * heights[0]
        _ppu = _ph / (_yr[1] - _yr[0]) if _yr else 0
        if _ppu > 0:
            _cur, _gap = last_c * _ppu, 23.0
            _pos = []
            for _v, _bg, _fg in sorted(_tags, key=lambda t_: -t_[0]):
                if _yr[0] <= _v <= _yr[1]:
                    _pos.append([_v * _ppu, _v, _bg, _fg])
            _prev = _cur                                  # nhãn giá hiện tại đứng yên; các nhãn phía trên xếp dần lên, phía dưới xếp dần xuống
            for _r in sorted((r_ for r_ in _pos if r_[0] >= _cur), key=lambda r_: r_[0]):
                _r[0] = _prev = max(_r[0], _prev + _gap)
            _prev = _cur
            for _r in sorted((r_ for r_ in _pos if r_[0] < _cur), key=lambda r_: -r_[0]):
                _r[0] = _prev = min(_r[0], _prev - _gap)
            for _p, _v, _bg, _fg in _pos:
                fig.add_annotation(xref="paper", yref="y", x=1, y=_v, xanchor="left", yanchor="middle", showarrow=False,
                                   yshift=_p - _v * _ppu, text=f"{_v:,.2f}", font=dict(size=11, color=_fg), bgcolor=_bg, borderpad=3)
    if mobile:
        fig.update_layout(dragmode=drag)
        if drag is False:                      # chế độ "Cuộn trang": khóa mọi thao tác kéo/zoom để biểu đồ không giữ cử chỉ vuốt
            fig.update_xaxes(fixedrange=True)
            fig.update_yaxes(fixedrange=True)
    return fig


MOBILE_MODES = ["Cuộn trang", "Kéo & zoom"]


def _restore_stock_layers(key, defaults):
    # Callback runs before widgets are rebuilt. Never assign a button's state.
    st.session_state[key] = list(defaults)


def reset_stock_layers(key, defaults=None):
    # Button keys must NOT start with min302_ (workspace state persistence).
    preset = tuple(LAYER_DEFAULT if defaults is None else defaults)
    st.button("Chỉ báo mặc định", key="stock_layers_reset_" + key,
              help="Khôi phục các lớp chỉ báo mặc định.",
              on_click=_restore_stock_layers, args=(key, preset))


def desktop_chart_opts():
    """Wheel zoom within loaded candles; matched time axes move together."""
    return {"displayModeBar": True, "displaylogo": False, "scrollZoom": True, "doubleClick": "reset"}


def mobile_chart_opts(mode: str):
    """Điện thoại. 'Cuộn trang': khóa kéo/zoom, vuốt trang không bị biểu đồ giữ lại (dùng thanh 'Số nến hiển thị' để phóng to).
    'Kéo & zoom': một ngón kéo ngang để xem, có thanh công cụ phóng to / thu nhỏ / đặt lại, chạm đúp để đặt lại."""
    if mode == "Kéo & zoom":
        return "pan", {"displayModeBar": True, "displaylogo": False, "scrollZoom": True, "doubleClick": "reset",
                       "modeBarButtonsToRemove": ["zoom2d", "select2d", "lasso2d", "toImage", "hoverClosestCartesian",
                                                  "hoverCompareCartesian", "toggleSpikelines"]}
    return False, {"displayModeBar": False, "scrollZoom": False}


def is_mobile() -> bool:
    """Nhận diện điện thoại qua User-Agent (Streamlit >= 1.37); không nhận diện được thì coi là máy tính."""
    try:
        ua = (st.context.headers.get("User-Agent") or "").lower()
    except Exception:  # noqa: BLE001
        return False
    return any(k in ua for k in ("iphone", "android", "mobile", "ipad"))


def metrics_html(metrics, code="", name="") -> str:
    """Điện thoại: mã + giá cạnh nhau, tên công ty (cỡ chữ bằng giá, hiện đủ) rồi lưới chỉ số 2 cột."""
    price_m = next((m for m in metrics if m["label"] == "Giá"), None)
    cells = []
    for m in metrics:
        if m is price_m:
            continue
        sub = (f'<div class="cm-sub" style="color:{m.get("color", "#8B95A5")}">{htmllib.escape(str(m["sub"])).replace(chr(10), "<br>")}</div>' if m.get("sub") else "")
        cells.append(f'<div class="cm-item"><div class="cm-lab">{htmllib.escape(m["label"])}</div>'
                     f'<div class="cm-val">{htmllib.escape(str(m["value"]))}</div>{sub}</div>')
    head = ""
    if code:
        _pc = price_m.get("px_color", "var(--txt2)") if price_m else ""
        price = (f'<span class="cm-price" style="color:{_pc}">{htmllib.escape(str(price_m["value"]))}'
                 + (f'<span style="display:block;font-size:13px;font-weight:600">{htmllib.escape(price_m["px_chg"])}</span>' if price_m.get("px_chg") else "")
                 + '</span>') if price_m else ""
        head = f'<div class="cm-head"><span class="cm-code">{htmllib.escape(str(code))}</span>{price}</div>'
        if name:
            head += f'<div class="cm-name">{htmllib.escape(str(name))}</div>'
        if price_m and price_m.get("sub"):
            head += f'<div class="cm-sub" style="color:{price_m.get("color", "#8B95A5")};margin-bottom:6px">{htmllib.escape(str(price_m["sub"]))}</div>'
    return ('<style>.cm-grid{display:grid;grid-template-columns:1fr 1fr;gap:12px 14px;margin:4px 0 6px}'
            '.cm-lab{font-size:12px;color:var(--muted)}.cm-val{font-size:24px;font-weight:800;line-height:1.25;color:var(--txt2)}'
            '.cm-sub{font-size:11.5px;line-height:1.35}.cm-code{font-size:56px;font-weight:800;line-height:1.1;color:var(--txt2)}'
            '.cm-head{display:flex;align-items:baseline;gap:14px;flex-wrap:wrap;margin:2px 0 2px}'
            '.cm-price{font-size:24px;font-weight:800;color:var(--txt2)}'
            '.cm-name{font-size:24px;line-height:1.3;color:var(--txt);margin:0 0 4px}</style>'
            + head + '<div class="cm-grid">' + "".join(cells) + '</div>')


# Thanh chọn khoảng thời gian dưới biểu đồ (kiểu TradingView): mỗi mốc = số nến hiển thị gần nhất; trục giá tự co giãn theo vùng chọn
RANGE_OPTS = {"1H": [("5D", 25), ("1M", 110), ("3M", 320), ("Tất cả", None)],
              "D": [("5D", 5), ("1M", 22), ("3M", 65), ("6M", 130), ("1Y", 250), ("2Y", 500), ("3Y", 750), ("Tất cả", None)],
              "W": [("3M", 13), ("6M", 26), ("1Y", 52), ("2Y", 104), ("3Y", 156), ("5Y", 260), ("Tất cả", None)],
              "M": [("1Y", 12), ("2Y", 24), ("3Y", 36), ("5Y", 60), ("10Y", 120), ("Tất cả", None)]}
RANGE_DEFAULT = {"1H": "1M", "D": "1Y", "W": "3Y", "M": "10Y"}


def _range_opts(tf: str, n_total: int) -> list:
    """Chỉ giữ các mốc không dài hơn số nến thật sự có của mã (mã / khung ngắn hơn 10 năm thì không hiện 10Y); luôn có 'Tất cả'."""
    return [lb for lb, n in RANGE_OPTS[tf] if n is None or n <= n_total]


def _range_key(tf: str, n_total: int, ns: str = "") -> str:
    return f"{ns}rng_{tf}_{len(_range_opts(tf, n_total))}"        # khoá đổi theo danh sách mốc để không giữ lại lựa chọn không còn tồn tại


def _range_default(tf: str, opts: list, dflt=None) -> str:
    d = dflt or RANGE_DEFAULT[tf]
    return d if d in opts else "Tất cả"


def range_bars(tf: str, n_total: int, ns: str = "", dflt=None) -> int:
    """Số nến theo mốc đang chọn (đọc từ session_state nên dùng được trước khi thanh chọn được vẽ ở dưới biểu đồ)."""
    opts = _range_opts(tf, n_total)
    sel = st.session_state.get(_range_key(tf, n_total, ns))
    if sel not in opts:
        sel = _range_default(tf, opts, dflt)
    n = dict(RANGE_OPTS[tf]).get(sel)
    return max(2, min(n or n_total, n_total))


def range_bar_ui(tf: str, n_total: int, ns: str = "", dflt=None):
    opts = _range_opts(tf, n_total)
    d_ = _range_default(tf, opts, dflt)
    if hasattr(st, "pills"):
        st.pills("Khoảng thời gian", opts, selection_mode="single", default=d_, key=_range_key(tf, n_total, ns), label_visibility="collapsed")
    else:
        st.radio("Khoảng thời gian", opts, index=opts.index(d_), horizontal=True, key=_range_key(tf, n_total, ns), label_visibility="collapsed")


def pick_layers(default=None, key=None):
    _defaults = LAYER_DEFAULT if default is None else default
    if hasattr(st, "pills"):
        sel = st.pills("Lớp hiển thị", LAYER_OPTS, selection_mode="multi", default=_defaults, key=key,
                       label_visibility="collapsed")
        return sel or []
    return st.multiselect("Lớp hiển thị", LAYER_OPTS, default=_defaults, key=key)


# ------------------------------------------------------------------ TRANG 2: CỔ PHIẾU
def _toggle_watch(code: str):
    """Bấm ngôi sao: thêm / bỏ mã khỏi Watchlist (data/watchlist_cua_toi.csv, cùng nguồn với mục ⭐ Watchlist)."""
    try:
        w = MW.load()
        if code in set(w["Mã"]):
            err, msg = MW.save(w[w["Mã"] != code]), f"Đã bỏ {code} khỏi Watchlist"
        else:
            err, msg = MW.save(MW.add_codes(w, [code])), f"Đã thêm {code} vào Watchlist ⭐"
    except Exception as e:  # noqa: BLE001
        err, msg = str(e), ""
    st.session_state["wl_ver"] = st.session_state.get("wl_ver", 0) + 1          # để trang Watchlist nạp lại danh sách
    st.session_state["_star_msg"] = ("error", f"Không lưu được Watchlist: {err}") if err else ("ok", msg)


_STAR_CSS = """<style>
.st-key-wl_star button{border-color:rgba(245,197,66,.5);padding:.1rem .8rem}
.st-key-wl_star button p{font-size:28px;line-height:1.1;color:#F5C542}
.st-key-wl_star button:hover{border-color:#F5C542;background:rgba(245,197,66,.12)}
</style>"""


def _chart_metrics(code, info, stock_meta=None) -> list[dict]:
    """Các chỉ số ở đầu biểu đồ (Giá + % từ đáy / đỉnh, Vol vs MA10, P/E, P/B, ROE, Vốn hóa, % Freefloat). Dùng chung cho trang Cổ phiếu và Livestream."""
    _sw_text, _, _sw_tip, _ = swing_view(info)
    _sw_col = "#E5586A" if info.get("Swing_kind") == "down" else ("#8B95A5" if info.get("Swing_bear", False) else "#25A879")
    chart_metrics = [
        {"label": "Giá", "value": f"{info['Giá']:,.2f}", "sub": (_sw_text if _sw_text != "—" else ""), "color": _sw_col, "tip": _sw_tip,
         **_price_change(code)},
        {"label": "Vol vs MA10", "value": f"{info['Vol/Avg10']:.1f}x" if pd.notna(info["Vol/Avg10"]) else "-"},
    ]
    # Cạnh Vol: P/E, P/B, ROE, Vốn hóa (cùng nguồn với thẻ ở Bộ lọc) và % freefloat (chỉ hiện khi đã có số trong data/thong_tin_chung.csv)
    if str(code).upper() not in E.INDEX_CODES:
        _wm = _wb_meta(code) if stock_meta is None else stock_meta
        _na = lambda v: "-" if v in (None, "", "Chưa có") else v
        chart_metrics += [
            {"label": "P/E", "value": _na(_wm.get("P/E")), "sub": "Thua lỗ" if str(_wm.get("P/E", "")).startswith("-") else ""},
            {"label": "P/B", "value": _na(_wm.get("P/B"))},
            {"label": "ROE", "value": _na(_wm.get("ROE")), "sub": _roe_rank_note(code) if not (stock_meta or {}).get("_canonical_v302") else "", "color": "#25A879"},
            {"label": "Vốn hóa", "value": _na(_wm.get("Vốn hóa")), "sub": _cap_rank_note(code) if not (stock_meta or {}).get("_canonical_v302") else "", "color": "#25A879"},
        ]
        try:
            _ff = pd.to_numeric(ST._read_csv_by_code(ST.INFO_PATH).at[str(code).upper(), "%freefloat"], errors="coerce")
        except Exception:  # noqa: BLE001
            _ff = float("nan")
        if pd.notna(_ff):
            chart_metrics.append({"label": "% Freefloat", "value": f"{float(_ff):.1f}%"})

    return chart_metrics


@st.cache_data(show_spinner=False, max_entries=2)
def _all_eod_symbols_cached(path, mtime_ns):
    return EAO.list_symbols(path)


@st.cache_data(show_spinner=False, max_entries=8)
def _single_eod_symbol_cached(path, mtime_ns, code):
    return EAO.read_symbol(path, code)


@st.cache_data(show_spinner=False, max_entries=8)
def _native_hourly_symbol_cached(path, mtime_ns, code):
    return NH.read_symbol(path, code)


@st.cache_data(ttl=600, max_entries=16, show_spinner="Đang tải nến DNSE...")
def _dnse_chart_cached(code, tf, api_key, api_secret):
    # Credentials are used solely for server-side authentication; never logged.
    return DC.fetch(code, tf, api_key, api_secret)


def page_stock():
    from stock_workspace_v302 import preserve_state, valuation
    from stock_navigation_v311 import render_views, chart_identity, chart_config, presets, anchor, nav, render_layer_controls
    from stock_compact_header_v3314 import compact_css, technical_first
    from stock_flat_navigation_v33162 import render_research_menu as _min33162_menu, INDEX as _min33162_index
    from chart_toolbar_v3193 import tf_label, quote_html, compact_defaults, add_indicator
    from adaptive_chart_v3192 import adaptive_rebalance as _adapt3193
    from stock_chart_layout_v312 import rebalance as rebalance3193
    from chart_workspace_v3194 import workspace_css
    from stock_inline_toolbar_v3315 import inline_css, plot_key
    from stock_inline_toolbar_v33151 import hotfix_css, inject as _min33151_inject
    preserve_state(st.session_state)

    # All symbols present in the saved EOD file, including excluded or stale ones.
    all_eod = _all_eod_symbols_cached(EOD_CSV, os.path.getmtime(EOD_CSV)) if data_mode == MODE_EOD else []
    codes = sorted(set(res_df["Mã"].astype(str).str.upper()) | set(INDEX_LIST) | set(all_eod))
    saved = st.session_state.get("selected_code")
    # V3314: reserve the real visual chart and nav before resolving the selected ticker.
    # The selector, watchlist, timeframe and indicators are native widgets in ONE row.
    st.html(workspace_css()+compact_css()+inline_css())
    st.html(hotfix_css())
    _min3314_nav = st.container(key="min3314_nav_slot", gap=None)
    _min3314_warnings = st.container(gap=None)
    _min3313_chart_root = st.container(key="min3313_chart_first", gap=None)
    _min3313_quick_root = st.container(key="min3313_quick_after_chart", gap="small")
    with _min3313_chart_root:
        _min3314_technical_anchor = st.container(gap=None)
        # V3315: source warnings/controls stay above the chart workspace so the
        # title-row toolbar is aligned to the chart, not to a variable-height caption.
        _min3194_context = st.container(gap=None)
        with st.container(key="min3194_chart_workspace",gap=None):
            with st.container(key="min3194_quote_fallback",gap=None):
                _min3193_quote_slot = st.empty()
            with st.container(key="min3193_chart_toolbar",gap=None):
                c1, c_star, c2, _min3193_icol, c_settings = st.columns([2.7,.8,1.3,2.3,1.1],gap="small",vertical_alignment="center")
            _min3194_plot = st.container(key="min3194_plot",gap=None)
            _min33151_inject()
        _min3193_alert = st.container(gap=None)
    code = c1.selectbox("Mã cổ phiếu", codes, index=codes.index(saved) if saved in codes else 0, label_visibility="collapsed", help="Chọn mã cổ phiếu hoặc chỉ số")
    _settings_popover = c_settings.popover("⚙",use_container_width=True,help="Ghi chú dữ liệu và cài đặt mô phỏng")
    st.session_state["selected_code"] = code
    with c_star:                                    # ngôi sao: bấm để thêm / bỏ mã khỏi Watchlist
        st.html(_STAR_CSS)
        if code in INDEX_LIST:
            st.caption("")
        else:
            try:
                _watched = code in set(MW.load()["Mã"])
            except Exception:  # noqa: BLE001
                _watched = False
            st.button("★" if _watched else "☆", key="wl_star", on_click=_toggle_watch, args=(code,),
                      help=("Đang trong Watchlist. Bấm để bỏ theo dõi." if _watched else "Bấm để thêm mã này vào Watchlist."))
    _sm = st.session_state.pop("_star_msg", None)
    if _sm:
        (st.toast if _sm[0] == "ok" else st.error)(_sm[1])
    _is_index = code in INDEX_LIST or code in E.INDEX_CODES
    _px_rows = latest_df.loc[latest_df["Mã"].astype(str).str.upper().eq(code), "Giá đóng cửa"]
    _px = float(_px_rows.iloc[0]) * 1000 if data_mode == MODE_EOD and len(_px_rows) == 1 else None
    _day = str(latest_date)[:10] if _px is not None else None
    _stock_meta, _valuation_note = valuation(code, _wb_meta(code), _px, _day) if not _is_index else ({}, '')
    if not _is_index:
        _stock_meta['Vốn hóa'] = _wb_meta(code)['Vốn hóa']
        _cap_record = _stock_master_caps(WY_KEY).get(code, {})
        _valuation_note += ' · Vốn hóa hiển thị dùng Stock Master chung; nguồn: ' + str(_cap_record.get('source') or 'chưa có') + ', ngày nguồn: ' + str(_cap_record.get('source_day') or 'chưa xác minh') + '. Cơ sở FA chuyên ngành không thay đổi.'
    # One-page company workspace. Retire the former per-company radio, not market-wide tools.
    st.session_state.pop("min302_workspace", None)
    with _settings_popover:
        st.markdown("**Ghi chú dữ liệu**")
        if _MIN315_PRICE_LEGEND: st.caption("Màu tím/xanh lơ: trần/sàn chính thức hoặc ước tính từ EOD nếu thiếu giới hạn cùng ngày. Dấu *: ước tính, chưa xác minh giá tham chiếu chính thức.")
        for _note in header(compact=True): st.caption(_note)
        if not _is_index: st.caption(_valuation_note)
        if data_mode == MODE_EOD: st.caption(f"Kho EOD: {len(all_eod)} mã · 1H: VCI nguyên gốc · 1D/1W/1M: EOD đã xác nhận.")
    with _min3314_warnings:
        if _MARKET_EOD_STALE: st.warning("Dữ liệu EOD chưa cập nhật; chỉ dùng nghiên cứu lịch sử.")
        if code in _sess.index and int(_sess.loc[code]) < 60:
            st.warning(f"{code}: chưa đủ 60 phiên; chỉ báo dài hạn và backtest có thể thiếu.")

    _events_done = False
    # Versioned module avoids stale symbol imports during Streamlit hot reload.
    _phr_unified=lambda symbol: False
    _phr_header=lambda symbol, metrics: metrics
    if code == "PHR":
        try:
            from stock_research_unified_v3172 import enabled as _phr_unified, NAV as _phr_nav, header_metrics as _phr_header, render as _render_phr_unified, render_summary as _phr_summary_impl
        except ImportError:
            import logging
            logging.exception("PHR V3.1.7.2 import failed; using standard stock view")
            _phr_unified=lambda symbol: False
            _phr_header=lambda symbol, metrics: metrics
            st.warning("Research PHR chưa sẵn sàng; sử dụng giao diện cổ phiếu chuẩn.")
    def _render_phr_summary(st,code,header=""):
        return _phr_summary_impl(st,code,header=header,dark=TH.is_dark())
    from stock_research_layout_v3318f3e1a import enabled as _layout_enabled, NAV as _layout_nav, render_nav as _layout_render_nav, single_identity as _layout_single_identity
    _layout_pilot=not _is_index and _layout_enabled(code)
    _hose_premium=_layout_pilot and code not in ("PHR", "IDC")
    _hose_summary_slot=None
    _overview_header=None
    _phr_top=None
    from company_profile_v3318f3e2d import menu as _profile_menu, render as _render_company_profile
    _separate_profile=not _is_index and (_phr_unified(code) or _layout_pilot)
    if _phr_unified(code): _phr_nav=_profile_menu(_phr_nav)
    if _layout_pilot: _layout_nav=_profile_menu(_layout_nav)
    with _min3314_nav:
        if _is_index:
            _min33162_menu(st, list(_min33162_index), lambda: nav(st,list(_min33162_index)), NAV.goto)
        elif _phr_unified(code):
            _min33162_menu(st, technical_first(_phr_nav), lambda: nav(st,technical_first(_phr_nav)), NAV.goto)
        elif _layout_pilot:
            _min33162_menu(st, list(_layout_nav), lambda: _layout_render_nav(st,lambda ui,items: nav(ui,_layout_nav)), NAV.goto)
        else:
            # Preserve the original standard OnePage destinations and labels.
            _stock_items=technical_first([("chart","Tổng quan"),("technical","Kỹ thuật"),("overview","Doanh nghiệp"),("finance","Tài chính"),("valuation","Định giá"),("sector-strength","Sức mạnh ngành"),("flow","Dòng tiền"),("events","Tin & sự kiện")])
            _min33162_menu(st, _stock_items, lambda: nav(st,_stock_items), NAV.goto)

    _min3178_compact = code == "PHR"
    if _hose_premium: _min3178_compact = True
    with _min3313_quick_root:
        if not _is_index and not _separate_profile:
            anchor(st,"chart")
        summary_slot = st.container() if not _min3178_compact else st.container(key="min3178_technical")
        # Streamlit preserves allocation order even when content is populated later.
        if _separate_profile:
            anchor(st,"chart")
            if _phr_unified(code):
                _phr_top=st.empty()
                with _phr_top.container():
                    _render_phr_summary(st,code)
            else:
                _overview_header=st.empty()
                _hose_summary_slot=st.empty()

    def _render_sector_strength3189():
        from stock_navigation_v311 import anchor
        if data_mode != MODE_EOD:
            anchor(st,'sector-strength')
            st.caption('Sức mạnh ngành: cần dữ liệu EOD cùng phiên; không trộn với giá realtime.')
            return
        try:
            from sector_preview_v33181b28 import configured as _stock_b30_configured
            _stock_b30_doc = _stock_b30_configured(st, latest_date)
            if _stock_b30_doc is not None:
                anchor(st,'sector-strength')
                from sector_preview_ui_v33181b28 import stock as _stock_b30_render
                return _stock_b30_render(st,_stock_b30_doc,load_eod(EOD_CSV, os.path.getmtime(EOD_CSV)),latest_date,code,NAV.goto)
            from stock_sector_strength_v3189 import render as _sector_strength
            from live_peer_fa import make_lookup
            _caps,_funds=_wb_meta_maps(WY_KEY)
            _sector_strength(st,code,WL.GROUPS,raw,mkt,mkt_src,res_df,frames['D'],latest_date,_caps,make_lookup(frames['D'],_funds,latest_date,st=st),TH.is_dark(),open_symbol=_cap_open)
            from sector_universe_ui_v33181 import render_stock as _sector_universe_stock
            _sector_universe_stock(st, raw, latest_date, code)
        except (OSError,ValueError,TypeError,KeyError,ImportError,AttributeError,IndexError) as exc:
            st.caption('Chưa thể hiển thị sức mạnh ngành: '+type(exc).__name__+'. Không ảnh hưởng phân tích cổ phiếu hiện tại.')

    def _company_profile_below_chart():
        if _is_index:
            return
        from stock_onepage_v3060 import render as _render_company
        def _flow():
            from foreign_session_card import render as _foreign
            if _phr_unified(code):
                from phr_money_flow_v3318f2 import render as _phr_flow_f2
                _phr_flow_f2(st, code, frames["D"], latest_date, dark=TH.is_dark(), eod=data_mode == MODE_EOD)
            elif _layout_pilot:
                from phr_money_flow_v3318f2 import render as _shared_flow_f2
                _shared_flow_f2(st, code, frames["D"], latest_date, dark=TH.is_dark(), eod=data_mode == MODE_EOD, shared=True)
            else:
                _foreign(code, frames["D"], latest_date, key="stock", dark=TH.is_dark())
            # DNSE remains opt-in; collapse it for premium layouts.
            def _optional_dnse():
                if st.checkbox("Hiển thị dòng tiền DNSE (nếu đã cấu hình)", key="min302_onepage_dnse_flow"):
                    from dnse_online_private import render as _dnse
                    _dnse(code, frames["D"], latest_date, key="stock", dark=TH.is_dark())
            if _phr_unified(code) or _layout_pilot:
                with st.expander("Dòng tiền DNSE (tùy chọn)", expanded=False):
                    _optional_dnse()
            else:
                _optional_dnse()
        try:
            if _separate_profile:
                try: _render_company_profile(st,code,dark=TH.is_dark())
                except (OSError,ValueError,TypeError,KeyError,ImportError,ArithmeticError):
                    st.caption("Hồ sơ DN chưa đọc được nguồn; các mục nghiên cứu khác vẫn hiển thị.")
            if _phr_unified(code):
                _render_phr_unified(st, code, WL.GROUPS, _stock_meta, _px, _day, _valuation_note, flow=_flow, show_summary=False, interactive=True, dark=TH.is_dark(), events=_upcoming_events_below_chart, sector_strength=_render_sector_strength3189, separate_profile=_separate_profile)
            else:
                _render_company(code, WL.GROUPS, _stock_meta, _px, _day, _valuation_note, flow=_flow, frames_d=frames["D"], asof_prices=latest_date, events=_upcoming_events_below_chart, foundation=True, navigation=True, sector_strength=_render_sector_strength3189, premium_summary_slot=_hose_summary_slot, separate_profile=_separate_profile)
        except (OSError, ValueError, TypeError, KeyError, ImportError) as _err:
            st.warning("Chưa thể hiển thị đầy đủ hồ sơ doanh nghiệp. Biểu đồ và phân tích kỹ thuật vẫn được giữ nguyên.")
        if not _events_done:
            _upcoming_events_below_chart()

    with _min3314_technical_anchor:
        if _is_index:
            anchor(st,"chart")
        anchor(st,"technical")
    tf = c2.selectbox("Khung thời gian", ["1H", "D", "W", "M"], index=1, format_func=tf_label, key="min302_tf", label_visibility="collapsed", help="1h: 1 giờ · D: Ngày · W: Tuần · M: Tháng")
    _indicator_menu = _min3193_icol.popover("ƒx Chỉ báo",use_container_width=True)
    def _min3193_quote(value, metric, source):
        _min3193_quote_slot.html(quote_html(code,_chart_name(code),value,change=metric.get("px_chg",""),color=metric.get("px_color",""),source=source))
    _min3193_quote(None,{},"Chưa có giá nến")
    # MIN_VIP_SCORE_BRIDGE_CHART_LIVE_20261124
    # MIN_VIP_SCORE_CARDS_BELOW_CHART_V2_20261124
    from vip_score_bridge import render_vip_scores as _render_vip_scores_chart

    def _upcoming_events_below_chart():
        nonlocal _events_done
        if not _is_index and not _events_done:
            _events_done=True
            from stock_events_v3055 import render as _render_events
            from research_refinement_v3185 import news_heading
            from news_sources_v3185 import render as _render_stock_news
            anchor(st,"events")
            st.html(news_heading(TH.is_dark()))
            _render_stock_news(st, code, _chart_name(code))
            _render_events(code, hide_empty=False)

    def _stock_score_panel_below_chart(side=False):
        return _render_vip_scores_chart(code, frames["D"], res_df, _wb_meta_maps(WY_KEY)[1], latest_date,
                                 key="vip_scores_stock_chart", mode="stock_compact" if not side else "stock_side")

    # Chart-only DNSE mode: leave EOD/VCI scanners, VIP, forecasts, Backtest,
    # index pages, Redis, and R2 workflows untouched. Fail closed on DNSE errors.
    if tf not in ("D", "W", "M") and DC.enabled(st.secrets):
        _cfg = st.secrets.get("dnse_chart", {})
        try:
            _candles = _dnse_chart_cached(code, tf, str(_cfg.get("api_key", "")),
                                          str(_cfg.get("api_secret", "")))
        except (DC.CandleSourceError, ValueError, OSError, KeyError) as _err:
            st.error(f"DNSE {tf}: {type(_err).__name__}: {_err}")
            st.info("Không thay bằng nến EOD/VCI hoặc nến 15 phút. Kiểm tra quyền API và định dạng dữ liệu DNSE.")
            _company_profile_below_chart()
            return
        if len(_candles) < 2:
            st.warning(f"DNSE {tf}: {code} chưa có đủ hai nến OHLCV hợp lệ.")
            _company_profile_below_chart()
            return
        _g = E.add_indicators(_candles)
        _source = "nến 1D DNSE gộp theo tháng" if tf == "M" else f"nến {tf} DNSE nguyên gốc"
        _last = pd.Timestamp(_g["Ngày"].iat[-1])
        _min3194_context.caption(f"Biểu đồ: {_source} · {_last:%d/%m/%Y %H:%M} (giờ VN) · {len(_g)} nến. "
                   "Dữ liệu tài chính và bộ lọc vẫn từ kho EOD/nguồn khác.")
        if len(_g) < 129:
            _min3194_context.caption("Ichimoku dài hạn có thể chưa đủ lịch sử để hiển thị.")
        # Match Livestream: show the D/W MA values row and draw the MA20 curve.
        # MA row values come from confirmed EOD; MA20 curve is native DNSE bars.
        with _indicator_menu:
            _hour_defaults = compact_defaults(LAYER_OPTS)
            reset_stock_layers("min302_layers_dnse", _hour_defaults)
            _hour_allowed = {MA_LAYER, "MA20", "Bollinger", "Dual Ichimoku", "EMA 50/200", "Hull Suite", "Supertrend", "Khối lượng", "MACD", "RSI", "StochRSI"}
            _hour_opts=[x for x in LAYER_OPTS if x in _hour_allowed and x != MA_LAYER]
            add_indicator(st,"min302_layers_dnse",_hour_opts,_hour_defaults)
            _layers = render_layer_controls(st,_hour_opts,"min302_layers_dnse",_hour_defaults)
        if len(_g) < 30:
            _layers = [x for x in _layers if x == "Khối lượng"]
        _close = float(_g["Giá đóng cửa"].iat[-1])
        _prev = float(_g["Giá đóng cửa"].iat[-2])
        _delta = _close - _prev
        _pct = _delta / _prev * 100 if _prev else 0.0
        _px_state = PC.display(code, _close, day=_last, prev=_prev, session=tf == "D")
        _pc = _min_price_text_color(_px_state)
        _info = stock_row(code)
        if _info is not None:
            _metrics = _phr_header(code, _chart_metrics(code, _info, _stock_meta if not _is_index else None))
        else:
            _metrics = [{"label": "Giá", "value": "—"}]
        for _met in _metrics:
            if _met["label"] == "Giá":
                _met.update(value=f"{_close:,.2f}", px_color=_pc,
                            px_chg=_px_state.change_text, sub="")
            if _met["label"] == "Vol vs MA10":
                _r = pd.to_numeric(_g["Vol_vs_MA10"].iat[-1], errors="coerce")
                _met["value"] = f"{float(_r):.1f}x" if pd.notna(_r) else "—"
        _min3193_metric = next((m for m in _metrics if m.get("label")=="Giá"),{})
        _min3193_quote(_close,_min3193_metric,f"DNSE {tf} · {_last:%d/%m/%Y %H:%M}")
        _mob = is_mobile()
        _drag, _plot_cfg = "pan", desktop_chart_opts()
        _n = None
        with _min3194_context:
            if _mob:
                st.markdown(metrics_html(_metrics, code, _chart_name(code)),
                            unsafe_allow_html=True)
                _mode = st.radio("Thao tác trên biểu đồ", MOBILE_MODES, horizontal=True,
                                 key="mob_chart_dnse_mode")
                _drag, _plot_cfg = mobile_chart_opts(_mode)
                _max = min(BARS_SHOWN[tf], len(_g))
                if _max > 30:
                    _n = st.slider("Số nến hiển thị", 30, _max, min(90, _max),
                                   key=f"mob_bars_dnse_{tf}")
            else:
                _n = range_bars(tf, len(_g), ns="dnse_")
        _main = _min3194_plot
        with _main:
            _figure = make_chart({"g": _g, "enough": False, "ma_values_source": "EOD"}, code, tf, _layers,
                                 None if _mob or _layout_pilot else _metrics, _mob, _n, _drag,
                                 sub_hdr_right=not _mob)
            if _layout_pilot: _figure=_layout_single_identity(_figure,_brand_tag(),mobile=_mob)
            _figure=chart_identity(rebalance3193(_figure,mobile=_mob),code,_chart_name(code),tf,_last.strftime("%d/%m/%Y %H:%M"),mobile=_mob)
            _figure=_adapt3193(_figure,mobile=_mob,code=code,price=_close,change=_min3193_metric.get("px_chg",""),color=_min3193_metric.get("px_color",""))
            with st.container(key=plot_key(_figure,mobile=_mob),gap=None):
                st.plotly_chart(_figure, config=chart_config(_plot_cfg,code,tf), **_STRETCH)
            if not _mob:
                range_bar_ui(tf, len(_g), ns="dnse_")
                CH.inject()
                DT.inject(code, tf)
        if _separate_profile:
            with summary_slot: _stock_score_panel_below_chart()
        else: _stock_score_panel_below_chart()
        with st.expander("Phân tích kỹ thuật EOD · DNSE 1H", expanded=False):
            # Stock chart uses raw DNSE candles, while the cards below use confirmed EOD.
            # Compact provenance replaces duplicated DNSE prices/MA/RSI/MACD and the long caption.
            st.caption(f"Biểu đồ: DNSE · Phân tích kỹ thuật: EOD {latest_date:%d/%m/%Y}")
            _eod_eligible = code in set(res_df["Mã"].astype(str).str.upper())
            if not _eod_eligible:
                st.info(f"{code}: chưa thuộc danh sách phân tích EOD phiên mới nhất; "
                        "không tạo tín hiệu, dự báo hay backtest từ dữ liệu cũ.")
            else:
                try:
                    _eod_info = stock_row(code)
                    if _eod_info is None:
                        st.info(f"{code}: chưa đủ dữ liệu EOD để dựng các thẻ phân tích.")
                    else:
                        _eod_A = {t: analyze_cached(frames, code, t, DATA_KEY) for t in ("M", "W", "D")}
                        # A DNSE 1H chart has no matching EOD hourly frame.
                        _eod_tf = tf if tf in ("D", "W", "M") else "D"
                        if tf == "1H":
                            st.caption("Đang xem DNSE 1H: các thẻ tham chiếu khung Ngày (EOD).")
                        _eod_a = _eod_A[_eod_tf]
                        _eod_change = df.loc[df["Mã"].astype(str).str.upper().eq(code), "Chg_%"]
                        if _eod_change.empty:
                            st.info(f"{code}: chưa có biến động phiên EOD hợp lệ để hiển thị các thẻ.")
                        else:
                            _eod_d_chg = _eod_change.iloc[-1]
                            _eod_short = st.toggle(
                                "Mô phỏng cả lệnh Bán (short) · EOD", value=False,
                                key="dnse_eod_cards_short",
                                help="Chỉ áp dụng cho thẻ tín hiệu/backtest EOD, không thay đổi nến DNSE.")
                            st.markdown(
                                mtf_card(E.mtf_conclusion(_eod_A), _eod_A, code,
                                         _eod_info["Giá"], _eod_d_chg),
                                unsafe_allow_html=True)
                            try:
                                st.markdown(setup_card(_eod_A["D"]["g"]), unsafe_allow_html=True)
                            except Exception as _e:
                                st.caption(f"Không tính được phân loại trạng thái EOD: {_e}")
                            if _eod_a["enough"]:
                                st.markdown(forecast_card(_eod_a, _eod_tf), unsafe_allow_html=True)
                            st.markdown(backtest_card(_eod_a, _eod_tf, code, _eod_short),
                                        unsafe_allow_html=True)
                            st.markdown(rsi_card(_eod_a, _eod_tf, code), unsafe_allow_html=True)
                            if _eod_a["enough"]:
                                st.markdown(wyckoff_card(_eod_a), unsafe_allow_html=True)
                                st.markdown(zones_card(_eod_a), unsafe_allow_html=True)
                            st.markdown(signals_card(_eod_a, _eod_short), unsafe_allow_html=True)
                            with st.expander("📋 Thẻ lý do Wyckoff · Volume (khung Ngày · EOD)"):
                                if _eod_info["Tín hiệu"] != "WAIT":
                                    st.markdown(
                                        f'<div class="ticket-buy"><b>{_eod_info["Tín hiệu"]}</b> · '
                                        f'Điểm {_eod_info["Điểm số"]}/6.0<br>'
                                        f'📍 Entry: {fp(_eod_info["Entry"])} · '
                                        f'🛑 Stoploss: {fp(_eod_info["Stoploss"])} · '
                                        f'🎯 TakeProfit: {fp(_eod_info["TakeProfit"])}</div>',
                                        unsafe_allow_html=True)
                                else:
                                    st.warning("ĐỨNG NGOÀI (WAIT) – chưa đủ điểm đồng thuận")
                                for _cat, _pts, _txt in _eod_info["reasons"] or []:
                                    st.write(f"• **{_cat} (+{_pts}đ):** {_txt}")
                                if not _eod_info["reasons"]:
                                    st.write("Chưa có chỉ báo nào đóng góp điểm.")
                except (KeyError, IndexError, ValueError, TypeError) as _e:
                    st.warning(f"Không dựng được thẻ phân tích EOD cho {code}: "
                               f"{type(_e).__name__}: {_e}")
        _company_profile_below_chart()
        return
    if tf == "1H":
        hourly_path = NH.FILE
        if not hourly_path.is_file():
            st.warning("Chưa có kho nến 1H VCI trực tiếp trên máy chủ. Cập nhật qua Windows và đồng bộ R2 khi được cấp quyền.")
            _company_profile_below_chart()
            return
        try:
            hourly_raw = _native_hourly_symbol_cached(
                str(hourly_path), hourly_path.stat().st_mtime_ns, code)
        except (OSError, ValueError, KeyError) as exc:
            st.error(f"Kho nến 1H không hợp lệ ({type(exc).__name__}); không dùng nến 15 phút hoặc EOD để thay thế.")
            _company_profile_below_chart()
            return
        if len(hourly_raw) < 2:
            st.info(f"{code}: chưa có đủ nến 1H nguyên gốc do VCI cung cấp.")
            _company_profile_below_chart()
            return
        hourly_g = E.add_indicators(hourly_raw)
        stamp = pd.Timestamp(hourly_g['Ngày'].iat[-1])
        latest_hour_eod = raw.loc[raw['Mã'].astype(str).str.upper().eq(code), 'Ngày']
        if len(latest_hour_eod) and stamp.normalize() < pd.Timestamp(latest_hour_eod.max()).normalize():
            st.warning(f"Dữ liệu 1H của {code} mới đến {stamp:%d/%m/%Y}; cũ hơn EOD gần nhất.")
        st.caption(f"Nguồn gốc: VCI · interval=1H · nến cuối {stamp:%H:%M %d/%m/%Y} (giờ VN) "
                   f"· {len(hourly_g)} nến đã lưu · KHÔNG phải nến 15m tổng hợp.")
        st.caption("Dữ liệu 1H là dữ liệu quan sát; không kết hợp giá EOD vào nến hoặc tự sinh tín hiệu giao dịch 1H.")
        hourly_allowed = {"MA20", "Bollinger", "Dual Ichimoku", "EMA 50/200",
                          "Hull Suite", "Supertrend", "Khối lượng", "MACD", "RSI", "StochRSI"}
        with _indicator_menu:
            _hour_defaults=compact_defaults(LAYER_OPTS)
            reset_stock_layers("min302_layers_hour",_hour_defaults)
            _hour_opts=[x for x in LAYER_OPTS if x in hourly_allowed]
            add_indicator(st,"min302_layers_hour",_hour_opts,_hour_defaults)
            hourly_layers_all = render_layer_controls(st,_hour_opts,"min302_layers_hour",_hour_defaults)
        hourly_layers = [key for key in hourly_layers_all if key in hourly_allowed]
        if len(hourly_g) < 30:
            hourly_layers = [key for key in hourly_layers if key == "Khối lượng"]
        if len(hourly_g) < 129:
            st.caption("Kijun 129 (1H) cần ít nhất 129 nến; đường chưa đủ lịch sử sẽ không hiển thị.")
        info_hour = stock_row(code)
        header_metrics = (_phr_header(code, _chart_metrics(code, info_hour, _stock_meta if not _is_index else None)) if info_hour is not None
                          else [{"label": "Giá", "value": "—"}])
        close = float(hourly_g['Giá đóng cửa'].iat[-1])
        prev = float(hourly_g['Giá đóng cửa'].iat[-2])
        delta = close - prev
        _px_state = PC.display(code, close, prev=prev, session=False)
        pc = _min_price_text_color(_px_state)
        for m in header_metrics:
            if m['label'] == 'Giá':
                m['value'], m['px_color'] = f"{close:,.2f}", pc
                m['px_chg'] = _px_state.change_text
                m['sub'] = ''
            if m['label'] == 'Vol vs MA10':
                r = pd.to_numeric(hourly_g['Vol_vs_MA10'].iat[-1], errors='coerce')
                m['value'] = f"{float(r):.1f}x" if pd.notna(r) else '—'
        _min3193_metric=next((m for m in header_metrics if m.get("label")=="Giá"),{})
        _min3193_quote(close,_min3193_metric,f"VCI 1H · {stamp:%d/%m/%Y %H:%M}")
        mob = is_mobile()
        drag, cfg, bars = 'pan', desktop_chart_opts(), None
        with _min3194_context:
            if mob:
                st.markdown(metrics_html(header_metrics, code, _chart_name(code)), unsafe_allow_html=True)
                mode = st.radio("Thao tác trên biểu đồ", MOBILE_MODES, horizontal=True,
                                key="mob_chart_mode")
                drag, cfg = mobile_chart_opts(mode)
                nmax = min(BARS_SHOWN['1H'], len(hourly_g))
                if nmax > 30:
                    bars = st.slider("Số nến 1H hiển thị", 30, nmax, min(90, nmax),
                                     key="mob_bars_native_1H")
            else:
                bars = range_bars('1H', len(hourly_g))
        main_hour = _min3194_plot
        side_hour = st.expander("Chỉ báo tham khảo · 1H",expanded=False)
        with main_hour:
            figure = make_chart({'g': hourly_g, 'enough': False}, code, '1H', hourly_layers,
                                None if mob or _layout_pilot else header_metrics, mob, bars, drag,
                                sub_hdr_right=not mob)
            if _layout_pilot: figure=_layout_single_identity(figure,_brand_tag(),mobile=mob)
            figure=chart_identity(rebalance3193(figure,mobile=mob),code,_chart_name(code),"1H",pd.Timestamp(hourly_g["Ngày"].iat[-1]).strftime("%d/%m/%Y %H:%M"),mobile=mob)
            figure=_adapt3193(figure,mobile=mob,code=code,price=close,change=_min3193_metric.get("px_chg",""),color=_min3193_metric.get("px_color",""))
            with st.container(key=plot_key(figure,mobile=mob),gap=None):
                st.plotly_chart(figure, config=chart_config(cfg,code,"1H"), **_STRETCH)
            if not mob:
                range_bar_ui('1H', len(hourly_g))
                CH.inject()
                DT.inject(code, '1H')
        with side_hour:
            st.markdown('**Chỉ báo tham khảo · 1H nguyên gốc**')
            st.metric('Giá đóng nến giờ', f"{close:,.2f}")
            for label, key in [('MA20', 'MA20'), ('MA50', 'MA50'),
                               ('RSI (14)', 'RSI'), ('MACD', 'MACD')]:
                val = pd.to_numeric(hourly_g[key].iat[-1], errors='coerce')
                st.caption(f"{label}: {val:.2f}" if pd.notna(val) else f"{label}: chưa đủ dữ liệu")
            st.caption('P/E, P/B, ROE và vốn hóa (nếu có) lấy từ hồ sơ EOD; giá/MA/RSI/MACD ở biểu đồ từ VCI 1H.')
        if _separate_profile:
            with summary_slot: _stock_score_panel_below_chart()
        else: _stock_score_panel_below_chart()
        _company_profile_below_chart()
        return
    with _settings_popover:
        include_short = st.toggle("Mô phỏng cả lệnh Bán (short)", value=False, key="min302_short",
                                  help="Thị trường VN không bán khống được, mặc định chỉ tính lệnh Mua.")
    from stock_chart_layout_v312 import preset_label, rebalance
    # MA values belong to the header; the EOD chart controls only actual traces.
    _chart_opts=[x for x in LAYER_OPTS if x != MA_LAYER]
    _chart_defaults=[x for x in STOCK_EOD_LAYER_DEFAULT if x != MA_LAYER]
    _chart_defaults=compact_defaults(_chart_defaults)
    _presets={k:[x for x in v if x != MA_LAYER] for k,v in presets(LAYER_OPTS).items()}
    with _indicator_menu:
        _preset_cols=st.columns(3)
        _selected_layers=set(st.session_state.get("min302_layers_eod",_chart_defaults) or []) & set(_chart_opts)
        _active_preset=preset_label(_presets,_selected_layers)
        st.caption("Chế độ biểu đồ: "+_active_preset)
        for _col,(_label,_values) in zip(_preset_cols,_presets.items()):
            _col.button(("✓ " if _label==_active_preset else "")+_label,key="stock311_preset_"+_label,on_click=_restore_stock_layers,args=("min302_layers_eod",tuple(_values)),use_container_width=True,type="primary" if _selected_layers==set(_values) else "secondary")
        reset_stock_layers("min302_layers_eod", _chart_defaults)
        add_indicator(st,"min302_layers_eod",_chart_opts,_chart_defaults)
        layers = render_layer_controls(st,_chart_opts,"min302_layers_eod",_chart_defaults)
        st.caption("Giá trị MA20/MA50 D/W/M và MA200(D) luôn hiện ở thẻ giá và dưới tên biểu đồ. Các đường MA trên nến chỉ hiện khi bật chỉ báo tương ứng.")

    # Allow the full EOD inventory in charts. The trading screener stays
    # conservative: no stale ticker is promoted into active signals.
    if code not in set(res_df["Mã"].astype(str)) and code not in INDEX_LIST:
        if data_mode == MODE_EOD:
            base = _single_eod_symbol_cached(EOD_CSV, os.path.getmtime(EOD_CSV), code)
        else:
            base = raw.loc[raw["Mã"].astype(str).str.upper().eq(code)].copy()
        if base.empty:
            st.warning(f"{code} chưa có nến EOD hợp lệ trong nguồn được chọn.")
            _company_profile_below_chart()
            return
        g = E.add_indicators(E.resample_ohlcv(E.clean_raw(base), tf))
        latest_symbol_date = pd.Timestamp(g["Ngày"].iloc[-1])
        _min3194_context.warning(f"{code}: EOD gần nhất {latest_symbol_date:%d/%m/%Y}. "
                   "Mã không thuộc bảng lọc giao dịch phiên mới nhất; không hiển thị khuyến nghị/backtest.")
        close = float(g["Giá đóng cửa"].iloc[-1])
        prev = float(g["Giá đóng cửa"].iloc[-2]) if len(g) > 1 else close
        delta = close - prev
        _px_state = PC.display(code, close, day=latest_symbol_date, prev=prev, session=tf == "D")
        col = _min_price_text_color(_px_state)
        safe_layers = [layer for layer in layers if layer in (
            "MA20", "Bollinger", "Dual Ichimoku", "EMA 50/200",
            "Hull Suite", "Supertrend", "Khối lượng", "MACD", "RSI", "StochRSI")]
        if len(g) < 30:
            safe_layers = [layer for layer in safe_layers if layer in ("Khối lượng",)]
        metric = [{"label": "Giá", "value": f"{close:,.2f}", "px_color": col,
                   "px_chg": _px_state.change_text}]
        _min3193_quote(close,metric[0],f"Nến {tf} · {latest_symbol_date:%d/%m/%Y}")
        mobile = is_mobile()
        if mobile:
            _min3194_context.markdown(metrics_html(metric, code, _chart_name(code)), unsafe_allow_html=True)
        fig = make_chart({"g": g, "enough": False}, code, tf, safe_layers,
                         None if mobile or _layout_pilot else metric, mobile=mobile, bars=min(len(g), BARS_SHOWN[tf]))
        if _layout_pilot: fig=_layout_single_identity(fig,_brand_tag(),mobile=mobile)
        fig=chart_identity(rebalance3193(fig,mobile=mobile),code,_chart_name(code),tf,latest_symbol_date.strftime("%d/%m/%Y"),mobile=mobile,ma_html=_ma_row_html(code, localized=True))
        fig=_adapt3193(fig,mobile=mobile,code=code,price=close,change=metric[0].get("px_chg",""),color=col)
        with _min3194_plot:
            with st.container(key=plot_key(fig,mobile=mobile),gap=None):
                st.plotly_chart(fig, config=chart_config(mobile_chart_opts("Cuộn trang")[1] if mobile else desktop_chart_opts(),code,tf), **_STRETCH)
            if _layout_pilot and not mobile:
                CH.inject()
                DT.inject(code, tf)
        if _layout_pilot:
            from stock_research_presentation_v3318f3e1b import historical_context, history_html
            with summary_slot:
                st.html(history_html(historical_context(frames, code, E.clean_raw(base), latest_date), TH.is_dark()))
                _stock_score_panel_below_chart()
        else:
            _stock_score_panel_below_chart()
        _company_profile_below_chart()
        return
    A = {t: analyze_cached(frames, code, t, DATA_KEY) for t in ("M", "W", "D")}
    info = stock_row(code)
    if info is None:
        st.warning(f"Chưa đủ dữ liệu để phân tích {code}.")
        _company_profile_below_chart()
        return
    a = A[tf]

    d_chg = df[df["Mã"] == code]["Chg_%"].iloc[-1]
    chart_metrics = _phr_header(code, _chart_metrics(code, info, _stock_meta if not _is_index else None))

    _min3193_metric=next((m for m in chart_metrics if m.get("label")=="Giá"),{})
    _min3193_quote(info["Giá"],_min3193_metric,("Giá EOD · " if data_mode == MODE_EOD else "Nguồn giá đang chọn · ")+str(_day or latest_date)[:10])
    import stock_compact_v3021 as SC
    from stock_foundation_v310 import fmt_vn
    _conc = E.mtf_conclusion(A)
    _daily_last = A["D"]["g"].iloc[-1] if not A["D"]["g"].empty else {}
    _ma_states = [(h + " · MA", MAV.trend_state(_daily_last, h), "neutral") for h in ("Ngắn hạn", "Trung hạn", "Dài hạn")]
    try:
        _plan=SU.plan(A["D"]["g"])
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        _plan=None
    _fresh=not _MARKET_EOD_STALE and bool(_day) and str(_daily_last.get("Ngày", ""))[:10]==_day
    # The index uses its real daily bar, but does not receive a stock investment grade.
    if _is_index: _fresh=not _MARKET_EOD_STALE and str(_daily_last.get("Ngày", ""))[:10]==str(latest_date)[:10]
    from stock_technical_restore_v3321a import historical_day
    _historical_day = historical_day(A["D"]["g"],code,info["Giá"],latest_date) if not _fresh and data_mode == MODE_EOD else None
    _display_fresh = _fresh or bool(_historical_day)
    with summary_slot:
        with st.container(border=True):
            _metrics=[dict(x) for x in chart_metrics]
            for _metric in _metrics:
                if _metric.get("label")=="Giá":
                    _metric["value"]=fmt_vn(info["Giá"],2)
                    _metric["label"]="Giá"
            from stock_reading_v314 import MA_HEADER_CSS
            if _phr_unified(code) and _phr_top is not None:
                _header_html=SC.chart_header(code, _chart_name(code), _metrics, _brand_tag(), _ohlc_header(code, tf, a["g"]), _ma_row_html(code, localized=True)) + MA_HEADER_CSS
                with _phr_top.container():
                    _render_phr_summary(st,code,header=_header_html)
            elif _overview_header is not None:
                _overview_header.html(SC.chart_header(code, _chart_name(code), _metrics, _brand_tag(), _ohlc_header(code, tf, a["g"]), _ma_row_html(code, localized=True)) + MA_HEADER_CSS)
            else:
                st.html(SC.chart_header(code, _chart_name(code), _metrics, _brand_tag(), _ohlc_header(code, tf, a["g"]), _ma_row_html(code, localized=True)) + MA_HEADER_CSS)
            _min3178_price_note = ("Giá biểu đồ: nghìn đồng/CP · "+str(E.TF_NAME[tf])+" · EOD "+str(_day or latest_date)[:10] if not _is_index else "Chỉ số · điểm")+" · MA tuần/tháng có thể chưa chốt; —: thiếu dữ liệu."
            if not _min3178_compact: st.caption(_min3178_price_note)
            st.html("<style>.mvs-side .mvs-item{padding:3px 2px}.mvs-side .mvs-label{min-height:20px}.mvs-side .mvs-bar{height:3px;margin:3px auto}.mvs-side details{margin:2px 0!important;padding:3px 0!important}</style>")
            _views_slot,_score_slot=st.columns([2.3,1],gap="small")
            with _score_slot:
                if _historical_day: st.caption("Điểm tham chiếu EOD lịch sử; không phải điểm phiên mới.")
                _score_result=_stock_score_panel_below_chart(side=True) or {}
            with _views_slot:
                if _min3178_compact:
                    from technical_research_v3178 import title_html
                    st.html(title_html(TH.is_dark()))
                else:
                    st.markdown("**Góc nhìn đa khung thời gian**")
                from ma_horizon_v3202 import collect_ma_notes
                if _historical_day: st.warning("Phân tích lịch sử tại phiên "+_historical_day+" · EOD chưa xác nhận cập nhật; không phải tín hiệu hiện tại.")
                _ma_notes=collect_ma_notes(frames,code,info["Giá"],fresh=_display_fresh)
                _min3313_read_slot = st.empty() if _phr_unified(code) else None
                if _hose_premium: _min3313_read_slot=st.empty()
                _price_ctx=render_views(st,A,{h.split(" ·")[0]:v for h,v,_ in _ma_states},_plan,fresh=_display_fresh,valuation=_stock_meta,fa=_score_result,show_context=False,ma_notes=_ma_notes)
                if _min3313_read_slot is not None:
                    from research_easy_read_v3313 import position_text
                    _min3313_read_slot.caption(position_text(_price_ctx, fresh=_display_fresh))
                from stock_trading_context_v3111 import render_context
                if _price_ctx:
                    _min3191_quote = (code, info["Giá"], next((m for m in chart_metrics if m.get("label") == "Giá"), {}), TH.is_dark())
                    if _min3178_compact: render_context(st, _price_ctx, compact=True, quote=_min3191_quote)
                    else: render_context(st, _price_ctx, quote=_min3191_quote)
                else:st.caption("Vị trí giá: chưa đủ dữ liệu Ngày cập nhật.")
            if _min3178_compact: st.caption(_min3178_price_note)
    from research_glossary_v3181 import show_glossary
    show_glossary(st,"score")
    with _min3193_alert:
        alert_banner(a, tf)
    with _min3194_context:
        if not a["enough"]:
            st.warning(f"Khung {E.TF_NAME[tf]} chỉ có {a['n']} nến (< {E.MIN_BARS}): chưa đủ để tính điểm, dự báo "
                       "và backtest. Hãy chọn khung nhỏ hơn hoặc tải dữ liệu lịch sử dài hơn.")
        _mob = is_mobile()
        _drag, _cfg, _bars = "pan", desktop_chart_opts(), None
        # MIN_RESEARCH_V3022: flow layout outside Plotly, independent of sidebar width.
        if _mob:
            _mode = st.radio("Thao tác trên biểu đồ", MOBILE_MODES, horizontal=True, key="mob_chart_mode",
                             help="Cuộn trang: vuốt để cuộn trang bình thường, biểu đồ không bị kéo/zoom ngoài ý muốn. "
                                  "Kéo & zoom: kéo ngang để xem, dùng nút +/- và nút nhà (đặt lại) trên thanh công cụ; chạm đúp để đặt lại.")
            _nmax = min(BARS_SHOWN[tf], len(a["g"]))
            if _nmax > 30:
                _bars = st.slider("Số nến hiển thị (ít nến = phóng to)", 30, _nmax, min(90, _nmax), key=f"mob_bars_{tf}")
            _drag, _cfg = mobile_chart_opts(_mode)
        if not _mob:
            _bars = range_bars(tf, len(a["g"]))
        _fig = make_chart(a, code, tf, layers, None, _mob, _bars, _drag, sub_hdr_right=not _mob)
        _fig=chart_identity(rebalance(SC.responsive_figure(_fig, _brand_tag()),mobile=_mob),code,_chart_name(code),tf,pd.Timestamp(a["g"]["Ngày"].iat[-1]).strftime("%d/%m/%Y"),mobile=_mob,ma_html=_ma_row_html(code, localized=True))
        from adaptive_chart_v3192 import adaptive_rebalance
        _quote3192 = next((m for m in chart_metrics if m.get("label") == "Giá"), {})
        _fig = adaptive_rebalance(_fig,mobile=_mob,code=code,price=info["Giá"],change=_quote3192.get("px_chg",""),color=_quote3192.get("px_color",""))
    with _min3194_plot:
        with st.container(key=plot_key(_fig,mobile=_mob),gap=None):
            st.plotly_chart(_fig, config=chart_config(_cfg,code,tf), **_STRETCH)
        if not _mob:
            range_bar_ui(tf, len(a["g"]))
        if not _mob:
            st.caption("Lăn chuột để thu/phóng vùng thời gian; kéo ngang để di chuyển. Chọn khoảng dài hơn để tải thêm nến.")
        if not _mob:
            CH.inject()                # đường gióng dọc/ngang + nhãn Thứ, Ngày Tháng Năm và nhãn giá khi rê chuột
            DT.inject(code, tf)        # thanh công cụ vẽ kiểu TradingView (đường, mũi tên, hình, đo giá/ngày, chữ...), lưu theo mã + khung

    show_glossary(st,"technical")

    # MIN_RESEARCH_V3021: reuse existing computed frames; presentation only.
    _bt_stats = E.backtest_stats(a["trades"], a["n"], include_short)
    _last = a["g"].iloc[-1] if not a["g"].empty else {}
    _daily_last = A["D"]["g"].iloc[-1] if not A["D"]["g"].empty else {}
    st.markdown(SC.CSS, unsafe_allow_html=True)
    _ma_states = [(h + " · MA", MAV.trend_state(_daily_last, h), "neutral") for h in ("Ngắn hạn", "Trung hạn", "Dài hạn")]
    from stock_reading_v313 import neutral_conclusion, model_html
    _display_conc=neutral_conclusion(_conc,A)
    with st.expander("Chi tiết đa khung & vùng giá", expanded=False):
        st.caption("Thiên hướng chỉ báo · không phải tín hiệu vào lệnh. Vị trí giá ở trên là bối cảnh chính.")
        from stock_reading_v314 import detail_html
        st.html(detail_html(SC.mtf_summary(_display_conc, A, _ma_states),
                            SC.forecast_zones(dict(a,fc=None), _last.get("Giá đóng cửa"), E.TF_NAME[tf]),
                            SC.overview(a, _bt_stats, WYK.label, MAV.trend_state(_daily_last, "Ngắn hạn"),
                                        _last.get("RSI"), E.TF_NAME[tf])))
        with st.expander("Mô hình ATR · số liệu nghiên cứu", expanded=False):
            st.caption("Mốc tính toán giả định, không phải giá mua, bán hoặc mục tiêu khuyến nghị; chưa xác nhận vượt kháng cự.")
            st.markdown(model_html(SC.forecast_zones(a, _last.get("Giá đóng cửa"), E.TF_NAME[tf])), unsafe_allow_html=True)
        if _bt_stats and _bt_stats.get("pf") is not None and _bt_stats["pf"]<1:
            st.caption("Backtest PF dưới 1: tổng lãi gộp thấp hơn tổng lỗ gộp trong mẫu mô phỏng. Thiên hướng kỹ thuật không đồng nghĩa chiến lược có lợi nhuận.")
    with st.expander("Phân tích kỹ thuật chi tiết & Backtest", expanded=(st.session_state.get("rt_focus") or {}).get("id") == "wyckoff-detail"):
        if (st.session_state.get("rt_focus") or {}).get("id") == "wyckoff-detail":
            st.session_state["min302_technical_detail"] = "Wyckoff & vùng giá"
        _detail = st.radio("Phân tích kỹ thuật chi tiết", ["Trạng thái & dự báo", "Backtest", "RSI", "Wyckoff & vùng giá", "Tín hiệu"],
                           horizontal=True, key="min302_technical_detail")
        if _detail == "Trạng thái & dự báo":
            _left, _right = st.columns(2)
            with _left:
                with st.expander("Kết luận đa khung · cấu trúc MA & quy tắc", expanded=False):
                    st.markdown(mtf_card(_display_conc, A, code, info["Giá"], d_chg).replace('Nếu nến đóng ngay lúc này:', 'Thiên hướng khi đánh giá nến:').replace('id="mtf-conclusion"', 'id="mtf-conclusion-full"'), unsafe_allow_html=True)
                st.caption("Tham chiếu vị trí giá và hai kịch bản ở đầu trang. Không hiển thị thiết lập vào lệnh/2R/3R ở đây.")
            with _right:
                if a["enough"]:
                    with st.expander("Mô hình ATR & độ nghiêng chỉ báo · nghiên cứu", expanded=False):
                        st.caption("Mô hình giả định, không phải tín hiệu giao dịch.")
                        st.markdown(model_html(forecast_card(a, tf, compact=True)), unsafe_allow_html=True)
        elif _detail == "Backtest":
            st.markdown(backtest_card(a, tf, code, include_short, compact=True, stats=_bt_stats), unsafe_allow_html=True)
            show_glossary(st,"backtest")
        elif _detail == "RSI":
            st.markdown(rsi_card(a, tf, code, compact=True), unsafe_allow_html=True)
        elif _detail == "Wyckoff & vùng giá":
            if a["enough"]:
                _left, _right = st.columns([1.5, 1])
                _left.markdown(wyckoff_card(a, compact=True), unsafe_allow_html=True)
                _right.markdown(zones_card(a), unsafe_allow_html=True)
            else:
                st.caption("Chưa đủ nến cho Wyckoff và vùng giá.")
        else:
            st.markdown(signals_card(a, include_short), unsafe_allow_html=True)
            with st.expander("📋 Thẻ lý do Wyckoff · Volume (khung Ngày)"):
                if info["Tín hiệu"] != "WAIT":
                    st.markdown(f'<div class="ticket-buy"><b>{info["Tín hiệu"]}</b> · Điểm {info["Điểm số"]}/6.0<br>'
                                f'📍 Entry: {fp(info["Entry"])} · 🛑 Stoploss: {fp(info["Stoploss"])} · '
                                f'🎯 TakeProfit: {fp(info["TakeProfit"])}</div>', unsafe_allow_html=True)
                else:
                    st.warning("ĐỨNG NGOÀI (WAIT) – chưa đủ điểm đồng thuận")
                for cat, pts, txt in info["reasons"] or []:
                    st.write(f"• **{cat} (+{pts}đ):** {txt}")
                if not info["reasons"]:
                    st.write("Chưa có chỉ báo nào đóng góp điểm.")

    _company_profile_below_chart()
    _rt_focus_scroll()
    st.caption("Chỉ phục vụ nghiên cứu, không phải khuyến nghị đầu tư.")


def page_stock_tab(sub):
    st.title(f"📊 Cổ phiếu · {sub}")
    header()
    fm = {}
    fm = FG.load_fund_map()   # đã chặn số mặc định / ngoài miền (fund_guard.py)
    cap = {}
    if os.path.exists("data/stock_metadata.csv"):
        try:
            _m = pd.read_csv("data/stock_metadata.csv", dtype={"Mã": str})
            if {"Mã", "Vốn hóa TT"}.issubset(_m.columns): cap = dict(zip(_m["Mã"].str.upper(), _m["Vốn hóa TT"]))
        except Exception: pass
    XH.apply_to_maps(fm, cap)
    apply_manual_overrides(fm, cap)
    for _c, _v in cap.items():
        if pd.notna(_v): fm.setdefault(_c, {})["Vốn hóa TT"] = _v
    ST.render(sub, df, sorted(res_df["Mã"].unique()), fm, WL.GROUPS)


def page_stock_group_v315(sub):
    from stock_menu_v315 import display_sub
    if sub == "Dòng tiền":
        st.subheader("Xếp hạng dòng tiền · Bộ lọc chuyên sâu")
    else:
        st.title(f"📊 {display_sub(sub)}")
    if sub not in ("Thống kê giao dịch", "Dòng tiền"):
        header()
    cap, fm = _wb_meta_maps(WY_KEY)
    fm = {c: dict(v) for c, v in fm.items()}
    for _c, _v in cap.items():
        fm.setdefault(_c, {})["Vốn hóa TT"] = _v
    codes = sorted(res_df["Mã"].unique())
    if sub == "Thống kê giao dịch":
        from stock_menu_v315 import render_stats
        try:
            watched = set(MW.load()["Mã"])
        except (OSError, ValueError, KeyError, TypeError):
            watched = set()
            st.caption("Chưa đọc được Watchlist; bộ lọc Watchlist có thể trống.")
        from stock_stats_v3153 import universe_audit
        all_codes = _all_eod_symbols_cached(EOD_CSV, os.path.getmtime(EOD_CSV)) if data_mode == MODE_EOD else raw['Mã'].unique()
        loaded_last = raw.groupby('Mã')['Ngày'].max().to_dict()
        audit = universe_audit(all_codes, loaded_last, codes, latest_date)
        return render_stats(df, codes, fm, watched, NAV.goto, audit=audit, cap_records=_stock_master_caps(WY_KEY))
    if sub == "Dòng tiền":
        from stock_flow_ui_v3160 import render_flow
        try:
            watched = set(MW.load()["Mã"])
        except (OSError, ValueError, KeyError, TypeError):
            watched = set()
            st.caption("Chưa đọc được Watchlist; bộ lọc Watchlist có thể trống.")
        return render_flow(df, codes, fm, NAV.goto, watch_codes=watched,
                           cap_records=_stock_master_caps(WY_KEY), r2_status=_R2_SYNC_STATUS)
    ST.render(sub, df, codes, fm, WL.GROUPS)


# ------------------------------------------------------------------ ĐA KHUNG NGÀY · TUẦN · THÁNG
def mtf_level_card(tf, r):
    title = f"Khung {ML.TF_LABEL[tf]}"
    if not r["ok"]:
        return card(title, f'<div class="muted">{htmllib.escape(r["cmt"])}</div>')
    kind = {"Tăng": "green", "Giảm": "red"}.get(r["trend"], "amber")
    lo, hi = r["cloud"]
    return card(title, f'<div class="big c-{kind}">{r["trend"]}</div>'
                + row("Giá đóng cửa", fp(r["close"]))
                + row("Hỗ trợ", sup_text(r))
                + row("Kháng cự", res_text(r))
                + row("Mây Kumo", f"{fp(lo)} – {fp(hi)}")
                + f'<div class="muted" style="margin-top:8px">{htmllib.escape(r["cmt"])}</div>')


def mtf_strategy_card(s):
    title = "Chiến lược giao dịch (theo khung Ngày)"
    if not s["ok"]:
        return card(title, f'<div class="muted">{htmllib.escape(s["msg"])}</div>')
    kind = "green" if s["rr_value"] >= 1.8 else "amber" if s["rr_value"] > 0 else "red"
    body = (row("Vùng gom", s["entry"]) + row("Cắt lỗ (SL)", s["sl"]) + row("Chốt lời (TP)", s["tp"])
            + row("R:R", f'<span class="tag tag-{kind}">{s["rr"]}</span>')
            + f'<div class="box">{htmllib.escape(s["status"])}</div>')
    for w in s["warn"] + ([s["tp_note"]] if s["tp_note"] else []):
        body += f'<div class="muted c-amber">⚠ {htmllib.escape(w)}</div>'
    body += (f'<div class="muted" style="margin-top:8px">Vùng gom = hỗ trợ đến hỗ trợ +2%. Cắt lỗ = hỗ trợ −{s["sl_pct"]}%. '
             'Chốt lời = kháng cự gần nhất. R:R tính từ giữa vùng gom. Đây là kế hoạch tham khảo, không phải khuyến nghị.</div>')
    return card(title, body)


def page_mtf_levels():
    st.title("📐 Đa khung Ngày · Tuần · Tháng")
    header()
    codes = sorted(list(res_df["Mã"].unique()) + INDEX_LIST)      # gồm cả VNINDEX
    saved = st.session_state.get("selected_code")
    code = st.selectbox("Mã cổ phiếu", codes, index=codes.index(saved) if saved in codes else 0, key="mtf_code")
    st.session_state["selected_code"] = code
    res = mtf_cached(frames, code, DATA_KEY)
    for col, tf in zip(st.columns(3), ("D", "W", "M")):
        col.markdown(mtf_level_card(tf, res[tf]), unsafe_allow_html=True)
    st.markdown(mtf_strategy_card(res["strategy"]), unsafe_allow_html=True)
    st.caption("Mỗi khung cần ≥ 52 nến để có mây Ichimoku (khung Tháng cần khoảng 4,5 năm lịch sử). "
               "Chỉ phục vụ nghiên cứu, không phải khuyến nghị đầu tư.")


# ------------------------------------------------------------------ LIÊN KẾT TỪ SƠ ĐỒ (Bộ lọc Realtime)
_RT_JS = """<script>
const f=%s;let tries=0;
function find(d){
 if(f.kind==='wb')return [...d.querySelectorAll('[class*="st-key-wbcard-"]')].find(e=>[...e.classList].some(c=>c.startsWith('st-key-wbcard-')&&c.endsWith('-'+f.code)));
 return d.getElementById(f.id);}
function go(){const d=window.parent.document;
 if(f.tab){const t=[...d.querySelectorAll('[role="tab"]')].find(b=>b.textContent.trim().startsWith(f.tab));
  if(t&&t.getAttribute('aria-selected')!=='true')t.click();}
 const el=find(d);
 if(el&&el.offsetParent!==null){el.scrollIntoView({behavior:'smooth',block:'center'});
  if(f.kind==='wb'){el.classList.add('wb-focus');setTimeout(()=>el.classList.remove('wb-focus'),4000);}
  else if(f.kind==='sc'){el.classList.add('sc-flash');setTimeout(()=>el.classList.remove('sc-flash'),3000);}
  else{el.style.boxShadow='0 0 0 2px #2DD4A7';setTimeout(()=>{el.style.boxShadow=''},3000);}}
 else if(tries++<32)setTimeout(go,250);}
go();</script>"""


def _rt_focus_scroll():
    """Trang đích gọi sau khi vẽ xong thẻ: cuộn tới thẻ của mã vừa bấm ở sơ đồ Bộ lọc Realtime (chỉ một lần)."""
    f = st.session_state.pop("rt_focus", None)
    if f:
        import streamlit.components.v1 as components
        components.html(_RT_JS % json.dumps(f), height=0)


def _rt_go(target: str, code: str):
    """Đặt trang đích + mã cần cuộn tới theo liên kết ?rtgo=<đích>~<mã> ở sơ đồ Bộ lọc Realtime."""
    code = code.upper().strip()
    BT = "Bộ lọc & Backtest"
    if target == "wait":      # trang Chờ mua đã có sẵn cơ chế wb_focus
        st.session_state["_nav_pending"] = (BT, "Chờ mua")
        st.session_state["wb_view"], st.session_state["wb_focus"] = "Thẻ", code
    elif target == "buynow":
        st.session_state["_nav_pending"] = (BT, "Mua ngay")
        st.session_state["bn_all"] = True
        st.session_state["rt_focus"] = {"kind": "wb", "code": code}
    elif target == "watch":
        st.session_state["_nav_pending"] = (BT, "Watchlist")
        st.session_state["wl_view"] = "Thẻ"
        st.session_state["rt_focus"] = {"kind": "wb", "code": code}
    elif target == "dry":
        st.session_state["_nav_pending"] = (BT, "Cạn cung")
        st.session_state["rt_focus"] = {"kind": "wb", "code": code}
    elif target in ("recover", "risk", "over", "sell"):
        sub = {"recover": "Đang phục hồi", "risk": "Danh sách cảnh báo", "over": "Danh sách cảnh báo", "sell": "Bán / Chốt lời"}[target]
        st.session_state["_nav_pending"] = (BT, sub)
        st.session_state["rt_focus"] = {"kind": "sc", "id": f"sc-{code}", "tab": {"risk": "Xu hướng suy yếu", "over": "Tăng quá đà"}.get(target, "")}
    elif target in ("surge-s", "surge-l", "plunge-s", "plunge-l"):
        up = target.startswith("surge")
        kind = "surge" if up else "plunge"
        st.session_state["_nav_pending"] = (BT, "Tăng mạnh" if up else "Giảm mạnh")
        by_leg = target.endswith("-l")
        st.session_state[f"mv_mode_{kind}"] = ((("Tăng từ đáy" if up else "Giảm từ đỉnh")) if by_leg else ("Tăng trong phiên" if up else "Giảm trong phiên"))
        st.session_state["rt_focus"] = {"kind": "sc", "id": f"sc-{code}", "tab": ""}
    elif target in ("chart", "wyckoff"):
        st.session_state["selected_code"] = code
        for _k in ("mtf_code", "tab_code"):
            st.session_state[_k] = code
        st.session_state["_nav_pending"] = ("Cổ phiếu", "Biểu đồ")
        st.session_state["rt_focus"] = {"kind": "id", "id": "mtf-conclusion" if target == "chart" else "wyckoff-detail", "tab": ""}


# ------------------------------------------------------------------ ĐIỀU HƯỚNG (Mega Navigation Bar)
def _route_inner():
    from stock_workspace_v302 import preserve_state as _preserve_stock_state
    _preserve_stock_state(st.session_state)
    from stock_menu_v315 import preserve_controls
    preserve_controls(st.session_state)
    from stock_flow_bookmark_v3160 import preserve as _preserve_flow_controls
    _preserve_flow_controls(st.session_state)
    with st.container(key="min272-brand-row"):
        brand_col, theme_col = st.columns([8, 1.5], gap="small")
        with brand_col:
            BR.render_header(f"Dữ liệu EOD · {latest_date:%d/%m/%Y}")
        with theme_col:
            with st.container(key="min-theme-selector"):
                TH.toggle()
    TH.inject()  # cập nhật CSS sau lựa chọn giao diện
    # MIN_V3302_HEADER_SPACING: no hiding navigation or sticky research controls.
    st.markdown('<style>.stApp:has(.st-key-min272-brand-row):not(:has(.st-key-min-screener27)) :is(.block-container,[data-testid="stMainBlockContainer"]){padding-top:2.6rem!important;}</style>', unsafe_allow_html=True)
    _go = st.query_params.get("wbgo")      # liên kết "Xem thêm" ở bảng Cổ phiếu chờ mua -> mở thẻ của mã đó
    if _go:
        st.query_params.clear()
        st.session_state["_nav_pending"] = ("Bộ lọc & Backtest", "Chờ mua")
        st.session_state["wb_view"] = "Thẻ"
        st.session_state["wb_focus"] = str(_go).upper().strip()
    _rt = st.query_params.get("rtgo")      # liên kết ở sơ đồ Bộ lọc Realtime -> mở thẻ của mã ở đúng trang
    if _rt:
        st.query_params.clear()
        if "~" in str(_rt):
            _rt_go(*str(_rt).split("~", 1))
    # MIN_MACRO_MINDMAP_NAVFIX_20261123
    _mvn_requested_section = st.query_params.get("mvn_section")
    if _mvn_requested_section in MVN.SECTIONS:
        st.session_state["_nav_pending"] = ("Vĩ mô", None)
    from stock_presets_v3155 import route_query as _route_stock_bookmark
    from stock_flow_bookmark_v3160 import restore as _route_flow_bookmark
    _route_flow_bookmark(st.session_state, st.query_params)
    _route_stock_bookmark(st.session_state, st.query_params, set(res_df['Mã'].astype(str)))
    from sector_preview_v33181b28 import configured as _b30_configured
    _b30_doc = _b30_configured(st, latest_date) if data_mode == MODE_EOD else None
    st.session_state['_min_b30_preview'] = _b30_doc is not None
    _b32_raw = load_eod(EOD_CSV, os.path.getmtime(EOD_CSV)) if _b30_doc is not None else raw
    main, sub = NAV.render_nav()
    # MIN_MORNING_NOTE_V1: read-only, no scanner or EOD changes.
    if main == "Bản tin sáng" or (main == "Thị trường" and sub == "Bản tin sáng"):
        from morning_note_v1 import render as _render_morning_note
        return _render_morning_note(st, lambda: VV.index_daily(raw), UOM._fetch_all,
                                    sorted(res_df["Mã"].astype(str).unique()), TH.is_dark(), NAV.goto, _cap_open, raw=raw)
    if main == "Tin tức":
        from market_news_navigation_v33161 import render as render_market_news
        return render_market_news(st, sub, lambda: page_stock_group_v315("Tin tức"), sorted(res_df["Mã"].astype(str).unique()))
    # MIN_INVESTOR_HOME_V3300: V3302 native menu route, no overlay state.
    st.session_state.pop("min3300_home_context", None)
    # V3309: isolate market scope from all scanner state and strategy inputs.
    _hose = None
    if data_mode == MODE_EOD and (main in ("Trang chủ", "Ngành") or (main == "Thị trường" and sub in ("Tổng quan", "Nhận định VNINDEX", "Nhóm ngành"))):
        import hose_market_v3309 as HS
        try:
            _identity = _stock_master_identity()
        except (ImportError, OSError, ValueError, KeyError, TypeError, AttributeError):
            _identity = {}
        _fresh_preview = _b30_doc is not None and _b30_doc['observed_date'] >= str(pd.Timestamp(latest_date).date())
        _observed = [r['symbol'] for r in _b30_doc['rows'] if r['exchange']=='HOSE'] if _fresh_preview else None
        _hose = HS.build(_b32_raw, latest_date, identity=_identity, observed_codes=_observed)
    def _hose_map(compact=False):
        caps, _ = _wb_meta_maps(WY_KEY)
        if _b30_doc is not None and _b30_doc['observed_date'] >= str(pd.Timestamp(latest_date).date()):
            from sector_unified_v33181b30 import heatmap_groups, heatmap_context
            _ctx = heatmap_context(_b30_doc, _hose)
            st.caption('B32 · phân ngành snapshot nội bộ '+str(_b30_doc['observed_date'])+'; màu giá giữ nguyên nguồn EOD.')
            return HS.heatmap(st, _ctx, heatmap_groups(_b30_doc, _ctx['codes']), caps, TH.is_dark(), _cap_open, set(res_df['Mã']), key='min3309_home' if compact else 'min3309_market', compact=compact)
        return HS.heatmap(st, _hose, WL.GROUPS, caps, TH.is_dark(), _cap_open, set(res_df['Mã']), key='min3309_home' if compact else 'min3309_market', compact=compact)
    if main == "Trang chủ" and _hose is not None:
        from investor_home_v3300 import render as _render_investor_home
        with st.container(key="min3300-home"):
            return _render_investor_home(st, _b32_raw, tuple(res_df["Mã"].astype(str).unique()), latest_date,
                                         _MARKET_EOD_STALE, True, NAV.goto, _cap_open, TH.is_dark(),
                                         index_loader=lambda: VV.index_daily(raw), compact_heatmap=lambda: _hose_map(True),
                                         sector_loader=lambda n: _home_sector3304(_hose['frame'], latest_date, n),
                                         international_loader=UOM._fetch_all, hose_scope=_hose)
    if main == "Trang chủ":
        # MIN_DYNAMIC_SECTOR_V33181: shared read-only coverage, not a scoring change.
        from sector_universe_ui_v33181 import render_compact as _sector_universe_compact
        _sector_universe_compact(st, raw, latest_date, "home")
        from investor_home_v3300 import render as _render_investor_home
        with st.container(key="min3300-home"):
            return _render_investor_home(st, raw, tuple(res_df["Mã"].astype(str).unique()), latest_date,
                                         _MARKET_EOD_STALE, data_mode == MODE_EOD, NAV.goto, _cap_open, TH.is_dark(),
                                         index_loader=lambda: VV.index_daily(raw),
                                         heatmap=lambda: _fp288_view(res_df, market=True),
                                         compact_heatmap=lambda: _fp288_view(res_df, market=True, compact=True),
                                         sector_loader=lambda n: _home_sector3304(raw, latest_date, n),
                                         international_loader=UOM._fetch_all)
    if main == "Cổ phiếu":
        st.markdown('<style>.stApp :is(.block-container,[data-testid="stMainBlockContainer"]){padding-top:2.6rem!important;}</style>', unsafe_allow_html=True)
    if _MIN315_PRICE_LEGEND and not (main == "Cổ phiếu" and sub in ("Biểu đồ", "Dòng tiền", "Thống kê giao dịch")) and not (main == "Thị trường" and sub in ("Dòng tiền khối ngoại", "Dòng tiền tự doanh")):
        with st.container(key="min276-price-legend"):
            with st.expander("Ghi chú giá trần/sàn", expanded=False):
                st.caption("Màu tím/xanh lơ: trần/sàn chính thức hoặc ước tính từ EOD nếu thiếu giới hạn cùng ngày. Dấu *: ước tính, chưa xác minh giá tham chiếu chính thức.")
    # EOD-only source caption; no 15m overlay in any page.
    # No modification to confirmed EOD scanners or backtests.
    if not (main == "Cổ phiếu" and sub in ("Dòng tiền", "Thống kê giao dịch")) and not (main == "Thị trường" and sub in ("Dòng tiền khối ngoại", "Dòng tiền tự doanh")):
        with st.container(key="min272-eod-caption"):
            st.caption("✅ Giá EOD đã xác nhận · Biểu đồ 1D / 1W / 1M")
    if main == "Vĩ mô":
        return MVN.render(UOM.render, sector_prices=raw)
    if main == "Cổ phiếu" and sub == "Đa khung D-W-M":
        return page_mtf_levels()
    if main == "Thị trường" and sub == "Tổng quan":
        from sector_universe_ui_v33181 import render_compact as _sector_universe_compact
        _sector_universe_compact(st, raw, latest_date, "market")
        try:
            _waiting_overview = _wb_table()
            _buy_overview = _buy_now_table(_waiting_overview)
            _wait_n = int(_waiting_overview["Mã"].nunique()) if "Mã" in _waiting_overview else len(_waiting_overview)
            _buy_n = int(_buy_overview["Mã"].nunique()) if "Mã" in _buy_overview else len(_buy_overview)
        except Exception:
            _buy_n, _wait_n = None, None
        if _hose is not None:
            return MO.render(_hose['frame'], DATA_KEY+'|HOSE3309|'+','.join(_hose['codes']), buy_n=_buy_n, wait_n=_wait_n, stock_heatmap=lambda: _hose_map(False), hose_scope=_hose)
        return MO.render(raw, DATA_KEY, buy_n=_buy_n, wait_n=_wait_n, stock_heatmap=lambda: _fp288_view(res_df, market=True))
    if main == "Thị trường" and sub == "Góc nhìn thị trường":
        return MV.render()
    if main == "Thị trường" and sub == "Nhận định VNINDEX":
        if _hose is not None:
            st.caption('Phạm vi phân tích cổ phiếu: '+HS.scope_caption(_hose))
            return VV.render(_hose['frame'], DATA_KEY+'|HOSE3309|'+','.join(_hose['codes']))
        return VV.render(raw, DATA_KEY)
    if main == "Thị trường" and sub == "Nhóm vốn hóa":
        return CG.render(raw, DATA_KEY, vn30=VN30_LIST, on_open=_cap_open, openable=set(res_df["Mã"]))
    if main == "Thị trường" and sub == "Dòng tiền khối ngoại":
        from market_flow_navigation_v3316 import render_foreign_market
        return render_foreign_market(st, FF.render, lambda: page_stock_group_v315("Dòng tiền"))
    if main == "Thị trường" and sub == "Dòng tiền tự doanh":
        import proprietary_market_dashboard as PMD
        from market_flow_navigation_v3316 import proprietary_rank_link
        proprietary_rank_link(st, NAV.goto)
        return PMD.render_from_index()
    if main == "Thị trường" and sub == "Thanh khoản & độ rộng":
        from min_hose_liquidity_v1h3 import render_page
        return render_page(st, VV.index_daily(raw), latest_date)
    if main == "Thị trường" and sub == "Nhóm ngành":
        if _b30_doc is not None:
            st.caption('B30 · dùng chung danh mục ngành; mở mục Ngành để xem phân tích chuyên sâu.')
            st.button('Mở Dòng dẫn sóng',key='b30_market_sector',on_click=NAV.goto,args=('Ngành','Dòng dẫn sóng'))
            from sector_unified_ui_v33181b30 import render as _b30_render
            return _b30_render(st,'Dòng dẫn sóng',_b30_doc,_b32_raw,latest_date,_cap_open,set(res_df['Mã'].astype(str)),NAV.goto,res_df)
        _live = data_mode == MODE_LIVE          # giá trực tiếp: đổi khoá cache theo phút để số liệu nhóm luôn mới
        if _hose is not None:
            st.caption(HS.scope_caption(_hose))
            return NNH.render(_hose['frame'], mkt, WL.GROUPS, DATA_KEY+'|HOSE3309|'+','.join(_hose['codes']), live=False, asof=f"{latest_date:%d/%m/%Y}")
        return NNH.render(raw, mkt, WL.GROUPS, DATA_KEY + (pd.Timestamp.now().strftime("|%H%M") if _live else ""), live=_live, asof=f"{latest_date:%d/%m/%Y}")
    if main == "Ngành":
        # B30 local-only, three consolidated tabs; retain legacy fallback outside preview.
        if _b30_doc is not None:
            from sector_unified_ui_v33181b30 import render as _b30_render
            _caps30, _funds30 = _wb_meta_maps(WY_KEY)
            return _b30_render(st, sub, _b30_doc, _b32_raw, latest_date, _cap_open, set(res_df['Mã'].astype(str)), NAV.goto, res_df, _caps30,
                               lambda selected: FAF.enrich(selected, frames["D"], _funds30, latest_date, WY_KEY, st, VP))
        import min_sector_ui_v3160 as MSI
        caps, funds = _wb_meta_maps(WY_KEY)
        def _sector_legacy(mode, sector=None):
            if mode == "rotation":
                DDS.render(raw, mkt, WL.GROUPS, DATA_KEY, name_of=_chart_name, on_open=_cap_open, openable=set(res_df["Mã"]))
                return SRT.render(raw, mkt, WL.GROUPS, mkt_src)
            if sector in WL.GROUPS:
                st.session_state["sr_sector"] = sector
                return page_sector_ranking(mode)
            st.info("Nhóm con mới: sử dụng bảng đồng bộ phía trên; bảng cũ chỉ hỗ trợ rổ ngành gốc.")
        if _hose is not None:
            st.caption('Phạm vi bảng ngành: '+HS.scope_caption(_hose)+' · các bảng FA cũ giữ phương pháp gốc.')
            return MSI.render(sub, _hose['frame'], mkt, mkt_src, WL.GROUPS, WY_KEY+'|HOSE3309|'+','.join(_hose['codes']), latest_date, caps, funds, res_df[res_df['Mã'].isin(_hose['codes'])].copy(),
                          _cap_open, lambda selected: FAF.enrich(selected, frames["D"], funds, latest_date, WY_KEY, st, VP), _sector_legacy)
        _sector_result = MSI.render(sub, raw, mkt, mkt_src, WL.GROUPS, WY_KEY, latest_date, caps, funds, res_df,
                          _cap_open, lambda selected: FAF.enrich(selected, frames["D"], funds, latest_date, WY_KEY, st, VP), _sector_legacy)
        if sub == "Tổng quan ngành":
            from sector_universe_ui_v33181 import render as _sector_universe
            _sector_universe(st, raw, latest_date)
        return _sector_result
    if main == "Bộ lọc & Backtest" and sub == "Trading T+2":
        return T2S.render(frames["D"], latest_date, WL.GROUPS, context_loader=lambda code: __import__("min_three_tab_context").build_context(code, frames["D"], _wb_table(), res_df, VV.index_daily(raw), latest_date, WL.GROUPS))  # MIN_3TAB_CONTEXT_V1
    if main == "Bộ lọc & Backtest" and sub == "Bản đồ trạng thái cổ phiếu":
        return SMV.render(_wb_table(), res_df, frames["D"], VV.index_daily(raw), latest_date, WL.GROUPS)  # MIN_STATE_MAP_V1
    if main == "Bộ lọc & Backtest" and sub == "Cấu trúc MA":
        return MAV.render(frames["D"], WL.GROUPS, latest_date, name_of=_chart_name)  # MIN_MA_STRUCTURE_V1
    if main == "Bộ lọc & Backtest":
        if sub == "Mua ngay": return page_buy_now()
        if sub == "Lọc tất cả CP": return page_filter()
        if sub == "Bảng giá trong phiên":
            import intraday_r2_view as _kbs_r2_board
            return _kbs_r2_board.render()
        if sub == "Bộ lọc Realtime": return page_realtime_filter()
        if sub == "Chờ mua": return page_wait_buy()
        if sub == "Tăng mạnh": return page_surge()
        if sub == "Giảm mạnh": return page_plunge()
        if sub == "Cạn cung": return page_dry_supply()
        if sub == "Đang phục hồi": return page_recovering()
        if sub == "Watchlist": return page_watchlist()
        if sub == "Cổ phiếu của tôi": return page_my_portfolio()
        if sub == "Khuyến nghị khách hàng": return page_vip_picks()
        if sub == "Danh sách cảnh báo": return page_alert_lists()
        if sub == "Bán / Chốt lời": return page_sell_list()
        return BV.render(_STRETCH_DF)
    if main == "Livestream":
        return page_livestream()
    if main == "Cổ phiếu" and sub == "Biểu đồ":
        return page_stock()
    if main == "Cổ phiếu" and sub == "Thống kê giao dịch":
        from stock_flat_navigation_v33162 import render_statistics_menu
        render_statistics_menu(st, set(INDEX_LIST) | set(E.INDEX_CODES), NAV.goto)
        return page_stock_group_v315(sub)
    if main == "Cổ phiếu" and sub in ST.TABS:
        return page_stock_tab(sub)
    NAV.placeholder(f"{NAV.ICON[main]} {main}" + (f" · {sub}" if sub else ""),
                    NAV.MARKET_DESC.get(sub) if main == "Thị trường" else None)



# ------------------------------------------------------------------ DASHBOARD LIVESTREAM
LIVE_DAILY_H = 540        # chiều cao nền (px) biểu đồ Ngày ở Livestream (chưa tính phần đầu); chỉnh nhỏ lại nếu muốn hai biểu đồ gọn hơn nữa
LIVE_CODE_W = 0.27        # đầu biểu đồ Ngày ở Livestream: phần bề ngang dành cho mã + giá (tăng để tên công ty nhích sang phải)
LIVE_WEEKLY_H = 300       # chiều cao (px) biểu đồ Tuần ở Livestream (đã gồm dòng chữ KHUNG TUẦN)
def page_livestream():
    """Bố cục phát sóng: chart ngày/tuần bên trái, kết luận và dữ liệu bên phải."""
    st.markdown("""
    <style>
    .live-shell{background:#0b1220;border:1px solid #263449;border-radius:14px;padding:14px 16px;margin:0 0 12px}
    .live-eyebrow{font-size:11px;letter-spacing:1.2px;font-weight:800;color:#8da3bd;text-transform:uppercase}
    .live-title{font-size:25px;font-weight:850;line-height:1.15;color:#f4f7fb;margin:4px 0}
    .live-sub{font-size:12px;color:#91a0b5}
    .live-card{background:#111b2b;border:1px solid #29384d;border-radius:12px;padding:13px 15px;margin-bottom:12px}
    .live-card-title{font-size:13px;font-weight:800;color:#c7d4e5;letter-spacing:.45px;margin-bottom:9px}
    .live-verdict{font-size:22px;line-height:1.15;font-weight:900;color:#40d6a0}
    .live-price{font-size:28px;line-height:1.15;font-weight:900;color:#f8fafc}
    .live-muted{font-size:12px;color:#8fa1b8}
    .live-kpi{background:#0b1422;border:1px solid #26364b;border-radius:8px;padding:9px}
    .live-kpi span{display:block;font-size:10px;color:#8fa1b8;margin-bottom:4px}
    .live-kpi b{font-size:16px;color:#f1f5f9}
    .live-table{width:100%;border-collapse:collapse;font-size:12px;color:#dce5f0}
    .live-table th{text-align:left;color:#8fa1b8;font-weight:700;border-bottom:1px solid #314158;padding:7px 5px}
    .live-table td{border-bottom:1px solid #202e42;padding:8px 5px}
    .live-positive{color:#43d6a1;font-weight:800}.live-warn{color:#f7bd55;font-weight:800}
    div[data-testid="stPlotlyChart"]{border:1px solid #263449;border-radius:10px;overflow:hidden}
    </style>
    """, unsafe_allow_html=True)
    st.markdown(
        '<div class="live-shell"><div class="live-eyebrow">MIN CHỨNG KHOÁN · ON AIR DASHBOARD</div>'
        '<div class="live-title">TRẠM TÍN HIỆU <span style="color:#39d6a0">/ LIVESTREAM</span></div>'
        '<div class="live-sub">Phân tích đa khung thời gian · Dữ liệu cuối phiên theo nguồn đang chọn · '
        'Thông tin chỉ phục vụ tham khảo, không phải khuyến nghị đầu tư</div></div>',
        unsafe_allow_html=True
    )
    available = sorted(set(res_df["Mã"].astype(str).tolist()))
    # Lọc theo ngành (nhóm ngành trong watchlist.GROUPS; mã thuộc nhiều nhóm thì hiện ở từng nhóm): danh sách mã bên cạnh thu hẹp theo ngành đã chọn
    ALL_SECTORS = "Tất cả ngành"
    sectors = sorted({g_ for c_ in available for g_ in MEMBER.get(c_, []) if g_ in WL.GROUPS})
    top_a, top_s, top_b, top_c = st.columns([1.25, 1, 1, 1])      # Mã đang phát bên trái, lọc Ngành bên phải ô mã (ô Ngành tạo trước vì danh sách mã phụ thuộc vào nó)
    sector = top_s.selectbox("Ngành", [ALL_SECTORS] + sectors, key="live_sector")
    codes_in = available if sector == ALL_SECTORS else [c_ for c_ in available if sector in MEMBER.get(c_, [])]
    default_code = st.session_state.get("selected_code", "DRI")
    if default_code not in codes_in:
        default_code = "DRI" if "DRI" in codes_in else (codes_in[0] if codes_in else None)
    if st.session_state.get("live_code") not in codes_in:       # chưa chọn, hoặc mã đang chọn không thuộc ngành mới: đặt trước khi tạo ô chọn mã
        st.session_state["live_code"] = default_code
    if not codes_in:
        st.info("Chưa có mã nào thuộc ngành này trong dữ liệu.")
        return
    code = top_a.selectbox("Mã đang phát", codes_in, key="live_code")      # giá trị lấy từ session_state["live_code"] (không truyền index để khỏi cảnh báo)
    st.session_state["selected_code"] = code
    top_b.markdown(f"<div class='live-muted' style='padding-top:32px'>📅 Dữ liệu đến {latest_date:%d/%m/%Y}</div>", unsafe_allow_html=True)
    top_c.markdown(f"<div class='live-muted' style='padding-top:32px'>🟢 {data_mode}</div>", unsafe_allow_html=True)

    A = {t: analyze_cached(frames, code, t, DATA_KEY) for t in ("M", "W", "D")}
    info = stock_row(code)
    if info is None:
        st.warning(f"Chưa đủ dữ liệu để hiển thị {code}.")
        return
    d_chg = df[df["Mã"] == code]["Chg_%"].iloc[-1]
    conclusion = E.mtf_conclusion(A)
    try:
        price = float(info["Giá"])
    except Exception:
        price = float("nan")
    # Mức hỗ trợ/kháng cự lấy từ bộ phân tích kỹ thuật hiện có, nếu thiếu sẽ hiển thị dấu gạch.
    daily = A["D"].get("g")
    support = resistance = None
    try:
        lev = ML.levels(daily) if daily is not None else {}
        support = lev.get("support") or lev.get("sup")
        resistance = lev.get("resistance") or lev.get("res")
    except Exception:
        pass
    def _fmt_level(v):
        try:
            return f"{float(v):,.2f}" if v is not None and pd.notna(v) else "—"
        except Exception:
            return "—"
    # Chỉ dùng mức mục tiêu/cắt lỗ tính minh họa khi không có mức kỹ thuật tương ứng.
    buy_low = price * 0.98 if pd.notna(price) else None
    buy_high = price * 1.02 if pd.notna(price) else None
    # Livestream display only: prefer a sourced overhead line to arbitrary +15% price.
    _ladder = LRL.build_ladder(A)
    _real_overhead = []
    _kijun = _ladder.get("overhead_kijun")
    if _kijun is not None and pd.notna(price):
        _real_overhead.append((_kijun, f"CẢN KIJUN {_ladder['kijun_period']} (D)"))
    try:
        _pivot = float(resistance)
        if pd.notna(price) and math.isfinite(_pivot) and _pivot > price:
            _real_overhead.append((_pivot, "CẢN ĐỈNH SÓNG"))
    except (TypeError, ValueError, OverflowError):
        pass
    target, target_label = (min(_real_overhead, key=lambda item: item[0])
                            if _real_overhead else (None, "CẢN KỸ THUẬT PHÍA TRÊN"))
    stop = support if support is not None else (price * 0.92 if pd.notna(price) else None)

    try:
        _rs_v = float(info.get("RS20", float("nan")))
    except (TypeError, ValueError):
        _rs_v = float("nan")
    _rs_txt = "—" if pd.isna(_rs_v) else f"{_rs_v:.2f}"
    left, right = st.columns([6, 4], gap="medium")
    with left:
        st.markdown("<div class='live-card-title'>📌 KHUNG NGÀY · DAILY</div>", unsafe_allow_html=True)
        DT.inject(code, ("D", "W"))                    # thanh công cụ vẽ bên trái cho cả biểu đồ Ngày và Tuần (nét vẽ lưu riêng theo mã + khung); đặt ở đầu cột để iframe luôn được nạp, không phụ thuộc cuộn trang
        # Đầu biểu đồ Ngày: mã, giá, tên công ty, O/H/L/C, Vol vs MA10, P/B, ROE, Vốn hóa y như biểu đồ ở trang Cổ phiếu (tên có thêm " - D").
        # Cho phép bật/tắt từng lớp chỉ báo ngay trong trang livestream.
        # Mặc định chỉ bật Khối lượng và Dual Ichimoku theo yêu cầu.
        layer_options = [
            "Khối lượng", "Dual Ichimoku", MA_LAYER, "MA20", "EMA 50/200", "Supertrend",
            "Bollinger", "MACD", "RSI", "StochRSI", "VNINDEX",
            "RS vs VNINDEX", "Vùng giá", "Dự báo", "Elliott",
            "Wyckoff", "Tín hiệu quá khứ", "Hull Suite"
        ]
        layers = st.multiselect(
            "Chỉ báo hiển thị trên biểu đồ",
            options=layer_options,
            default=["Khối lượng", "Dual Ichimoku", MA_LAYER, "MA20"],
            key="live_chart_layers_v2",
            help="Chọn hoặc bỏ chọn chỉ báo. Mặc định hiển thị Khối lượng, Dual Ichimoku, dòng giá MA20 / MA50 (ngày, tuần) và đường MA20 trên biểu đồ."
        )
        _nD, _nW = len(A["D"]["g"]), len(A["W"]["g"])
        try:
            st.plotly_chart(make_chart(A["D"], code, "D", layers, _chart_metrics(code, info), False, range_bars("D", _nD, "live_", "6M"), "pan", name_suffix=" - D",
                                      height_px=LIVE_DAILY_H, hide_legend=True, code_w=LIVE_CODE_W, hdr_right=True),
                            config={"displayModeBar": False, "scrollZoom": False}, **_STRETCH)
        except Exception as exc:
            st.warning(f"Không dựng được biểu đồ ngày: {exc}")
        range_bar_ui("D", _nD, "live_", "6M")          # thanh chọn khoảng thời gian dưới biểu đồ Ngày (giống trang Cổ phiếu)
        try:
            st.plotly_chart(make_chart(A["W"], code, "W", layers, None, False, range_bars("W", _nW, "live_", "2Y"), "pan",
                                      height_px=LIVE_WEEKLY_H, hide_legend=True, title_text="KHUNG TUẦN", hdr_right=True),
                            config={"displayModeBar": False, "scrollZoom": False}, **_STRETCH)
        except Exception as exc:
            st.warning(f"Không dựng được biểu đồ tuần: {exc}")
        range_bar_ui("W", _nW, "live_", "2Y")
        # MIN_VIP_SCORE_BRIDGE_CHART_LIVE_20261124
        # MIN_VIP_SCORE_CARDS_BELOW_CHART_V2_20261124
        # MIN_FOREIGN_CARD_BELOW_CHART_V2
        if code not in E.INDEX_CODES:
            from foreign_session_card import render as _render_foreign_session
            _render_foreign_session(code, frames["D"], latest_date, key="live", dark=TH.is_dark())
            from dnse_online_private import render as _render_dnse_online
            _render_dnse_online(code, frames["D"], latest_date, key="live", dark=TH.is_dark())
        st.caption("Biểu đồ sử dụng bộ chỉ báo sẵn có của ứng dụng. Biểu đồ tuần giúp kiểm tra xu hướng lớn trước khi diễn giải tín hiệu ngày.")

    with right:
        # MA and D/W/M are displayed together, but their scores are NOT mixed.
        # MAV.trend_state is the same rule used by the MA Structure tab.
        verdict = (conclusion.get("verdict", "ĐANG ĐÁNH GIÁ") if isinstance(conclusion, dict) else "ĐANG ĐÁNH GIÁ")
        _reason = (conclusion.get("text", "") if isinstance(conclusion, dict) else "Chưa đủ dữ liệu D/W/M")
        _score = (f'{conclusion["score"]:+.0f}/100' if isinstance(conclusion, dict) else "—")
        _v_color = ("#f38a96" if "TRÁNH" in verdict else "#43d6a1" if "MUA" in verdict else "#e4bf75")
        _stop_label = "HỖ TRỢ KỸ THUẬT" if support is not None else "MỐC DỰ PHÒNG −8% (KHÔNG PHẢI SL)"
        _level_rows = (
            ("VÙNG GIÁ ±2% · KHÔNG PHẢI ĐIỂM MUA", f"{_fmt_level(buy_low)} – {_fmt_level(buy_high)}"),
            (target_label, _fmt_level(target)),
            (_stop_label, _fmt_level(stop)),
            ("RS VS VNINDEX · THAM KHẢO", _rs_txt),
        )
        _level_html = "".join(
            "<div class='live-kpi' style='min-width:0'>"
            f"<span>{htmllib.escape(title_)}</span><b>{htmllib.escape(str(value_))}</b></div>"
            for title_, value_ in _level_rows
        )
        st.markdown(
            "<div class='live-card'><div class='live-card-title'>🏆 KẾT LUẬN XU HƯỚNG KỸ THUẬT</div>"
            "<div style='display:flex;justify-content:space-between;align-items:center;gap:8px'>"
            f"<div style='color:{_v_color};font-size:23px;font-weight:850'>{htmllib.escape(verdict.upper())}</div>"
            f"<div style='text-align:right'><div class='live-muted'>{htmllib.escape(code)} · EOD</div>"
            f"<div class='live-price' style='color:{_min_price_text_color(PC.display(code,price,d_chg))}'>{_fmt_level(price)}</div></div></div>"
            "<div style='height:1px;background:#29384d;margin:12px 0'></div>"
            + _technical_horizon_html(A, show_frames=True, show_ma=False)
            + f"<div style='color:#dce5f0;font-size:12px;line-height:1.6;margin-top:9px'>"
            f"{htmllib.escape(str(_reason))}</div>"
            "</div>",
            unsafe_allow_html=True
        )
        with st.expander("Chi tiết kỹ thuật · MA / điểm D/W/M / mốc giá & RS", expanded=False):
            st.markdown(
                f"<div class='live-muted'>Điểm D/W/M: {_score}</div>"
                + _technical_horizon_html(A, show_frames=False)
                + "<div style='font-size:12px;font-weight:800;color:#c7d4e5;margin:8px 0'>MỐC GIÁ & RS · THEO DÕI</div>"
                "<div style='display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px'>"
                + _level_html + "</div><div class='live-muted' style='margin-top:9px'>"
                "MA là cấu trúc nến ngày, D/W/M là điểm đa chỉ báo; hai kết quả không bị gộp thành tín hiệu mới. "
                "Vùng ±2% và mốc −8% là phép tính dự phòng, không phải điểm mua/cắt lỗ đã xác nhận. "
                "RS và các mốc giá không tham gia điểm D/W/M.</div>", unsafe_allow_html=True)


        # Ba thẻ dưới đây phụ thuộc vào MÃ ĐANG PHÁT (không còn gắn cứng ngành cao su): định giá, động lực/đầu vào/đầu ra của ngành, cổ phiếu cùng ngành.
        # Ngành dùng để so sánh: ngành đang lọc ở ô "Ngành" nếu mã thuộc ngành đó, không thì ngành đầu tiên của mã trong watchlist.py.
        _secs = SDV.sectors_of(code, MEMBER, WL.GROUPS)
        _sec_main = sector if (sector != ALL_SECTORS and sector in _secs) else (_secs[0] if _secs else None)
        if _sec_main:
            _secs = [_sec_main] + [x_ for x_ in _secs if x_ != _sec_main]
        try:
            _cm_card = SDV.commentary_card(code)
            if _cm_card:
                st.markdown(_cm_card, unsafe_allow_html=True)
        except Exception as exc:
            st.caption(f"Không dựng được nhận định theo mã: {exc}")

        from vip_score_bridge import render_vip_scores as _render_vip_scores_live
        _render_vip_scores_live(code, frames["D"], res_df, _wb_meta_maps(WY_KEY)[1], latest_date,
                                key="vip_scores_livestream", mode="live")
        LTP.render(code, A, latest_date)
        try:
            with st.expander("Động lực tăng trưởng & yếu tố theo ngành", expanded=False):
                st.markdown(SDV.drivers_card(code, _secs), unsafe_allow_html=True)
            from live_peer_fa import make_lookup as _make_peer_fa_lookup
            _peer_fa_lookup = _make_peer_fa_lookup(frames["D"], _wb_meta_maps(WY_KEY)[1], latest_date, st=st)
            st.markdown(SDV.peers_card(res_df, code, _sec_main, WL.GROUPS, fa_lookup=_peer_fa_lookup), unsafe_allow_html=True)
        except Exception as exc:  # noqa: BLE001
            st.caption(f"Không dựng được thông tin theo mã: {exc}")

        # Kịch bản livestream gắn với mã đang phát; nội dung được lưu riêng trong data/kich_ban_livestream.
        with st.expander(f"🎤 KỊCH BẢN LIVESTREAM · {code}", expanded=False):
            script_dir = os.path.join(os.path.dirname(__file__), "data", "kich_ban_livestream")
            short_path = os.path.join(script_dir, f"{code}_ngan.md")
            long_path = os.path.join(script_dir, f"{code}_dai.md")
            short_script = ""
            long_script = ""
            try:
                if os.path.isfile(short_path):
                    with open(short_path, "r", encoding="utf-8") as f:
                        short_script = f.read()
                if os.path.isfile(long_path):
                    with open(long_path, "r", encoding="utf-8") as f:
                        long_script = f.read()
            except OSError as exc:
                st.warning(f"Không đọc được tệp kịch bản: {exc}")

            tab_short, tab_long = st.tabs(["✂️ Bản ngắn", "🎙️ Bản dài"])
            with tab_short:
                if short_script:
                    st.code(short_script, language=None)
                else:
                    st.info(f"Chưa có bản ngắn cho {code}. Thêm tệp data/kich_ban_livestream/{code}_ngan.md để hiển thị tại đây.")
            with tab_long:
                if long_script:
                    st.code(long_script, language=None)
                else:
                    st.info(f"Chưa có bản dài cho {code}. Thêm tệp data/kich_ban_livestream/{code}_dai.md để hiển thị tại đây.")
            st.caption("Các số liệu và vùng giá trong kịch bản cần được kiểm tra, cập nhật trước khi phát sóng; nội dung không phải khuyến nghị đầu tư.")

    # --- Tăng trưởng LNST công ty mẹ (YoY) theo quý của ngành đang xem: ngành chọn ở ô lọc, nếu chưa chọn thì ngành của mã đang phát
    #     (dữ liệu data/lnst_quy.csv, cùng bảng với Ngành > Xếp hạng cổ phiếu)
    try:
        _lnst = SR._lnst_cached(os.path.getmtime(SR.LNST_PATH) if os.path.exists(SR.LNST_PATH) else 0.0)
        _cands = [sector] if sector != ALL_SECTORS else [g_ for g_ in MEMBER.get(code, []) if g_ in WL.GROUPS]
        _have = [g_ for g_ in _cands if not _lnst.empty and (_lnst["Ngành"].str.casefold() == g_.casefold()).any()]
        _sec = (_have or _cands or [None])[0]
        if _sec:
            st.markdown(SR.CSS, unsafe_allow_html=True)
            st.markdown(f"<div class='live-card-title' style='margin-top:14px'>📊 TĂNG TRƯỞNG LNST CÔNG TY MẸ (YoY) - NGÀNH {htmllib.escape(_sec.upper())}</div>",
                        unsafe_allow_html=True)
            _lh = SR.lnst_sector_html(_lnst, _sec) if _have else ""
            if _lh:
                st.markdown(_lh, unsafe_allow_html=True)
                if str(_sec).strip().casefold() == "bất động sản":
                    st.caption("Bổ sung KDH và NLG: tăng trưởng LNST cổ đông mẹ quý III/2026 theo báo cáo TCBS ngày 09–10/11/2026. "
                               "Mới có 2 doanh nghiệp, chưa đại diện toàn ngành; các quý khác chưa được cập nhật ở lần này.")
                st.caption("So với cùng quý năm trước. Xanh = lãi tăng, đỏ = lãi giảm hoặc lỗ; càng đậm càng lệch xa 0. Ô \"-\" là chưa có số liệu.")
            else:
                st.caption(f"Chưa có dữ liệu LNST theo quý cho ngành {_sec}. Thêm các dòng có cột Ngành = \"{_sec}\" vào {SR.LNST_PATH}.")
    except Exception as exc:  # noqa: BLE001
        st.caption(f"Không dựng được bảng LNST: {exc}")

    st.divider()
    st.markdown("### Các thẻ phân tích hiện có")
    st.caption("Khu vực này giữ lại các thẻ tín hiệu chi tiết bên dưới dashboard để không làm chật khung livestream.")
    lower_left, lower_right = st.columns([6, 4], gap="medium")
    with lower_left:
        try:
            st.markdown(setup_card(A["D"]["g"]), unsafe_allow_html=True)
        except Exception:
            pass
        if A["D"].get("enough"):
            st.markdown(forecast_card(A["D"], "D"), unsafe_allow_html=True)
        try:
            st.markdown(action_html(code), unsafe_allow_html=True)
        except Exception:
            pass
    with lower_right:
        # The visible verdict is in the right column; show only the numerical audit here.
        with st.expander("🔎 CHI TIẾT ĐIỂM SỐ D/W/M", expanded=False):
            for _tf, _w in (("D", "40%"), ("W", "30%"), ("M", "30%")):
                _a = A.get(_tf) or {}
                if _a.get("enough"):
                    st.caption(f"{E.TF_NAME[_tf]} · trọng số {_w}: {_a['bias']:+.1f}/100")
                else:
                    st.caption(f"{E.TF_NAME[_tf]} · chưa đủ dữ liệu")
            st.caption("Điểm tổng hợp chuẩn hóa lại trọng số nếu thiếu khung. Nến tuần/tháng có thể chưa hoàn tất.")
        try:
            st.markdown(_wy_note(code), unsafe_allow_html=True)
        except Exception:
            pass


def _cap_open(code):
    """Mở thẻ chi tiết của mã từ tab Nhóm vốn hóa (giống nút \"Xem biểu đồ\" ở các mục khác)."""
    st.session_state["selected_code"] = code
    for _k in ("mtf_code", "tab_code"):
        st.session_state[_k] = code
    NAV.goto("Cổ phiếu", "Biểu đồ")


def route():
    _route_inner()
    st.session_state.pop("rt_focus", None)      # trang đích không có thẻ của mã (rỗng / bị lọc): bỏ yêu cầu cuộn còn sót


route()

# MIN_GLOBAL_UI_284: semantic market colors
