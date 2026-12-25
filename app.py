"""
app.py — Giao diện web SCHOOL EXCHANGE (Streamlit) · v4
Phong cách: "Vở ô ly" tinh gọn — nền giấy kẻ ô, thẻ viền mảnh bóng mềm,
nhãn băng keo washi, bút dạ quang. Font tiêu đề: Plus Jakarta Sans.
Chạy:  streamlit run app.py
"""
import base64
import html
import io
import os
import re
from datetime import datetime

import streamlit as st
from PIL import Image, ImageDraw, ImageOps

import db
from avatar_editor import avatar_editor
import browser_session as bsess

BASE = os.path.dirname(os.path.abspath(__file__))
st.set_page_config(page_title="School Exchange", page_icon=os.path.join(BASE, "static/brand/favicon.png"),
                   layout="wide", initial_sidebar_state="collapsed")


# ====================================================================== TỐC ĐỘ: BỘ NHỚ ĐỆM (CACHE)
# Máy chủ Streamlit ở Mỹ, CSDL Supabase ở Singapore → mỗi lần hỏi CSDL mất ~0,2 giây.
# Vì vậy: (1) tạo bảng 1 lần khi web khởi động, (2) dữ liệu đọc rồi thì nhớ lại,
# (3) có thao tác ghi (đăng tin, nhắn tin...) thì xóa bộ nhớ để luôn hiện dữ liệu mới.
@st.cache_resource(show_spinner=False)
def _init_db_once():
    db.init_db()
    return True


_init_db_once()
CACHE_TTL = 600          # giây; dữ liệu được nhớ tối đa 10 phút (ghi mới là làm mới ngay)


def _cached(fn):
    return st.cache_data(ttl=CACHE_TTL, show_spinner=False, max_entries=500)(fn)


def _suggest(post_id, limit=4):
    p = db.get_post(post_id)
    return db.suggest_matches(p, limit) if p else []


def _my_matches(user_id):
    """Các tin của người khác khớp với tin của tôi → nhãn 'khớp với bạn!'."""
    ids = []
    for mine in db.list_posts(user_id=user_id):
        ids += [m["id"] for m in db.suggest_matches(mine, limit=10)]
    return set(ids)


class Q:
    """Đọc dữ liệu (có bộ nhớ đệm)."""
    list_posts = staticmethod(_cached(db.list_posts))
    get_post = staticmethod(_cached(db.get_post))
    get_user = staticmethod(_cached(db.get_user))
    impact_stats = staticmethod(_cached(db.impact_stats))
    count_by_category = staticmethod(_cached(db.count_by_category))
    favorite_counts = staticmethod(_cached(db.favorite_counts))
    user_stats = staticmethod(_cached(db.user_stats))
    unread_count = staticmethod(_cached(db.unread_count))
    unread_summary = staticmethod(_cached(db.unread_summary))
    conversations = staticmethod(_cached(db.list_conversations))
    thread = staticmethod(_cached(db.thread_messages))
    is_favorite = staticmethod(_cached(db.is_favorite))
    list_favorites = staticmethod(_cached(db.list_favorites))
    suggest = staticmethod(_cached(_suggest))
    my_matches = staticmethod(_cached(_my_matches))
    like_counts = staticmethod(_cached(db.like_counts))
    my_likes = staticmethod(_cached(db.my_likes))
    my_saves = staticmethod(_cached(db.my_saves))
    list_liked = staticmethod(_cached(db.list_liked))


def refresh_cache():
    for name in ("list_posts", "get_post", "get_user", "impact_stats", "count_by_category", "favorite_counts",
                 "user_stats", "unread_count", "unread_summary", "conversations", "thread", "is_favorite", "list_favorites", "suggest", "my_matches",
                 "like_counts", "my_likes", "my_saves", "list_liked"):
        getattr(Q, name).clear()


def _write(fn):
    def run(*args, **kwargs):
        result = fn(*args, **kwargs)
        refresh_cache()
        return result
    return run


class W:
    """Ghi dữ liệu (tự làm mới bộ nhớ đệm sau khi ghi)."""
    create_user = staticmethod(_write(db.create_user))
    create_post = staticmethod(_write(db.create_post))
    set_post_status = staticmethod(_write(db.set_post_status))
    delete_post = staticmethod(_write(db.delete_post))
    send_message = staticmethod(_write(db.send_message))
    toggle_favorite = staticmethod(_write(db.toggle_favorite))
    update_profile = staticmethod(_write(db.update_profile))
    change_password = staticmethod(_write(db.change_password))
    set_avatar = staticmethod(_write(db.set_avatar))
    update_post = staticmethod(_write(db.update_post))

# ====================================================================== BẢNG MÀU & DANH MỤC
INK, PAPER, PRIMARY, HL, CORAL, MUTED = "#16181D", "#FFFBF1", "#0B6E5F", "#FFE45C", "#FF6B4A", "#5E646E"
HERO_BG = "linear-gradient(135deg,#FFF5D6 0%,#FFE7A3 55%,#FFD978 100%)"   # màu nền khung chào (vàng bơ – mật ong)
LINE, LINE2 = "#E9E3D5", "#DCD5C4"                      # viền mảnh màu be ấm
SH_SM = "0 1px 2px rgba(22,24,29,.05)"                  # bóng nhỏ
SH = "0 1px 2px rgba(22,24,29,.04), 0 8px 24px rgba(22,24,29,.06)"      # bóng thường
SH_LG = "0 2px 6px rgba(22,24,29,.06), 0 18px 40px rgba(22,24,29,.10)"  # bóng khi rê chuột
HEAD = '"Plus Jakarta Sans","Be Vietnam Pro",sans-serif'                # font chữ đậm / tiêu đề
COOKIE = "se_token"
REMEMBER_DAYS = 30

CAT = {
    "lost_found": dict(vi="Tìm đồ thất lạc", en="Lost & Found", color="#FF5D5D", soft="#FFE1DE",
                       icon="search", desc="Mất đồ? Nhặt được đồ? Đăng ngay để trả về đúng chủ."),
    "buy_sell":   dict(vi="Mua bán", en="Buy & Sell", color="#F08C00", soft="#FFECCC",
                       icon="tag", desc="Sách, máy tính, dụng cụ đã qua sử dụng, giá học sinh."),
    "exchange":   dict(vi="Trao đổi", en="Exchange", color="#8B4FD8", soft="#EEE2FF",
                       icon="repeat", desc="Có món này, cần món kia? Đổi luôn, khỏi tốn tiền."),
    "rent":       dict(vi="Cho thuê", en="Rent", color="#2F7BF5", soft="#DCEAFF",
                       icon="calendar", desc="Thuê ngắn ngày đồ thực hành, dùng xong trả."),
    "free":       dict(vi="Cho tặng", en="Free Giving", color="#16A37B", soft="#D3F4E7",
                       icon="gift", desc="Tặng lại đồ còn tốt. Lan tỏa yêu thương."),
}
ITEM_ICON = {"Sách giáo khoa": "book", "Sách tham khảo": "book_open", "Tài liệu / Đề thi": "file",
             "Máy tính cầm tay": "calc", "Dụng cụ học tập": "pencil", "Dụng cụ thực hành": "flask",
             "Đồng phục": "shirt", "Khác": "box"}
AVATAR_COLORS = ["#0B6E5F", "#F08C00", "#8B4FD8", "#2F7BF5", "#16A37B", "#E03E7A", "#5F3DC4", "#B35A00"]

# Icon nét (Feather/Lucide, giấy phép MIT) — vẽ bằng SVG, không cần tải từ mạng
ICONS = {
    "search": '<circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>',
    "tag": '<path d="M20.59 13.41l-7.17 7.17a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z"/><line x1="7" y1="7" x2="7.01" y2="7"/>',
    "repeat": '<polyline points="17 1 21 5 17 9"/><path d="M3 11V9a4 4 0 0 1 4-4h14"/><polyline points="7 23 3 19 7 15"/><path d="M21 13v2a4 4 0 0 1-4 4H3"/>',
    "calendar": '<rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/>',
    "gift": '<polyline points="20 12 20 22 4 22 4 12"/><rect x="2" y="7" width="20" height="5"/><line x1="12" y1="22" x2="12" y2="7"/><path d="M12 7H7.5a2.5 2.5 0 0 1 0-5C11 2 12 7 12 7z"/><path d="M12 7h4.5a2.5 2.5 0 0 0 0-5C13 2 12 7 12 7z"/>',
    "heart": '<path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/>',
    "pin": '<path d="M21 10c0 7-9 13-9 13S3 17 3 10a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/>',
    "eye": '<path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    "book": '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>',
    "book_open": '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>',
    "file": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/>',
    "calc": '<rect x="4" y="2" width="16" height="20" rx="2"/><rect x="7" y="5" width="10" height="4" rx="1"/><line x1="8" y1="13" x2="8.01" y2="13"/><line x1="12" y1="13" x2="12.01" y2="13"/><line x1="16" y1="13" x2="16.01" y2="13"/><line x1="8" y1="17" x2="8.01" y2="17"/><line x1="12" y1="17" x2="12.01" y2="17"/><line x1="16" y1="17" x2="16.01" y2="17"/>',
    "pencil": '<path d="M17 3a2.83 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5L17 3z"/>',
    "flask": '<path d="M9 2h6"/><path d="M10 2v6L4.5 18.5A2 2 0 0 0 6.3 21h11.4a2 2 0 0 0 1.8-2.5L14 8V2"/><line x1="7" y1="15" x2="17" y2="15"/>',
    "shirt": '<path d="M20.38 3.46L16 2a4 4 0 0 1-8 0L3.62 3.46a2 2 0 0 0-1.34 2.23l.58 3.47a1 1 0 0 0 .99.84H6v10c0 1.1.9 2 2 2h8a2 2 0 0 0 2-2V10h2.15a1 1 0 0 0 .99-.84l.58-3.47a2 2 0 0 0-1.34-2.23z"/>',
    "box": '<path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/>',
}
ARROW = ('<svg viewBox="0 0 120 60" width="110" height="55" fill="none" stroke="#16181D" stroke-width="2.5" '
         'stroke-linecap="round"><path d="M6 10 C 40 50, 80 52, 110 34"/><path d="M98 28 L111 34 L101 45"/></svg>')


def icon(name, size=16, color="currentColor", stroke=2, fill="none"):
    return (f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" fill="{fill}" stroke="{color}" '
            f'stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round" '
            f'style="vertical-align:-0.15em;flex-shrink:0">{ICONS[name]}</svg>')


@st.cache_data(show_spinner=False)
def logo_b64():
    with open(os.path.join(BASE, "static/brand/logo_icon.svg"), "rb") as f:
        return base64.b64encode(f.read()).decode()


# Người tiếp nhận phản ánh / yêu cầu về dữ liệu — SỬA dòng này nếu muốn ghi thêm SĐT, email, fanpage của nhóm
CONTACT = "trưởng nhóm SCHOOL EXCHANGE – Đinh Quốc Khánh (lớp 10 Địa)"

POLICY_MD = f"""
**1. Dữ liệu nền tảng thu thập**
- Khi đăng ký: họ tên, mã số học sinh (MSHS), lớp, số điện thoại (không bắt buộc), mật khẩu.
- Khi sử dụng: ảnh đại diện (nếu bạn tự tải lên), nội dung và ảnh tin đăng, tin nhắn, lượt tim, tin đã lưu.
- Nền tảng **không** thu thập địa chỉ nhà, ngày sinh, số căn cước hay thông tin tài khoản ngân hàng.

**2. Mục đích sử dụng**
Chỉ để vận hành nền tảng: đăng nhập, hiển thị tin đăng, kết nối người có đồ với người cần đồ và xử lý phản ánh.
Dữ liệu **không** được bán hay cung cấp cho bên thứ ba.

**3. Ai nhìn thấy thông tin của bạn**
- Mọi người: họ tên, lớp, ảnh đại diện và các tin bạn đăng.
- Chỉ người đã đăng nhập: số điện thoại trong tin đăng của bạn.
- Chỉ hai người trong cuộc trò chuyện: nội dung tin nhắn.
- Nhóm quản trị chỉ xem dữ liệu liên quan khi cần xử lý phản ánh, vi phạm.

**4. Bảo vệ dữ liệu**
Mật khẩu được mã hóa một chiều (không ai xem được, kể cả nhóm quản trị). Dữ liệu lưu trên dịch vụ cơ sở dữ liệu Supabase
(máy chủ tại Singapore). Thoát web là phải đăng nhập lại.

**5. Học sinh chưa đủ 16 tuổi**
Theo Luật Bảo vệ dữ liệu cá nhân 2025, việc xử lý dữ liệu của trẻ em cần sự đồng ý của chính học sinh và
**cha mẹ hoặc người giám hộ**. Nếu bạn chưa đủ 16 tuổi, hãy cho cha mẹ biết và chỉ đăng ký khi cha mẹ đã đồng ý.
Nhóm phối hợp với nhà trường, giáo viên chủ nhiệm để gửi thông báo này tới phụ huynh.

**6. Quyền của bạn**
Bạn có thể xem và sửa thông tin của mình trong **Hồ sơ → Chỉnh sửa hồ sơ** (trừ MSHS), rút lại sự đồng ý
và đề nghị xóa tài khoản cùng dữ liệu bằng cách liên hệ {CONTACT}.

**7. Vi phạm**
Tài khoản đăng tin sai sự thật, lừa đảo, quấy rối hoặc khai mã số học sinh của người khác có thể bị gỡ tin
và **khóa tài khoản**.
"""

LOGO_URL = "app/static/brand/logo_school_hdr.webp"      # logo mới (ảnh trường + chữ Schoolexchange)
LOGO_BIG_URL = "app/static/brand/logo_school.webp"      # bản to, dùng ở khung chào


def logo_html(size=40):
    h = round(size * 1.75)                               # logo dạng huy hiệu nên cần cao hơn logo cũ
    return (f'<div class="se-logo"><img src="{LOGO_URL}" height="{h}" style="height:{h}px;width:auto" '
            f'alt="Schoolexchange"/></div>')


# ====================================================================== CSS
CAT_CSS = "".join(
    f'.st-key-nav-{k}-on button{{background:{v["color"]}!important;color:#fff!important;border-color:{v["color"]}!important}}'
    f'.st-key-nav-{k}-off button::before{{content:"";width:8px;height:8px;border-radius:50%;background:{v["color"]};'
    f'margin-right:8px;display:inline-block}}'
    f'.st-key-tile-{k}{{background:{v["soft"]}}}'
    for k, v in CAT.items())

