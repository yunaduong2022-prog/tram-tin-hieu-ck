"""Mega Navigation Bar (Top-Down) + Dark Theme cho Trạm Tín Hiệu Chứng Khoán VN."""
import streamlit as st
import streamlit.components.v1 as components
from stock_menu_v315 import normalize_sub, display_sub
from min_sector_v3160 import normalize_sub as normalize_sector_sub

# Menu chính -> danh sách tab phụ (rỗng = không có sub-menu)
MENU = {'Trang chủ': [], 'Bản tin sáng': [], 'Vĩ mô': [], 'Thị trường': ['Tổng quan', 'Góc nhìn thị trường', 'Nhận định VNINDEX', 'Nhóm vốn hóa', 'Dòng tiền khối ngoại', 'Dòng tiền tự doanh', 'Thanh khoản & độ rộng', 'Nhóm ngành', 'Kết quả kinh doanh'], 'Ngành': ['Tổng quan ngành', 'Dòng dẫn sóng', 'Luân chuyển dòng tiền', 'Sức mạnh cổ phiếu', 'Triển vọng ngành', 'Tài chính & Định giá'], 'Cổ phiếu': ['Biểu đồ', 'Thống kê giao dịch'], 'Tin tức': ['Điểm tin', 'Vĩ mô & Chính sách', 'Thị trường', 'Doanh nghiệp', 'Lịch sự kiện'], 'Bộ lọc & Backtest': ['Mua ngay', 'Chờ mua', 'Tăng mạnh', 'Lọc tất cả CP', 'Bộ lọc Realtime', 'Giảm mạnh', 'Cạn cung', 'Đang phục hồi', 'Watchlist', 'Cổ phiếu của tôi', 'Khuyến nghị khách hàng', 'Danh sách cảnh báo', 'Bán / Chốt lời', 'Bảng giá trong phiên', 'Cấu trúc MA', 'Bản đồ trạng thái cổ phiếu', 'Trading T+2', 'Backtest chiến lược'], 'Livestream': []}
DEFAULT_MAIN = 'Trang chủ'   # trang mở đầu khi vào app (muốn như cũ thì đổi thành "Bộ lọc & Backtest")
ICON = {'Trang chủ': '🏠', 'Bản tin sáng': '☀️', 'Vĩ mô': '🌐', 'Thị trường': '🏛️', 'Ngành': '🏭', 'Cổ phiếu': '📊', 'Tin tức': '📰', 'Bộ lọc & Backtest': '🔍', 'Livestream': '🎥'}

# MIN_NAV_FIVE_GROUPS_V1: UI-only groups, the existing route keys remain unchanged.
FILTER_GROUPS = {
    "Tìm cơ hội": ["Mua ngay", "Chờ mua", "Tăng mạnh", "Đang phục hồi", "Cạn cung", "Giảm mạnh"],
    "Phân tích kỹ thuật": ["Cấu trúc MA", "Bản đồ trạng thái cổ phiếu", "Bảng giá trong phiên"],
    "Tín hiệu & Giao dịch": ["Trading T+2", "Danh sách cảnh báo", "Bán / Chốt lời", "Khuyến nghị khách hàng"],
    "Danh mục": ["Watchlist", "Cổ phiếu của tôi"],
    "Nghiên cứu & Backtest": ["Lọc tất cả CP", "Bộ lọc Realtime", "Backtest chiến lược"],
}
FILTER_DEFAULT = "Nghiên cứu & Backtest"
# MIN_NAV_UI_286: default research entry


def _filter_group_for_sub(sub):
    return next((group for group, pages in FILTER_GROUPS.items() if sub in pages), FILTER_DEFAULT)


def _switch_filter_group():
    ss = st.session_state
    group = ss.get("nav_filter_group", FILTER_DEFAULT)
    if group in FILTER_GROUPS:
        remembered = ss.get("_nav275_last_groups", {}).get(group)
        ss["nav_sub"] = remembered if remembered in FILTER_GROUPS[group] else FILTER_GROUPS[group][0]


