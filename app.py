"""
app.py — Giao diện web SCHOOL EXCHANGE (Streamlit)
Phong cách: Vinted (trang chi tiết, hồ sơ người dùng) + Carousell (lưới thẻ ảnh, danh mục)
Chạy:  streamlit run app.py
"""
import base64
import html
import io
import os
from datetime import datetime

import streamlit as st
from PIL import Image

import db

BASE = os.path.dirname(os.path.abspath(__file__))
st.set_page_config(page_title="School Exchange", page_icon=os.path.join(BASE, "static/brand/favicon.png"),
                   layout="wide", initial_sidebar_state="collapsed")
db.init_db()

# ====================================================================== BẢNG MÀU & DANH MỤC
PRIMARY, INK, MUTED, LINE, SURFACE, CORAL = "#0B6E5F", "#16302B", "#6B7C78", "#E6ECEA", "#F4F7F6", "#F0623F"

CAT = {
    "lost_found": dict(vi="Tìm đồ thất lạc", en="Lost & Found", color="#E5484D", soft="#FDECEC",
                       icon="search", desc="Đăng tin mất đồ hoặc nhặt được đồ"),
    "buy_sell":   dict(vi="Mua bán", en="Buy & Sell", color="#E8590C", soft="#FFF0E5",
                       icon="tag", desc="Sách, máy tính, dụng cụ đã qua sử dụng"),
    "exchange":   dict(vi="Trao đổi", en="Exchange", color="#8E4EC6", soft="#F4ECFB",
                       icon="repeat", desc="Đổi món bạn có lấy món bạn cần"),
    "rent":       dict(vi="Cho thuê", en="Rent", color="#0081F1", soft="#E6F3FF",
                       icon="calendar", desc="Thuê ngắn ngày đồ dùng thực hành"),
    "free":       dict(vi="Cho tặng", en="Free Giving", color="#2B9A66", soft="#E7F6EE",
                       icon="gift", desc="Tặng lại đồ còn tốt cho khóa sau"),
}
ITEM_ICON = {"Sách giáo khoa": "book", "Sách tham khảo": "book_open", "Tài liệu / Đề thi": "file",
             "Máy tính cầm tay": "calc", "Dụng cụ học tập": "pencil", "Dụng cụ thực hành": "flask",
             "Đồng phục": "shirt", "Khác": "box"}
AVATAR_COLORS = ["#0B6E5F", "#E8590C", "#8E4EC6", "#0081F1", "#2B9A66", "#C2255C", "#5F3DC4", "#B35A00"]

# Bộ icon nét (Feather/Lucide, giấy phép MIT) — vẽ bằng SVG nên không cần tải gì từ mạng
ICONS = {
    "search": '<circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>',
    "tag": '<path d="M20.59 13.41l-7.17 7.17a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z"/><line x1="7" y1="7" x2="7.01" y2="7"/>',
    "repeat": '<polyline points="17 1 21 5 17 9"/><path d="M3 11V9a4 4 0 0 1 4-4h14"/><polyline points="7 23 3 19 7 15"/><path d="M21 13v2a4 4 0 0 1-4 4H3"/>',
    "calendar": '<rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/>',
    "gift": '<polyline points="20 12 20 22 4 22 4 12"/><rect x="2" y="7" width="20" height="5"/><line x1="12" y1="22" x2="12" y2="7"/><path d="M12 7H7.5a2.5 2.5 0 0 1 0-5C11 2 12 7 12 7z"/><path d="M12 7h4.5a2.5 2.5 0 0 0 0-5C13 2 12 7 12 7z"/>',
    "heart": '<path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/>',
    "pin": '<path d="M21 10c0 7-9 13-9 13S3 17 3 10a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    "spark": '<path d="M12 2l2.4 7.6L22 12l-7.6 2.4L12 22l-2.4-7.6L2 12l7.6-2.4z"/>',
    "book": '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>',
    "book_open": '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>',
    "file": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/>',
    "calc": '<rect x="4" y="2" width="16" height="20" rx="2"/><rect x="7" y="5" width="10" height="4" rx="1"/><line x1="8" y1="13" x2="8.01" y2="13"/><line x1="12" y1="13" x2="12.01" y2="13"/><line x1="16" y1="13" x2="16.01" y2="13"/><line x1="8" y1="17" x2="8.01" y2="17"/><line x1="12" y1="17" x2="12.01" y2="17"/><line x1="16" y1="17" x2="16.01" y2="17"/>',
    "pencil": '<path d="M17 3a2.83 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5L17 3z"/>',
    "flask": '<path d="M9 2h6"/><path d="M10 2v6L4.5 18.5A2 2 0 0 0 6.3 21h11.4a2 2 0 0 0 1.8-2.5L14 8V2"/><line x1="7" y1="15" x2="17" y2="15"/>',
    "shirt": '<path d="M20.38 3.46L16 2a4 4 0 0 1-8 0L3.62 3.46a2 2 0 0 0-1.34 2.23l.58 3.47a1 1 0 0 0 .99.84H6v10c0 1.1.9 2 2 2h8a2 2 0 0 0 2-2V10h2.15a1 1 0 0 0 .99-.84l.58-3.47a2 2 0 0 0-1.34-2.23z"/>',
    "box": '<path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/>',
}


def icon(name, size=16, color="currentColor", stroke=2, fill="none"):
    return (f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" fill="{fill}" stroke="{color}" '
            f'stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round" '
            f'style="vertical-align:-0.15em;flex-shrink:0">{ICONS[name]}</svg>')


@st.cache_data(show_spinner=False)
def logo_b64():
    with open(os.path.join(BASE, "static/brand/logo_icon.svg"), "rb") as f:
        return base64.b64encode(f.read()).decode()


def logo_html(size=40, tagline=False):
    tag = '<div class="se-logo-tag">Đồ dùng cũ · Giá trị mới</div>' if tagline else ""
    return (f'<div class="se-logo"><img src="data:image/svg+xml;base64,{logo_b64()}" width="{size}" height="{size}"/>'
            f'<div><div class="se-logo-word" style="font-size:{size * 0.5:.0f}px">school<b>e</b><i>x</i><b>change</b></div>{tag}</div></div>')