st.markdown(f"""<style>
[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],header[data-testid="stHeader"],#MainMenu,footer{{display:none!important}}
/* ---------- nền giấy vở ô ly ---------- */
.stApp{{background-color:{PAPER};background-image:linear-gradient(rgba(47,123,245,.06) 1px,transparent 1px),
  linear-gradient(90deg,rgba(47,123,245,.06) 1px,transparent 1px);background-size:28px 28px}}
.stApp::before{{content:"";position:fixed;left:64px;top:0;bottom:0;width:1.5px;background:rgba(255,93,93,.28);z-index:0;pointer-events:none}}
.block-container,[data-testid="stMainBlockContainer"]{{padding-top:1.1rem!important;padding-bottom:6rem!important;max-width:1240px}}
h1,h2,h3,.se-display{{font-family:{HEAD}!important;letter-spacing:-.015em;color:{INK}}}
.se-hand{{font-family:"Pangolin",cursive}}
.hl{{background:linear-gradient(transparent 55%,{HL} 55%,{HL} 92%,transparent 92%);padding:0 .08em}}
/* ---------- nút ---------- */
.stButton button,.stFormSubmitButton button,[data-testid="stPopover"] > div > button{{border:1px solid {LINE2}!important;
  box-shadow:{SH_SM};font-weight:600;transition:transform .15s ease,box-shadow .15s ease,border-color .15s ease}}
.stButton button:hover,.stFormSubmitButton button:hover,[data-testid="stPopover"] > div > button:hover{{transform:translateY(-1px);
  box-shadow:{SH};border-color:#C9C1AD!important}}
.stButton button[kind="primary"],.stFormSubmitButton button[kind="primary"],[data-testid="stPopover"] > div > button[kind="primary"]{{border-color:{PRIMARY}!important}}
.stButton button[kind="tertiary"]{{border:0!important;box-shadow:none!important;padding-left:0}}
[data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea{{background:#fff}}
/* ---------- logo ---------- */
.se-logo{{display:flex;align-items:center;gap:10px;height:100%}}
.se-logo img{{display:block;filter:drop-shadow(0 2px 4px rgba(22,24,29,.12))}}
.se-logo-word{{font-family:{HEAD};font-weight:800;letter-spacing:-.025em;color:{INK};line-height:1}}
.se-logo-word b{{color:{PRIMARY};font-weight:800}} .se-logo-word i{{color:{CORAL};font-style:normal}}
/* ---------- header ---------- */
.st-key-hdr{{background:#fff;border:1px solid {LINE};border-radius:18px;box-shadow:{SH};padding:10px 16px;margin-bottom:6px}}
.st-key-hdr [data-testid="stHorizontalBlock"]{{align-items:center!important}}
.st-key-hdr [data-testid="stColumn"] > div{{justify-content:center}}
.st-key-hdr [data-testid="stMarkdownContainer"],.st-key-hdr [data-testid="stMarkdown"]{{margin:0!important}}
.st-key-hdr [data-testid="stElementContainer"]:has(.se-logo){{display:flex;align-items:center;min-height:44px}}
.st-key-hdr [data-testid="stTextInput"] input{{border-radius:999px;background:{PAPER};height:44px;padding-left:18px}}
.st-key-hdr [data-testid="stTextInput"] > div > div{{border-radius:999px}}
.st-key-hdr .stButton button{{height:44px;border-radius:999px;white-space:nowrap}}
.st-key-hdr-chat-on button,.st-key-hdr-me-on button{{background:#FFF1B8!important;border-color:#EBCB5A!important;font-weight:800}}
.st-key-hdr-post-on button{{box-shadow:0 0 0 3px #FFE07A!important}}
.st-key-logohome{{position:relative;gap:0!important;cursor:pointer;width:fit-content!important}}
.st-key-logohome [data-testid="stElementContainer"]:has(.stButton){{position:absolute!important;inset:0;z-index:2;width:100%!important;height:100%!important;margin:0!important}}
.st-key-logohome .stButton,.st-key-logohome .stButton > div,.st-key-logohome .stButton button{{width:100%!important;height:100%!important}}
.st-key-logohome .stButton button{{min-height:0;opacity:0;cursor:pointer;padding:0}}
/* máy tính màn nhỏ (laptop ~1024px): thu gọn nút trên thanh trên cùng để chữ không bị cắt */
@media (min-width:641px) and (max-width:1180px){{
  .st-key-hdr-actions [data-testid="stIconMaterial"],.st-key-hdr-actions .stButton button span:has(> [data-testid="stIconMaterial"]){{display:none!important}}
  .st-key-hdr-actions .stButton button > div,.st-key-hdr-actions .stButton button > div > span{{gap:6px!important;justify-content:center!important}}
  .st-key-hdr-actions .stButton button{{padding-left:6px!important;padding-right:6px!important}}
  .st-key-hdr-actions .stButton button p{{font-size:14px!important}}
  .st-key-hdr-actions [data-testid="stHorizontalBlock"]{{gap:8px!important}}
}}
/* ---------- ô lọc danh mục + tìm kiếm (kiểu Vinted) ---------- */
.st-key-hdrsearch{{background:{PAPER};border:1.5px solid {LINE2};border-radius:999px;padding:0 6px 0 4px;transition:border-color .15s,box-shadow .15s}}
.st-key-hdrsearch:focus-within{{border-color:{PRIMARY};box-shadow:0 0 0 3px rgba(11,110,95,.12)}}
.st-key-hdrsearch [data-testid="stHorizontalBlock"]{{flex-wrap:nowrap!important;gap:0!important}}
.st-key-hdrsearch [data-testid="stColumn"]:first-child{{border-right:1.5px solid {LINE2};flex:0 0 172px!important;width:172px!important;min-width:0!important}}
.st-key-hdrsearch [data-testid="stColumn"]:last-child{{flex:1 1 0!important;min-width:0!important}}
.st-key-hdrsearch [data-testid="stSelectbox"] [role="group"]{{border:0!important;background:transparent!important;box-shadow:none!important;min-height:42px;padding-left:8px}}
.st-key-hdrsearch [data-testid="stSelectbox"] input{{font-weight:600;font-size:14px;color:{INK};cursor:pointer;text-overflow:ellipsis;padding-right:0}}
.st-key-hdrsearch [data-testid="stTextInput"] > div,.st-key-hdrsearch [data-testid="stTextInput"] > div > div,
.st-key-hdrsearch [data-baseweb="input"],.st-key-hdrsearch [data-baseweb="base-input"]{{border:0!important;background:transparent!important;box-shadow:none!important}}
.st-key-hdr .st-key-hdrsearch [data-testid="stTextInput"] input{{background:transparent!important;height:42px;padding-left:12px}}
/* ---------- thanh danh mục (cũ) ---------- */
.st-key-catnav [data-testid="stHorizontalBlock"]{{flex-wrap:nowrap!important;overflow-x:auto;gap:8px;scrollbar-width:none;padding:4px 2px 8px}}
.st-key-catnav [data-testid="stColumn"]{{flex:0 0 auto!important;width:auto!important;min-width:0!important}}
.st-key-catnav .stButton button{{border-radius:999px;padding:6px 16px;min-height:38px;background:#fff;white-space:nowrap;box-shadow:none}}
.st-key-nav-all-on button{{background:{INK}!important;color:#fff!important;border-color:{INK}!important}}
{CAT_CSS}
/* ---------- thẻ tin ---------- */
[class*="st-key-card-"]{{background:#fff;border:1px solid {LINE};border-radius:16px;box-shadow:{SH};overflow:hidden;
  gap:0!important;transition:transform .18s ease,box-shadow .18s ease;height:100%}}
[class*="st-key-card-"]:hover{{transform:translateY(-4px);box-shadow:{SH_LG}}}
[class*="st-key-card-"] .stButton button{{border:0!important;border-top:1px solid {LINE}!important;border-radius:0;box-shadow:none!important;
  width:100%;background:#fff;color:{PRIMARY};min-height:42px;transform:none!important}}
[class*="st-key-card-"] .stButton button:hover{{background:#FFF8DB}}
[class*="st-key-card-"] [data-testid="stElementContainer"]{{margin:0}}
/* hàng nút dưới thẻ tin: ♥ tim · 🔖 lưu · xem */
[class*="st-key-cact-"] [data-testid="stHorizontalBlock"]{{flex-wrap:nowrap!important;gap:0!important}}
[class*="st-key-cact-"] [data-testid="stColumn"]{{min-width:0!important}}
[class*="st-key-cact-"] [data-testid="stColumn"]:not(:last-child) .stButton button{{border-right:1px solid {LINE}!important}}
[class*="st-key-cact-"] .stButton button{{color:{MUTED}}}
[class*="st-key-cact-"] [data-testid="stColumn"]:last-child .stButton button{{color:{PRIMARY}}}
[class*="st-key-lk-on-"] button,[class*="st-key-lk-on-"] button span,[class*="st-key-dlk-on"] button span{{color:#E5484D!important}}
[class*="st-key-sv-on-"] button,[class*="st-key-sv-on-"] button span,[class*="st-key-dsv-on"] button span{{color:{PRIMARY}!important}}
.se-views{{position:absolute;bottom:10px;right:10px;background:rgba(255,255,255,.92);color:{INK};font-size:12px;font-weight:700;
  padding:3px 9px;border-radius:999px;display:flex;gap:4px;align-items:center;box-shadow:0 1px 4px rgba(22,24,29,.15)}}
/* lỗi ngay dưới ô nhập khi đăng tin */
.se-ferr{{color:#D92D20;font-size:13.5px;font-weight:600;margin:-4px 0 10px}}
/* ảnh đại diện trên thanh trên cùng */
[class*="st-key-hdr-me-"] button > div,.st-key-hdr-avm button > div{{display:flex;align-items:center;gap:8px}}
.st-key-hdr{{position:relative}}
.st-key-hdr-avm{{display:none}}
.st-key-scroller{{display:none}}
.st-key-detailnav [data-testid="stHorizontalBlock"]{{flex-wrap:nowrap!important;gap:4px!important}}
.st-key-detailnav [data-testid="stColumn"]{{width:auto!important;flex:0 0 auto!important;min-width:0!important}}
.st-key-detailnav .stButton button{{white-space:nowrap;padding:4px 10px!important}}
.se-img{{position:relative;aspect-ratio:1/1;display:flex;align-items:center;justify-content:center;overflow:hidden}}
.se-img.ph{{background-image:radial-gradient(rgba(22,24,29,.10) 1.1px,transparent 1.3px);background-size:14px 14px}}
.se-img img{{width:100%;height:100%;object-fit:cover}}
.se-tape{{position:absolute;top:14px;left:-6px;transform:rotate(-4deg);color:#fff;font-family:"Pangolin",cursive;font-size:15px;
  padding:3px 14px 2px 18px;box-shadow:0 2px 6px rgba(22,24,29,.18);opacity:.96}}
.se-match{{position:absolute;top:10px;right:10px;transform:rotate(4deg);background:{HL};color:{INK};font-family:"Pangolin",cursive;
  font-size:14px;padding:3px 10px;border-radius:999px;box-shadow:0 2px 6px rgba(22,24,29,.15)}}
.se-fav{{position:absolute;bottom:10px;right:10px;background:#fff;color:{INK};font-size:12.5px;font-weight:700;
  padding:3px 9px;border-radius:999px;display:flex;gap:4px;align-items:center;box-shadow:0 1px 4px rgba(22,24,29,.15)}}
.se-done{{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;background:rgba(255,251,241,.7)}}
.se-done span{{font-family:{HEAD};font-weight:800;font-size:20px;color:{CORAL};border:2.5px solid {CORAL};
  padding:4px 14px;border-radius:10px;transform:rotate(-12deg)}}
.se-body{{padding:12px 14px 16px}}
.se-catlbl{{display:inline-flex;align-items:center;gap:6px;font-size:12px;font-weight:700;margin-bottom:6px;letter-spacing:.01em}}
.se-catlbl i{{width:8px;height:8px;border-radius:50%;display:inline-block}}
.st-key-catsearch input{{border-radius:12px}}
.se-guest{{background:#fff;border:1px solid {LINE};border-radius:14px;padding:12px 16px;margin:4px 0 10px;color:{INK};font-size:14.5px;box-shadow:{SH_SM}}}
.se-price{{font-family:{HEAD};font-weight:800;font-size:20px;color:{INK};letter-spacing:-.02em}}
.se-price small{{font-family:"Be Vietnam Pro";font-weight:600;color:{MUTED};font-size:13px}}
.se-free{{color:#16A37B}}
.se-title{{font-size:14.5px;color:{INK};margin-top:2px;line-height:1.4;display:-webkit-box;-webkit-line-clamp:2;
  -webkit-box-orient:vertical;overflow:hidden;min-height:2.8em;font-weight:500}}
.se-meta{{font-size:12.5px;color:{MUTED};margin-top:4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.se-loc{{font-weight:700;color:{INK};font-size:14.5px;display:flex;gap:6px;align-items:flex-start}}
.se-swap{{font-size:14px;color:{INK};display:flex;gap:8px;align-items:center;line-height:1.35;font-weight:500}}
.se-swap span{{font-size:10.5px;font-weight:800;letter-spacing:.05em;padding:2px 6px;border-radius:5px;
  background:#EEE2FF;color:#6A35B8;flex-shrink:0}}
.se-swap.want span{{background:#8B4FD8;color:#fff}}
.se-swap div{{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.se-seller{{display:flex;align-items:center;gap:8px;margin-top:10px;font-size:12.5px;color:{MUTED}}}
.se-seller .se-time{{margin-left:auto;white-space:nowrap}}
.se-av{{border-radius:50%;color:#fff;display:inline-flex;align-items:center;justify-content:center;font-weight:800;flex-shrink:0;box-shadow:0 0 0 2px #fff}}
/* ---------- tiêu đề mục ---------- */
.se-sec{{display:flex;align-items:baseline;gap:12px;margin:30px 0 14px;flex-wrap:wrap}}
.se-sec-t{{font-family:{HEAD};font-weight:800;font-size:1.55rem;color:{INK};letter-spacing:-.015em;line-height:1.15}}
.se-sec span.se-hand{{color:{MUTED};font-size:17px}}
/* ---------- hero trang chủ ---------- */
.se-hero{{position:relative;border-radius:24px;box-shadow:{SH};background:{HERO_BG};
  padding:38px 40px 34px;min-height:250px;margin:10px 0 8px;overflow:hidden}}
.se-hero h1{{font-size:2.8rem;line-height:1.08;margin:0 0 14px;max-width:640px;font-weight:800}}
.se-hero h1 .ul{{background:linear-gradient(transparent 62%,rgba(255,255,255,.9) 62%,rgba(255,255,255,.9) 92%,transparent 92%)}}
.se-hero p{{font-size:16.5px;max-width:540px;margin:0 0 8px;color:#3A3D44}}
.se-hero-stats{{display:flex;gap:12px;flex-wrap:wrap}}
.se-stat{{background:rgba(255,255,255,.92);border-radius:14px;padding:10px 18px;box-shadow:{SH_SM};min-width:132px}}
.se-stat b{{display:block;font-family:{HEAD};font-size:26px;font-weight:800;line-height:1.1}}
.se-stat span{{font-size:12.5px;color:{MUTED}}}
.se-hero-art{{position:absolute;right:50px;top:14px;width:270px;height:auto;transform:rotate(3deg);filter:drop-shadow(0 14px 24px rgba(11,110,95,.22))}}
.se-hero-note{{position:absolute;right:50px;bottom:14px;width:270px;font-family:"Pangolin",cursive;font-size:18px;transform:rotate(-2deg);color:{INK};text-align:center;white-space:nowrap}}
/* ---------- giấy nhớ chức năng ---------- */
[class*="st-key-tile-"]{{border:1px solid rgba(22,24,29,.06);border-radius:16px;box-shadow:{SH_SM};padding:16px 16px 8px;gap:6px!important;height:100%;
  transition:transform .18s ease,box-shadow .18s ease}}
[class*="st-key-tile-"]:hover{{transform:translateY(-3px);box-shadow:{SH}}}
[class*="st-key-tile-"] .stButton button{{background:#fff;min-height:34px;padding:2px 14px;border-radius:999px;font-size:14px;border-color:transparent!important}}
.se-tile-ic{{width:46px;height:46px;border-radius:12px;display:flex;align-items:center;justify-content:center;background:#fff;box-shadow:{SH_SM}}}
.se-tile-name{{font-family:{HEAD};font-weight:800;color:{INK};font-size:18px;margin-top:12px;letter-spacing:-.02em}}
.se-tile-en{{font-size:12.5px;color:{MUTED};font-weight:600}}
.se-tile-desc{{font-size:13px;color:#3A3D44;margin-top:6px;line-height:1.45;min-height:4.4em;padding-bottom:16px}}
/* ---------- băng tiêu đề danh mục ---------- */
.se-band{{border:1px solid rgba(22,24,29,.06);border-radius:20px;box-shadow:{SH_SM};padding:22px 26px;display:flex;align-items:center;gap:18px;margin:8px 0 14px}}
.se-band-ic{{width:60px;height:60px;border-radius:16px;display:flex;align-items:center;justify-content:center;background:#fff;box-shadow:{SH_SM}}}
.se-band h2{{margin:0;font-size:1.9rem;font-weight:800;line-height:1.1}} .se-band p{{margin:4px 0 0;color:#3A3D44}}
/* ---------- trang chi tiết ---------- */
.se-photo{{border:1px solid {LINE};border-radius:18px;box-shadow:{SH};overflow:hidden;aspect-ratio:4/3;max-height:540px;
  display:flex;align-items:center;justify-content:center;position:relative}}
.se-photo img{{width:100%;height:100%;object-fit:contain;background:#fff}}
.st-key-buybox,.st-key-sellerbox,.st-key-profilebox{{background:#fff;border:1px solid {LINE};border-radius:18px;box-shadow:{SH};padding:20px 22px}}
.st-key-sellerbox{{margin-top:14px}}
.se-avbox{{display:flex;align-items:center;gap:18px;padding:14px;margin:4px 0 12px;border:1px dashed {LINE2};border-radius:16px;background:{PAPER}}}
.se-avhint{{color:{MUTED};font-size:14px;line-height:1.5;margin:6px 0 14px;text-align:center}}
.se-avhint b{{color:{INK}}}
.st-key-avtab{{padding:10px 0 6px}}
.se-avnote{{text-align:center;color:{MUTED};font-size:13px;margin:10px 0 4px}}
.se-avbox b{{display:block;font-size:16px;color:{INK}}} .se-avbox span{{display:block;color:{MUTED};font-size:13.5px;margin-top:2px}}
.se-bigprice{{font-family:{HEAD};font-size:32px;font-weight:800;letter-spacing:-.03em;color:{INK}}}
.se-chip{{display:inline-block;color:#fff;font-family:"Pangolin",cursive;font-size:15px;padding:2px 12px;border-radius:8px;transform:rotate(-2deg)}}
.se-attr{{display:grid;grid-template-columns:120px 1fr;row-gap:9px;font-size:14px;margin:14px 0 4px;padding-top:14px;border-top:1px solid {LINE}}}
.se-attr span{{color:{MUTED}}} .se-attr b{{font-weight:600;color:{INK}}}
.se-sellerrow{{display:flex;align-items:center;gap:12px}}
.se-sellerrow b{{font-size:15.5px;color:{INK}}} .se-sellerrow small{{display:block;color:{MUTED};font-size:12.5px}}
.se-safe{{display:flex;gap:10px;align-items:flex-start;font-size:12.5px;color:#3A3D44;background:#F5F1E6;border-radius:12px;padding:10px 12px;margin-top:12px}}
.se-desc{{font-size:15px;line-height:1.65;color:{INK};white-space:pre-wrap}}
/* ---------- hồ sơ ---------- */
.se-profile{{display:flex;align-items:center;gap:20px}}
.se-profile h2{{margin:0;font-weight:800;font-size:1.9rem}} .se-profile p{{margin:2px 0 0;color:{MUTED}}}
.se-pstats{{display:flex;gap:26px;margin-top:10px}} .se-pstats b{{font-family:{HEAD};font-size:21px;color:{INK}}} .se-pstats span{{color:{MUTED};font-size:13px;margin-left:4px}}
/* ---------- form & trống ---------- */
[data-testid="stFileUploaderDropzone"]{{border:1.5px dashed {LINE2}!important;background:{PAPER}!important;border-radius:14px!important;padding:22px!important}}
.st-key-newbox,.st-key-inboxbox,.st-key-setbox{{background:#fff;border:1px solid {LINE};border-radius:20px;box-shadow:{SH};padding:22px 26px}}
.se-empty{{text-align:center;padding:44px 16px;color:{MUTED};border:1.5px dashed {LINE2};border-radius:16px;background:#fff}}
.se-empty b{{display:block;color:{INK};font-family:{HEAD};font-size:19px;margin-bottom:4px}}
/* ---------- trang chào / đăng nhập ---------- */
.se-land h1{{font-size:3.3rem;line-height:1.05;margin:18px 0 16px;font-weight:800}}
.se-land p.lead{{font-size:17px;color:#3A3D44;max-width:520px;margin:0 0 22px}}
.se-collage{{position:relative;height:300px;margin-top:6px}}
.se-note{{position:absolute;width:210px;background:#fff;border:1px solid {LINE};border-radius:14px;box-shadow:{SH_LG};padding:12px 14px}}
.se-note .t{{font-family:"Pangolin",cursive;font-size:14px;color:#fff;padding:1px 10px;display:inline-block;transform:rotate(-3deg);margin-bottom:6px;border-radius:4px}}
.se-note b{{display:block;font-size:14.5px;line-height:1.35}} .se-note .p{{font-family:{HEAD};font-weight:800;font-size:20px;margin-top:4px}}
.se-note small{{color:{MUTED};font-size:12px}}
.se-scrawl{{position:absolute;font-family:"Pangolin",cursive;font-size:21px;color:{INK}}}
.se-catrow{{display:flex;flex-wrap:wrap;gap:8px;margin-top:4px}}
.se-catrow span{{border:1px solid {LINE2};border-radius:999px;padding:4px 12px;font-size:13.5px;font-weight:600;background:#fff}}
.st-key-authbox{{background:#fff;border:1px solid {LINE};border-radius:22px;box-shadow:{SH_LG};padding:24px 26px 12px;margin-top:22px}}
.st-key-authbox [data-baseweb="tab-list"]{{gap:6px}}
.se-auth-h{{font-family:{HEAD};font-weight:800;font-size:25px;letter-spacing:-.015em;margin:14px 0 2px}}
.se-auth-sub{{color:{MUTED};font-size:14px;margin-bottom:6px}}
/* ---------- thanh điều hướng dưới (điện thoại) ---------- */
.st-key-mnav{{display:none}}
.se-mobile-only{{display:none}}
.st-key-authbox [data-testid="stElementContainer"]:has(.se-mobile-only){{display:none}}
.st-key-cookiejar{{display:none}}
.se-boot{{min-height:60vh;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;color:{MUTED};font-size:18px}}
@media (hover:none){{
  [class*="st-key-card-"]:hover,[class*="st-key-tile-"]:hover{{transform:none!important;box-shadow:{SH}!important}}
  .stButton button:hover,.stFormSubmitButton button:hover{{transform:none!important}}
}}
@media (max-width:640px){{
  .stApp::before{{display:none}}
  .block-container,[data-testid="stMainBlockContainer"]{{padding-left:12px!important;padding-right:12px!important;padding-bottom:10rem!important}}
  .st-key-hdr-actions,.st-key-hdr [data-testid="stColumn"]:has(.st-key-hdr-actions){{display:none!important}}
  /* 3 hoặc 4 nút chia đều nhau, mỗi nút rộng bằng nhau, icon trên – chữ dưới thẳng hàng */
  .st-key-mnav [data-testid="stElementContainer"]{{width:100%!important}}
  .st-key-mnav .stButton button{{min-width:0!important;height:62px;padding:8px 2px 4px!important;align-items:flex-start!important}}
  .st-key-mnav .stButton button > div > span{{justify-content:flex-start!important}}
  [class*="st-key-mnav-me"] button p{{white-space:normal!important;text-align:center;line-height:1.15!important}}
  .st-key-hdr [data-testid="stColumn"]:has(.st-key-hdr-avm) > div,.st-key-hdr [data-testid="stColumn"]:has(.st-key-hdr-avm){{gap:0!important}}
  .st-key-hdr-avm{{display:block;position:absolute!important;top:12px;right:14px;width:auto!important;z-index:5}}
  .st-key-hdr-avm .stButton button{{width:44px;height:44px;min-height:0;padding:0;border-radius:50%;border:2px solid #fff;box-shadow:{SH_SM};background:#fff}}
  .st-key-hdr-avm .stButton button p{{display:none}}
  [class*="st-key-cact-"] .stButton button{{padding-left:0!important;padding-right:0!important}}
  [class*="st-key-cact-"] .stButton button p{{font-size:12.5px!important}}
  [class*="st-key-cact-"] [data-testid="stIconMaterial"]{{font-size:17px!important;margin-right:2px!important}}
  .st-key-hdrsearch [data-testid="stColumn"]:first-child{{flex:0 0 160px!important;width:160px!important}}
  .st-key-hdrsearch [data-testid="stSelectbox"] input{{font-size:14px!important}}
  .st-key-hdrsearch [data-testid="stColumn"]:last-child{{width:auto!important}}
  .se-hero{{padding:24px 20px;min-height:0}} .se-hero h1{{font-size:1.9rem}} .se-hero-art,.se-hero-note{{display:none}}
  .se-stat{{flex:1;min-width:0;padding:8px 10px}} .se-stat b{{font-size:21px}} .se-stat span{{font-size:11.5px;display:block;line-height:1.3}}
  .se-land h1{{font-size:2.2rem}} .se-collage{{display:none}} .se-mobile-only{{display:block}} .se-desktop-only{{display:none}}
  .st-key-authbox [data-testid="stElementContainer"]:has(.se-mobile-only){{display:block}}
  .st-key-landwrap [data-testid="stHorizontalBlock"]{{flex-direction:column-reverse!important;gap:8px!important}}
  /* các hàng ô nhập bên trong khung đăng ký giữ đúng thứ tự (Mật khẩu trước, Nhập lại mật khẩu sau) */
  .st-key-landwrap [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"]{{flex-direction:column!important}}
  .st-key-landwrap [data-testid="stElementContainer"]:has(.se-desktop-only){{display:none!important}}
  .se-land h1{{margin-top:6px!important}}
  .st-key-landwrap [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]{{width:100%!important;min-width:100%!important;flex:1 1 100%!important}}
  /* iPhone tự phóng to trang khi chữ trong ô nhập < 16px → giữ 16px để trang không bị xô lệch */
  input,textarea,select,[data-baseweb="select"] div{{font-size:16px!important}}
  /* hàng nút trong thẻ tin: luôn nằm trên 1 hàng */
  [class*="st-key-grid-"] [class*="st-key-card-"] [data-testid="stHorizontalBlock"]{{flex-wrap:nowrap!important;gap:0!important}}
  [class*="st-key-grid-"] [class*="st-key-card-"] [data-testid="stColumn"]{{flex:1 1 0!important;min-width:0!important;width:auto!important}}
  [class*="st-key-card-"] .stButton button{{padding-left:2px;padding-right:2px}}
  [class*="st-key-card-"] .stButton button p{{font-size:13px!important;white-space:nowrap}}
  /* thẻ tin trong hồ sơ: hàng dưới "Đã giao dịch | Xóa" → nút Đã giao dịch rộng hơn cho đủ chữ */
  [class*="st-key-grid-"] [class*="st-key-card-"] [data-testid="stHorizontalBlock"]:last-child > [data-testid="stColumn"]:first-child:has(button){{flex:1.9 1 0!important}}
  .st-key-authbox{{margin-top:0}}
  [class*="st-key-grid-"] [data-testid="stHorizontalBlock"],[class*="st-key-tiles"] [data-testid="stHorizontalBlock"]{{flex-wrap:wrap!important;gap:12px!important}}
  [class*="st-key-grid-"] [data-testid="stColumn"],[class*="st-key-tiles"] [data-testid="stColumn"]{{flex:1 1 calc(50% - 6px)!important;min-width:calc(50% - 6px)!important;width:calc(50% - 6px)!important}}
  .se-body{{padding:10px 10px 14px}} .se-price{{font-size:17px}} .se-seller .se-time{{display:none}} .se-tape{{font-size:13px}}
  .se-sec{{gap:8px}} .se-sec span.se-hand{{font-size:14.5px}} .se-sec-t{{font-size:1.3rem}}
  /* thanh điều hướng nổi, nằm phía trên 2 nút của Streamlit Cloud ở đáy màn hình */
  .st-key-mnav{{display:block;position:fixed;left:10px;right:10px;width:auto!important;bottom:calc(64px + env(safe-area-inset-bottom));z-index:1000;
    background:#fff;border:1px solid {LINE};border-radius:18px;box-shadow:0 8px 28px rgba(22,24,29,.14);padding:5px 6px}}
  .st-key-mnav [data-testid="stHorizontalBlock"]{{flex-wrap:nowrap!important;gap:4px!important}}
  .st-key-mnav [data-testid="stColumn"]{{flex:1 1 0!important;min-width:0!important;width:auto!important}}
  .st-key-mnav .stButton button{{border:0!important;box-shadow:none!important;background:transparent;padding:4px 0;min-height:50px;width:100%}}
  .st-key-mnav .stButton button p{{font-size:11px!important;white-space:nowrap;line-height:1.2;margin:0!important}}
  /* icon nằm trên, chữ nằm dưới, căn giữa (kiểu thanh điều hướng của app điện thoại) */
  .st-key-mnav .stButton button > div{{width:100%;justify-content:center}}
  .st-key-mnav .stButton button > div > span{{display:flex!important;flex-direction:column!important;align-items:center!important;justify-content:center;gap:3px;width:100%}}
  .st-key-mnav .stButton button > div > span > span:first-child{{margin:0!important;display:flex;justify-content:center}}
  .st-key-mnav [data-testid="stIconMaterial"]{{font-size:23px!important;margin:0!important;line-height:1}}
  .st-key-mnav [data-testid="stMarkdownContainer"]{{display:flex;justify-content:center;width:100%}}
  .st-key-mnav [data-testid="stColumn"] .stButton{{display:flex!important;justify-content:center}}
  .st-key-mnav .stButton button{{min-width:78px!important;padding:6px 8px!important;border-radius:14px!important}}
  .st-key-mnav .stButton{{width:100%!important}} .st-key-mnav .stButton button{{justify-content:center!important;width:100%!important}}
  .st-key-mnav [data-testid="stColumn"] > div{{width:100%}}
  [class*="st-key-mnav-"][class*="-on"] button{{background:#FFF1B8!important;border-radius:14px!important}}
  [class*="st-key-mnav-"][class*="-on"] button p,[class*="st-key-mnav-"][class*="-on"] button span{{color:{INK}!important}}
  [class*="st-key-mnav-"][class*="-on"] button p{{font-weight:800!important}}
  [class*="st-key-mnav-"][class*="-off"] button p,[class*="st-key-mnav-"][class*="-off"] button span{{color:{MUTED}!important}}
}}
</style>""", unsafe_allow_html=True)

