# SCHOOL EXCHANGE — Hướng dẫn từ A đến Z

Stack: **Python + Streamlit + SQLite**, dùng hoàn toàn miễn phí.

```
school_exchange/
├── .streamlit/config.toml   # màu, bo góc, font Be Vietnam Pro, bật static
├── static/
│   ├── fonts/               # font Be Vietnam Pro, Bricolage Grotesque, Pangolin (đóng gói sẵn)
│   └── brand/               # logo: logo_icon.svg/png, logo_full.svg/png, favicon.png
├── db.py                    # CSDL: tài khoản, tin đăng, tin nhắn, gợi ý ghép cặp
├── app.py                   # giao diện web
├── notebook_du_lieu.ipynb   # tạo CSDL + dữ liệu mẫu + kiểm thử
├── requirements.txt
└── .gitignore
```

## A. Cài công cụ (làm 1 lần)
1. Cài **Python 3.11+** từ python.org. Khi cài trên Windows, tick ô **Add Python to PATH**.
2. Cài **VS Code**, rồi vào Extensions (Ctrl+Shift+X) và cài: **Python** và **Jupyter** (của Microsoft).
3. Cài **Git** từ git-scm.com (cần đến khi đưa web lên mạng).

## B. Mở dự án và tạo môi trường ảo
1. Giải nén thư mục `school_exchange`. Trong VS Code chọn **File → Open Folder** rồi chọn thư mục đó.
2. Mở terminal bằng **Ctrl + `**:
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # macOS/Linux:
   source .venv/bin/activate
   pip install -r requirements.txt ipykernel
   ```
3. Nhấn Ctrl+Shift+P, chọn **Python: Select Interpreter** rồi chọn `.venv`.

## C. Chạy notebook: tạo CSDL và dữ liệu mẫu
1. Mở `notebook_du_lieu.ipynb`. Góc trên bên phải chọn **Select Kernel → .venv**.
2. Bấm **Run All**, hoặc chạy từng ô bằng Shift+Enter, rồi đọc kết quả từng bước:
   - Bước 1: tạo 3 bảng `users`, `posts`, `messages`
   - Bước 2–3: tạo 4 học sinh mẫu và 8 tin cho đủ 5 chức năng
   - Bước 4–6: kiểm thử tìm kiếm, gợi ý ghép cặp (mất ↔ nhặt, đổi Địa ↔ Sử, mua ↔ bán) và nhắn tin
   - Bước 7: thống kê số tin
3. Chạy xong sẽ có file `school_exchange.db`.

## D. Chạy web trên máy
```bash
streamlit run app.py
```
Trình duyệt sẽ mở `http://localhost:8501`. Đăng nhập thử bằng mã số học sinh `HS2024001` / mật khẩu `123456`.
Nếu muốn mở web trên điện thoại cùng mạng Wi-Fi, dùng địa chỉ **Network URL** in trong terminal.

## E. Hiểu code để tự sửa
| Muốn sửa | Sửa ở đâu |
|---|---|
| Thêm loại đồ, khối lớp, tình trạng | `ITEM_TYPES`, `GRADES`, `CONDITIONS` trong `db.py` |
| Đổi tên hoặc thêm chức năng | `CATEGORIES`, `SUBTYPES` trong `db.py` |
| Thêm cột dữ liệu | `init_db()` và `create_post()` trong `db.py`, form trong `page_new()` của `app.py`. Sau đó chạy lại notebook với `RESET = True` |
| Màu chủ đạo, font, bo góc | `.streamlit/config.toml` |
| Màu từng chức năng | biến `CAT` đầu `app.py` |
| Kiểu thẻ tin, hero, header | khối `<style>` trong `app.py` (tìm chú thích `/* ---------- ... */`) |
| Logo | `static/brand/` — sửa file `.svg` bằng VS Code hoặc Figma |
| Cách gợi ý ghép cặp | `suggest_matches()` trong `db.py` |
| Thêm trang mới | viết hàm `page_xxx()` rồi thêm vào `PAGES` và `menu` trong `app.py` |