# ====================================================================== CSS
CAT_CSS = "".join(
    f'.st-key-nav-{k}-on button{{background:{v["color"]}!important;border-color:{v["color"]}!important;color:#fff!important}}'
    f'.st-key-nav-{k}-off button::before,.st-key-nav-{k}-on button::before{{content:"";width:8px;height:8px;border-radius:50%;'
    f'background:{v["color"]};margin-right:8px;display:inline-block}}'
    f'.st-key-nav-{k}-on button::before{{background:#fff}}'
    f'.st-key-tile-{k}{{background:{v["soft"]}}}.st-key-tile-{k} button{{color:{v["color"]}!important}}'
    for k, v in CAT.items())

st.markdown(f"""<style>
[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],header[data-testid="stHeader"],#MainMenu,footer{{display:none!important}}
.block-container,[data-testid="stMainBlockContainer"]{{padding-top:1rem!important;padding-bottom:6rem!important;max-width:1240px}}
h1,h2,h3{{letter-spacing:-.02em;color:{INK}}}
/* ---------- logo ---------- */
.se-logo{{display:flex;align-items:center;gap:10px}}
.se-logo img{{border-radius:22%}}
.se-logo-word{{font-weight:800;letter-spacing:-.04em;color:{INK};line-height:1}}
.se-logo-word b{{color:{PRIMARY};font-weight:800}} .se-logo-word i{{color:{CORAL};font-style:normal}}
.se-logo-tag{{font-size:12px;color:{MUTED};font-weight:600;margin-top:4px}}
/* ---------- header ---------- */
.st-key-hdr{{border-bottom:1px solid {LINE};padding-bottom:12px;margin-bottom:4px}}
.st-key-hdr [data-testid="stTextInput"] input{{border-radius:999px;background:{SURFACE};padding-left:18px;height:44px}}
.st-key-hdr .stButton button{{height:44px;border-radius:999px;font-weight:600;white-space:nowrap}}
/* ---------- thanh danh mục ---------- */
.st-key-catnav [data-testid="stHorizontalBlock"]{{flex-wrap:nowrap!important;overflow-x:auto;gap:8px;scrollbar-width:none}}
.st-key-catnav [data-testid="stColumn"]{{flex:0 0 auto!important;width:auto!important;min-width:0!important}}
.st-key-catnav .stButton button{{border-radius:999px;font-weight:600;padding:6px 16px;min-height:38px;background:#fff;white-space:nowrap}}
.st-key-nav-all-on button{{background:{INK}!important;color:#fff!important;border-color:{INK}!important}}
{CAT_CSS}
/* ---------- thẻ tin (kiểu Carousell) ---------- */
[class*="st-key-card-"]{{border:1px solid {LINE};border-radius:14px;overflow:hidden;background:#fff;gap:0!important;
  transition:box-shadow .18s ease,transform .18s ease;height:100%}}
[class*="st-key-card-"]:hover{{box-shadow:0 10px 28px rgba(22,48,43,.10);transform:translateY(-2px)}}
[class*="st-key-card-"] .stButton button{{border:0;border-top:1px solid {LINE};border-radius:0;width:100%;font-weight:600;
  color:{PRIMARY};background:#fff;min-height:40px}}
[class*="st-key-card-"] .stButton button:hover{{background:{SURFACE}}}
[class*="st-key-card-"] [data-testid="stElementContainer"]{{margin:0}}
.se-img{{position:relative;aspect-ratio:1/1;display:flex;align-items:center;justify-content:center;overflow:hidden}}
.se-img img{{width:100%;height:100%;object-fit:cover}}
.se-badge{{position:absolute;top:10px;left:10px;color:#fff;font-size:11px;font-weight:700;letter-spacing:.04em;
  padding:4px 9px;border-radius:6px}}
.se-match{{position:absolute;top:10px;right:10px;background:#FFD45C;color:{INK};font-size:11px;font-weight:700;padding:4px 8px;border-radius:6px}}
.se-fav{{position:absolute;bottom:10px;right:10px;background:rgba(255,255,255,.95);color:{INK};font-size:12px;font-weight:600;
  padding:4px 9px;border-radius:999px;display:flex;gap:4px;align-items:center}}
.se-body{{padding:12px 14px 16px}}
.se-price{{font-weight:800;font-size:17px;color:{INK};letter-spacing:-.01em}}
.se-price small{{font-weight:600;color:{MUTED};font-size:13px}}
.se-free{{color:#2B9A66}}
.se-title{{font-size:14px;color:{INK};margin-top:3px;line-height:1.4;display:-webkit-box;-webkit-line-clamp:2;
  -webkit-box-orient:vertical;overflow:hidden;min-height:2.8em}}
.se-meta{{font-size:12.5px;color:{MUTED};margin-top:4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.se-loc{{font-weight:700;color:{INK};font-size:14px;display:flex;gap:6px;align-items:flex-start}}
.se-swap{{font-size:13.5px;color:{INK};display:flex;gap:8px;align-items:center;line-height:1.35}}
.se-swap span{{font-size:10.5px;font-weight:800;letter-spacing:.05em;padding:2px 6px;border-radius:5px;background:#F4ECFB;color:#8E4EC6;flex-shrink:0}}
.se-swap.want span{{background:#8E4EC6;color:#fff}}
.se-swap div{{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.se-seller{{display:flex;align-items:center;gap:8px;margin-top:10px;font-size:12.5px;color:{MUTED}}}
.se-seller .se-time{{margin-left:auto;white-space:nowrap}}
.se-av{{border-radius:50%;color:#fff;display:inline-flex;align-items:center;justify-content:center;font-weight:700;flex-shrink:0}}
/* ---------- hero trang chủ ---------- */
.se-hero{{border-radius:20px;padding:34px 36px;background:linear-gradient(115deg,{PRIMARY} 0%,#0F8A73 60%,#14A385 100%);
  color:#fff;position:relative;overflow:hidden;margin:8px 0 6px}}
.se-hero h1{{color:#fff;font-size:2.1rem;line-height:1.15;margin:0 0 10px;max-width:620px;font-weight:800}}
.se-hero p{{opacity:.92;margin:0 0 22px;max-width:560px;font-size:15.5px}}
.se-hero-stats{{display:flex;gap:12px;flex-wrap:wrap}}
.se-stat{{background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.22);border-radius:14px;padding:10px 16px;min-width:150px}}
.se-stat b{{display:block;font-size:24px;font-weight:800;letter-spacing:-.02em}}
.se-stat span{{font-size:12.5px;opacity:.9}}
.se-hero-art{{position:absolute;right:-10px;bottom:-24px;width:250px;opacity:.95;transform:rotate(-8deg)}}
/* ---------- ô chức năng ---------- */
[class*="st-key-tile-"]{{border-radius:16px;padding:16px 16px 6px;gap:6px!important;height:100%}}
[class*="st-key-tile-"] .stButton button{{background:transparent;border:0;padding:0;font-weight:700;min-height:0;justify-content:flex-start}}
.se-tile-ic{{width:42px;height:42px;border-radius:12px;display:flex;align-items:center;justify-content:center;background:#fff}}
.se-tile-name{{font-weight:800;color:{INK};font-size:15.5px;margin-top:10px}}
.se-tile-en{{font-size:12px;color:{MUTED};font-weight:600}}
.se-tile-desc{{font-size:13px;color:{MUTED};margin-top:6px;line-height:1.4;min-height:2.8em;padding-bottom:14px}}
.se-sec{{display:flex;align-items:baseline;gap:10px;margin:26px 0 12px}}
.se-sec-t{{margin:0;font-size:1.3rem;font-weight:800;color:{INK};letter-spacing:-.02em}}
.se-sec span{{color:{MUTED};font-size:14px}}
/* ---------- băng tiêu đề danh mục ---------- */
.se-band{{border-radius:18px;padding:22px 26px;display:flex;align-items:center;gap:18px;margin:6px 0 10px}}
.se-band-ic{{width:56px;height:56px;border-radius:16px;display:flex;align-items:center;justify-content:center;background:#fff}}
.se-band h2{{margin:0;font-size:1.6rem;font-weight:800}} .se-band p{{margin:2px 0 0;color:{MUTED}}}
/* ---------- trang chi tiết (kiểu Vinted) ---------- */
.se-photo{{border-radius:16px;overflow:hidden;background:{SURFACE};aspect-ratio:4/3;max-height:520px;display:flex;align-items:center;justify-content:center}}
.se-photo img{{width:100%;height:100%;object-fit:contain;background:#fff}}
.st-key-buybox{{border:1px solid {LINE};border-radius:16px;padding:20px 22px;position:sticky;top:16px}}
.se-bigprice{{font-size:28px;font-weight:800;letter-spacing:-.02em;color:{INK}}}
.se-attr{{display:grid;grid-template-columns:120px 1fr;row-gap:9px;font-size:14px;margin:14px 0 4px;padding-top:14px;border-top:1px solid {LINE}}}
.se-attr span{{color:{MUTED}}} .se-attr b{{font-weight:600;color:{INK}}}
.st-key-sellerbox{{border:1px solid {LINE};border-radius:16px;padding:16px 18px;margin-top:12px}}
.se-sellerrow{{display:flex;align-items:center;gap:12px}}
.se-sellerrow b{{font-size:15px;color:{INK}}} .se-sellerrow small{{display:block;color:{MUTED};font-size:12.5px}}
.se-safe{{display:flex;gap:10px;align-items:flex-start;font-size:12.5px;color:{MUTED};background:{SURFACE};border-radius:12px;padding:10px 12px;margin-top:12px}}
.se-desc{{font-size:15px;line-height:1.65;color:{INK};white-space:pre-wrap}}
/* ---------- hồ sơ ---------- */
.se-profile{{display:flex;align-items:center;gap:20px;padding:10px 0 18px}}
.se-profile h2{{margin:0;font-weight:800}} .se-profile p{{margin:2px 0 0;color:{MUTED}}}
.se-pstats{{display:flex;gap:26px;margin-top:10px}} .se-pstats b{{font-size:18px;color:{INK}}} .se-pstats span{{color:{MUTED};font-size:13px;margin-left:4px}}
/* ---------- form đăng tin ---------- */
[data-testid="stFileUploaderDropzone"]{{border:2px dashed #BFD3CE!important;background:{SURFACE}!important;border-radius:14px!important;padding:22px!important}}
.se-empty{{text-align:center;padding:48px 16px;color:{MUTED};border:1px dashed {LINE};border-radius:16px}}
.se-empty b{{display:block;color:{INK};font-size:16px;margin-bottom:4px}}
/* ---------- thanh điều hướng dưới (chỉ hiện trên điện thoại) ---------- */
.st-key-mnav{{display:none}}
@media (max-width:640px){{
  .block-container,[data-testid="stMainBlockContainer"]{{padding-left:12px!important;padding-right:12px!important}}
  .st-key-hdr-actions{{display:none!important}}
  .se-hero{{padding:24px 20px}} .se-hero h1{{font-size:1.5rem}} .se-hero-art{{display:none}} .se-stat{{min-width:0;flex:1}}
  [class*="st-key-grid-"] [data-testid="stHorizontalBlock"]{{flex-wrap:wrap!important;gap:10px!important}}
  [class*="st-key-grid-"] [data-testid="stColumn"]{{flex:1 1 calc(50% - 6px)!important;min-width:calc(50% - 6px)!important;width:calc(50% - 6px)!important}}
  [class*="st-key-tiles"] [data-testid="stHorizontalBlock"]{{flex-wrap:wrap!important;gap:10px!important}}
  [class*="st-key-tiles"] [data-testid="stColumn"]{{flex:1 1 calc(50% - 6px)!important;min-width:calc(50% - 6px)!important}}
  .se-body{{padding:10px 10px 14px}} .se-price{{font-size:15px}} .se-seller .se-time{{display:none}}
  .se-sec span{{display:none}} .se-stat{{padding:8px 10px}} .se-stat b{{font-size:20px}} .se-stat span{{font-size:11.5px;line-height:1.3;display:block}}
  .st-key-mnav{{display:block;position:fixed;left:0;right:0;bottom:0;z-index:1000;background:#fff;border-top:1px solid {LINE};
    padding:6px 8px calc(6px + env(safe-area-inset-bottom))}}
  .st-key-mnav [data-testid="stHorizontalBlock"]{{flex-wrap:nowrap!important;gap:4px!important}}
  .st-key-mnav [data-testid="stColumn"]{{flex:1 1 0!important;min-width:0!important;width:auto!important}}
  .st-key-mnav .stButton button{{border:0;background:transparent;padding:4px 0;min-height:50px;width:100%}}
  .st-key-mnav .stButton button > div{{flex-direction:column!important;gap:2px!important}}
  .st-key-mnav .stButton button p{{font-size:11px!important;white-space:nowrap}}
  .st-key-mnav-post button{{background:{PRIMARY}!important;color:#fff!important;border-radius:14px!important}}
}}
</style>""", unsafe_allow_html=True)