# ====================================================================== TRẠNG THÁI & ĐĂNG NHẬP
ss = st.session_state
for k, v in {"user": None, "token": None, "page": "home", "post_id": None, "chat": None, "cat": None,
             "profile_id": None, "q": "", "logged_out": False, "cookie_op": None, "flash": None,
             "cookie_checked": False}.items():
    ss.setdefault(k, v)

# Tải lại trang (F5) khi đang dùng → vẫn giữ đăng nhập (phiếu cất trong tab, xem browser_session.py).
# Đóng tab / thoát web → phiếu tự mất → lần sau vào phải đăng nhập lại.
if ss.user is None and not ss.logged_out:
    tok = None
    # (Không đọc cookie lâu dài nữa: thoát web là phải đăng nhập lại)
    u = db.user_from_session(tok)
    if u:
        ss.user, ss.token = u, tok
    elif not ss.cookie_checked:
        browser_tok = bsess.read_token()
        if browser_tok is None:                  # trình duyệt chưa trả lời → màn hình chờ rất ngắn
            st.markdown(f'<div class="se-boot">{logo_html(48)}<div class="se-hand">đang mở trang…</div></div>',
                        unsafe_allow_html=True)
            _, mid, _ = st.columns([1, 1, 1])
            if mid.button("Mở trang đăng nhập", type="tertiary", width="stretch"):
                ss.cookie_checked = True
                st.rerun()
            st.stop()
        ss.cookie_checked = True
        u = db.user_from_session(browser_tok)
        if u:
            ss.user, ss.token = u, browser_tok
        st.rerun()


