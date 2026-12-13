"""
avatar_editor.py — Ảnh đại diện kiểu Facebook cho SCHOOL EXCHANGE.

• Chạm vào ảnh đại diện tròn → bảng lựa chọn: Xem ảnh đại diện / Chọn ảnh đại diện / Dùng ảnh mặc định / Hủy
• Chọn ảnh → màn hình căn chỉnh toàn màn hình: kéo 1 ngón để di chuyển, chụm 2 ngón (hoặc lăn chuột,
  hoặc lăn chuột) để phóng to; "Lưu" gửi ảnh đã cắt (vuông 480px) về Python.
• Mọi thao tác kéo/phóng to chạy ngay trên trình duyệt (không chờ máy chủ) nên mượt trên điện thoại.

Dùng Streamlit Custom Components v2 (có sẵn từ Streamlit 1.5x, không cần cài thêm thư viện).
"""
import streamlit as st

_HTML = '<div class="se-av-root"></div>'

_CSS = r"""
:host { display:block; }
.se-av-root { display:flex; justify-content:center; }
.av-btn { position:relative; border:0; padding:0; border-radius:50%; cursor:pointer; background:transparent;
  box-shadow:0 0 0 3px #fff, 0 4px 14px rgba(22,24,29,.18); -webkit-tap-highlight-color:transparent; }
.av-btn img, .av-btn .letter { width:100%; height:100%; border-radius:50%; object-fit:cover; display:flex;
  align-items:center; justify-content:center; color:#fff; font-weight:800; font-family:inherit; }
.av-btn:active { transform:scale(.97); }
.cam { position:absolute; right:-2px; bottom:-2px; width:34%; height:34%; min-width:26px; min-height:26px; max-width:40px; max-height:40px;
  border-radius:50%; background:#E9E5DA; border:3px solid #fff; display:flex; align-items:center; justify-content:center; color:#16181D; }
.cam svg { width:56%; height:56%; }

/* ---------- lớp phủ chung ---------- */
.ov { position:fixed; inset:0; z-index:100000; font-family:inherit; -webkit-font-smoothing:antialiased; }

/* ---------- bảng lựa chọn (giống Facebook) ---------- */
.sheet-bg { background:rgba(10,12,16,.45); display:flex; align-items:flex-end; justify-content:center; animation:fade .15s ease; }
.sheet { width:100%; max-width:440px; background:#fff; border-radius:18px 18px 0 0; padding:8px 8px calc(10px + env(safe-area-inset-bottom));
  box-shadow:0 -8px 30px rgba(0,0,0,.18); animation:up .2s ease; }
@media (min-width:641px){ .sheet-bg{ align-items:center; } .sheet{ border-radius:18px; } }
.grip { width:40px; height:4px; border-radius:4px; background:#D9D4C7; margin:6px auto 10px; }
.item { display:flex; align-items:center; gap:14px; width:100%; border:0; background:transparent; padding:13px 14px; border-radius:12px;
  font-size:16px; font-weight:600; color:#16181D; text-align:left; cursor:pointer; font-family:inherit; }
.item:hover, .item:active { background:#F4F1E8; }
.item .ic { width:38px; height:38px; border-radius:50%; background:#EEEBE2; display:flex; align-items:center; justify-content:center; flex-shrink:0; }
.item .ic svg { width:20px; height:20px; }
.item.danger { color:#C9362F; }
.item.cancel { justify-content:center; color:#5E646E; margin-top:4px; border-top:1px solid #EEE9DD; border-radius:0 0 12px 12px; }

/* ---------- xem ảnh đại diện ---------- */
.viewer { background:#0B0C0F; display:flex; flex-direction:column; align-items:center; justify-content:center; animation:fade .15s ease; }
.viewer img, .viewer .big-letter { width:min(82vw, 440px); height:min(82vw, 440px); border-radius:50%; object-fit:cover; }
.viewer .big-letter { display:flex; align-items:center; justify-content:center; color:#fff; font-weight:800; font-size:min(34vw,180px); }
.viewer .vname { color:#fff; font-size:18px; font-weight:700; margin-top:18px; }
.x { position:absolute; top:calc(14px + env(safe-area-inset-top)); left:14px; width:42px; height:42px; border-radius:50%; border:0;
  background:rgba(255,255,255,.14); color:#fff; font-size:22px; cursor:pointer; }

/* ---------- căn chỉnh ảnh ---------- */
.crop { background:#111317; display:flex; flex-direction:column; color:#fff; animation:fade .15s ease; touch-action:none; }
.bar { display:flex; align-items:center; justify-content:space-between; padding:calc(10px + env(safe-area-inset-top)) 14px 10px;
  border-bottom:1px solid rgba(255,255,255,.08); }
.bar b { font-size:17px; font-weight:700; }
.bar button { border:0; background:transparent; color:#fff; font-size:16px; font-weight:600; padding:8px 6px; cursor:pointer; font-family:inherit; }
.bar .save { color:#7FE0C6; font-weight:800; }
.bar .save[disabled] { opacity:.5; }
.stage-wrap { flex:1; display:flex; align-items:center; justify-content:center; padding:16px; }
.stage { position:relative; overflow:hidden; touch-action:none; cursor:grab; background:#000; border-radius:4px; }
.stage:active { cursor:grabbing; }
.stage img { position:absolute; left:0; top:0; transform-origin:0 0; user-select:none; -webkit-user-drag:none; pointer-events:none; max-width:none; }
.mask { position:absolute; inset:0; border-radius:50%; box-shadow:0 0 0 9999px rgba(0,0,0,.58); border:2px solid rgba(255,255,255,.9); pointer-events:none; }
.grid { position:absolute; inset:0; pointer-events:none; opacity:0; transition:opacity .2s;
  background:linear-gradient(rgba(255,255,255,.35),rgba(255,255,255,.35)) 33.33% 0/1px 100% no-repeat,
             linear-gradient(rgba(255,255,255,.35),rgba(255,255,255,.35)) 66.66% 0/1px 100% no-repeat,
             linear-gradient(rgba(255,255,255,.35),rgba(255,255,255,.35)) 0 33.33%/100% 1px no-repeat,
             linear-gradient(rgba(255,255,255,.35),rgba(255,255,255,.35)) 0 66.66%/100% 1px no-repeat; }
.stage.moving .grid { opacity:1; }
.tools { padding:6px 20px calc(18px + env(safe-area-inset-bottom)); }
.hint { text-align:center; color:rgba(255,255,255,.7); font-size:13.5px; margin-bottom:12px; }
.row { display:flex; justify-content:center; gap:10px; margin-top:4px; }
.pill { border:0; background:rgba(255,255,255,.12); color:#fff; border-radius:999px; padding:9px 16px; font-size:14.5px; font-weight:600;
  display:flex; gap:8px; align-items:center; cursor:pointer; font-family:inherit; }
.pill svg { width:18px; height:18px; }
.busy { position:absolute; inset:0; background:rgba(0,0,0,.55); display:flex; align-items:center; justify-content:center; font-size:16px; font-weight:700; }
@keyframes fade { from{opacity:0} to{opacity:1} }
@keyframes up { from{transform:translateY(30px);opacity:.6} to{transform:none;opacity:1} }
"""