# ====================================================================== TRẠNG THÁI & TIỆN ÍCH
ss = st.session_state
for k, v in {"user": None, "page": "home", "post_id": None, "chat": None, "cat": None,
             "profile_id": None, "q": ""}.items():
    ss.setdefault(k, v)


def go(page, **kw):
    ss.page = page
    for k, v in kw.items():
        ss[k] = v
    st.rerun()


def esc(x):
    return html.escape(str(x or ""))


def money(v):
    return f"{int(v):,}".replace(",", ".") + "đ"


def ago(ts):
    try:
        d = datetime.strptime(ts, "%Y-%m-%d %H:%M")
    except (TypeError, ValueError):
        return ts or ""
    s = (datetime.now() - d).total_seconds()
    if s < 60:
        return "vừa xong"
    if s < 3600:
        return f"{int(s // 60)} phút trước"
    if s < 86400:
        return f"{int(s // 3600)} giờ trước"
    if s < 7 * 86400:
        return f"{int(s // 86400)} ngày trước"
    return d.strftime("%d/%m/%Y")


def avatar(name, size=28):
    name = name or "?"
    color = AVATAR_COLORS[sum(map(ord, name)) % len(AVATAR_COLORS)]
    letter = esc(name.strip().split()[-1][0].upper()) if name.strip() else "?"
    return (f'<span class="se-av" style="width:{size}px;height:{size}px;background:{color};'
            f'font-size:{size * 0.42:.0f}px">{letter}</span>')