# ---- Điều hướng: mỗi trang có 1 địa chỉ riêng (?p=...) → nút "quay lại" của trình duyệt / điện thoại
#      sẽ về đúng trang vừa xem (kể cả trang kết quả tìm kiếm) thay vì thoát khỏi web.
NEED_LOGIN = {"new", "inbox", "settings", "admin", "edit"}          # khách chưa đăng nhập vào các trang này → bắt đăng nhập
PAGE_NAMES = {"home", "cat", "search", "detail", "profile", "settings", "new", "inbox", "login", "policy", "admin", "edit"}


def _url_state():
    d = {}
    if ss.page != "home":
        d["p"] = ss.page
    if ss.page == "cat" and ss.cat:
        d["c"] = ss.cat
    if ss.page in ("detail", "edit") and ss.post_id:
        d["id"] = str(ss.post_id)
    if ss.page == "profile" and ss.profile_id:
        d["u"] = str(ss.profile_id)
    if ss.page == "search" and ss.q:
        d["q"] = ss.q
    if ss.page == "cat" and ss.get("cat_q"):
        d["q"] = ss.cat_q
    return d


def _here():
    return ss.page, {"cat": ss.cat, "post_id": ss.post_id, "profile_id": ss.profile_id}


def apply_url():
    """Đọc địa chỉ trang hiện tại (cả khi người dùng bấm quay lại) → mở đúng trang đó."""
    qp = st.query_params
    page = qp.get("p", "home")
    page = page if page in PAGE_NAMES else "home"
    num = lambda x: int(x) if x and str(x).isdigit() else None
    if page == "cat":
        ss.cat = qp.get("c") if qp.get("c") in CAT else "buy_sell"
        ss.cat_q = qp.get("q", "")                  # từ khóa tìm trong mục (giữ lại khi bấm quay lại)
    elif page == "home":
        ss.cat = None
    if page in ("detail", "edit"):
        ss.post_id = num(qp.get("id"))
    if page == "profile":
        ss.profile_id = num(qp.get("u")) or (ss.user["id"] if ss.user else None)
        if not ss.profile_id:
            page = "login"
    ss.q = qp.get("q", "") if page in ("search", "cat") else ""     # ô tìm kiếm trên cùng
    ss.hdr_cat = ss.cat if page == "cat" else "all"                 # ô lọc danh mục trên cùng
    if page == "search" and not ss.q:
        page = "home"
    if page in NEED_LOGIN and not ss.user:
        ss.next = (page, {})
        page = "login"
    if page == "login" and ss.user:
        page = "home"
    ss.page = page


def _snap():
    return {"page": ss.page, "cat": ss.cat, "post_id": ss.post_id, "profile_id": ss.profile_id,
            "q": ss.get("q", ""), "cat_q": ss.get("cat_q", "")}


def go_back():
    """Nút "← Quay lại" trong web: về trang vừa xem trước đó (không phụ thuộc nút quay lại của trình duyệt)."""
    hist, cur = ss.get("hist") or [], _snap()
    while hist and (hist[-1] == cur or hist[-1]["page"] == "login"):
        hist.pop()
    target = hist.pop() if hist else {"page": "home", "cat": None}
    ss.hist = hist
    t = target["page"]                                 # dựng lại địa chỉ trang đích; apply_url() sẽ mở đúng trang
    d = {} if t == "home" else {"p": t}
    if t == "cat" and target.get("cat"):
        d["c"] = target["cat"]
    if t in ("detail", "edit") and target.get("post_id"):
        d["id"] = str(target["post_id"])
    if t == "profile" and target.get("profile_id"):
        d["u"] = str(target["profile_id"])
    q = target.get("q") if t == "search" else target.get("cat_q") if t == "cat" else ""
    if q:
        d["q"] = q
    st.query_params.from_dict(d)
    st.rerun()


def go(page, **kw):
    if ss.page not in ("login",):                       # ghi lại trang đang xem để nút "← Quay lại" dùng
        hist, cur = ss.get("hist") or [], _snap()
        if not hist or hist[-1] != cur:
            ss.hist = (hist + [cur])[-30:]
    if page in NEED_LOGIN and not ss.user:              # khách bấm Đăng tin / Tin nhắn → đăng nhập trước
        ss.next = (page, kw)
        page, kw = "login", {}
    elif page == "login":                               # bấm "Đăng nhập" → xong quay về đúng trang đang xem
        ss.next = _here()
    if page == "login":
        ss.back = _here()
    if page in ("new", "edit"):
        ss.nf_errs = {}                                 # mở form đăng / sửa tin → không còn báo lỗi cũ
        for k in [k for k in ss.keys() if str(k).startswith("nf_") and k not in ("nf_errs", "nf_n")]:
            del ss[k]                                   # xóa nội dung form cũ (giữa Đăng tin và Sửa tin)
    ss.page = page
    for k, v in kw.items():
        ss[k] = v
    st.query_params.from_dict(_url_state())
    st.rerun()


def need_login(page, **kw):
    """Gọi khi khách bấm một thao tác cần tài khoản (nhắn tin, lưu tin...)."""
    ss.back, ss.next = _here(), (page, kw)
    ss.page = "login"
    st.query_params.from_dict(_url_state())
    st.rerun()


def sign_in(user, remember=True):
    ss.user, ss.logged_out = user, False
    if remember:
        ss.token = db.create_session(user["id"])
        ss.cookie_op = ("set", ss.token)
    nxt = ss.get("next") or ("home", {})
    ss.next = None
    if nxt[0] in ("login", "profile") and not nxt[1].get("profile_id"):
        nxt = ("home", {})
    go(nxt[0], **nxt[1])


def sign_out():
    if ss.token:
        db.delete_session(ss.token)
    ss.user, ss.token, ss.logged_out = None, None, True
    ss.cookie_op = ("clear", None)
    go("home", cat=None)


def flush_cookie():
    """Ghi / xóa phiếu ghi nhớ đăng nhập trên trình duyệt (ẩn)."""
    if ss.cookie_op:
        op, token = ss.cookie_op
        with st.container(key="cookiejar"):
            if op == "set":
                bsess.write_token(token, REMEMBER_DAYS, key=f"se_write_{token[:10]}")
            else:
                bsess.clear_token(key=f"se_clear_{ss.get('clear_n', 0)}")
                ss.clear_n = ss.get("clear_n", 0) + 1
        ss.cookie_op = None


# ====================================================================== TIỆN ÍCH
def esc(x):
    return html.escape(str(x or ""))


def money(v):
    return f"{int(v):,}".replace(",", ".") + "đ"


def parse_price(text):
    """'150000', '150.000', '150k', '1tr2', '1,5tr' → số đồng. Trả về None nếu không hiểu."""
    t = (text or "").strip().lower().replace(" ", "").replace("đ", "").replace("vnd", "")
    if not t:
        return None
    m = re.fullmatch(r"(\d+)(?:[.,](\d+))?(k|tr|triệu|trieu)(\d*)", t)
    if m:
        whole, frac, unit, tail = m.groups()
        if unit == "k":
            return int(float(f"{whole}.{frac or 0}") * 1000)
        frac = frac or tail or "0"
        return int(float(f"{whole}.{frac}") * 1_000_000)
    t = t.replace(".", "").replace(",", "")
    return int(t) if t.isdigit() else None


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


def avatar(name, size=28, img=None):
    """Ảnh đại diện: nếu người dùng đã tải ảnh lên thì dùng ảnh đó,
    chưa có thì dùng avatar chữ cái do app tự tạo (chữ cái đầu của tên + màu theo tên)."""
    if img:
        data = base64.b64encode(bytes(img)).decode()
        return (f'<img class="se-av" src="data:image/jpeg;base64,{data}" '
                f'style="width:{size}px;height:{size}px;object-fit:cover"/>')
    name = (name or "?").strip() or "?"
    color = AVATAR_COLORS[sum(map(ord, name)) % len(AVATAR_COLORS)]
    return (f'<span class="se-av" style="width:{size}px;height:{size}px;background:{color};'
            f'font-size:{size * 0.42:.0f}px">{esc(name.split()[-1][0].upper())}</span>')


def avatar_css(selector, u, size=26):
    """Gắn ảnh đại diện (hoặc chữ cái + màu do app tự tạo) vào trước chữ trong một nút."""
    img = u.get("avatar")
    if img:
        bg = f"background:url(data:image/jpeg;base64,{base64.b64encode(bytes(img)).decode()}) center/cover;content:''"
    else:
        name = (u.get("full_name") or "?").strip() or "?"
        color = AVATAR_COLORS[sum(map(ord, name)) % len(AVATAR_COLORS)]
        bg = (f"background:{color};content:'{name.split()[-1][0].upper()}';color:#fff;font-weight:800;"
              f"font-size:{size * 0.45:.0f}px;display:flex;align-items:center;justify-content:center")
    return (f"<style>{selector} button > div::before{{{bg};width:{size}px;height:{size}px;border-radius:50%;"
            f"flex:none;box-shadow:0 0 0 2px #fff}}</style>")


_SCROLL_JS = r"""
export default function (component) {
  const { data } = component;
  const top = () => {
    window.scrollTo(0, 0);
    document.querySelectorAll('[data-testid="stMain"],[data-testid="stAppViewContainer"],section.main')
      .forEach(e => { try { e.scrollTo(0, 0); } catch (_) {} });
  };
  const toTarget = () => {
    const el = document.querySelector(data.target);
    if (!el) return;
    el.scrollIntoView({ behavior: 'smooth', block: 'center' });
    const i = el.querySelector('input,textarea');
    if (i) { try { i.focus({ preventScroll: true }); } catch (_) {} }
  };
  if (window.__sePage !== data.page) {            // vừa sang trang khác → lên đầu trang
    window.__sePage = data.page;
    requestAnimationFrame(top); setTimeout(top, 150); setTimeout(top, 450);
  } else if (data.tsig && window.__seTarget !== data.tsig) {   // báo lỗi → cuộn tới ô bị thiếu
    window.__seTarget = data.tsig;
    setTimeout(toTarget, 120); setTimeout(toTarget, 450);
  }
}
"""
_scroller = st.components.v2.component("se_scroller", html="<span></span>", js=_SCROLL_JS)


def scroller():
    """Mỗi lần đổi trang (mở chi tiết tin, sang mục khác...) tự cuộn lên đầu trang."""
    page = f"{ss.page}|{ss.post_id}|{ss.cat}|{ss.profile_id}|{ss.get('q', '')}"
    tsig, target = ss.get("scroll_to") or ("", "")
    with st.container(key="scroller"):
        _scroller(data={"page": page, "tsig": tsig, "target": target}, key="se_scroller")