Luồng hoạt động: `app.py` hiển thị giao diện. Khi người dùng bấm nút, app gọi các hàm trong `db.py`, các hàm này đọc/ghi SQLite, rồi `st.rerun()` vẽ lại trang.

## F. Đưa web lên mạng (miễn phí)
1. Tạo repo trên GitHub, rồi trong terminal:
   ```bash
   git init && git add . && git commit -m "School Exchange MVP"
   git branch -M main
   git remote add origin https://github.com/<ten-ban>/school-exchange.git
   git push -u origin main
   ```
2. Vào **share.streamlit.io**, đăng nhập bằng GitHub, chọn **Create app**, chọn repo, đặt main file là `app.py`, rồi bấm **Deploy**.
3. Bạn sẽ nhận được link dạng `https://<ten>.streamlit.app` để gửi cho cả trường.

⚠️ **Lưu ý:** trên Streamlit Cloud, file SQLite **có thể bị xóa** mỗi khi app khởi động lại. Bản này phù hợp để demo và thử nghiệm giai đoạn 1. Khi có người dùng thật, cần chuyển CSDL sang **Supabase** (PostgreSQL, gói miễn phí). Lúc đó chỉ phải sửa `db.py`, còn `app.py` giữ nguyên.

## G. Lộ trình tiếp theo (bám theo 3 giai đoạn trong ý tưởng)
- **Giai đoạn 1:** bản hiện tại, gồm 5 chức năng, đăng nhập, đăng tin kèm ảnh, tìm/lọc, gợi ý ghép cặp, nhắn tin và đánh dấu "đã xong".
- **Giai đoạn 2:** chuyển sang Supabase, thêm trang admin duyệt/xóa tin vi phạm (đã có sẵn cột `is_admin`), bật **tin nổi bật** (cột `featured` đã có và tin nổi bật được xếp lên đầu), thêm đánh giá người dùng.
- **Giai đoạn 3:** thêm cột `school` vào `users` và `posts` để lọc theo trường, thêm trang quản lý chương trình tặng sách cho nhà trường.

## H. Lưu dữ liệu lâu dài với Supabase (miễn phí)
- Trên máy (không có Secrets) → app dùng SQLite `school_exchange.db`, notebook dùng như cũ.
- Trên Streamlit Cloud có Secret `DATABASE_URL` → app tự dùng PostgreSQL của Supabase, dữ liệu không mất khi web khởi động lại.
- Lấy chuỗi kết nối: Supabase → nút **Connect** → **Session pooler** (cổng 5432).
- Dán vào Streamlit Cloud → app → **Settings → Secrets**:
  ```toml
  DATABASE_URL = "postgresql://postgres.xxxx:MAT-KHAU@aws-...pooler.supabase.com:5432/postgres"
  ```
- Muốn chạy thử trên máy với Supabase: tạo file `.streamlit/secrets.toml` cùng nội dung trên (file này đã nằm trong `.gitignore`, không bị đẩy lên GitHub).
- Gói miễn phí: 500 MB/project; project tạm dừng nếu 1 tuần không có hoạt động (vào Supabase bấm **Resume** để bật lại, dữ liệu vẫn còn).

## I. Tốc độ & chỉnh sửa hồ sơ (bản v6)
- Tạo bảng CSDL chỉ chạy 1 lần khi web khởi động; dữ liệu đọc được nhớ trong bộ nhớ đệm (cache) tối đa 10 phút,
  mọi thao tác ghi (đăng tin, nhắn tin, lưu tin, sửa hồ sơ...) tự làm mới cache → luôn hiện dữ liệu mới.
- Thẻ tin dùng ảnh thu nhỏ (cột `thumb`), ảnh gốc chỉ tải ở trang chi tiết. Tin cũ tự tạo ảnh thu nhỏ khi hiển thị lần đầu.
- Trang cá nhân → **Chỉnh sửa hồ sơ**: sửa họ tên, lớp, SĐT; đổi mật khẩu (cần mật khẩu hiện tại, đổi xong đăng xuất thiết bị khác).
  Mã số học sinh bị khóa, không sửa được.
- Muốn chỉnh thời gian nhớ cache: sửa `CACHE_TTL` đầu file `app.py`.
