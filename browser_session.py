"""
browser_session.py — "Ghi nhớ đăng nhập" chạy được trên Streamlit Community Cloud.

Vì sao cần file này: trên Community Cloud, hệ thống trung gian lọc bỏ cookie trước khi tới app,
nên st.context.cookies luôn rỗng → tải lại trang là bị đăng xuất.
Cách làm: để TRÌNH DUYỆT tự đọc / ghi phiếu đăng nhập (cookie + localStorage) bằng JavaScript
rồi gửi lên Python. Dùng Streamlit Custom Components v2 (có sẵn, không cần cài thêm).
"""
import streamlit as st

NAME = "se_token"

_JS = r"""
export default function (component) {
  const { data, setTriggerValue } = component;
  const NAME = data.name;
  const secure = location.protocol === 'https:' ? '; Secure' : '';
  const read = () => {
    let v = '';
    try { const m = document.cookie.match(new RegExp('(?:^|; )' + NAME + '=([^;]*)')); if (m) v = decodeURIComponent(m[1]); } catch (e) {}
    if (!v) { try { v = window.localStorage.getItem(NAME) || ''; } catch (e) {} }
    return v;
  };
  if (data.op === 'set' && data.token) {
    try { document.cookie = NAME + '=' + encodeURIComponent(data.token) + '; path=/; max-age=' + data.max_age + '; SameSite=Lax' + secure; } catch (e) {}
    try { window.localStorage.setItem(NAME, data.token); } catch (e) {}
  } else if (data.op === 'clear') {
    try { document.cookie = NAME + '=; path=/; max-age=0; SameSite=Lax' + secure; } catch (e) {}
    try { window.localStorage.removeItem(NAME); } catch (e) {}
  } else if (data.op === 'read') {
    setTriggerValue('token', read() || '__none__');
  }
}
"""

_component = st.components.v2.component("se_browser_session", html="<span></span>", js=_JS)


def _noop():
    pass


def read_token(key="se_read"):
    """Trả về: chuỗi phiếu đăng nhập | "" (trình duyệt không có) | None (trình duyệt chưa trả lời)."""
    res = _component(data={"op": "read", "name": NAME}, key=key, on_token_change=_noop)
    val = getattr(res, "token", None)
    if val is None:
        return None
    return "" if val == "__none__" else val


def write_token(token, max_age_days=30, key="se_write"):
    _component(data={"op": "set", "name": NAME, "token": token, "max_age": max_age_days * 86400}, key=key)


def clear_token(key="se_clear"):
    _component(data={"op": "clear", "name": NAME}, key=key)