def _login_cb():
    """Khách bấm tim / lưu → sang trang đăng nhập, xong quay lại đúng chỗ đang xem."""
    ss.back = ss.next = _here()
    ss.page = "login"
    st.query_params.from_dict(_url_state())


def like_cb(pid):
    if not ss.user:
        return _login_cb()
    db.toggle_like(ss.user["id"], pid)
    Q.like_counts.clear(); Q.my_likes.clear(); Q.list_liked.clear()


def save_cb(pid):
    if not ss.user:
        return _login_cb()
    db.toggle_favorite(ss.user["id"], pid)
    for name in ("my_saves", "is_favorite", "list_favorites"):
        getattr(Q, name).clear()


def make_thumb(img_bytes, size=480):
    """Ảnh thu nhỏ (~20–40 KB) dùng cho thẻ tin, thay cho ảnh gốc (~100–150 KB)."""
    im = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    im.thumbnail((size, size))
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=76)
    return buf.getvalue()


@st.cache_data(show_spinner=False, max_entries=1000)
def ensure_thumb(post_id):
    """Tin cũ đăng trước khi có ảnh thu nhỏ: tạo 1 lần rồi lưu lại vào CSDL."""
    img = db.get_image(post_id)
    if not img:
        return None
    t = make_thumb(img)
    db.set_thumb(post_id, t)
    return t


def avatar_letter_color(name):
    name = (name or "?").strip() or "?"
    return esc(name.split()[-1][0].upper()), AVATAR_COLORS[sum(map(ord, name)) % len(AVATAR_COLORS)]


def _uri(b):
    return f"data:image/jpeg;base64,{base64.b64encode(bytes(b)).decode()}" if b else None


def avatar_widget(u, size, key):
    """Ảnh đại diện kiểu Facebook. Của mình: chạm để Xem / Chọn ảnh / Dùng ảnh mặc định.
    Của người khác: chạm để xem ảnh lớn."""
    letter, color = avatar_letter_color(u["full_name"])
    editable = bool(ss.user) and ss.user["id"] == u["id"]
    action, payload = avatar_editor(key=f"{key}_{u['id']}_{ss.get('avatar_ver', 0)}", size=size, letter=letter,
                                    color=color, name=u["full_name"], img_uri=_uri(u.get("avatar")),
                                    big_uri=_uri(u.get("avatar_lg")), editable=editable)
    if not editable or not action:
        return
    if action == "saved":
        try:
            raw = base64.b64decode(payload.split(",", 1)[1])
            if len(raw) > 4_000_000:
                raise ValueError("ảnh quá lớn")
            img = ImageOps.fit(Image.open(io.BytesIO(raw)).convert("RGB"), (480, 480), method=Image.LANCZOS)
            large, small = io.BytesIO(), io.BytesIO()
            img.save(large, format="JPEG", quality=85)
            img.resize((160, 160), Image.LANCZOS).save(small, format="JPEG", quality=85)
            W.set_avatar(u["id"], small.getvalue(), large.getvalue())
            ss.toast = "Đã cập nhật ảnh đại diện."
        except Exception:
            ss.toast = "Không lưu được ảnh này, bạn thử ảnh khác nhé."
    else:
        W.set_avatar(u["id"], None, None)
        ss.toast = "Đã quay lại ảnh đại diện mặc định."
    ss.user = db.get_user(u["id"])
    ss.avatar_ver = ss.get("avatar_ver", 0) + 1
    st.rerun()


def compress_image(file):
    img = ImageOps.exif_transpose(Image.open(file)).convert("RGB")      # ảnh điện thoại: xoay đúng chiều
    img.thumbnail((1000, 1000))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=82)
    return buf.getvalue()


def badge(p):
    c, s = p["category"], p["subtype"]
    if c == "lost_found":
        return ("Mất đồ!", "#FF5D5D") if s == "lost" else ("Nhặt được", "#16A37B")
    if c == "buy_sell":
        return ("Cần mua", "#F08C00") if s == "buy" else ("Bán", "#F08C00")
    if c == "exchange":
        return ("Trao đổi", "#8B4FD8")
    if c == "rent":
        return ("Cho thuê", "#2F7BF5") if s == "offer" else ("Cần thuê", "#2F7BF5")
    return ("Miễn phí", "#16A37B") if s == "offer" else ("Cần xin", "#16A37B")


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
    if detail and p.get("image"):
        return f'<img src="data:image/jpeg;base64,{base64.b64encode(bytes(p["image"])).decode()}"/>'
    if not detail:
        t = p.get("thumb") or (ensure_thumb(p["id"]) if p.get("has_image") else None)
        if t:
            return f'<img src="data:image/jpeg;base64,{base64.b64encode(bytes(t)).decode()}"/>'
    return icon(ITEM_ICON.get(p["item_type"], "box"), 96 if detail else 66, INK, 1.5)


def my_matches():
    return Q.my_matches(ss.user["id"]) if ss.user else set()


def section(title, note=""):
    n = f'<span class="se-hand">{note}</span>' if note else ""
    st.markdown(f'<div class="se-sec"><div class="se-sec-t">{title}</div>{n}</div>', unsafe_allow_html=True)


# ====================================================================== THẺ TIN & LƯỚI
def card(p, prefix, social, matches, actions=False):
    meta = CAT[p["category"]]
    b = badge(p)
    tape = f'<span class="se-tape" style="background:{b[1]}">{b[0]}</span>'
    match = '<span class="se-match">khớp với bạn!</span>' if p["id"] in matches else ""
    fav = (f'<span class="se-views">{icon("eye", 13, INK, 2.2)} {p["views"]}</span>' if p.get("views") else "")   # lượt xem
    done = '<div class="se-done"><span>ĐÃ GIAO DỊCH</span></div>' if p["status"] == "closed" else ""

    if p["category"] == "lost_found":
        head = (f'<div class="se-loc">{icon("pin", 16, meta["color"], 2.4)}<span>{esc(p["location"]) or "Chưa rõ địa điểm"}</span></div>'
                f'<div class="se-title">{esc(p["title"])}</div>')
    elif p["category"] == "exchange":
        head = (f'<div class="se-swap"><span>CÓ</span><div>{esc(p["title"])}</div></div>'
                f'<div class="se-swap want" style="margin-top:7px"><span>CẦN</span><div>{esc(p["want_item"])}</div></div>')
    else:
        head = price_html(p) + f'<div class="se-title">{esc(p["title"])}</div>'

    bits = [x for x in (p["grade"] if p["grade"] != "Không áp dụng" else "",
                        p["condition"] if p["category"] != "lost_found" else "", p["item_type"]) if x]
    seller = (f'<div class="se-seller">{avatar(p["full_name"], 22, p.get("avatar"))}<span>{esc(p["full_name"].split()[-1])}'
              f'{" · " + esc(p["class_name"]) if p["class_name"] else ""}</span>'
              f'<span class="se-time">{ago(p["created_at"])}</span></div>')
    ph = "" if p.get("has_image") else " ph"

    with st.container(key=f"card-{prefix}{p['id']}"):
        st.markdown(f'<div class="se-img{ph}" style="background-color:{meta["soft"]}">{photo_html(p)}{tape}{match}{fav}{done}</div>'
                    f'<div class="se-body"><div class="se-catlbl" style="color:{meta["color"]}"><i style="background:{meta["color"]}"></i>{meta["vi"]}</div>{head}<div class="se-meta">{esc(" · ".join(bits))}</div>{seller}</div>',
                    unsafe_allow_html=True)
        if actions:
            c1, c2 = st.columns(2, gap=None)
            if c1.button("Xem", key=f"{prefix}v{p['id']}", width="stretch"):
                go("detail", post_id=p["id"])
            if c2.button("Sửa", key=f"{prefix}e{p['id']}", width="stretch", help="Sửa thông tin tin đăng"):
                go("edit", post_id=p["id"])
            c3, c4 = st.columns(2, gap=None)
            if p["status"] == "open":
                if c3.button("Đã giao dịch", key=f"{prefix}c{p['id']}", width="stretch", help="Đánh dấu món đồ đã giao dịch"):
                    W.set_post_status(p["id"], ss.user["id"], "closed"); st.rerun()
            elif c3.button("Mở lại", key=f"{prefix}o{p['id']}", width="stretch"):
                W.set_post_status(p["id"], ss.user["id"], "open"); st.rerun()
            if c4.button("Xóa", key=f"{prefix}d{p['id']}", width="stretch"):
                W.delete_post(p["id"], ss.user["id"]); st.rerun()
        else:
            likes, mine_l, mine_s = social
            liked, saved = p["id"] in mine_l, p["id"] in mine_s
            with st.container(key=f"cact-{prefix}{p['id']}"):
                c1, c2, c3 = st.columns([1, 1.1, 1.15], gap=None)
                c1.button(str(likes.get(p["id"], 0)), icon=":material/favorite:" if liked else ":material/favorite_border:",
                          key=f"lk-{'on' if liked else 'off'}-{prefix}{p['id']}", on_click=like_cb, args=(p["id"],),
                          width="stretch", help="Bỏ tim" if liked else "Tim tin này")
                c2.button("Lưu", icon=":material/bookmark:" if saved else ":material/bookmark_border:",
                          key=f"sv-{'on' if saved else 'off'}-{prefix}{p['id']}", on_click=save_cb, args=(p["id"],),
                          width="stretch", help="Bỏ lưu" if saved else "Lưu tin để xem lại sau")
                if c3.button("Xem →", key=f"{prefix}v{p['id']}", width="stretch"):
                    go("detail", post_id=p["id"])


def grid(posts, prefix, cols=4, actions=False, empty="Chưa có tin nào phù hợp."):
    if not posts:
        st.markdown(f'<div class="se-empty"><b>Trống trơn!</b>{empty}</div>', unsafe_allow_html=True)
        return
    matches = my_matches()
    social = (Q.like_counts(), Q.my_likes(ss.user["id"]) if ss.user else set(),
              Q.my_saves(ss.user["id"]) if ss.user else set())
    with st.container(key=f"grid-{prefix}"):
        for i in range(0, len(posts), cols):
            row = st.columns(cols, gap="medium")
            for col, p in zip(row, posts[i:i + cols]):
                with col:
                    card(p, prefix, social, matches, actions)


# ====================================================================== TRANG CHÀO + ĐĂNG NHẬP / ĐĂNG KÝ
def page_landing():
    b1, _ = st.columns([1, 3])
    if b1.button("← Quay lại xem tin", type="tertiary", key="login_back"):
        page, kw = ss.get("back") or ("home", {})
        ss.next = None
        go(page if page != "login" else "home", **kw)
    left, right = st.container(key="landwrap").columns([1.35, 1], gap="large")
    with left:
        st.markdown(f'<div class="se-desktop-only">{logo_html(46)}</div>', unsafe_allow_html=True)
        st.markdown(f"""<div class="se-land">
<h1>Đồ cũ của bạn,<br/><span class="hl">kho báu</span> của<br/>bạn cùng trường.</h1>
<p class="lead">Mua bán, trao đổi, cho thuê, cho tặng và tìm lại đồ thất lạc. Chỉ dành cho học sinh trong trường, giao dịch tận tay, an toàn.</p>

<div class="se-collage">
<div class="se-note" style="left:0;top:34px;transform:rotate(-5deg)"><span class="t" style="background:#F08C00">Bán</span>
<b>Casio fx-580VN X, còn 95%</b><div class="p">150.000đ</div><small>Lớp 11A2 · 5 phút trước</small></div>
<div class="se-note" style="left:200px;top:8px;transform:rotate(3deg);z-index:2"><span class="t" style="background:#8B4FD8">Trao đổi</span>
<b>Địa lí 11 ⇄ Lịch sử 11</b><small>Lớp 11A1 · khớp với bạn!</small></div>
<div class="se-note" style="left:400px;top:60px;transform:rotate(-2deg)"><span class="t" style="background:#FF5D5D">Mất đồ!</span>
<b>Bình nước xanh, quên ở phòng 203</b><small>Nhà A · 1 giờ trước</small></div>
<div class="se-scrawl" style="left:60px;top:205px;transform:rotate(-3deg)">trao tay ngay trong trường ✌</div>
<div style="position:absolute;left:300px;top:190px;transform:rotate(8deg)">{ARROW}</div>
</div>
<div class="se-catrow">{''.join(f'<span>{v["vi"]}</span>' for v in CAT.values())}</div>
</div>""", unsafe_allow_html=True)

    with right, st.container(key="authbox"):
        st.markdown(f'<div class="se-mobile-only">{logo_html(38)}<div class="se-hand" style="margin:6px 0 4px;color:{MUTED}">'
                    f'chợ đồ học tập của trường mình ✏️</div></div>', unsafe_allow_html=True)
        st.markdown('<div class="se-guest">🔒 Đăng nhập hoặc tạo tài khoản để <b>đăng tin, nhắn tin và lưu tin</b>.</div>', unsafe_allow_html=True)
        t1, t2 = st.tabs(["Đăng nhập", "Tạo tài khoản"])
        with t1:
            st.markdown('<div class="se-auth-h">Chào bạn quay lại 👋</div>'
                        '<div class="se-auth-sub">Đăng nhập bằng mã số học sinh của bạn.</div>', unsafe_allow_html=True)
            with st.form("login", border=False):
                # autocomplete → Google / điện thoại nhận ra ô đăng nhập và tự đề xuất lưu, điền mật khẩu
                u = st.text_input("Mã số học sinh", placeholder="VD: HS2024001", autocomplete="username")
                pw = st.text_input("Mật khẩu", type="password", autocomplete="current-password")
                if st.form_submit_button("Đăng nhập", type="primary", width="stretch"):
                    user = db.login(u, pw)
                    if user and user.get("is_locked"):
                        st.error(f"Tài khoản này đã bị khóa do vi phạm quy định. Liên hệ {CONTACT} để được hỗ trợ.")
                    else:
                        if user:
                            sign_in(user)
                        st.error("Sai mã số học sinh hoặc mật khẩu.")
        with t2:
            st.markdown('<div class="se-auth-h">Tham gia cùng trường</div>'
                        '<div class="se-auth-sub">Mất chưa đến 1 phút. Mã số học sinh sẽ là tên đăng nhập của bạn.</div>',
                        unsafe_allow_html=True)
            with st.form("register", border=False):
                full_name = st.text_input("Họ và tên *")
                c1, c2 = st.columns(2)
                student_id = c1.text_input("Mã số học sinh *", placeholder="VD: HS2024001", autocomplete="username")
                class_name = c2.text_input("Lớp *", placeholder="VD: 10A1")
                phone = st.text_input("SĐT / Zalo", placeholder="Để bạn cùng trường liên hệ (không bắt buộc)")
                c3, c4 = st.columns(2)
                pw = c3.text_input("Mật khẩu *", type="password", placeholder="≥ 6 ký tự", autocomplete="new-password")
                pw2 = c4.text_input("Nhập lại mật khẩu *", type="password", autocomplete="new-password")
                agree = st.checkbox("Tôi cam kết đăng tin trung thực và giao dịch trong khuôn viên trường.")
                with st.expander("📄 Đọc Chính sách dữ liệu"):
                    st.markdown(POLICY_MD)
                consent = st.checkbox("Tôi đã đọc và đồng ý với Chính sách dữ liệu. Nếu chưa đủ 16 tuổi, "
                                      "tôi xác nhận cha mẹ / người giám hộ đã biết và đồng ý.")
                if st.form_submit_button("Tạo tài khoản", type="primary", width="stretch"):
                    if not full_name.strip() or not class_name.strip():
                        st.error("Vui lòng nhập đầy đủ họ tên và lớp.")
                    elif pw != pw2:
                        st.error("Hai lần nhập mật khẩu không khớp.")
                    elif not agree:
                        st.error("Bạn cần đồng ý cam kết trước khi tạo tài khoản.")
                    elif not consent:
                        st.error("Bạn cần đọc và đồng ý với Chính sách dữ liệu trước khi tạo tài khoản.")
                    else:
                        ok, res = W.create_user("", pw, full_name, class_name, phone, student_id, consent=True)
                        if ok:
                            sign_in(Q.get_user(res), True)
                        st.error(res)