@st.cache_data(show_spinner=False, max_entries=600)
def thumb(img_bytes, size=480):
    """Thu nhỏ ảnh cho thẻ tin (nhanh hơn khi hiển thị lưới)."""
    im = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    im.thumbnail((size, size))
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=78)
    return base64.b64encode(buf.getvalue()).decode()


def compress_image(file):
    img = Image.open(file).convert("RGB")
    img.thumbnail((1000, 1000))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=82)
    return buf.getvalue()


def badge(p):
    c, s = p["category"], p["subtype"]
    if c == "lost_found":
        return ("MẤT ĐỒ", "#E5484D") if s == "lost" else ("NHẶT ĐƯỢC", "#2B9A66")
    if c == "buy_sell":
        return ("CẦN MUA", "#E8590C") if s == "buy" else None
    if c == "exchange":
        return ("TRAO ĐỔI", "#8E4EC6")
    if c == "rent":
        return ("CHO THUÊ", "#0081F1") if s == "offer" else ("CẦN THUÊ", "#0081F1")
    return ("MIỄN PHÍ", "#2B9A66") if s == "offer" else ("CẦN XIN", "#2B9A66")


def price_html(p, big=False):
    cls = "se-bigprice" if big else "se-price"
    c = p["category"]
    if c == "free":
        return f'<div class="{cls} se-free">Miễn phí</div>'
    if c in ("buy_sell", "rent"):
        if not p["price"]:
            return f'<div class="{cls}">Thỏa thuận</div>'
        unit = f' <small>/ {esc(p["rent_unit"])}</small>' if c == "rent" and p["rent_unit"] else ""
        return f'<div class="{cls}">{money(p["price"])}{unit}</div>'
    return ""


def photo_html(p, detail=False):
    if p["image"]:
        data = base64.b64encode(p["image"]).decode() if detail else thumb(p["image"])
        return f'<img src="data:image/jpeg;base64,{data}"/>'
    meta = CAT[p["category"]]
    return icon(ITEM_ICON.get(p["item_type"], "box"), 96 if detail else 64, meta["color"], 1.4)


def my_matches():
    """Các tin của người khác khớp với tin của tôi → gắn nhãn 'Khớp với bạn'."""
    if not ss.user:
        return set()
    ids = set()
    for mine in db.list_posts(user_id=ss.user["id"]):
        ids |= {m["id"] for m in db.suggest_matches(mine, limit=10)}
    return ids


