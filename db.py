"""
db.py — Tầng dữ liệu của SCHOOL EXCHANGE.
Mọi thao tác đọc/ghi CSDL đều nằm ở file này; app.py chỉ gọi các hàm bên dưới.

Hai chế độ, tự chọn:
  • Có DATABASE_URL (trong Secrets của Streamlit hoặc biến môi trường) → PostgreSQL / Supabase
    — dữ liệu lưu lâu dài, dùng khi đưa web lên mạng.
  • Không có → SQLite (file school_exchange.db) — dùng khi chạy thử trên máy và trong notebook.
"""
import hashlib
import os
import secrets
import sqlite3
import threading
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "school_exchange.db")


def _database_url():
    url = os.environ.get("DATABASE_URL", "").strip()
    if url:
        return url
    try:  # chỉ đọc Secrets khi chạy bằng "streamlit run" (notebook luôn dùng SQLite)
        from streamlit import runtime
        if runtime.exists():
            import streamlit as st
            return str(st.secrets.get("DATABASE_URL", "")).strip()
    except Exception:
        pass
    return ""


DATABASE_URL = _database_url()
USE_PG = DATABASE_URL.startswith(("postgres://", "postgresql://"))

# 5 chức năng chính
CATEGORIES = {
    "lost_found": "🔎 Lost & Found – Tìm đồ thất lạc",
    "buy_sell":   "💰 Buy & Sell – Mua bán",
    "exchange":   "🔄 Exchange – Trao đổi",
    "rent":       "📅 Rent – Cho thuê",
    "free":       "🎁 Free Giving – Cho tặng",
}

# Loại tin trong từng chức năng
SUBTYPES = {
    "lost_found": {"lost": "Mất đồ", "found": "Nhặt được"},
    "buy_sell":   {"sell": "Cần bán", "buy": "Cần mua"},
    "exchange":   {"offer": "Muốn đổi"},
    "rent":       {"offer": "Cho thuê", "need": "Cần thuê"},
    "free":       {"offer": "Cho tặng", "need": "Cần xin"},
}

ITEM_TYPES = ["Sách giáo khoa", "Sách tham khảo", "Tài liệu / Đề thi", "Máy tính cầm tay",
              "Dụng cụ học tập", "Dụng cụ thực hành", "Đồng phục", "Khác"]
CONDITIONS = ["Mới", "Như mới", "Đã dùng – còn tốt", "Cũ"]
GRADES = ["Không áp dụng", "Lớp 10", "Lớp 11", "Lớp 12"]


# ---------------------------------------------------------------- kết nối
_pg_conn = None
_pg_lock = threading.Lock()


class _Result:
    """Kết quả truy vấn đã đọc sẵn — dùng như cursor của sqlite3."""
    def __init__(self, rows):
        self.rows = rows

    def fetchone(self):
        return self.rows[0] if self.rows else None

    def fetchall(self):
        return self.rows

    def __iter__(self):
        return iter(self.rows)


class _PGConn:
    """Bọc PostgreSQL để dùng y như sqlite3: dấu ?, with get_conn() as conn, conn.execute(...)."""
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, args=()):
        global _pg_conn
        import psycopg
        from psycopg.rows import dict_row
        sql = sql.replace("?", "%s").replace(" LIKE ", " ILIKE ")   # ILIKE: tìm không phân biệt hoa/thường
        with _pg_lock:
            for attempt in (1, 2):
                try:
                    if _pg_conn is None or _pg_conn.closed or _pg_conn.broken:
                        _pg_conn = psycopg.connect(DATABASE_URL, autocommit=True, row_factory=dict_row,
                                                   prepare_threshold=None, connect_timeout=15)
                    cur = _pg_conn.execute(sql, args)
                    return _Result(cur.fetchall() if cur.description else [])
                except psycopg.OperationalError:
                    _pg_conn = None          # mất kết nối (máy chủ ngắt khi rảnh) → nối lại 1 lần
                    if attempt == 2:
                        raise


def get_conn():
    if USE_PG:
        return _PGConn()
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row          # truy cập cột theo tên: row["title"]
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


PG_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id BIGSERIAL PRIMARY KEY, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL,
    full_name TEXT NOT NULL, class_name TEXT, phone TEXT, is_admin INTEGER DEFAULT 0,
    created_at TEXT NOT NULL, student_id TEXT);