# Mô tả nội dung từng tab phụ của mục "Thị trường" (hiển thị ở trang chờ cho tới khi có nội dung thật)
MARKET_DESC = {
    "Tổng quan": ["Xu hướng, độ rộng, dòng tiền, mức độ rủi ro", "Bản đồ sức mạnh ngành", "Số cổ phiếu phát tín hiệu MUA / CHỜ MUA"],
    "Góc nhìn thị trường": ["Bản tin nhận định thị trường theo ngày"],
    "Nhận định VNINDEX": ["Biểu đồ nến VNINDEX kèm khối lượng, đường MA", "Nhận định tự động: tin tức, dòng tiền, hành động"],
    "Nhóm vốn hóa": ["Tỷ số VNSmallcap/VN30 và VNSmallcap/VN-Index: dòng tiền chấp nhận rủi ro hay co về cổ phiếu lớn", "Nến VN30, VNMidcap, VNSmallcap", "Hiệu suất so sánh các nhóm"],
    "Dòng tiền khối ngoại": ["Mua/bán ròng", "Top cổ phiếu được mua/bán ròng", "Lũy kế 5–20 phiên"],
    "Dòng tiền tự doanh": ["Theo dõi giao dịch tự doanh (chỉ hiển thị khi có dữ liệu)"],
    "Thanh khoản & độ rộng": ["Giá trị giao dịch", "Số mã tăng / giảm"],
    "Nhóm ngành": ["Luân chuyển dòng tiền", "Sức mạnh ngành"],
    "Kết quả kinh doanh": ["Tổng hợp tình hình doanh nghiệp"],
}

DARK_CSS = """
<style>
/* ===== MEGA NAV BAR ===== */
.st-key-mega-nav{position:sticky;top:0;z-index:999;margin:0 -1rem 14px;background:var(--bg2);
  border-bottom:1px solid var(--line);padding:6px 1rem 0}
.st-key-mega-nav [data-testid="stVerticalBlock"]{gap:0}
.st-key-mega-nav [data-testid="stButtonGroup"]{gap:0}
.st-key-mega-nav button{background:transparent!important;border:none!important;border-radius:0!important;
  box-shadow:none!important;color:var(--muted)!important;font-weight:600;padding:10px 18px;
  border-bottom:2px solid transparent!important;transition:color .15s,background .15s,border-color .15s}
.st-key-mega-nav button:hover{color:var(--txt)!important;background:var(--line2)!important}
.st-key-mega-nav button[aria-checked="true"],.st-key-mega-nav button[aria-pressed="true"],
.st-key-mega-nav button[data-testid*="Active"]{color:var(--accent)!important;border-bottom-color:var(--accent)!important;background:transparent!important}
/* Group selector: distinct hierarchy from the page submenu. */
.st-key-nav-filter-groups{background:var(--bg2);margin:0 -1rem;padding:4px 1rem 3px;border-top:1px solid var(--line)}
.st-key-nav-filter-groups button{font-size:14px!important;font-weight:700!important;padding:10px 14px!important}
/* hàng sub-menu: trượt xuống mượt */
.st-key-nav-sub{background:var(--bg);margin:0 -1rem;padding:2px 1rem;border-top:1px solid var(--line);
  animation:subslide .22s ease-out}
.st-key-nav-sub button{font-size:13px;padding:8px 14px}
/* MIN_NAV_UI_274: two controls in the same native row */
.st-key-mega-nav:has(.st-key-nav-filter-groups) :is(.st-key-nav-filter-groups,.st-key-nav-sub){margin:0!important;padding:0!important;border-top:0!important;animation:none!important;}
.st-key-mega-nav:has(.st-key-nav-filter-groups) [data-testid="stHorizontalBlock"]{align-items:center;gap:.5rem;}
@keyframes subslide{from{opacity:0;transform:translateY(-8px)}to{opacity:1;transform:none}}
</style>
"""


# Cuộn lên đầu trang sau khi chuyển trang bằng code; thử lại vài lần vì nội dung trang mới hiện ra sau
_SCROLL_TOP_JS = """<script>
(function(){
  var d = window.parent.document;
  function go(){
    [d.querySelector('section[data-testid="stMain"]'), d.querySelector('section.main'),
     d.querySelector('[data-testid="stAppViewContainer"]'), d.documentElement, d.body].forEach(function(e){
      if (e && e.scrollTo) e.scrollTo(0, 0);
    });
  }
  go(); setTimeout(go, 150); setTimeout(go, 500);
})();
</script>"""