# ====================================================================== THẺ TIN & LƯỚI
def card(p, prefix, favs, matches, actions=False):
    meta = CAT[p["category"]]
    b = badge(p)
    badge_html = f'<span class="se-badge" style="background:{b[1]}">{b[0]}</span>' if b else ""
    match_html = '<span class="se-match">✦ Khớp với bạn</span>' if p["id"] in matches else ""
    fav_html = f'<span class="se-fav">{icon("heart", 13, CORAL, 2.4, CORAL)} {favs[p["id"]]}</span>' if favs.get(p["id"]) else ""

    if p["category"] == "lost_found":
        head = (f'<div class="se-loc">{icon("pin", 15, meta["color"])}<span>{esc(p["location"]) or "Chưa rõ địa điểm"}</span></div>'
                f'<div class="se-title">{esc(p["title"])}</div>')
    elif p["category"] == "exchange":
        head = (f'<div class="se-swap"><span>CÓ</span><div>{esc(p["title"])}</div></div>'
                f'<div class="se-swap want" style="margin-top:6px"><span>CẦN</span><div>{esc(p["want_item"])}</div></div>')
    else:
        head = price_html(p) + f'<div class="se-title">{esc(p["title"])}</div>'

    bits = [x for x in (p["grade"] if p["grade"] != "Không áp dụng" else "",
                        p["condition"] if p["category"] != "lost_found" else "", p["item_type"]) if x]
    seller = (f'<div class="se-seller">{avatar(p["full_name"], 22)}<span>{esc(p["full_name"].split()[-1])}'
              f'{" · " + esc(p["class_name"]) if p["class_name"] else ""}</span>'
              f'<span class="se-time">{ago(p["created_at"])}</span></div>')
    dim = ' style="opacity:.55"' if p["status"] == "closed" else ""

    with st.container(key=f"card-{prefix}{p['id']}"):
        st.markdown(f'<div{dim}><div class="se-img" style="background:{meta["soft"]}">{photo_html(p)}{badge_html}'
                    f'{match_html}{fav_html}</div><div class="se-body">{head}'
                    f'<div class="se-meta">{esc(" · ".join(bits))}</div>{seller}</div></div>',
                    unsafe_allow_html=True)
        if actions:
            c1, c2, c3 = st.columns(3, gap=None)
            if c1.button("Xem", key=f"{prefix}v{p['id']}"):
                go("detail", post_id=p["id"])
            if p["status"] == "open":
                if c2.button("Đã xong", key=f"{prefix}c{p['id']}"):
                    db.set_post_status(p["id"], ss.user["id"], "closed"); st.rerun()
            elif c2.button("Mở lại", key=f"{prefix}o{p['id']}"):
                db.set_post_status(p["id"], ss.user["id"], "open"); st.rerun()
            if c3.button("Xóa", key=f"{prefix}d{p['id']}"):
                db.delete_post(p["id"], ss.user["id"]); st.rerun()
        elif st.button("Xem chi tiết", key=f"{prefix}v{p['id']}"):
            go("detail", post_id=p["id"])


def grid(posts, prefix, cols=4, actions=False, empty="Chưa có tin nào phù hợp."):
    if not posts:
        st.markdown(f'<div class="se-empty"><b>Chưa có gì ở đây</b>{empty}</div>', unsafe_allow_html=True)
        return
    favs, matches = db.favorite_counts(), my_matches()
    with st.container(key=f"grid-{prefix}"):
        for i in range(0, len(posts), cols):
            row = st.columns(cols, gap="small")
            for col, p in zip(row, posts[i:i + cols]):
                with col:
                    card(p, prefix, favs, matches, actions)


def section(title, sub=""):
    st.markdown(f'<div class="se-sec"><div class="se-sec-t">{title}</div><span>{sub}</span></div>', unsafe_allow_html=True)


# ====================================================================== HEADER + THANH DANH MỤC
def on_search():
    if ss.q.strip():
        ss.page = "search"


def header():
    unread = db.unread_count(ss.user["id"]) if ss.user else 0
    with st.container(key="hdr"):
        c1, c2, c3 = st.columns([2.2, 4.6, 3.4], vertical_alignment="center")
        with c1:
            st.markdown(logo_html(40), unsafe_allow_html=True)
        c2.text_input("Tìm kiếm", key="q", on_change=on_search, label_visibility="collapsed",
                      placeholder="🔍  Tìm sách, máy tính Casio, dụng cụ thực hành...")
        with c3, st.container(key="hdr-actions"):
            a1, a2, a3 = st.columns([1.1, 1, 1.15] if ss.user else [0.2, 1.5, 1.15], gap="small")
            if ss.user:
                if a1.button(f"Tin nhắn{f' ({unread})' if unread else ''}", icon=":material/chat_bubble:", width="stretch"):
                    go("inbox")
                if a2.button(ss.user["full_name"].split()[-1], icon=":material/person:", width="stretch"):
                    go("profile", profile_id=ss.user["id"])
            else:
                if a2.button("Đăng nhập", icon=":material/login:", width="stretch"):
                    go("auth")
            if a3.button("Đăng tin", type="primary", icon=":material/add:", width="stretch"):
                go("new" if ss.user else "auth")

    with st.container(key="catnav"):
        cols = st.columns(6, gap=None)
        cur = ss.cat if ss.page == "cat" else ("all" if ss.page == "home" else None)
        if cols[0].button("Tất cả", key=f"nav-all-{'on' if cur == 'all' else 'off'}"):
            go("home", cat=None)
        for col, (k, v) in zip(cols[1:], CAT.items()):
            if col.button(v["vi"], key=f"nav-{k}-{'on' if cur == k else 'off'}"):
                go("cat", cat=k)


def mobile_nav():
    unread = db.unread_count(ss.user["id"]) if ss.user else 0
    with st.container(key="mnav"):
        c = st.columns(4, gap=None)
        if c[0].button("Trang chủ", icon=":material/home:", key="mnav-home"):
            go("home", cat=None)
        if c[1].button("Đăng tin", icon=":material/add_circle:", key="mnav-post"):
            go("new" if ss.user else "auth")
        if c[2].button(f"Tin nhắn{f' {unread}' if unread else ''}", icon=":material/chat_bubble:", key="mnav-chat"):
            go("inbox" if ss.user else "auth")
        if c[3].button("Tôi", icon=":material/person:", key="mnav-me"):
            go("profile", profile_id=ss.user["id"]) if ss.user else go("auth")