CREATE TABLE IF NOT EXISTS posts (
    id BIGSERIAL PRIMARY KEY, user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category TEXT NOT NULL, subtype TEXT NOT NULL, title TEXT NOT NULL, description TEXT,
    item_type TEXT, grade TEXT, condition TEXT, price BIGINT DEFAULT 0, rent_unit TEXT,
    want_item TEXT, location TEXT, image BYTEA, status TEXT DEFAULT 'open',
    featured INTEGER DEFAULT 0, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS messages (
    id BIGSERIAL PRIMARY KEY, post_id BIGINT REFERENCES posts(id) ON DELETE CASCADE,
    sender_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    receiver_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    content TEXT NOT NULL, is_read INTEGER DEFAULT 0, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS favorites (
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    post_id BIGINT NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL, PRIMARY KEY (user_id, post_id));
CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY, user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL);
ALTER TABLE users ADD COLUMN IF NOT EXISTS student_id TEXT;
ALTER TABLE posts ADD COLUMN IF NOT EXISTS thumb BYTEA;
ALTER TABLE users ADD COLUMN IF NOT EXISTS avatar BYTEA;
ALTER TABLE users ADD COLUMN IF NOT EXISTS avatar_lg BYTEA;
ALTER TABLE posts ADD COLUMN IF NOT EXISTS views INTEGER DEFAULT 0;
ALTER TABLE users ADD COLUMN IF NOT EXISTS is_locked INTEGER DEFAULT 0;
ALTER TABLE users ADD COLUMN IF NOT EXISTS consent_at TEXT;
ALTER TABLE posts ADD COLUMN IF NOT EXISTS updated_at TEXT;
CREATE TABLE IF NOT EXISTS likes (
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    post_id BIGINT NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL, PRIMARY KEY (user_id, post_id));
CREATE INDEX IF NOT EXISTS idx_posts_cat ON posts(category, status);
CREATE INDEX IF NOT EXISTS idx_msg_recv ON messages(receiver_id, is_read);
CREATE UNIQUE INDEX IF NOT EXISTS idx_users_sid ON users(student_id) WHERE student_id IS NOT NULL AND student_id <> '';
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE posts ENABLE ROW LEVEL SECURITY;
ALTER TABLE messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE favorites ENABLE ROW LEVEL SECURITY;
ALTER TABLE likes ENABLE ROW LEVEL SECURITY;
ALTER TABLE sessions ENABLE ROW LEVEL SECURITY
"""
# ROW LEVEL SECURITY: chặn truy cập bảng qua API công khai của Supabase.
# App vẫn đọc/ghi bình thường vì kết nối bằng tài khoản chủ CSDL.


def init_db():
    """Tạo các bảng nếu chưa có: users, posts, messages, favorites, sessions."""
    if USE_PG:
        with get_conn() as conn:
            for stmt in PG_SCHEMA.split(";"):
                if stmt.strip():
                    conn.execute(stmt)
        return
    with get_conn() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            username      TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name     TEXT NOT NULL,
            class_name    TEXT,
            phone         TEXT,
            is_admin      INTEGER DEFAULT 0,
            created_at    TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS posts (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            category     TEXT NOT NULL,      -- lost_found | buy_sell | exchange | rent | free
            subtype      TEXT NOT NULL,      -- lost/found, sell/buy, offer/need
            title        TEXT NOT NULL,
            description  TEXT,
            item_type    TEXT,
            grade        TEXT,
            condition    TEXT,
            price        INTEGER DEFAULT 0,  -- giá bán / giá thuê (VNĐ)
            rent_unit    TEXT,               -- ngày / tuần / tháng (chỉ cho Rent)
            want_item    TEXT,               -- món muốn đổi lấy (chỉ cho Exchange)
            location     TEXT,               -- nơi mất/nhặt/bàn giao
            image        BLOB,
            status       TEXT DEFAULT 'open',-- open | closed
            featured     INTEGER DEFAULT 0,  -- tin nổi bật (giai đoạn 2)
            created_at   TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS messages (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id     INTEGER REFERENCES posts(id) ON DELETE CASCADE,
            sender_id   INTEGER NOT NULL REFERENCES users(id),
            receiver_id INTEGER NOT NULL REFERENCES users(id),
            content     TEXT NOT NULL,
            is_read     INTEGER DEFAULT 0,
            created_at  TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS favorites (
            user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            post_id    INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
            created_at TEXT NOT NULL,
            PRIMARY KEY (user_id, post_id)
        );
        CREATE TABLE IF NOT EXISTS sessions (
            token      TEXT PRIMARY KEY,
            user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_posts_cat ON posts(category, status);
        CREATE INDEX IF NOT EXISTS idx_msg_recv ON messages(receiver_id, is_read);
        """)
        # Nâng cấp CSDL cũ: thêm cột mã số học sinh nếu chưa có
        cols = [r["name"] for r in conn.execute("PRAGMA table_info(users)")]
        if "student_id" not in cols:
            conn.execute("ALTER TABLE users ADD COLUMN student_id TEXT")
        if "thumb" not in [r["name"] for r in conn.execute("PRAGMA table_info(posts)")]:
            conn.execute("ALTER TABLE posts ADD COLUMN thumb BLOB")      # ảnh thu nhỏ cho thẻ tin
        ucols = [r["name"] for r in conn.execute("PRAGMA table_info(users)")]
        if "avatar" not in ucols:
            conn.execute("ALTER TABLE users ADD COLUMN avatar BLOB")     # ảnh đại diện nhỏ (thẻ tin, danh sách)
        if "avatar_lg" not in ucols:
            conn.execute("ALTER TABLE users ADD COLUMN avatar_lg BLOB")  # ảnh đại diện lớn (khi bấm "Xem ảnh đại diện")
        ucols = [r["name"] for r in conn.execute("PRAGMA table_info(users)")]
        if "is_locked" not in ucols:
            conn.execute("ALTER TABLE users ADD COLUMN is_locked INTEGER DEFAULT 0")   # tài khoản bị khóa
        if "consent_at" not in ucols:
            conn.execute("ALTER TABLE users ADD COLUMN consent_at TEXT")              # lúc đồng ý chính sách dữ liệu
        pcols = [r["name"] for r in conn.execute("PRAGMA table_info(posts)")]
        if "views" not in pcols:
            conn.execute("ALTER TABLE posts ADD COLUMN views INTEGER DEFAULT 0")   # lượt xem tin
        if "updated_at" not in pcols:
            conn.execute("ALTER TABLE posts ADD COLUMN updated_at TEXT")           # lần sửa tin gần nhất
        conn.execute("""CREATE TABLE IF NOT EXISTS likes (
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
            created_at TEXT NOT NULL, PRIMARY KEY (user_id, post_id))""")             # lượt tim (♥)
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_users_sid ON users(student_id)"
                     " WHERE student_id IS NOT NULL AND student_id <> ''")


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