# ====================================================================== HEADER + THANH DANH MỤC
def on_search():
    """Enter trong ô tìm kiếm: đang chọn mục nào thì chỉ tìm trong mục đó."""
    q, c = ss.q.strip(), ss.hdr_cat
    if c != "all":
        ss.page, ss.cat, ss.cat_q = "cat", c, q
    elif q:
        ss.page = "search"
    else:
        ss.page, ss.cat = "home", None
    st.query_params.from_dict(_url_state())


def on_pick_cat():
    """Chọn mục trong ô lọc → mở luôn trang mục đó (giữ từ khóa đang gõ nếu có)."""
    q, c = ss.q.strip(), ss.hdr_cat
    if c == "all":
        ss.page, ss.cat = ("search", None) if q else ("home", None)
    else:
        ss.page, ss.cat, ss.cat_q = "cat", c, q
    st.query_params.from_dict(_url_state())


def header():
    with st.container(key="hdr"):
        c1, c2, c3 = st.columns([1.05, 4.75, 4.2] if ss.user else [1.05, 6.0, 2.95], vertical_alignment="center", gap="medium")
        me_u = (Q.get_user(ss.user["id"]) or ss.user) if ss.user else None
        # ảnh đại diện trên nút (máy tính + điện thoại) — gắn chung vào khối logo để không sinh thêm khoảng trống
        av_css = (avatar_css('[class*="st-key-hdr-me-"]', me_u, 26) + avatar_css(".st-key-hdr-avm", me_u, 40)) if me_u else ""
        with c1, st.container(key="logohome"):          # bấm logo → về trang chính
            st.markdown(logo_html(40) + av_css, unsafe_allow_html=True)
            if st.button("Về trang chính", key="logo_home"):
                ss.feed_n = FEED_STEP
                go("home", cat=None, cat_q="")
        with c2, st.container(key="hdrsearch"):          # ô lọc danh mục + ô tìm kiếm (kiểu Vinted)
            s1, s2 = st.columns([1, 2.1], gap=None, vertical_alignment="center")
            s1.selectbox("Danh mục", ["all"] + list(CAT), key="hdr_cat", on_change=on_pick_cat,
                         format_func=lambda k: "Tất cả mục" if k == "all" else CAT[k]["vi"], label_visibility="collapsed")
            where = "Tìm sách, Casio, áo đồng phục..." if ss.hdr_cat == "all" else "Tìm trong mục này..."
            s2.text_input("Tìm kiếm", key="q", on_change=on_search, label_visibility="collapsed", placeholder=f"🔍  {where}")
        if ss.user:                                       # điện thoại: ảnh đại diện ở góc phải thanh trên
            with c1, st.container(key="hdr-avm"):
                if st.button("Hồ sơ của tôi", key="hdr_avm_btn"):
                    go("profile", profile_id=ss.user["id"])
        with c3, st.container(key="hdr-actions"):
            cur = active_tab()
            if ss.user:
                a1, a2, a3 = st.columns([1.15, 1.15, 1.15], gap="small")
                if a1.button("Tin nhắn", icon=":material/chat_bubble:", width="stretch",
                             key=f"hdr-chat-{'on' if cur == 'chat' else 'off'}"):
                    go("inbox")
                if a2.button(ss.user["full_name"].split()[-1], width="stretch",
                             key=f"hdr-me-{'on' if cur == 'me' else 'off'}"):
                    go("profile", profile_id=ss.user["id"])
            else:                                         # khách: không có mục Tin nhắn
                a2, a3 = st.columns([1.3, 1.15], gap="small")
                if a2.button("Đăng nhập", icon=":material/login:", width="stretch",
                             key=f"hdr-me-{'on' if cur == 'me' else 'off'}"):
                    go("login")
            if a3.button("Đăng tin", type="primary", icon=":material/add:", width="stretch",
                         key=f"hdr-post-{'on' if cur == 'post' else 'off'}"):
                go("new")


def active_tab():
    """Trang đang mở thuộc nút nào → nút đó sáng lên."""
    if ss.page in ("home", "cat", "search"):
        return "home"
    if ss.page == "new":
        return "post"
    if ss.page == "inbox":
        return "chat"
    if ss.page in ("settings", "login") or (ss.page == "profile" and ss.user and ss.profile_id == ss.user["id"]):
        return "me"
    return None


def mobile_nav():
    cur = active_tab()
    k = lambda name: f"mnav-{name}-{'on' if cur == name else 'off'}"
    with st.container(key="mnav"):
        c = st.columns(4 if ss.user else 3, gap=None)
        if c[0].button("Trang chủ", icon=":material/home:", key=k("home"), width="stretch"):
            go("home", cat=None)
        if c[1].button("Đăng tin", icon=":material/add_circle:", key=k("post"), width="stretch"):
            go("new")
        if not ss.user:                                   # khách: thay "Tin nhắn" bằng Đăng nhập / Đăng ký
            if c[2].button("Đăng\u00a0nhập / Đăng\u00a0ký", icon=":material/login:", key=k("me"), width="stretch"):
                go("login")
            return
        if c[2].button("Tin nhắn", icon=":material/chat_bubble:", key=k("chat"), width="stretch"):
            go("inbox")
        if c[3].button("Tôi", icon=":material/person:", key=k("me"), width="stretch"):
            go("profile", profile_id=ss.user["id"])


# ====================================================================== THÔNG BÁO TIN NHẮN MỚI
CHECK_EVERY = 15        # giây: tự kiểm tra tin nhắn mới (chỉ chạy phần nhỏ này, không tải lại cả trang)


def badge_css(n):
    """Chấm đỏ có số trên nút Tin nhắn (thanh trên máy tính + thanh dưới điện thoại)."""
    if not n:
        return "<style>[class*='st-key-hdr-chat'] button::after,[class*='st-key-mnav-chat'] button::after{display:none}</style>"
    txt = "9+" if n > 9 else str(n)
    return ("<style>[class*='st-key-hdr-chat'] button,[class*='st-key-mnav-chat'] button{position:relative;overflow:visible}"
            "[class*='st-key-hdr-chat'] button::after,[class*='st-key-mnav-chat'] button::after{"
            f"content:'{txt}';position:absolute;top:-6px;right:-4px;min-width:20px;height:20px;padding:0 5px;border-radius:999px;"
            "background:#E5484D;color:#fff;font-size:11.5px;font-weight:800;line-height:20px;text-align:center;"
            "box-shadow:0 0 0 2px #fff;animation:se-pop .3s ease}"
            "[class*='st-key-mnav-chat'] button::after{top:0;right:calc(50% - 26px)}"
            "@keyframes se-pop{0%{transform:scale(.3)}70%{transform:scale(1.15)}100%{transform:scale(1)}}</style>")


@st.fragment(run_every=CHECK_EVERY)
def message_watch():
    info = Q.unread_summary(ss.user["id"])
    st.markdown(badge_css(info["count"]), unsafe_allow_html=True)
    last = info["last"]
    if last and last["id"] != ss.get("notified_id"):
        if ss.page != "inbox":
            text = " ".join(str(last["content"]).split())
            text = text[:70] + ("…" if len(text) > 70 else "")
            more = f" (và {info['count'] - 1} tin khác)" if info["count"] > 1 else ""
            st.toast(f"**{last['sender_name']}**: {text}{more}", icon="💬", duration=8)
        ss.notified_id = last["id"]


# ====================================================================== TRANG CHỦ
FEED_STEP = 12          # số tin hiện mỗi lần ở mục "Tất cả tin đăng"


def page_home():
    if not ss.user:                                   # khách: bảng tin, tin nhiều lượt xem lên đầu
        posts = Q.list_posts(order="views")
        section("Bảng tin", "tin được xem nhiều nhất")
        feed(posts)
        return
    first = esc(ss.user["full_name"].split()[-1])
    st.markdown(f"""<div class="se-hero">
<img class="se-hero-art" src="{LOGO_BIG_URL}" alt=""/>
<div class="se-hero-note">đưa – nhận trong 1 giờ ra chơi!</div>
<h1>Chào {first}! Hôm nay<br/><span class="ul">trao tay</span> món gì nào?</h1>
<p>Đồ học tập cũ vẫn còn giá trị. Bán lại, đổi lấy món cần, cho thuê hoặc tặng khóa sau, ngay trong trường.</p>
</div>""", unsafe_allow_html=True)

    posts = Q.list_posts()
    section("Tất cả tin đăng", f"{len(posts)} tin từ cả 5 mục, mới nhất ở trên")
    feed(posts)


def feed(posts):
    n = ss.get("feed_n", FEED_STEP)
    grid(posts[:n], "all_")
    if len(posts) > n:
        _, mid, _ = st.columns([1, 1, 1])
        if mid.button(f"Xem thêm ({len(posts) - n} tin)", width="stretch", key="feed_more"):
            ss.feed_n = n + FEED_STEP
            st.rerun()


# ====================================================================== DANH MỤC / TÌM KIẾM
def page_category():
    k = ss.cat or "buy_sell"
    v = CAT[k]
    st.markdown(f'<div class="se-band" style="background:{v["soft"]}"><div class="se-band-ic">{icon(v["icon"], 30, INK, 2.2)}</div>'
                f'<div><h2>{v["vi"]} <span class="se-hand" style="font-size:1.1rem;color:{MUTED};font-weight:400">{v["en"]}</span></h2>'
                f'<p>{v["desc"]}</p></div></div>', unsafe_allow_html=True)

    kw = ss.get("cat_q") or ""                      # từ khóa gõ ở ô tìm kiếm trên cùng
    subs = db.SUBTYPES[k]
    f1, f2, f3 = st.columns([1.3, 1.6, 1.1])
    sub = f1.pills("Loại tin", list(subs.keys()), format_func=lambda x: subs[x], key=f"f_sub_{k}")
    grade = f2.pills("Khối lớp", [g for g in db.GRADES if g != "Không áp dụng"], key=f"f_grade_{k}")
    item = f3.selectbox("Loại đồ", ["Tất cả"] + db.ITEM_TYPES, key=f"f_item_{k}")

    posts = Q.list_posts(category=k, subtype=sub, grade=grade, item_type=None if item == "Tất cả" else item,
                         keyword=kw.strip())
    section(f"{len(posts)} tin" + (f' cho “{esc(kw.strip())}”' if kw.strip() else ""), "mới nhất ở trên cùng")
    grid(posts, f"cat_{k}_", empty="Không có tin khớp. Thử từ khóa ngắn hơn hoặc bỏ bớt bộ lọc." if kw.strip() else "Chưa có tin nào phù hợp.")


def page_search():
    section(f'Kết quả cho “{esc(ss.q)}”')
    grid(Q.list_posts(keyword=ss.q), "s_", empty="Thử từ khóa ngắn hơn, ví dụ “casio” hoặc “toán 10”.")