# ====================================================================== TRANG CHỦ
def page_home():
    s = db.impact_stats()
    st.markdown(f"""<div class="se-hero">
<img class="se-hero-art" src="data:image/svg+xml;base64,{logo_b64()}"/>
<h1>Đồ học tập cũ, trao tay bạn cùng trường.</h1>
<p>Mua bán, trao đổi, cho thuê, cho tặng và tìm lại đồ thất lạc. Tất cả trong một nơi, dành riêng cho học sinh.</p>
<div class="se-hero-stats">
<div class="se-stat"><b>{s['done']}</b><span>món đồ đã được trao tay</span></div>
<div class="se-stat"><b>{s['open']}</b><span>tin đang chờ bạn</span></div>
<div class="se-stat"><b>{s['users']}</b><span>học sinh tham gia</span></div>
</div></div>""", unsafe_allow_html=True)

    section("Bạn cần gì hôm nay?", "5 cách để đồ dùng tiếp tục có ích")
    counts = db.count_by_category()
    with st.container(key="tiles"):
        cols = st.columns(5, gap="small")
        for col, (k, v) in zip(cols, CAT.items()):
            with col, st.container(key=f"tile-{k}"):
                st.markdown(f'<div class="se-tile-ic">{icon(v["icon"], 22, v["color"])}</div>'
                            f'<div class="se-tile-name">{v["vi"]}</div><div class="se-tile-en">{v["en"]} · {counts.get(k, 0)} tin</div>'
                            f'<div class="se-tile-desc">{v["desc"]}</div>', unsafe_allow_html=True)
                if st.button("Khám phá →", key=f"tilebtn-{k}"):
                    go("cat", cat=k)

    section("Tin mới đăng", "cập nhật liên tục")
    grid(db.list_posts()[:8], "new_")

    free = db.list_posts(category="free", subtype="offer")[:4]
    if free:
        section("Đang được tặng miễn phí", "nhận về, dùng tiếp, tặng lại khóa sau 💚")
        grid(free, "free_")


# ====================================================================== DANH MỤC / TÌM KIẾM
def page_category():
    k = ss.cat or "buy_sell"
    v = CAT[k]
    st.markdown(f'<div class="se-band" style="background:{v["soft"]}"><div class="se-band-ic">{icon(v["icon"], 28, v["color"])}</div>'
                f'<div><h2>{v["vi"]} <span style="color:{v["color"]};font-weight:700;font-size:1rem">{v["en"]}</span></h2>'
                f'<p>{v["desc"]}</p></div></div>', unsafe_allow_html=True)

    subs = db.SUBTYPES[k]
    f1, f2, f3 = st.columns([1.3, 1.6, 1.1])
    sub = f1.pills("Loại tin", list(subs.keys()), format_func=lambda x: subs[x], key=f"f_sub_{k}")
    grade = f2.pills("Khối lớp", [g for g in db.GRADES if g != "Không áp dụng"], key=f"f_grade_{k}")
    item = f3.selectbox("Loại đồ", ["Tất cả"] + db.ITEM_TYPES, key=f"f_item_{k}")
    sort, max_price = "Mới nhất", None
    if k in ("buy_sell", "rent"):
        g1, g2 = st.columns([1.3, 2.7])
        sort = g1.pills("Sắp xếp", ["Mới nhất", "Giá thấp", "Giá cao"], default="Mới nhất", key=f"f_sort_{k}") or "Mới nhất"
        max_price = g2.select_slider("Giá tối đa", [0, 20000, 50000, 100000, 200000, 500000, 1000000],
                                     value=0, format_func=lambda x: "Không giới hạn" if x == 0 else money(x),
                                     key=f"f_price_{k}")

    posts = db.list_posts(category=k, subtype=sub, grade=grade,
                          item_type=None if item == "Tất cả" else item, max_price=max_price or None)
    if sort == "Giá thấp":
        posts.sort(key=lambda p: (p["price"] == 0, p["price"]))
    elif sort == "Giá cao":
        posts.sort(key=lambda p: -p["price"])
    section(f"{len(posts)} tin")
    grid(posts, f"cat_{k}_")


def page_search():
    section(f'Kết quả cho “{esc(ss.q)}”')
    grid(db.list_posts(keyword=ss.q), "s_", empty="Thử từ khóa ngắn hơn, ví dụ “casio” hoặc “toán 10”.")