_JS = r"""
const I = {
  cam:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg>',
  eye:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>',
  img:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/></svg>',
  undo:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="1 4 1 10 7 10"/><path d="M3.51 15a9 9 0 1 0 2.13-9.36L1 10"/></svg>',
  minus:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/><line x1="8" y1="11" x2="14" y2="11"/></svg>',
  plus:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/><line x1="11" y1="8" x2="11" y2="14"/><line x1="8" y1="11" x2="14" y2="11"/></svg>',
  rot:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/></svg>',
};
const OUT = 480;          // cỡ ảnh gửi về Python (vuông)
const MAXZ = 5;           // phóng to tối đa 5 lần so với vừa khít

export default function (component) {
  const { data, setTriggerValue, parentElement } = component;
  const root = parentElement.querySelector('.se-av-root');
  root.innerHTML = '';
  const S = data.size || 96;
  const el = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; };
  const lockScroll = (on) => { document.documentElement.style.overflow = on ? 'hidden' : ''; document.body.style.overflow = on ? 'hidden' : ''; };

  // ---------- ảnh đại diện tròn ----------
  const btn = el('button', 'av-btn'); btn.type = 'button';
  btn.style.width = btn.style.height = S + 'px';
  btn.setAttribute('aria-label', data.editable ? 'Ảnh đại diện – chạm để xem hoặc đổi' : 'Xem ảnh đại diện');
  if (data.img) { const im = el('img'); im.src = data.img; im.alt = ''; btn.appendChild(im); }
  else { const sp = el('span', 'letter', data.letter); sp.style.background = data.color; sp.style.fontSize = Math.round(S * 0.42) + 'px'; btn.appendChild(sp); }
  if (data.editable) btn.appendChild(el('span', 'cam', I.cam));
  root.appendChild(btn);

  const file = el('input'); file.type = 'file'; file.accept = 'image/*'; file.style.display = 'none';
  root.appendChild(file);

  btn.onclick = () => (data.editable ? openSheet() : openViewer());

  // ---------- bảng lựa chọn ----------
  function openSheet() {
    const ov = el('div', 'ov sheet-bg'); const sh = el('div', 'sheet');
    sh.appendChild(el('div', 'grip'));
    const add = (icon, label, fn, cls) => { const b = el('button', 'item' + (cls ? ' ' + cls : ''), (icon ? '<span class="ic">' + icon + '</span>' : '') + label); b.type = 'button'; b.onclick = fn; sh.appendChild(b); };
    const close = () => { ov.remove(); lockScroll(false); };
    add(I.eye, 'Xem ảnh đại diện', () => { close(); openViewer(); });
    add(I.img, 'Chọn ảnh đại diện', () => { close(); file.value = ''; file.click(); });
    if (data.has_photo) add(I.undo, 'Dùng ảnh mặc định', () => {
      if (confirm('Xóa ảnh đại diện hiện tại và quay lại ảnh mặc định (chữ cái đầu của tên)?')) { close(); setTriggerValue('reset', Date.now()); }
    }, 'danger');
    add('', 'Hủy', close, 'cancel');
    ov.onclick = (e) => { if (e.target === ov) close(); };
    ov.appendChild(sh); root.appendChild(ov); lockScroll(true);
  }

  // ---------- xem ảnh đại diện ----------
  function openViewer() {
    const ov = el('div', 'ov viewer');
    const x = el('button', 'x', '✕'); x.type = 'button'; x.setAttribute('aria-label', 'Đóng');
    const close = () => { ov.remove(); lockScroll(false); };
    x.onclick = close; ov.onclick = (e) => { if (e.target === ov) close(); };
    if (data.big || data.img) { const im = el('img'); im.src = data.big || data.img; im.alt = 'Ảnh đại diện'; ov.appendChild(im); }
    else { const b = el('div', 'big-letter', data.letter); b.style.background = data.color; ov.appendChild(b); }
    ov.appendChild(el('div', 'vname', data.name || ''));
    ov.appendChild(x); root.appendChild(ov); lockScroll(true);
  }

  // ---------- chọn ảnh → căn chỉnh ----------
  file.onchange = () => {
    const f = file.files && file.files[0]; if (!f) return;
    if (!f.type.startsWith('image/')) { alert('Vui lòng chọn một tệp ảnh.'); return; }
    const url = URL.createObjectURL(f);
    const img = new Image();
    img.onload = () => openCropper(img, url);
    img.onerror = () => { alert('Không đọc được ảnh này. Hãy thử ảnh JPG hoặc PNG khác.'); URL.revokeObjectURL(url); };
    img.src = url;
  };

  function openCropper(img, url) {
    const ov = el('div', 'ov crop');
    const bar = el('div', 'bar');
    const cancel = el('button', '', 'Hủy'); cancel.type = 'button';
    const save = el('button', 'save', 'Lưu'); save.type = 'button';
    bar.append(cancel, el('b', '', 'Xem trước ảnh đại diện'), save);
    const wrap = el('div', 'stage-wrap'); const stage = el('div', 'stage');
    const pic = el('img'); pic.src = url; pic.alt = '';
    stage.append(pic, el('div', 'grid'), el('div', 'mask'));
    wrap.appendChild(stage);
    const tools = el('div', 'tools');
    const touch = window.matchMedia('(pointer: coarse)').matches;
    tools.appendChild(el('div', 'hint', touch ? 'Kéo để di chuyển · Chụm 2 ngón để phóng to, thu nhỏ'
                                              : 'Kéo để di chuyển · Lăn chuột để phóng to, thu nhỏ'));
    const row = el('div', 'row');
    const rot = el('button', 'pill', I.rot + 'Xoay'); rot.type = 'button';
    const rst = el('button', 'pill', I.undo + 'Đặt lại'); rst.type = 'button';
    row.append(rot, rst); tools.appendChild(row);
    ov.append(bar, wrap, tools); root.appendChild(ov); lockScroll(true);

    // ảnh nguồn (có thể xoay 90°) vẽ ra canvas để xử lý đồng nhất
    let src = img, W = img.naturalWidth, H = img.naturalHeight;
    let side = 300, minS = 1, s = 1, tx = 0, ty = 0;

    function layout() {
      const bh = bar.getBoundingClientRect().height, th = tools.getBoundingClientRect().height;
      side = Math.max(180, Math.min(window.innerWidth - 32, window.innerHeight - bh - th - 40, 520));
      stage.style.width = stage.style.height = side + 'px';
      minS = Math.max(side / W, side / H);
    }
    function clamp() {
      s = Math.min(Math.max(s, minS), minS * MAXZ);
      tx = Math.min(0, Math.max(side - W * s, tx));
      ty = Math.min(0, Math.max(side - H * s, ty));
    }
    function apply() {
      clamp();
      pic.style.width = W + 'px'; pic.style.height = H + 'px';
      pic.style.transform = 'translate(' + tx + 'px,' + ty + 'px) scale(' + s + ')';
    }
    function fit() { layout(); s = minS; tx = (side - W * s) / 2; ty = (side - H * s) / 2; apply(); }
    function zoomAt(px, py, ns) {
      ns = Math.min(Math.max(ns, minS), minS * MAXZ);
      tx = px - (px - tx) * (ns / s); ty = py - (py - ty) * (ns / s); s = ns; apply();
    }
    function setSource(c) { src = c; W = c.width || c.naturalWidth; H = c.height || c.naturalHeight; pic.src = c.toDataURL ? c.toDataURL('image/jpeg', 0.92) : url; }

    // kéo / chụm bằng con trỏ (chuột + cảm ứng)
    const pts = new Map(); let last = null;
    const local = (e) => { const r = stage.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
    stage.addEventListener('pointerdown', (e) => { stage.setPointerCapture(e.pointerId); pts.set(e.pointerId, local(e)); stage.classList.add('moving'); last = null; e.preventDefault(); });
    stage.addEventListener('pointermove', (e) => {
      if (!pts.has(e.pointerId)) return;
      const prev = pts.get(e.pointerId), cur = local(e); pts.set(e.pointerId, cur);
      if (pts.size === 1) { tx += cur[0] - prev[0]; ty += cur[1] - prev[1]; apply(); }
      else if (pts.size >= 2) {
        const [a, b] = [...pts.values()];
        const d = Math.hypot(a[0] - b[0], a[1] - b[1]), mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2;
        if (last) { tx += mx - last.mx; ty += my - last.my; zoomAt(mx, my, s * d / last.d); }
        last = { d, mx, my };
      }
      e.preventDefault();
    });
    const up = (e) => { pts.delete(e.pointerId); last = null; if (!pts.size) stage.classList.remove('moving'); };
    stage.addEventListener('pointerup', up); stage.addEventListener('pointercancel', up);
    stage.addEventListener('wheel', (e) => { e.preventDefault(); const [x, y] = local(e); zoomAt(x, y, s * Math.exp(-e.deltaY * 0.0015)); }, { passive: false });
    rst.onclick = fit;
    rot.onclick = () => {
      const c = document.createElement('canvas'); c.width = H; c.height = W;
      const g = c.getContext('2d'); g.translate(H, 0); g.rotate(Math.PI / 2); g.drawImage(src, 0, 0);
      setSource(c); pic.onload = () => { fit(); pic.onload = null; };
    };
    const onResize = () => { const cx = (side / 2 - tx) / s, cy = (side / 2 - ty) / s, k = s / minS; layout(); s = minS * k; tx = side / 2 - cx * s; ty = side / 2 - cy * s; apply(); };
    window.addEventListener('resize', onResize);

    const close = () => { window.removeEventListener('resize', onResize); ov.remove(); lockScroll(false); URL.revokeObjectURL(url); };
    cancel.onclick = close;
    save.onclick = () => {
      save.disabled = true; stage.appendChild(el('div', 'busy', 'Đang lưu…'));
      const c = document.createElement('canvas'); c.width = c.height = OUT;
      const g = c.getContext('2d'); g.imageSmoothingQuality = 'high';
      g.drawImage(src, -tx / s, -ty / s, side / s, side / s, 0, 0, OUT, OUT);
      setTriggerValue('saved', c.toDataURL('image/jpeg', 0.88));
      setTimeout(close, 2500);
    };
    requestAnimationFrame(fit);
  }
}
"""

_component = st.components.v2.component("se_avatar_editor", html=_HTML, css=_CSS, js=_JS, isolate_styles=True)


def _noop():
    pass


def avatar_editor(*, key, size, letter, color, name, img_uri=None, big_uri=None, editable=True):
    """Hiển thị ảnh đại diện tròn. Trả về ("saved", dataURL) | ("reset", None) | (None, None)."""
    res = _component(
        data={"size": size, "letter": letter, "color": color, "name": name, "img": img_uri, "big": big_uri,
              "has_photo": bool(img_uri), "editable": editable},
        key=key, on_saved_change=_noop, on_reset_change=_noop)
    saved = getattr(res, "saved", None)
    if saved:
        return "saved", saved
    if getattr(res, "reset", None):
        return "reset", None
    return None, None