# ====================================================================== CHI TIẾT TIN
def page_detail():
    p = Q.get_post(ss.post_id)
    if not p:
        st.warning("Tin không tồn tại hoặc đã bị xóa.")
        return
    admin = is_admin()
    if (p["status"] == "removed" or p.get("owner_locked")) and not admin:
        st.warning("Tin này đã bị quản trị viên gỡ do vi phạm quy định đăng tin."
                   if ss.user and ss.user["id"] == p["user_id"] else "Tin không tồn tại hoặc đã bị gỡ.")
        return
    seen = ss.setdefault("seen", set())               # mỗi người xem chỉ tính 1 lượt / lần mở web
    if p["id"] not in seen and not (ss.user and ss.user["id"] == p["user_id"]):
        seen.add(p["id"])
        db.add_view(p["id"])
        Q.get_post.clear(); Q.list_posts.clear()
        p = Q.get_post(ss.post_id)
    v = CAT[p["category"]]
    with st.container(key="detailnav"):                 # quay lại trang trước / về mục
        b1, b3, _ = st.columns([1, 1.3, 4], gap="small")
        if b1.button("← Quay lại", type="tertiary", key="dn_back"):
            go_back()
        if b3.button(f"Mục {v['vi']}", icon=":material/grid_view:", type="tertiary", key="dn_cat"):
            go("cat", cat=p["category"])

    left, right = st.columns([1.45, 1], gap="large")
    with left:
        ph = "" if p.get("has_image") else " se-img ph"
        done = '<div class="se-done"><span>ĐÃ GIAO DỊCH</span></div>' if p["status"] == "closed" else ""
        st.markdown(f'<div class="se-photo{ph}" style="background-color:{v["soft"]}">'
                    f'{photo_html(p, detail=True)}{done}</div>', unsafe_allow_html=True)

    with right:
        with st.container(key="buybox"):
            b = badge(p)
            title = (f'{esc(p["title"])} <span style="color:{v["color"]}">⇄</span> {esc(p["want_item"])}'
                     if p["category"] == "exchange" else esc(p["title"]))
            rows = {"Chức năng": f'{v["vi"]} ({v["en"]})', "Loại đồ": p["item_type"],
                    "Khối lớp": p["grade"] if p["grade"] != "Không áp dụng" else "",
                    "Tình trạng": p["condition"] if p["category"] != "lost_found" else "",
                    "Có": p["title"] if p["category"] == "exchange" else "", "Muốn đổi lấy": p["want_item"],
                    "Địa điểm": p["location"], "Đăng": ago(p["created_at"])
                    + (f' · sửa {ago(p["updated_at"])}' if p.get("updated_at") else ""),
                    "Lượt xem": str(p.get("views") or 0)}
            attrs = "".join(f"<span>{k}</span><b>{esc(x)}</b>" for k, x in rows.items() if x)
            st.markdown(f'<span class="se-chip" style="background:{b[1]}">{b[0]}</span>'
                        f'<h2 style="margin:12px 0 4px;font-size:1.7rem;font-weight:800;line-height:1.15">{title}</h2>'
                        f'{price_html(p, big=True)}<div class="se-attr">{attrs}</div>'
                        f'<div style="font-weight:800;margin:16px 0 4px">Mô tả</div>'
                        f'<div class="se-desc">{esc(p["description"]) or "Người đăng chưa thêm mô tả."}</div>',
                        unsafe_allow_html=True)

            if not ss.user:
                if st.button("Đăng nhập để nhắn tin", icon=":material/chat_bubble:", type="primary", width="stretch"):
                    need_login("detail", post_id=p["id"])
            elif ss.user["id"] == p["user_id"]:
                if st.button("Sửa tin", icon=":material/edit:", width="stretch", type="primary"):
                    go("edit", post_id=p["id"])
                c1, c2 = st.columns(2)
                if p["status"] == "open":
                    if c1.button("Đã giao dịch", icon=":material/check_circle:", width="stretch"):
                        W.set_post_status(p["id"], ss.user["id"], "closed"); st.rerun()
                elif c1.button("Mở lại tin", icon=":material/replay:", width="stretch"):
                    W.set_post_status(p["id"], ss.user["id"], "open"); st.rerun()
                if c2.button("Xóa tin", icon=":material/delete:", width="stretch"):
                    W.delete_post(p["id"], ss.user["id"]); go("profile", profile_id=ss.user["id"])
            elif p["status"] == "removed":
                st.error("Tin này đã bị gỡ (chỉ quản trị viên nhìn thấy).")
            else:
                with st.popover("Nhắn tin cho người đăng", icon=":material/chat_bubble:", type="primary", width="stretch"):
                    with st.form("msg_form", clear_on_submit=True, border=False):
                        msg = st.text_area("Tin nhắn", value=f"Chào bạn, mình quan tâm “{p['title']}”. Mình gặp nhau ở trường được không?")
                        if st.form_submit_button("Gửi", type="primary") and msg.strip():
                            W.send_message(p["id"], ss.user["id"], p["user_id"], msg)
                            st.success("Đã gửi! Xem phản hồi trong mục Tin nhắn.")

            # ♥ Tim và 🔖 Lưu (giống Facebook): tim = thích bài, lưu = cất vào mục "Đã lưu" để xem lại
            n_like = Q.like_counts().get(p["id"], 0)
            liked = bool(ss.user) and p["id"] in Q.my_likes(ss.user["id"])
            saved = bool(ss.user) and p["id"] in Q.my_saves(ss.user["id"])
            d1, d2 = st.columns(2)
            d1.button(f"{'Đã tim' if liked else 'Tim'} · {n_like}", icon=":material/favorite:" if liked else ":material/favorite_border:",
                      key=f"dlk-{'on' if liked else 'off'}", on_click=like_cb, args=(p["id"],), width="stretch")
            d2.button("Đã lưu" if saved else "Lưu tin", icon=":material/bookmark:" if saved else ":material/bookmark_border:",
                      key=f"dsv-{'on' if saved else 'off'}", on_click=save_cb, args=(p["id"],), width="stretch")

        with st.container(key="sellerbox"):
            s = Q.user_stats(p["user_id"])
            phone = (f' · ☎ {esc(p["phone"])}' if p["phone"] and ss.user and ss.user["id"] != p["user_id"]
                     else (" · đăng nhập để xem SĐT" if p["phone"] and not ss.user else ""))
            st.markdown(f'<div class="se-sellerrow">{avatar(p["full_name"], 46, p.get("avatar"))}<div><b>{esc(p["full_name"])}</b>'
                        f'<small>{("Lớp " + esc(p["class_name"]) + " · ") if p["class_name"] else ""}{s["done"]} món đã giao dịch{phone}</small></div></div>',
                        unsafe_allow_html=True)
            if st.button("Xem hồ sơ", type="tertiary", icon=":material/arrow_forward:"):
                go("profile", profile_id=p["user_id"])
            st.markdown(f'<div class="se-safe">{icon("shield", 18, PRIMARY)}<span>Nên gặp mặt tại trường để xem đồ và bàn giao. '
                        f'School Exchange chỉ kết nối, không giữ tiền hay giữ đồ.</span></div>', unsafe_allow_html=True)

    matches = Q.suggest(p["id"], 4)
    if matches:
        section("Có thể phù hợp", "hệ thống tự ghép cặp cho bạn ✦")
        grid(matches, "m_")
    others = [x for x in Q.list_posts(user_id=p["user_id"]) if x["id"] != p["id"]][:4]
    if others:
        section(f"Tin khác của {esc(p['full_name'].split()[-1])}")
        grid(others, "o_")


# ====================================================================== HỒ SƠ
def page_profile():
    u = Q.get_user(ss.profile_id) if ss.profile_id else None
    if not u:
        go("home")
    me = bool(ss.user) and ss.user["id"] == u["id"]
    s = Q.user_stats(u["id"])
    joined = u["created_at"][:7].split("-")
    sid = f' · MSHS {esc(u["student_id"])}' if me and u.get("student_id") else ""
    with st.container(key="profilebox"):
        c0, c1, c2 = st.columns([1.15, 4, 1.5], vertical_alignment="center")
        with c0:
            avatar_widget(u, 96, "pav")
        c1.markdown(f'<div class="se-profile"><div><h2>{esc(u["full_name"])}</h2>'
                    f'<p>{("Lớp " + esc(u["class_name"]) + " · ") if u["class_name"] else ""}Tham gia {joined[1]}/{joined[0]}{sid}</p>'
                    f'<div class="se-pstats"><div><b>{s["open"]}</b><span>tin đang đăng</span></div>'
                    f'<div><b>{s["done"]}</b><span>món đã giao dịch</span></div></div></div></div>', unsafe_allow_html=True)
        if me:
            if c2.button("Chỉnh sửa hồ sơ", icon=":material/edit:", type="primary", width="stretch"):
                go("settings")
            if c2.button("Đăng xuất", icon=":material/logout:", width="stretch"):
                sign_out()
            if u.get("is_admin") and c2.button("Quản trị", icon=":material/shield_person:", width="stretch"):
                go("admin")

    tabs = ["Đang đăng", "Đã giao dịch"] + (["♥ Đã tim", "🔖 Đã lưu"] if me else [])
    t = st.tabs(tabs)
    all_posts = Q.list_posts(user_id=u["id"], status=None)
    with t[0]:
        grid([p for p in all_posts if p["status"] == "open"], "po_", actions=me,
             empty="Bấm “Đăng tin” để bắt đầu." if me else "Bạn này chưa có tin nào.")
    with t[1]:
        grid([p for p in all_posts if p["status"] == "closed"], "pc_", actions=me)
    if me:
        with t[2]:                                    # các tin mình đã tim
            grid(Q.list_liked(u["id"]), "pl_", empty="Bấm ♥ ở thẻ tin hoặc “Tim” ở trang chi tiết để tim tin bạn thích.")
        with t[3]:
            grid(Q.list_favorites(u["id"]), "pf_", empty="Bấm “Lưu” ở thẻ tin hoặc “Lưu tin” ở trang chi tiết để xem lại sau.")


# ====================================================================== CHỈNH SỬA HỒ SƠ
def is_admin():
    return bool(ss.user and (Q.get_user(ss.user["id"]) or {}).get("is_admin"))


# ====================================================================== CHÍNH SÁCH DỮ LIỆU
def page_policy():
    section("Chính sách dữ liệu", "SCHOOL EXCHANGE dùng thông tin của bạn như thế nào")
    with st.container(border=True):
        st.markdown(POLICY_MD)


# ====================================================================== QUẢN TRỊ (trưởng nhóm)
def admin_tool(fn, *args):
    fn(*args)
    refresh_cache()
    st.rerun()


def page_admin():
    if not is_admin():
        st.warning("Trang này chỉ dành cho quản trị viên.")
        return
    section("Quản trị", "khóa tài khoản vi phạm, gỡ tin không phù hợp")
    t1, t2 = st.tabs(["Tài khoản", "Tin đăng"])
    with t1:
        kw = st.text_input("Tìm tài khoản", placeholder="🔍  Tên, mã số học sinh hoặc lớp...", key="adm_u_kw",
                           label_visibility="collapsed")
        users = db.admin_list_users(kw.strip())
        locked = sum(1 for x in users if x["is_locked"])
        n_posts = sum(x["n_posts"] for x in users)      # tổng số tin của các tài khoản đang hiện
        n_done = sum(x.get("n_done") or 0 for x in users)   # tin người đăng đã đánh dấu "Đã giao dịch"
        st.caption(f"{len(users)} tài khoản · {locked} đang bị khóa · {n_posts} tin đã đăng · "
                   f"{n_done} giao dịch thành công")
        for x in users[:200]:
            with st.container(border=True):
                a, b = st.columns([4, 1.3], vertical_alignment="center")
                tag = (" · 🛡️ Quản trị viên" if x["is_admin"] else "") + (" · 🔒 **Đang bị khóa**" if x["is_locked"] else "")
                consent = "đã đồng ý chính sách" if x.get("consent_at") else "chưa đồng ý chính sách"
                a.markdown(f"**{esc(x['full_name'])}** · MSHS {esc(x['student_id'] or '—')} · Lớp {esc(x['class_name'] or '—')}{tag}  \n"
                           f"<span style='color:{MUTED};font-size:13.5px'>SĐT {esc(x['phone'] or '—')} · {x['n_posts']} tin · "
                           f"tạo {x['created_at'][:10]} · {consent}</span>", unsafe_allow_html=True)
                if x["is_admin"]:
                    continue
                if x["is_locked"]:
                    if b.button("Mở khóa", icon=":material/lock_open:", key=f"unl{x['id']}", width="stretch"):
                        admin_tool(db.set_locked, x["id"], False)
                elif b.button("Khóa", icon=":material/lock:", key=f"lck{x['id']}", width="stretch", type="primary"):
                    ss.confirm_lock = x["id"]
                if ss.get("confirm_lock") == x["id"]:
                    st.warning(f"Khóa tài khoản **{esc(x['full_name'])}**? Người này sẽ bị đăng xuất ngay, "
                               "không đăng nhập được và mọi tin đăng bị ẩn.")
                    y, n = st.columns(2)
                    if y.button("Xác nhận khóa", key=f"cf{x['id']}", type="primary", width="stretch"):
                        ss.confirm_lock = None
                        admin_tool(db.set_locked, x["id"], True)
                    if n.button("Hủy", key=f"cn{x['id']}", width="stretch"):
                        ss.confirm_lock = None
                        st.rerun()
    with t2:
        kw2 = st.text_input("Tìm tin", placeholder="🔍  Tiêu đề, tên hoặc mã số học sinh người đăng...", key="adm_p_kw",
                            label_visibility="collapsed")
        status_vi = {"open": "đang đăng", "closed": "đã giao dịch", "removed": "🚫 đã gỡ"}
        for x in db.admin_list_posts(kw2.strip()):
            with st.container(border=True):
                a, b, c = st.columns([4, 1, 1.2], vertical_alignment="center")
                a.markdown(f"**{esc(x['title'])}** · {CAT[x['category']]['vi']} · {status_vi.get(x['status'], x['status'])}  \n"
                           f"<span style='color:{MUTED};font-size:13.5px'>{esc(x['full_name'])} · MSHS {esc(x['student_id'] or '—')}"
                           f" · {x['created_at'][:10]}</span>", unsafe_allow_html=True)
                if b.button("Xem", key=f"av{x['id']}", width="stretch"):
                    go("detail", post_id=x["id"])
                if x["status"] == "removed":
                    if c.button("Khôi phục", icon=":material/restore:", key=f"ar{x['id']}", width="stretch"):
                        admin_tool(db.admin_remove_post, x["id"], False)
                elif c.button("Gỡ tin", icon=":material/block:", key=f"ad{x['id']}", width="stretch", type="primary"):
                    admin_tool(db.admin_remove_post, x["id"], True)


def page_settings():
    u = db.get_user(ss.user["id"])
    if st.button("← Hồ sơ của tôi", type="tertiary"):
        go("profile", profile_id=u["id"])
    _, mid, _ = st.columns([1, 2.2, 1])
    with mid, st.container(key="setbox"):
        st.markdown('<h2 style="font-weight:800;margin:0 0 2px;font-size:1.9rem">Chỉnh sửa hồ sơ</h2>'
                    f'<div style="color:{MUTED};margin-bottom:8px">Cập nhật thông tin để bạn cùng trường dễ liên hệ.</div>',
                    unsafe_allow_html=True)
        if ss.get("flash"):
            st.success(ss.flash)
            ss.flash = None
        t1, t_av, t2 = st.tabs(["Thông tin cá nhân", "Ảnh đại diện", "Đổi mật khẩu"])
        with t_av:
            st.markdown('<div class="se-avhint">Chạm vào ảnh để <b>xem</b> hoặc <b>chọn ảnh đại diện mới</b>.<br/>'
                        'Bạn có thể kéo để di chuyển và chụm 2 ngón để phóng to trước khi lưu.</div>', unsafe_allow_html=True)
            with st.container(key="avtab"):
                avatar_widget(u, 132, "sav")
            st.markdown(f'<div class="se-avnote">{"Đang dùng ảnh bạn tải lên." if u.get("avatar") else "Đang dùng ảnh mặc định (chữ cái đầu của tên)."}</div>',
                        unsafe_allow_html=True)
        with t1, st.form("profile_form", border=False):
            st.text_input("Mã số học sinh", value=u.get("student_id") or "—", disabled=True,
                          help="Mã số học sinh dùng để đăng nhập nên không thể thay đổi. "
                               "Nếu đăng ký nhầm, hãy liên hệ ban quản trị School Exchange.")
            st.caption("🔒 Mã số học sinh không thể thay đổi.")
            full_name = st.text_input("Họ và tên *", value=u["full_name"])
            c1, c2 = st.columns(2)
            class_name = c1.text_input("Lớp *", value=u.get("class_name") or "")
            phone = c2.text_input("SĐT / Zalo", value=u.get("phone") or "", placeholder="Không bắt buộc")
            if st.form_submit_button("Lưu thay đổi", type="primary", width="stretch"):
                ok, msg = W.update_profile(u["id"], full_name, class_name, phone)
                if ok:
                    ss.user = db.get_user(u["id"])
                    ss.flash = msg
                    st.rerun()
                st.error(msg)
        with t2, st.form("password_form", clear_on_submit=True, border=False):
            old = st.text_input("Mật khẩu hiện tại *", type="password", autocomplete="current-password")
            new = st.text_input("Mật khẩu mới * (≥ 6 ký tự)", type="password", autocomplete="new-password")
            new2 = st.text_input("Nhập lại mật khẩu mới *", type="password", autocomplete="new-password")
            if st.form_submit_button("Đổi mật khẩu", type="primary", width="stretch"):
                if new != new2:
                    st.error("Hai lần nhập mật khẩu mới không khớp.")
                else:
                    ok, msg = W.change_password(u["id"], old, new, ss.token)
                    if ok:
                        ss.flash = msg
                        st.rerun()
                    st.error(msg)