# ====================================================================== CHI TIẾT TIN (kiểu Vinted)
def page_detail():
    p = db.get_post(ss.post_id)
    if not p:
        st.warning("Tin không tồn tại hoặc đã bị xóa.")
        return
    v = CAT[p["category"]]
    if st.button(f"← {v['vi']}", type="tertiary"):
        go("cat", cat=p["category"])

    left, right = st.columns([1.45, 1], gap="large")
    with left:
        st.markdown(f'<div class="se-photo" style="background:{v["soft"]}">{photo_html(p, detail=True)}</div>',
                    unsafe_allow_html=True)

    with right:
        with st.container(key="buybox"):
            b = badge(p)
            tag = (f'<span style="background:{b[1]};color:#fff;font-size:11px;font-weight:700;padding:4px 9px;'
                   f'border-radius:6px;letter-spacing:.04em">{b[0]}</span>') if b else ""
            closed = ('<span style="background:#E6ECEA;color:#46534F;font-size:11px;font-weight:700;padding:4px 9px;'
                      'border-radius:6px;margin-left:6px">ĐÃ XONG</span>') if p["status"] == "closed" else ""
            title = (f'{esc(p["title"])} <span style="color:{v["color"]}">⇄</span> {esc(p["want_item"])}'
                     if p["category"] == "exchange" else esc(p["title"]))
            rows = {"Chức năng": f'{v["vi"]} ({v["en"]})', "Loại đồ": p["item_type"],
                    "Khối lớp": p["grade"] if p["grade"] != "Không áp dụng" else "",
                    "Tình trạng": p["condition"] if p["category"] != "lost_found" else "",
                    "Có": p["title"] if p["category"] == "exchange" else "",
                    "Muốn đổi lấy": p["want_item"],
                    "Địa điểm": p["location"], "Đăng": ago(p["created_at"])}
            attrs = "".join(f"<span>{k}</span><b>{esc(x)}</b>" for k, x in rows.items() if x)
            st.markdown(f'<div>{tag}{closed}</div><h2 style="margin:10px 0 6px;font-size:1.45rem;font-weight:800;line-height:1.3">{title}</h2>'
                        f'{price_html(p, big=True)}<div class="se-attr">{attrs}</div>'
                        f'<div style="font-weight:700;margin:16px 0 4px">Mô tả</div>'
                        f'<div class="se-desc">{esc(p["description"]) or "Người đăng chưa thêm mô tả."}</div>',
                        unsafe_allow_html=True)

            mine = ss.user and ss.user["id"] == p["user_id"]
            if not ss.user:
                if st.button("Đăng nhập để nhắn tin", type="primary", width="stretch"):
                    go("auth")
            elif mine:
                c1, c2 = st.columns(2)
                if p["status"] == "open":
                    if c1.button("Đã xong", icon=":material/check_circle:", width="stretch"):
                        db.set_post_status(p["id"], ss.user["id"], "closed"); st.rerun()
                elif c1.button("Mở lại tin", icon=":material/replay:", width="stretch"):
                    db.set_post_status(p["id"], ss.user["id"], "open"); st.rerun()
                if c2.button("Xóa tin", icon=":material/delete:", width="stretch"):
                    db.delete_post(p["id"], ss.user["id"]); go("profile", profile_id=ss.user["id"])
            else:
                with st.popover("Nhắn tin cho người đăng", icon=":material/chat_bubble:", type="primary", width="stretch"):
                    with st.form("msg_form", clear_on_submit=True, border=False):
                        msg = st.text_area("Tin nhắn", value=f"Chào bạn, mình quan tâm “{p['title']}”. Mình gặp nhau ở trường được không?")
                        if st.form_submit_button("Gửi", type="primary") and msg.strip():
                            db.send_message(p["id"], ss.user["id"], p["user_id"], msg)
                            st.success("Đã gửi! Xem phản hồi trong mục Tin nhắn.")
                saved = db.is_favorite(ss.user["id"], p["id"])
                if st.button("Đã lưu" if saved else "Lưu tin", icon=":material/favorite:" if saved else ":material/favorite_border:",
                             width="stretch"):
                    db.toggle_favorite(ss.user["id"], p["id"]); st.rerun()

        with st.container(key="sellerbox"):
            s = db.user_stats(p["user_id"])
            phone = f' · ☎ {esc(p["phone"])}' if ss.user and p["phone"] and not (ss.user["id"] == p["user_id"]) else ""
            st.markdown(f'<div class="se-sellerrow">{avatar(p["full_name"], 46)}<div><b>{esc(p["full_name"])}</b>'
                        f'<small>{("Lớp " + esc(p["class_name"]) + " · ") if p["class_name"] else ""}{s["done"]} giao dịch đã xong{phone}</small></div></div>',
                        unsafe_allow_html=True)
            if st.button("Xem hồ sơ", type="tertiary", icon=":material/arrow_forward:"):
                go("profile", profile_id=p["user_id"])
            st.markdown(f'<div class="se-safe">{icon("shield", 18, PRIMARY)}<span>Nên gặp mặt tại trường để xem đồ và bàn giao. '
                        f'School Exchange chỉ kết nối, không giữ tiền hay giữ đồ.</span></div>', unsafe_allow_html=True)

    matches = db.suggest_matches(p, limit=4)
    if matches:
        section("✦ Có thể phù hợp", "hệ thống tự ghép cặp theo nội dung tin")
        grid(matches, "m_")
    others = [x for x in db.list_posts(user_id=p["user_id"]) if x["id"] != p["id"]][:4]
    if others:
        section(f"Tin khác của {esc(p['full_name'].split()[-1])}")
        grid(others, "o_")


# ====================================================================== HỒ SƠ
def page_profile():
    u = db.get_user(ss.profile_id) if ss.profile_id else None
    if not u:
        go("home")
    me = ss.user and ss.user["id"] == u["id"]
    s = db.user_stats(u["id"])
    joined = u["created_at"][:7].split("-")
    st.markdown(f'<div class="se-profile">{avatar(u["full_name"], 84)}<div><h2>{esc(u["full_name"])}</h2>'
                f'<p>{("Lớp " + esc(u["class_name"]) + " · ") if u["class_name"] else ""}Tham gia {joined[1]}/{joined[0]}</p>'
                f'<div class="se-pstats"><div><b>{s["open"]}</b><span>tin đang đăng</span></div>'
                f'<div><b>{s["done"]}</b><span>giao dịch đã xong</span></div></div></div></div>', unsafe_allow_html=True)
    if me and st.button("Đăng xuất", icon=":material/logout:"):
        ss.user = None
        go("home")

    tabs = ["Đang đăng", "Đã xong"] + (["Đã lưu ♡"] if me else [])
    t = st.tabs(tabs)
    all_posts = db.list_posts(user_id=u["id"], status=None)
    with t[0]:
        grid([p for p in all_posts if p["status"] == "open"], "po_", actions=me,
             empty="Bấm “Đăng tin” để bắt đầu." if me else "Bạn này chưa có tin nào.")
    with t[1]:
        grid([p for p in all_posts if p["status"] == "closed"], "pc_", actions=me)
    if me:
        with t[2]:
            grid(db.list_favorites(u["id"]), "pf_", empty="Bấm “Lưu tin” ở trang chi tiết để theo dõi món đồ bạn thích.")


