"""
db.py — Tầng dữ liệu của SCHOOL EXCHANGE (SQLite, miễn phí, không cần cài server).
Mọi thao tác đọc/ghi CSDL đều nằm ở file này; app.py chỉ gọi các hàm bên dưới.
"""
import hashlib
import os
import secrets
import sqlite3
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "school_exchange.db")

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
def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row          # truy cập cột theo tên: row["title"]
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Tạo 3 bảng nếu chưa có: users, posts, messages."""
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
        CREATE INDEX IF NOT EXISTS idx_posts_cat ON posts(category, status);
        CREATE INDEX IF NOT EXISTS idx_msg_recv ON messages(receiver_id, is_read);
        """)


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


def create_user(username, password, full_name, class_name="", phone=""):
    """Trả về (True, id) nếu thành công, (False, lý do) nếu lỗi."""
    username = username.strip().lower()
    if len(username) < 3 or len(password) < 6:
        return False, "Tên đăng nhập ≥ 3 ký tự, mật khẩu ≥ 6 ký tự."
    try:
        with get_conn() as conn:
            cur = conn.execute(
                "INSERT INTO users (username, password_hash, full_name, class_name, phone, created_at)"
                " VALUES (?,?,?,?,?,?)",
                (username, _hash_password(password), full_name.strip(), class_name.strip(),
                 phone.strip(), _now()))
            return True, cur.lastrowid
    except sqlite3.IntegrityError:
        return False, "Tên đăng nhập đã tồn tại."


def login(username, password):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE username=?",
                           (username.strip().lower(),)).fetchone()
    if row and _check_password(password, row["password_hash"]):
        return dict(row)
    return None


def get_user(user_id):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    return dict(row) if row else None


# ---------------------------------------------------------------- tin đăng
def create_post(user_id, category, subtype, title, description="", item_type="",
                grade="", condition="", price=0, rent_unit=None, want_item=None,
                location="", image=None):
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO posts (user_id, category, subtype, title, description, item_type,
               grade, condition, price, rent_unit, want_item, location, image, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (user_id, category, subtype, title.strip(), description.strip(), item_type, grade,
             condition, int(price or 0), rent_unit, want_item, location.strip(), image, _now()))
        return cur.lastrowid


def list_posts(category=None, subtype=None, keyword="", item_type=None, grade=None,
               max_price=None, status="open", user_id=None):
    """Tìm kiếm có lọc. Tin nổi bật luôn lên đầu, sau đó là tin mới nhất."""
    sql = """SELECT p.*, u.full_name, u.class_name FROM posts p
             JOIN users u ON u.id = p.user_id WHERE 1=1"""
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
    sql += " ORDER BY p.featured DESC, p.id DESC"
    with get_conn() as conn:
        return [dict(r) for r in conn.execute(sql, args).fetchall()]


def get_post(post_id):
    with get_conn() as conn:
        row = conn.execute("""SELECT p.*, u.full_name, u.class_name, u.phone FROM posts p
                              JOIN users u ON u.id=p.user_id WHERE p.id=?""", (post_id,)).fetchone()
    return dict(row) if row else None


def set_post_status(post_id, user_id, status):
    with get_conn() as conn:
        conn.execute("UPDATE posts SET status=? WHERE id=? AND user_id=?", (status, post_id, user_id))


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
    """Mỗi cặp (tin đăng, người kia) là một cuộc trò chuyện."""
    sql = """
    SELECT m.post_id,
           CASE WHEN m.sender_id=? THEN m.receiver_id ELSE m.sender_id END AS other_id,
           MAX(m.id) AS last_id,
           SUM(CASE WHEN m.receiver_id=? AND m.is_read=0 THEN 1 ELSE 0 END) AS unread
    FROM messages m WHERE m.sender_id=? OR m.receiver_id=?
    GROUP BY m.post_id, other_id ORDER BY last_id DESC"""
    with get_conn() as conn:
        rows = conn.execute(sql, (user_id,) * 4).fetchall()
        out = []
        for r in rows:
            other = conn.execute("SELECT full_name FROM users WHERE id=?", (r["other_id"],)).fetchone()
            post = conn.execute("SELECT title FROM posts WHERE id=?", (r["post_id"],)).fetchone()
            out.append({**dict(r), "other_name": other["full_name"] if other else "?",
                        "post_title": post["title"] if post else "(tin đã xóa)"})
    return out


def get_thread(user_id, other_id, post_id):
    with get_conn() as conn:
        conn.execute("UPDATE messages SET is_read=1 WHERE receiver_id=? AND sender_id=? AND post_id=?",
                     (user_id, other_id, post_id))
        rows = conn.execute("""SELECT * FROM messages WHERE post_id=? AND
                               ((sender_id=? AND receiver_id=?) OR (sender_id=? AND receiver_id=?))
                               ORDER BY id""", (post_id, user_id, other_id, other_id, user_id)).fetchall()
    return [dict(r) for r in rows]


def unread_count(user_id):
    with get_conn() as conn:
        return conn.execute("SELECT COUNT(*) FROM messages WHERE receiver_id=? AND is_read=0",
                            (user_id,)).fetchone()[0]


# ---------------------------------------------------------------- lưu tin (♡)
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
        rows = conn.execute("""SELECT p.*, u.full_name, u.class_name FROM favorites f
                               JOIN posts p ON p.id=f.post_id JOIN users u ON u.id=p.user_id
                               WHERE f.user_id=? ORDER BY f.created_at DESC""", (user_id,)).fetchall()
    return [dict(r) for r in rows]


# ---------------------------------------------------------------- hồ sơ & bộ đếm tác động
def user_stats(user_id):
    with get_conn() as conn:
        r = conn.execute("""SELECT SUM(status='open') AS open_n, SUM(status='closed') AS done_n
                            FROM posts WHERE user_id=?""", (user_id,)).fetchone()
    return {"open": r["open_n"] or 0, "done": r["done_n"] or 0}


def impact_stats():
    """Số liệu thật từ CSDL cho băng 'tác động' trên trang chủ."""
    with get_conn() as conn:
        done = conn.execute("SELECT COUNT(*) FROM posts WHERE status='closed'").fetchone()[0]
        free_done = conn.execute("SELECT COUNT(*) FROM posts WHERE status='closed' AND category='free'"
                                 ).fetchone()[0]
        users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        open_n = conn.execute("SELECT COUNT(*) FROM posts WHERE status='open'").fetchone()[0]
    return {"done": done, "free_done": free_done, "users": users, "open": open_n}