# ---------------------------------------------------------------- tài khoản
def _hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 200_000).hex()
    return f"{salt}${h}"


def _check_password(password, stored):
    salt, _ = stored.split("$", 1)
    return secrets.compare_digest(_hash_password(password, salt), stored)


def create_user(username, password, full_name, class_name="", phone="", student_id="", consent=False):
    """Trả về (True, id) nếu thành công, (False, lý do) nếu lỗi.
    Đăng nhập bằng mã số học sinh; nếu không truyền username thì username = mã số học sinh."""
    student_id = student_id.strip().upper()
    if not (4 <= len(student_id) <= 20) or not student_id.replace("-", "").isalnum():
        return False, "Mã số học sinh gồm 4–20 ký tự chữ hoặc số."
    if len(password) < 6:
        return False, "Mật khẩu cần ít nhất 6 ký tự."
    username = (username or student_id).strip().lower()
    with get_conn() as conn:
        if conn.execute("SELECT 1 FROM users WHERE student_id=?", (student_id,)).fetchone():
            return False, "Mã số học sinh này đã được đăng ký."
        if conn.execute("SELECT 1 FROM users WHERE username=?", (username,)).fetchone():
            return False, "Tài khoản này đã tồn tại."
        cur = conn.execute(
            "INSERT INTO users (username, password_hash, full_name, class_name, phone, student_id, created_at, consent_at)"
            " VALUES (?,?,?,?,?,?,?,?) RETURNING id",
            (username, _hash_password(password), full_name.strip(), class_name.strip(),
             phone.strip(), student_id, _now(), _now() if consent else None))
        return True, cur.fetchone()["id"]


def login(username, password):
    """Đăng nhập bằng mã số học sinh (tài khoản cũ vẫn dùng được tên đăng nhập)."""
    key = username.strip()
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE username=? OR student_id=?",
                           (key.lower(), key.upper())).fetchone()
    if row and _check_password(password, row["password_hash"]):
        return dict(row)
    return None


def get_user(user_id):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    return dict(row) if row else None


