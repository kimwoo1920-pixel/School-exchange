"""
browser_session.py — Giữ đăng nhập trong lúc đang dùng web (tải lại trang không bị đăng xuất),
nhưng THOÁT WEB (đóng tab / đóng trình duyệt) là phải đăng nhập lại.
Phiếu đăng nhập được cất trong sessionStorage của tab, tự mất khi đóng tab.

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
  // Xóa phiếu "ghi nhớ lâu dài" của bản cũ (cookie + localStorage) → không còn tự đăng nhập sau khi thoát web
  try { document.cookie = NAME + '=; path=/; max-age=0; SameSite=Lax' + secure; } catch (e) {}
  try { window.localStorage.removeItem(NAME); } catch (e) {}
  // sessionStorage: còn khi tải lại trang, tự mất khi đóng tab / thoát web
  if (data.op === 'set' && data.token) {
    try { window.sessionStorage.setItem(NAME, data.token); } catch (e) {}
  } else if (data.op === 'clear') {
    try { window.sessionStorage.removeItem(NAME); } catch (e) {}
  } else if (data.op === 'read') {
    let v = '';
    try { v = window.sessionStorage.getItem(NAME) || ''; } catch (e) {}
    setTriggerValue('token', v || '__none__');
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