# ====================================================================== ĐĂNG TIN
def page_new():
    _, mid, _ = st.columns([1, 2.2, 1])
    with mid:
        st.markdown('<h2 style="font-weight:800;margin-bottom:4px">Đăng tin mới</h2>'
                    f'<p style="color:{MUTED};margin-top:0">Chọn chức năng, thêm ảnh và mô tả. Chỉ mất 1 phút.</p>',
                    unsafe_allow_html=True)
        keys = list(CAT.keys())
        cat = st.pills("1. Bạn muốn làm gì?", keys, default=ss.get("cat") or "buy_sell",
                       format_func=lambda k: CAT[k]["vi"], key="new_cat", required=True) or "buy_sell"
        subs = db.SUBTYPES[cat]

        with st.form("new_post", clear_on_submit=True):
            photo = st.file_uploader("2. Ảnh món đồ (nên có, giúp tin được chú ý hơn)", type=["jpg", "jpeg", "png", "webp"])
            subtype = st.radio("3. Loại tin", list(subs.keys()), format_func=lambda k: subs[k], horizontal=True)
            title = st.text_input("Tiêu đề *", placeholder="VD: Máy tính Casio fx-580VN X còn mới 90%"
                                  if cat != "exchange" else "Món bạn đang có, VD: Sách Địa lí 11")
            want_item = None
            if cat == "exchange":
                want_item = st.text_input("Bạn muốn đổi lấy món gì? *", placeholder="VD: Sách Lịch sử 11")
            c1, c2, c3 = st.columns(3)
            item_type = c1.selectbox("Loại đồ", db.ITEM_TYPES)
            grade = c2.selectbox("Khối lớp", db.GRADES)
            condition = c3.selectbox("Tình trạng", db.CONDITIONS, disabled=cat == "lost_found")
            price, rent_unit = 0, None
            if cat == "buy_sell":
                price = st.number_input("Giá (đ), để 0 nếu muốn thỏa thuận", 0, step=5000)
            elif cat == "rent":
                c1, c2 = st.columns(2)
                price = c1.number_input("Giá thuê (đ)", 0, step=5000)
                rent_unit = c2.selectbox("Tính theo", ["ngày", "tuần", "tháng"])
            location = st.text_input("Địa điểm" + (" mất / nhặt được *" if cat == "lost_found" else " bàn giao"),
                                     placeholder="VD: Phòng 203 nhà A, thư viện, căng-tin...")
            description = st.text_area("Mô tả", placeholder="Đặc điểm nhận dạng, tình trạng, thời gian có thể gặp...")

            if st.form_submit_button("Đăng tin", type="primary", width="stretch"):
                if not title.strip():
                    st.error("Vui lòng nhập tiêu đề.")
                elif cat == "exchange" and not (want_item or "").strip():
                    st.error("Vui lòng nhập món bạn muốn đổi lấy.")
                elif cat == "lost_found" and not location.strip():
                    st.error("Vui lòng nhập địa điểm mất / nhặt được.")
                else:
                    pid = db.create_post(ss.user["id"], cat, subtype, title, description, item_type, grade,
                                         "" if cat == "lost_found" else condition, price, rent_unit, want_item,
                                         location, compress_image(photo) if photo else None)
                    go("detail", post_id=pid)


# ====================================================================== TIN NHẮN
def page_inbox():
    st.markdown('<h2 style="font-weight:800">Tin nhắn</h2>', unsafe_allow_html=True)
    convs = db.list_conversations(ss.user["id"])
    if not convs:
        st.markdown('<div class="se-empty"><b>Chưa có cuộc trò chuyện nào</b>Mở một tin bạn quan tâm và bấm “Nhắn tin cho người đăng”.</div>',
                    unsafe_allow_html=True)
        return
    if not ss.chat:
        ss.chat = (convs[0]["other_id"], convs[0]["post_id"])
    left, right = st.columns([1, 2.2], gap="medium")
    with left:
        for c in convs:
            dot = f"  ●{c['unread']}" if c["unread"] else ""
            active = ss.chat == (c["other_id"], c["post_id"])
            if st.button(f"**{c['other_name']}**{dot}  \n{c['post_title'][:34]}", key=f"conv_{c['post_id']}_{c['other_id']}",
                         width="stretch", type="primary" if active else "secondary"):
                ss.chat = (c["other_id"], c["post_id"]); st.rerun()
    with right:
        other_id, post_id = ss.chat
        other, post = db.get_user(other_id), db.get_post(post_id)
        with st.container(border=True):
            h1, h2 = st.columns([4, 1], vertical_alignment="center")
            h1.markdown(f'<div class="se-sellerrow">{avatar(other["full_name"], 38)}<div><b>{esc(other["full_name"])}</b>'
                        f'<small>về tin: {esc(post["title"]) if post else "(tin đã xóa)"}</small></div></div>',
                        unsafe_allow_html=True)
            if post and h2.button("Xem tin", key="see_post"):
                go("detail", post_id=post_id)
            box = st.container(height=420, border=False)
            with box:
                for m in db.get_thread(ss.user["id"], other_id, post_id):
                    mine = m["sender_id"] == ss.user["id"]
                    with st.chat_message("user" if mine else "assistant", avatar="🙂" if mine else "👤"):
                        st.write(m["content"])
                        st.caption(ago(m["created_at"]))
            reply = st.chat_input("Nhập tin nhắn...")
            if reply:
                db.send_message(post_id, ss.user["id"], other_id, reply)
                st.rerun()


# ====================================================================== ĐĂNG NHẬP / ĐĂNG KÝ
def page_auth():
    _, mid, _ = st.columns([1, 1.3, 1])
    with mid:
        st.markdown(f'<div style="display:flex;justify-content:center;margin:20px 0 8px">{logo_html(56, tagline=True)}</div>',
                    unsafe_allow_html=True)
        t1, t2 = st.tabs(["Đăng nhập", "Tạo tài khoản"])
        with t1, st.form("login"):
            u = st.text_input("Tên đăng nhập")
            pw = st.text_input("Mật khẩu", type="password")
            if st.form_submit_button("Đăng nhập", type="primary", width="stretch"):
                user = db.login(u, pw)
                if user:
                    ss.user = user
                    go("home")
                st.error("Sai tên đăng nhập hoặc mật khẩu.")
        with t2, st.form("register"):
            full_name = st.text_input("Họ và tên *")
            c1, c2 = st.columns(2)
            class_name = c1.text_input("Lớp", placeholder="10A1")
            phone = c2.text_input("SĐT / Zalo")
            u = st.text_input("Tên đăng nhập * (≥ 3 ký tự)")
            pw = st.text_input("Mật khẩu * (≥ 6 ký tự)", type="password")
            if st.form_submit_button("Tạo tài khoản", type="primary", width="stretch"):
                if not full_name.strip():
                    st.error("Vui lòng nhập họ tên.")
                else:
                    ok, res = db.create_user(u, pw, full_name, class_name, phone)
                    if ok:
                        ss.user = db.get_user(res)
                        go("home")
                    st.error(res)


# ====================================================================== ĐIỀU HƯỚNG
PAGES = {"home": page_home, "cat": page_category, "search": page_search, "detail": page_detail,
         "profile": page_profile, "new": page_new, "inbox": page_inbox, "auth": page_auth}
if ss.page in ("new", "inbox") and not ss.user:
    ss.page = "auth"

header()
PAGES.get(ss.page, page_home)()
mobile_nav()
st.markdown(f'<div style="text-align:center;color:{MUTED};font-size:12.5px;margin-top:48px">'
            f'© School Exchange · Kết nối để chia sẻ, tái sử dụng để phát triển bền vững</div>', unsafe_allow_html=True)