def update_profile(user_id, full_name, class_name, phone):
    """Sửa họ tên, lớp, SĐT. Mã số học sinh KHÔNG được sửa."""
    full_name, class_name, phone = full_name.strip(), class_name.strip(), phone.strip()
    if len(full_name) < 2:
        return False, "Họ tên quá ngắn."
    if not class_name:
        return False, "Vui lòng nhập lớp."
    if phone and not phone.replace(" ", "").replace(".", "").replace("+", "").isdigit():
        return False, "Số điện thoại chỉ gồm chữ số."
    with get_conn() as conn:
        conn.execute("UPDATE users SET full_name=?, class_name=?, phone=? WHERE id=?",
                     (full_name, class_name, phone, user_id))
    return True, "Đã lưu thông tin."


def set_avatar(user_id, image_bytes, large_bytes=None):
    """Lưu ảnh đại diện: bản nhỏ (thẻ tin, danh sách) + bản lớn (xem ảnh).
    Truyền None để quay lại avatar chữ cái mặc định."""
    with get_conn() as conn:
        conn.execute("UPDATE users SET avatar=?, avatar_lg=? WHERE id=?", (image_bytes, large_bytes, user_id))


def change_password(user_id, old_password, new_password, keep_token=None):
    """Đổi mật khẩu: phải đúng mật khẩu cũ. Đăng xuất mọi thiết bị khác (giữ phiên hiện tại)."""
    if len(new_password) < 6:
        return False, "Mật khẩu mới cần ít nhất 6 ký tự."
    with get_conn() as conn:
        row = conn.execute("SELECT password_hash FROM users WHERE id=?", (user_id,)).fetchone()
        if not row or not _check_password(old_password, row["password_hash"]):
            return False, "Mật khẩu hiện tại không đúng."
        if _check_password(new_password, row["password_hash"]):
            return False, "Mật khẩu mới phải khác mật khẩu cũ."
        conn.execute("UPDATE users SET password_hash=? WHERE id=?", (_hash_password(new_password), user_id))
        conn.execute("DELETE FROM sessions WHERE user_id=? AND token<>?", (user_id, keep_token or ""))
    return True, "Đã đổi mật khẩu. Các thiết bị khác đã được đăng xuất."