# ====================================================================== ĐĂNG TIN
def _fill_edit_form(p):
    """Mở trang Sửa tin: điền sẵn nội dung cũ của tin vào các ô (chỉ làm 1 lần)."""
    if ss.get("nf_loaded") == p["id"]:
        return
    ss.nf_loaded = p["id"]
    ss.nf_sub = p["subtype"]
    ss.nf_title = p["title"] or ""
    ss.nf_want = p.get("want_item") or ""
    ss.nf_item = p["item_type"] if p["item_type"] in db.ITEM_TYPES else db.ITEM_TYPES[0]
    ss.nf_grade = p["grade"] if p["grade"] in db.GRADES else db.GRADES[0]
    ss.nf_cond = p["condition"] if p["condition"] in db.CONDITIONS else db.CONDITIONS[0]
    ss.nf_price = f'{p["price"]:,}'.replace(",", ".") if p["price"] else ""
    ss.nf_neg = p["category"] in ("buy_sell", "rent") and not p["price"]
    ss.nf_unit = p.get("rent_unit") or "ngày"
    ss.nf_loc = p["location"] or ""
    ss.nf_desc = p["description"] or ""


def page_new(edit=False):
    p = None
    if edit:                                          # Sửa tin: chỉ người đăng sửa được, tin chưa bị gỡ
        p = Q.get_post(ss.post_id)
        if not p or not ss.user or p["user_id"] != ss.user["id"] or p["status"] == "removed":
            st.warning("Bạn không thể sửa tin này.")
            return
        _fill_edit_form(p)
    _, mid, _ = st.columns([1, 2.4, 1])
    with mid, st.container(key="newbox"):
        st.markdown('<h2 style="font-weight:800;margin:0 0 2px;font-size:2rem">' + ("Sửa tin" if edit else "Đăng tin mới") + '</h2>'
                    '<div class="se-hand" style="color:#5E646E;font-size:17px;margin-bottom:10px">'
                    + ("cập nhật thông tin mới cho món đồ của bạn" if edit else "chỉ mất 1 phút thôi!") + '</div>',
                    unsafe_allow_html=True)
        if edit:                                      # sửa tin: giữ nguyên mục, chỉ hiện để biết
            cat = p["category"]
            st.pills("1. Mục", [cat], default=cat, format_func=lambda k: CAT[k]["vi"], key="edit_cat", disabled=True)
        else:
            cat = st.pills("1. Bạn muốn làm gì?", list(CAT.keys()), default=ss.get("cat") or "buy_sell",
                           format_func=lambda k: CAT[k]["vi"], key="new_cat", required=True,
                           on_change=lambda: ss.update(nf_errs={})) or "buy_sell"
        errs = ss.get("nf_errs") or {}

        def ferr(k):                                  # chữ đỏ ngay dưới ô bị thiếu
            if k in errs:
                st.markdown(f'<div class="se-ferr">⚠ {errs[k]}</div>', unsafe_allow_html=True)
        if errs:
            st.markdown("<style>" + "".join(
                f'.st-key-nf_{k} [data-baseweb="input"],.st-key-nf_{k} [data-baseweb="textarea"]'
                f'{{border-color:#D92D20!important;box-shadow:0 0 0 2px rgba(217,45,32,.15)!important}}' for k in errs)
                + "</style>", unsafe_allow_html=True)
        subs = db.SUBTYPES[cat]

        # clear_on_submit=False: ghi thiếu 1 ô thì các ô khác vẫn giữ nguyên nội dung đã nhập
        with st.form("new_post", clear_on_submit=False, border=False):
            photo = st.file_uploader("2. Đổi ảnh khác (để trống nếu giữ ảnh cũ)" if edit else
                                     "2. Ảnh món đồ (nên có, tin có ảnh được chú ý hơn nhiều)", type=["jpg", "jpeg", "png", "webp"])
            subtype = st.radio("3. Loại tin", list(subs.keys()), format_func=lambda k: subs[k], horizontal=True, key="nf_sub")
            title = st.text_input("Tiêu đề *", placeholder="VD: Máy tính Casio fx-580VN X còn mới 90%"
                                  if cat != "exchange" else "Món bạn đang có, VD: Sách Địa lí 11", key="nf_title")
            ferr("title")
            want_item = None
            if cat == "exchange":
                want_item = st.text_input("Bạn muốn đổi lấy món gì? *", placeholder="VD: Sách Lịch sử 11", key="nf_want")
                ferr("want")
            c1, c2, c3 = st.columns(3)
            item_type = c1.selectbox("Loại đồ", db.ITEM_TYPES, key="nf_item")
            grade = c2.selectbox("Khối lớp", db.GRADES, key="nf_grade")
            condition = c3.selectbox("Tình trạng", db.CONDITIONS, disabled=cat == "lost_found", key="nf_cond")

            price_text, negotiable, rent_unit = "", False, None
            if cat in ("buy_sell", "rent"):
                c1, c2 = st.columns([2, 1], vertical_alignment="bottom")
                label = "Giá bán (đ) *" if cat == "buy_sell" else "Giá thuê (đ) *"
                price_text = c1.text_input(label, placeholder="VD: 150000 hoặc 150k", key="nf_price")
                if cat == "rent":
                    rent_unit = c2.selectbox("Tính theo", ["ngày", "tuần", "tháng"], key="nf_unit")
                ferr("price")
                negotiable = st.checkbox("Giá thỏa thuận (không ghi giá cụ thể)", key="nf_neg")

            location = st.text_input("Địa điểm" + (" mất / nhặt được *" if cat == "lost_found" else " bàn giao"),
                                     placeholder="VD: Phòng 203 nhà A, thư viện, căng-tin...", key="nf_loc")
            ferr("loc")
            description = st.text_area("Mô tả", placeholder="Đặc điểm nhận dạng, tình trạng, giờ có thể gặp...", key="nf_desc")

            if st.form_submit_button("Lưu thay đổi" if edit else "Đăng tin", type="primary", width="stretch"):
                price = 0
                if cat in ("buy_sell", "rent") and not negotiable:
                    price = parse_price(price_text)
                bad = {}                              # thứ tự = thứ tự các ô trên màn hình
                if not title.strip():
                    bad["title"] = "Bạn chưa nhập tiêu đề."
                if cat == "exchange" and not (want_item or "").strip():
                    bad["want"] = "Bạn chưa nhập món muốn đổi lấy."
                if cat in ("buy_sell", "rent") and not negotiable and not price:
                    bad["price"] = ("Giá chưa đúng, hãy nhập số (VD: 150000 hoặc 150k)" if price_text.strip()
                                    else "Bạn chưa nhập giá") + ", hoặc tick “Giá thỏa thuận”."
                if cat == "lost_found" and not location.strip():
                    bad["loc"] = "Bạn chưa nhập địa điểm mất / nhặt được."
                if bad:
                    ss.nf_errs = bad
                    ss.scroll_to = (f"err{ss.get('nf_n', 0) + 1}", f".st-key-nf_{next(iter(bad))}")
                    ss.nf_n = ss.get("nf_n", 0) + 1
                    st.rerun()
                else:
                    ss.nf_errs = {}
                    img = compress_image(photo) if photo else None
                    if edit:
                        W.update_post(p["id"], ss.user["id"], subtype, title, description, item_type, grade,
                                      "" if cat == "lost_found" else condition, price, rent_unit, want_item,
                                      location, img, thumb=make_thumb(img) if img else None)
                        go("detail", post_id=p["id"])
                    pid = W.create_post(ss.user["id"], cat, subtype, title, description, item_type, grade,
                                        "" if cat == "lost_found" else condition, price, rent_unit, want_item,
                                        location, img, thumb=make_thumb(img) if img else None)
                    go("detail", post_id=pid)


# ====================================================================== TIN NHẮN
def open_chat(other_id, post_id):
    ss.chat = (other_id, post_id)


def mark_chat_read(other_id, post_id):
    db.mark_read(ss.user["id"], other_id, post_id)
    for name in ("conversations", "thread", "unread_count", "unread_summary"):
        getattr(Q, name).clear()


def page_inbox():
    section("Tin nhắn", "trò chuyện để hẹn gặp ở trường")
    inbox_body()


@st.fragment(run_every=8)
def inbox_body():
    """Cả khung Tin nhắn là 1 vùng cập nhật riêng: bấm đổi cuộc trò chuyện chỉ tải lại vùng này (nhanh),
    và tự làm mới mỗi 8 giây để tin của người kia tự hiện ra."""
    uid = ss.user["id"]
    convs = Q.conversations(uid)
    if not convs:
        st.markdown('<div class="se-empty"><b>Chưa có cuộc trò chuyện nào</b>Mở một tin bạn quan tâm và bấm “Nhắn tin cho người đăng”.</div>',
                    unsafe_allow_html=True)
        return
    keys = [(c["other_id"], c["post_id"]) for c in convs]
    if ss.chat not in keys:
        ss.chat = keys[0]
    other_id, post_id = ss.chat
    cur = next(c for c in convs if (c["other_id"], c["post_id"]) == ss.chat)
    if cur["unread"]:                                   # chỉ đánh dấu khi thật sự có tin chưa đọc
        mark_chat_read(other_id, post_id)
        convs = Q.conversations(uid)
    st.markdown(badge_css(Q.unread_count(uid)), unsafe_allow_html=True)

    left, right = st.columns([1, 2.2], gap="medium")
    with left:
        for c in convs:
            dot = f"  ●{c['unread']}" if c["unread"] else ""
            active = (c["other_id"], c["post_id"]) == ss.chat
            st.button(f"**{c['other_name']}**{dot}  \n{c['post_title'][:34]}", key=f"conv_{c['post_id']}_{c['other_id']}",
                      width="stretch", type="primary" if active else "secondary",
                      on_click=open_chat, args=(c["other_id"], c["post_id"]))
    with right, st.container(key="inboxbox"):
        other, post = Q.get_user(other_id), Q.get_post(post_id)
        h1, h2 = st.columns([4, 1], vertical_alignment="center")
        h1.markdown(f'<div class="se-sellerrow">{avatar(other["full_name"], 40, other.get("avatar"))}<div><b>{esc(other["full_name"])}</b>'
                    f'<small>về tin: {esc(post["title"]) if post else "(tin đã xóa)"}</small></div></div>', unsafe_allow_html=True)
        if post and h2.button("Xem tin", key="see_post"):
            go("detail", post_id=post_id)
        with st.container(height=420, border=False):
            for m in Q.thread(uid, other_id, post_id):
                mine = m["sender_id"] == uid
                with st.chat_message("user" if mine else "assistant", avatar="🙂" if mine else "👤"):
                    st.write(m["content"])
                    st.caption(ago(m["created_at"]))
        reply = st.chat_input("Nhập tin nhắn...", key="chat_reply")
        if reply:
            W.send_message(post_id, uid, other_id, reply)
            st.rerun(scope="fragment")


# ====================================================================== ĐIỀU HƯỚNG
PAGES = {"home": page_home, "cat": page_category, "search": page_search, "detail": page_detail,
         "profile": page_profile, "settings": page_settings, "new": page_new, "inbox": page_inbox,
         "policy": page_policy, "admin": page_admin, "edit": lambda: page_new(edit=True)}

if ss.user:                         # tài khoản vừa bị quản trị viên khóa → đăng xuất ngay
    _me = Q.get_user(ss.user["id"])
    if not _me or _me.get("is_locked"):
        ss.user, ss.token, ss.logged_out = None, None, True
        ss.cookie_op = ("clear", None)
        st.error(f"Tài khoản của bạn đã bị khóa do vi phạm quy định. Liên hệ {CONTACT} để được hỗ trợ.")
apply_url()
if ss.page == "login":              # chỉ hiện trang đăng nhập khi khách bấm thao tác cần tài khoản
    page_landing()
    flush_cookie()
    st.stop()

if ss.get("toast"):
    st.toast(ss.toast, icon="✅")
    ss.toast = None
header()
if ss.user and not (Q.get_user(ss.user["id"]) or {}).get("consent_at") and ss.page != "policy":
    with st.container(border=True, key="consentbox"):   # tài khoản tạo trước khi có Chính sách dữ liệu
        st.markdown("**📄 SCHOOL EXCHANGE vừa bổ sung Chính sách dữ liệu.** Vui lòng đọc và xác nhận đồng ý để tiếp tục sử dụng.")
        with st.expander("Đọc Chính sách dữ liệu"):
            st.markdown(POLICY_MD)
        if st.button("Tôi đã đọc và đồng ý (nếu chưa đủ 16 tuổi: cha mẹ / người giám hộ đã biết và đồng ý)",
                     type="primary", key="consent_ok"):
            db.set_consent(ss.user["id"]); Q.get_user.clear(); st.rerun()
if ss.user and ss.page != "inbox":   # trang Tin nhắn tự cập nhật chấm đỏ (trong inbox_body)
    message_watch()
PAGES.get(ss.page, page_home)()
mobile_nav()
scroller()
flush_cookie()
st.markdown(f'<div style="text-align:center;color:{MUTED};font-size:13px;margin-top:56px" class="se-hand">'
            f'School Exchange · kết nối để chia sẻ, tái sử dụng để phát triển bền vững ✏️</div>', unsafe_allow_html=True)
_, fcol, _ = st.columns([1, 1, 1])
if fcol.button("Chính sách dữ liệu", type="tertiary", width="stretch", key="foot_policy"):
    go("policy")