def _sector_preview():
    return bool(st.session_state.get('_min_b30_preview'))


def _subs(main):
    if main == 'Ngành' and _sector_preview():
        from sector_unified_v33181b30 import TABS
        return list(TABS)
    return MENU[main]


def _sector_route(sub):
    if _sector_preview():
        from sector_unified_v33181b30 import route
        return route(sub)
    return normalize_sector_sub(sub)


def _reset_sub():
    ss = st.session_state
    main = ss.get("nav_main")
    if main not in MENU:
        return
    remembered = ss.get("_nav275_last_pages", {}).get(main)
    if main == "Cổ phiếu":
        remembered = normalize_sub(remembered, ss)
        # V33162: clicking the main stock menu starts at the chart. Explicit goto still wins.
        remembered = "Biểu đồ"
        ss.pop("_min33162_section", None)
        ss["_scroll_top"] = True
    if main == "Ngành":
        remembered = _sector_route(remembered)
    if main == "Bộ lọc & Backtest":
        ss["nav_filter_group"] = FILTER_DEFAULT
        ss["nav_sub"] = FILTER_GROUPS[FILTER_DEFAULT][0]
    else:
        ss["nav_sub"] = remembered if remembered in _subs(main) else (_subs(main) or [None])[0]


def goto(main: str, sub: str | None = None):
    """Chuyển trang bằng code (thay cho st.switch_page).

    Không được gán thẳng st.session_state["nav_main"] ở đây: lúc này widget segmented_control
    cùng key đã được tạo trong lượt chạy hiện tại (render_nav chạy đầu route) nên Streamlit báo
    StreamlitWidgetAlreadyInstantiatedError. Ta chỉ ghi "yêu cầu chuyển trang", rồi rerun;
    render_nav() ở đầu lượt sau sẽ áp dụng TRƯỚC khi tạo widget.
    """
    if (main, sub) == ("Thị trường", "Bản tin sáng"):
        main, sub = "Bản tin sáng", None
    default_sub = FILTER_GROUPS[FILTER_DEFAULT][0] if main == "Bộ lọc & Backtest" else (_subs(main) or [None])[0]
    st.session_state["_nav_pending"] = (main, sub or default_sub)
    st.rerun()