# ---------------------------------------------------------------- tin đăng
def create_post(user_id, category, subtype, title, description="", item_type="",
                grade="", condition="", price=0, rent_unit=None, want_item=None,
                location="", image=None, thumb=None):
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO posts (user_id, category, subtype, title, description, item_type,
               grade, condition, price, rent_unit, want_item, location, image, thumb, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) RETURNING id""",
            (user_id, category, subtype, title.strip(), description.strip(), item_type, grade,
             condition, int(price or 0), rent_unit, want_item, location.strip(), image, thumb, _now()))
        return cur.fetchone()["id"]


def update_post(post_id, user_id, subtype, title, description="", item_type="", grade="", condition="",
                price=0, rent_unit=None, want_item=None, location="", image=None, thumb=None):
    """Người đăng sửa tin của mình (không sửa được tin đã bị quản trị viên gỡ).
    image=None: giữ nguyên ảnh cũ."""
    with get_conn() as conn:
        conn.execute(
            """UPDATE posts SET subtype=?, title=?, description=?, item_type=?, grade=?, condition=?, price=?,
               rent_unit=?, want_item=?, location=?, updated_at=? WHERE id=? AND user_id=? AND status<>'removed'""",
            (subtype, title.strip(), description.strip(), item_type, grade, condition, int(price or 0),
             rent_unit, want_item, location.strip(), _now(), post_id, user_id))
        if image is not None:
            conn.execute("UPDATE posts SET image=?, thumb=? WHERE id=? AND user_id=? AND status<>'removed'",
                         (image, thumb, post_id, user_id))


# Cột dùng cho danh sách tin: lấy ảnh thu nhỏ (thumb), KHÔNG lấy ảnh gốc (image) cho nhẹ
LIST_COLS = """p.id, p.user_id, p.category, p.subtype, p.title, p.description, p.item_type, p.grade,
    p.condition, p.price, p.rent_unit, p.want_item, p.location, p.status, p.featured, p.created_at,
    p.thumb, (p.image IS NOT NULL) AS has_image, COALESCE(p.views, 0) AS views"""


def list_posts(category=None, subtype=None, keyword="", item_type=None, grade=None,
               max_price=None, status="open", user_id=None, order="new"):
    """Tìm kiếm có lọc. Tin nổi bật luôn lên đầu, sau đó là tin mới nhất.
    order="views": tin nhiều lượt xem lên đầu (bảng tin cho khách)."""
    sql = f"""SELECT {LIST_COLS}, u.full_name, u.class_name, u.avatar FROM posts p
             JOIN users u ON u.id = p.user_id WHERE COALESCE(u.is_locked, 0)=0"""
    args = []
    if category:
        sql += " AND p.category=?"; args.append(category)
    if subtype:
        sql += " AND p.subtype=?"; args.append(subtype)
    if status:
        sql += " AND p.status=?"; args.append(status)
    if user_id:
        sql += " AND p.user_id=?"; args.append(user_id)
    if item_type:
        sql += " AND p.item_type=?"; args.append(item_type)
    if grade:
        sql += " AND p.grade=?"; args.append(grade)
    if max_price:
        sql += " AND p.price<=?"; args.append(int(max_price))
    for word in keyword.split():
        sql += " AND (p.title LIKE ? OR p.description LIKE ? OR p.want_item LIKE ?)"
        args += [f"%{word}%"] * 3
    sql += (" ORDER BY COALESCE(p.views, 0) DESC, p.id DESC" if order == "views"
            else " ORDER BY p.featured DESC, p.id DESC")
    with get_conn() as conn:
        return [dict(r) for r in conn.execute(sql, args).fetchall()]


def get_post(post_id):
    with get_conn() as conn:
        row = conn.execute("""SELECT p.*, (p.image IS NOT NULL) AS has_image, u.full_name, u.class_name, u.phone, u.avatar,
                              COALESCE(u.is_locked, 0) AS owner_locked FROM posts p
                              JOIN users u ON u.id=p.user_id WHERE p.id=?""", (post_id,)).fetchone()
    return dict(row) if row else None


def get_image(post_id):
    """Ảnh gốc của 1 tin (chỉ dùng khi cần tạo ảnh thu nhỏ cho tin cũ)."""
    with get_conn() as conn:
        row = conn.execute("SELECT image FROM posts WHERE id=?", (post_id,)).fetchone()
    return bytes(row["image"]) if row and row["image"] else None


def set_thumb(post_id, thumb):
    with get_conn() as conn:
        conn.execute("UPDATE posts SET thumb=? WHERE id=?", (thumb, post_id))


def set_post_status(post_id, user_id, status):
    with get_conn() as conn:
        conn.execute("UPDATE posts SET status=? WHERE id=? AND user_id=? AND status<>'removed'",   # tin bị gỡ: chỉ quản trị viên mở lại
                     (status, post_id, user_id))


def delete_post(post_id, user_id):
    with get_conn() as conn:
        conn.execute("DELETE FROM posts WHERE id=? AND user_id=?", (post_id, user_id))


def count_by_category():
    with get_conn() as conn:
        rows = conn.execute("SELECT category, COUNT(*) n FROM posts WHERE status='open'"
                            " GROUP BY category").fetchall()
    return {r["category"]: r["n"] for r in rows}


# ---------------------------------------------------------------- gợi ý ghép cặp
_STOP = {"của", "và", "cho", "một", "các", "những", "bị", "đã", "tại", "ở", "với", "muốn",
         "cần", "lớp", "sách", "the", "a"}


def _words(text):
    return {w for w in (text or "").lower().replace(",", " ").split() if len(w) > 1 and w not in _STOP}


def suggest_matches(post, limit=5):
    """
    Lost & Found: tin 'mất' ↔ tin 'nhặt được' có từ khóa giống nhau.
    Exchange: món A muốn đổi lấy khớp với món B đang có, và ngược lại.
    Buy & Sell / Rent / Free: tin 'cần' ↔ tin 'có' cùng chức năng.
    """
    opposite = {"lost": "found", "found": "lost", "sell": "buy", "buy": "sell",
                "offer": "need", "need": "offer"}
    cat = post["category"]
    if cat == "exchange":
        candidates = list_posts(category="exchange")
        mine_have, mine_want = _words(post["title"]), _words(post["want_item"])
        scored = []
        for c in candidates:
            if c["id"] == post["id"] or c["user_id"] == post["user_id"]:
                continue
            s = len(mine_want & _words(c["title"])) * 2 + len(mine_have & _words(c["want_item"])) * 2
            if s:
                scored.append((s, c))
    else:
        candidates = list_posts(category=cat, subtype=opposite.get(post["subtype"]))
        base = _words(post["title"]) | _words(post["description"])
        scored = []
        for c in candidates:
            if c["user_id"] == post["user_id"]:
                continue
            s = len(base & (_words(c["title"]) | _words(c["description"])))
            if c["item_type"] == post["item_type"]:
                s += 1
            if s >= 2:
                scored.append((s, c))
    scored.sort(key=lambda x: -x[0])
    return [c for _, c in scored[:limit]]


# ---------------------------------------------------------------- tin nhắn
def send_message(post_id, sender_id, receiver_id, content):
    with get_conn() as conn:
        conn.execute("INSERT INTO messages (post_id, sender_id, receiver_id, content, created_at)"
                     " VALUES (?,?,?,?,?)", (post_id, sender_id, receiver_id, content.strip(), _now()))


def list_conversations(user_id):
    """Mỗi cặp (tin đăng, người kia) là một cuộc trò chuyện. Gộp thành 1 truy vấn duy nhất (nhanh)."""
    sql = """
    SELECT c.post_id, c.other_id, c.last_id, c.unread,
           u.full_name AS other_name, u.avatar AS other_avatar, p.title AS post_title
    FROM (SELECT x.post_id, x.other_id, MAX(x.id) AS last_id,
                 SUM(CASE WHEN x.receiver_id=? AND x.is_read=0 THEN 1 ELSE 0 END) AS unread
          FROM (SELECT m.id, m.post_id, m.receiver_id, m.is_read,
                       CASE WHEN m.sender_id=? THEN m.receiver_id ELSE m.sender_id END AS other_id
                FROM messages m WHERE m.sender_id=? OR m.receiver_id=?) x
          GROUP BY x.post_id, x.other_id) c
    LEFT JOIN users u ON u.id = c.other_id
    LEFT JOIN posts p ON p.id = c.post_id
    ORDER BY c.last_id DESC"""
    with get_conn() as conn:
        rows = conn.execute(sql, (user_id,) * 4).fetchall()
    return [{**dict(r), "other_name": r["other_name"] or "?", "post_title": r["post_title"] or "(tin đã xóa)",
             "unread": int(r["unread"] or 0)} for r in rows]


def thread_messages(user_id, other_id, post_id):
    """Nội dung 1 cuộc trò chuyện (chỉ đọc, không đánh dấu)."""
    with get_conn() as conn:
        rows = conn.execute("""SELECT * FROM messages WHERE post_id=? AND
                               ((sender_id=? AND receiver_id=?) OR (sender_id=? AND receiver_id=?))
                               ORDER BY id""", (post_id, user_id, other_id, other_id, user_id)).fetchall()
    return [dict(r) for r in rows]


def mark_read(user_id, other_id, post_id):
    """Đánh dấu đã đọc các tin người kia gửi cho mình trong cuộc trò chuyện này."""
    with get_conn() as conn:
        conn.execute("UPDATE messages SET is_read=1 WHERE receiver_id=? AND sender_id=? AND post_id=? AND is_read=0",
                     (user_id, other_id, post_id))


def get_thread(user_id, other_id, post_id):
    with get_conn() as conn:
        conn.execute("UPDATE messages SET is_read=1 WHERE receiver_id=? AND sender_id=? AND post_id=?",
                     (user_id, other_id, post_id))
        rows = conn.execute("""SELECT * FROM messages WHERE post_id=? AND
                               ((sender_id=? AND receiver_id=?) OR (sender_id=? AND receiver_id=?))
                               ORDER BY id""", (post_id, user_id, other_id, other_id, user_id)).fetchall()
    return [dict(r) for r in rows]


def unread_summary(user_id):
    """Số tin chưa đọc + tin chưa đọc mới nhất (người gửi, nội dung) để hiện thông báo."""
    with get_conn() as conn:
        n = conn.execute("SELECT COUNT(*) AS n FROM messages WHERE receiver_id=? AND is_read=0",
                         (user_id,)).fetchone()["n"]
        row = conn.execute("""SELECT m.id, m.sender_id, m.post_id, m.content, u.full_name AS sender_name
                              FROM messages m JOIN users u ON u.id = m.sender_id
                              WHERE m.receiver_id=? AND m.is_read=0 ORDER BY m.id DESC LIMIT 1""",
                           (user_id,)).fetchone()
    return {"count": n, "last": dict(row) if row else None}


def unread_count(user_id):
    with get_conn() as conn:
        return conn.execute("SELECT COUNT(*) AS n FROM messages WHERE receiver_id=? AND is_read=0",
                            (user_id,)).fetchone()["n"]


# ---------------------------------------------------------------- quản trị (trưởng nhóm)
def admin_list_users(keyword=""):
    """Danh sách tài khoản cho trang Quản trị (tìm theo tên, mã số học sinh, lớp)."""
    sql = """SELECT u.id, u.full_name, u.student_id, u.class_name, u.phone, u.created_at, u.consent_at,
                    COALESCE(u.is_admin, 0) AS is_admin, COALESCE(u.is_locked, 0) AS is_locked,
                    (SELECT COUNT(*) FROM posts p WHERE p.user_id=u.id) AS n_posts,
                    (SELECT COUNT(*) FROM posts p WHERE p.user_id=u.id AND p.status='closed') AS n_done
             FROM users u WHERE 1=1"""
    args = []
    for word in keyword.split():
        sql += " AND (u.full_name LIKE ? OR u.student_id LIKE ? OR u.class_name LIKE ?)"
        args += [f"%{word}%"] * 3
    sql += " ORDER BY u.id DESC"
    with get_conn() as conn:
        return [dict(r) for r in conn.execute(sql, args).fetchall()]


def set_locked(user_id, locked):
    """Khóa / mở khóa tài khoản. Khóa thì đăng xuất ngay mọi nơi. Không khóa được quản trị viên."""
    with get_conn() as conn:
        conn.execute("UPDATE users SET is_locked=? WHERE id=? AND COALESCE(is_admin, 0)=0",
                     (1 if locked else 0, user_id))
        if locked:
            conn.execute("DELETE FROM sessions WHERE user_id=?", (user_id,))


def admin_remove_post(post_id, removed=True):
    """Quản trị viên gỡ tin vi phạm (hoặc khôi phục). Tin bị gỡ bị ẩn khỏi web nhưng vẫn giữ lại
    trong cơ sở dữ liệu, kèm tin nhắn liên quan, để làm căn cứ khi xử lý phản ánh."""
    with get_conn() as conn:
        conn.execute("UPDATE posts SET status=? WHERE id=?", ("removed" if removed else "open", post_id))


def admin_list_posts(keyword=""):
    """Tất cả tin (kể cả đã xong, đã gỡ) cho trang Quản trị, mới nhất ở trên."""
    sql = """SELECT p.id, p.title, p.category, p.status, p.created_at, u.full_name, u.student_id, u.class_name
             FROM posts p JOIN users u ON u.id=p.user_id WHERE 1=1"""
    args = []
    for word in keyword.split():
        sql += " AND (p.title LIKE ? OR u.full_name LIKE ? OR u.student_id LIKE ?)"
        args += [f"%{word}%"] * 3
    sql += " ORDER BY p.id DESC LIMIT 200"
    with get_conn() as conn:
        return [dict(r) for r in conn.execute(sql, args).fetchall()]


def set_consent(user_id):
    """Ghi nhận tài khoản cũ đồng ý Chính sách dữ liệu."""
    with get_conn() as conn:
        conn.execute("UPDATE users SET consent_at=? WHERE id=?", (_now(), user_id))


def set_admin(student_id, admin=True):
    """Cấp quyền quản trị cho một mã số học sinh (chạy 1 lần trong notebook hoặc bằng SQL)."""
    with get_conn() as conn:
        conn.execute("UPDATE users SET is_admin=? WHERE student_id=?", (1 if admin else 0, student_id.strip().upper()))


# ---------------------------------------------------------------- lượt xem & tim (♥)
def add_view(post_id):
    with get_conn() as conn:
        conn.execute("UPDATE posts SET views = COALESCE(views, 0) + 1 WHERE id=?", (post_id,))


def toggle_like(user_id, post_id):
    """Bấm ♥ lần 1 = tim, lần 2 = bỏ tim. Trả về True nếu đang tim."""
    with get_conn() as conn:
        if conn.execute("SELECT 1 FROM likes WHERE user_id=? AND post_id=?", (user_id, post_id)).fetchone():
            conn.execute("DELETE FROM likes WHERE user_id=? AND post_id=?", (user_id, post_id))
            return False
        conn.execute("INSERT INTO likes (user_id, post_id, created_at) VALUES (?,?,?)", (user_id, post_id, _now()))
        return True


def like_counts():
    """{post_id: số lượt tim}."""
    with get_conn() as conn:
        rows = conn.execute("SELECT post_id, COUNT(*) AS n FROM likes GROUP BY post_id").fetchall()
    return {r["post_id"]: r["n"] for r in rows}


def my_likes(user_id):
    with get_conn() as conn:
        return {r["post_id"] for r in conn.execute("SELECT post_id FROM likes WHERE user_id=?", (user_id,)).fetchall()}


def list_liked(user_id):
    """Các tin mình đã tim (mới tim nhất ở trên)."""
    with get_conn() as conn:
        rows = conn.execute(f"""SELECT {LIST_COLS}, u.full_name, u.class_name, u.avatar FROM likes l
                               JOIN posts p ON p.id=l.post_id JOIN users u ON u.id=p.user_id
                               WHERE l.user_id=? ORDER BY l.created_at DESC""", (user_id,)).fetchall()
    return [dict(r) for r in rows]


def my_saves(user_id):
    with get_conn() as conn:
        return {r["post_id"] for r in conn.execute("SELECT post_id FROM favorites WHERE user_id=?", (user_id,)).fetchall()}


# ---------------------------------------------------------------- lưu tin (🔖, như "Lưu" của Facebook)
def toggle_favorite(user_id, post_id):
    """Bấm ♡ lần 1 = lưu, lần 2 = bỏ lưu. Trả về True nếu đang được lưu."""
    with get_conn() as conn:
        exists = conn.execute("SELECT 1 FROM favorites WHERE user_id=? AND post_id=?",
                              (user_id, post_id)).fetchone()
        if exists:
            conn.execute("DELETE FROM favorites WHERE user_id=? AND post_id=?", (user_id, post_id))
            return False
        conn.execute("INSERT INTO favorites (user_id, post_id, created_at) VALUES (?,?,?)",
                     (user_id, post_id, _now()))
        return True


def is_favorite(user_id, post_id):
    with get_conn() as conn:
        return conn.execute("SELECT 1 FROM favorites WHERE user_id=? AND post_id=?",
                            (user_id, post_id)).fetchone() is not None


def favorite_counts():
    """{post_id: số người đã lưu} — hiển thị ♡ trên thẻ tin."""
    with get_conn() as conn:
        rows = conn.execute("SELECT post_id, COUNT(*) n FROM favorites GROUP BY post_id").fetchall()
    return {r["post_id"]: r["n"] for r in rows}


def list_favorites(user_id):
    with get_conn() as conn:
        rows = conn.execute(f"""SELECT {LIST_COLS}, u.full_name, u.class_name, u.avatar FROM favorites f
                               JOIN posts p ON p.id=f.post_id JOIN users u ON u.id=p.user_id
                               WHERE f.user_id=? ORDER BY f.created_at DESC""", (user_id,)).fetchall()
    return [dict(r) for r in rows]


# ---------------------------------------------------------------- hồ sơ & bộ đếm tác động
def user_stats(user_id):
    with get_conn() as conn:
        r = conn.execute("""SELECT SUM(CASE WHEN status='open' THEN 1 ELSE 0 END) AS open_n,
                                   SUM(CASE WHEN status='closed' THEN 1 ELSE 0 END) AS done_n
                            FROM posts WHERE user_id=?""", (user_id,)).fetchone()
    return {"open": r["open_n"] or 0, "done": r["done_n"] or 0}


def impact_stats():
    """Số liệu thật từ CSDL cho băng 'tác động' trên trang chủ."""
    with get_conn() as conn:
        r = conn.execute("""SELECT
              (SELECT COUNT(*) FROM posts WHERE status='closed') AS done,
              (SELECT COUNT(*) FROM posts WHERE status='closed' AND category='free') AS free_done,
              (SELECT COUNT(*) FROM users) AS users,
              (SELECT COUNT(*) FROM posts WHERE status='open') AS open_n""").fetchone()
    return {"done": r["done"], "free_done": r["free_done"], "users": r["users"], "open": r["open_n"]}


# ---------------------------------------------------------------- ghi nhớ đăng nhập
def create_session(user_id):
    token = secrets.token_urlsafe(32)
    with get_conn() as conn:
        conn.execute("INSERT INTO sessions (token, user_id, created_at) VALUES (?,?,?)",
                     (token, user_id, _now()))
    return token


def user_from_session(token):
    if not isinstance(token, str) or not token:
        return None
    with get_conn() as conn:
        row = conn.execute("""SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id
                              WHERE s.token=? AND COALESCE(u.is_locked, 0)=0""", (token,)).fetchone()
    return dict(row) if row else None


def delete_session(token):
    with get_conn() as conn:
        conn.execute("DELETE FROM sessions WHERE token=?", (token,))