# MIN_NAV_UI_274: two-row filter navigation; same routes
# MIN_NAV_UI_275: remember route per group in session
def render_nav():
    from market_flow_navigation_v3316 import migrate_route
    migrate_route(st.session_state)  # before any navigation widgets
    from market_news_navigation_v33161 import migrate_route as migrate_news_route
    migrate_news_route(st.session_state)
    st.markdown(DARK_CSS, unsafe_allow_html=True)
    if (st.session_state.get("nav_main"), st.session_state.get("nav_sub")) == ("Thị trường", "Bản tin sáng") and not st.session_state.get("_nav_pending"):
        st.session_state["_nav_pending"] = ("Bản tin sáng", None)
    if st.session_state.get("_nav_pending") == ("Thị trường", "Bản tin sáng"):
        st.session_state["_nav_pending"] = ("Bản tin sáng", None)
    pending = st.session_state.pop("_nav_pending", None)  # áp dụng yêu cầu goto() trước khi tạo widget
    if pending:
        st.session_state["nav_main"], st.session_state["nav_sub"] = pending
        if st.session_state["nav_main"] == "Bộ lọc & Backtest":
            st.session_state["nav_filter_group"] = _filter_group_for_sub(st.session_state["nav_sub"])
        if tuple(pending) != ("Cổ phiếu", "Biểu đồ"):
            st.session_state.pop("_min33162_section", None)
        if "rt_focus" not in st.session_state and not st.session_state.get("_min33162_section"):       # chuyển trang bằng nút (vd. "Xem biểu đồ"): trang mới mở ở đầu trang, không giữ vị trí cuộn cũ
            st.session_state["_scroll_top"] = True   # (có rt_focus thì trang đích tự cuộn tới đúng thẻ)
    st.session_state.setdefault("nav_main", DEFAULT_MAIN)
    if st.session_state.get("nav_main") not in MENU:
        st.session_state["nav_main"] = DEFAULT_MAIN
    main_key = st.session_state["nav_main"]
    remembered = st.session_state.get("_nav275_last_pages", {}).get(main_key)
    if main_key == "Bộ lọc & Backtest":
        st.session_state.setdefault("nav_sub", FILTER_GROUPS[FILTER_DEFAULT][0])
    else:
        st.session_state.setdefault("nav_sub", remembered if remembered in MENU[main_key] else (MENU[main_key] or [None])[0])

    with st.container(key="mega-nav"):
        main = st.segmented_control("Menu", list(MENU), key="nav_main", label_visibility="collapsed",
                                    format_func=lambda m: f"{ICON[m]} {m}", on_change=_reset_sub)
        if main is None:  # bấm lại mục đang chọn -> giữ nguyên mục vừa xem
            main = st.session_state.get("_nav_last_main", DEFAULT_MAIN)
            st.session_state["nav_main"] = main
        st.session_state["_nav_last_main"] = main
        subs = _subs(main)
        sub = None
        if main == "Cổ phiếu":
            # No intermediate widget: the existing OnePage anchor menu is the visible submenu.
            normalized = normalize_sub(st.session_state.get("nav_sub"), st.session_state)
            sub = normalized if normalized in subs else subs[0]
            st.session_state["nav_sub"] = sub
        elif subs:
            sub_parent = st
            if main == "Bộ lọc & Backtest":
                current_sub = st.session_state.get("nav_sub")
                # Follow an existing nav_sub, including direct internal navigation
                # from older pages, without changing the original page identity.
                if current_sub in MENU[main]:
                    inferred = _filter_group_for_sub(current_sub)
                else:
                    inferred = FILTER_DEFAULT
                if st.session_state.get("nav_filter_group") not in FILTER_GROUPS or current_sub not in FILTER_GROUPS[st.session_state.get("nav_filter_group", "")]:
                    st.session_state["nav_filter_group"] = inferred
                sub_parent, group_parent = st.columns([3, 1.3], gap="small")
                with group_parent.container(key="nav-filter-groups"):
                    group = st.selectbox("Nhóm chức năng", list(FILTER_GROUPS),
                                         key="nav_filter_group", label_visibility="collapsed",
                                         on_change=_switch_filter_group)
                    group = group or st.session_state.get("nav_filter_group", FILTER_DEFAULT)
                    if group not in FILTER_GROUPS:
                        group = FILTER_DEFAULT
                    subs = FILTER_GROUPS[group]
            with sub_parent.container(key="nav-sub"):
                if main == "Ngành":
                    current = st.session_state.get("nav_sub")
                    normalized = _sector_route(current)
                    if normalized != current: st.session_state["nav_sub"] = normalized
                if st.session_state.get("nav_sub") not in subs:
                    st.session_state["nav_sub"] = subs[0]
                # MIN_ALERT_CLARITY_V2: display-only alias; preserve old nav_sub routing identity.
                sub = st.segmented_control("Tab phụ", subs, key="nav_sub", label_visibility="collapsed",
                                            format_func=lambda label: "Cảnh báo xu hướng cổ phiếu"
                                            if main == "Bộ lọc & Backtest" and label == "Danh sách cảnh báo"
                                            else display_sub(label) if main == "Cổ phiếu" else label)
                sub = sub or subs[0]
    if st.session_state.pop("_scroll_top", False):
        components.html(_SCROLL_TOP_JS, height=0)
    pages = dict(st.session_state.get("_nav275_last_pages", {}))
    pages[main] = sub
    st.session_state["_nav275_last_pages"] = pages
    if main == "Bộ lọc & Backtest" and sub in MENU[main]:
        groups = dict(st.session_state.get("_nav275_last_groups", {}))
        groups[_filter_group_for_sub(sub)] = sub
        st.session_state["_nav275_last_groups"] = groups
    return main, sub


def placeholder(title: str, bullets: list[str] | None = None):
    st.title(title)
    st.info("Mục này đã có chỗ trong thanh điều hướng, nội dung đang được xây dựng.")
    for b in bullets or []:
        st.markdown(f"- {b}")
