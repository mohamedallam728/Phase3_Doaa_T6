/* Smart Campus Parking - single-page frontend (no framework, no build step).
   Every piece of data comes from the JSON API in campus_parking/web/api.py.
   The DOM is built with h() only (never innerHTML), so server text is always escaped. */
'use strict';

// ---------------------------------------------------------------- DOM helpers
const SVG_NS = 'http://www.w3.org/2000/svg';

const TEXT_ATTRS = new Set(['placeholder', 'title', 'aria-label']);

function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  let value;
  for (const [key, val] of Object.entries(attrs || {})) {
    if (val == null || val === false) continue;
    if (key === 'class') el.className = val;
    else if (key === 'value') value = val;
    else if (key.startsWith('on')) el.addEventListener(key.slice(2), val);
    else if (TEXT_ATTRS.has(key)) el.setAttribute(key, tr(val));
    else el.setAttribute(key, val === true ? '' : val);
  }
  for (const kid of kids.flat(Infinity)) {
    if (kid == null || kid === false) continue;
    el.append(kid.nodeType ? kid : tr(String(kid)));      // every text node goes through the translator
  }
  if (value !== undefined) el.value = value;      // after children, so <select> can match an option
  return el;
}

const circle = (cx, cy, r) => `M${cx - r} ${cy}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0`;
const ICONS = {
  grid: 'M4 4h7v7H4z M13 4h7v7h-7z M4 13h7v7H4z M13 13h7v7h-7z',
  car: 'M3 13l2-5.2A2 2 0 0 1 6.9 6.5h10.2A2 2 0 0 1 19 7.8L21 13v5h-3v-2H6v2H3z M3 13h18 M7 13v.01 M17 13v.01',
  permit: `M3 6h18v12H3z M13 10h5 M13 14h5 ${circle(8, 11, 1.8)} M5.5 16a2.6 2.6 0 0 1 5 0`,
  receipt: 'M6 3h12v18l-3-2-3 2-3-2-3 2z M9 8h6 M9 12h6',
  ticket: 'M3 8a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v2a2 2 0 0 0 0 4v2a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-2a2 2 0 0 0 0-4z M14 6v12',
  gauge: 'M4.5 18a9 9 0 1 1 15 0 M12 13l4-4',
  bell: 'M6 16v-5a6 6 0 0 1 12 0v5l2 2H4z M10 21h4',
  alert: 'M12 3l10 17H2z M12 10v4 M12 17v.01',
  list: 'M8 6h12 M8 12h12 M8 18h12 M4 6v.01 M4 12v.01 M4 18v.01',
  check: 'M5 12.5l4.5 4.5L19 7.5',
  x: 'M6 6l12 12 M18 6L6 18',
  gate: 'M5 21V8 M5 10h16 M9 10v4 M13 10v4 M17 10v4 M2 21h6',
  sliders: `M4 7h10 M18 7h2 M4 17h2 M10 17h10 ${circle(16, 7, 2)} ${circle(8, 17, 2)}`,
  logout: 'M10 4H5v16h5 M14 8l4 4-4 4 M18 12H9',
  arrow: 'M5 12h14 M13 6l6 6-6 6',
  camera: `M4 8h3l2-3h6l2 3h3v11H4z ${circle(12, 13, 3.2)}`,
  qr: 'M4 4h6v6H4z M14 4h6v6h-6z M4 14h6v6H4z M14 14h2v2h-2z M18 14h2 M14 19h2 M19 18v2',
  card: 'M3 6h18v12H3z M3 10h18 M7 15h3',
  chart: 'M4 20V10 M10 20V4 M16 20v-7 M22 20H2',
  clock: `${circle(12, 12, 9)} M12 7v5l3 2`,
  copy: 'M9 9h11v11H9z M5 15H4V4h11v1',
  plus: 'M12 5v14 M5 12h14',
  shield: 'M12 3l8 3v6c0 4.5-3.4 8-8 9-4.6-1-8-4.5-8-9V6z',
  user: `${circle(12, 8, 3.5)} M5 20a7 7 0 0 1 14 0`,
  info: `${circle(12, 12, 9)} M12 11v5 M12 8v.01`,
  trash: 'M4 7h16 M9 7V4h6v3 M6 7l1 13h10l1-13',
  globe: `${circle(12, 12, 9)} M3 12h18 M12 3c3 3.2 3 14.8 0 18 M12 3c-3 3.2-3 14.8 0 18`,
};

function icon(name) {
  const svg = document.createElementNS(SVG_NS, 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('class', name === 'arrow' || name === 'logout' ? 'icon icon-flip' : 'icon');   // mirrored in Arabic
  svg.setAttribute('aria-hidden', 'true');
  for (const [k, v] of Object.entries({ fill: 'none', stroke: 'currentColor', 'stroke-width': '1.8',
    'stroke-linecap': 'round', 'stroke-linejoin': 'round' })) svg.setAttribute(k, v);
  const path = document.createElementNS(SVG_NS, 'path');
  path.setAttribute('d', ICONS[name] || ICONS.info);
  path.setAttribute('pathLength', '1');           // lets CSS draw the stroke in (verdict icons)
  svg.append(path);
  return svg;
}

// ---------------------------------------------------------------- motion helpers
// Every animation is decoration: with "reduce motion" on, the final state is shown at once.
const motionQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
const reducedMotion = () => motionQuery.matches;
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

/** Counts a number up from zero (ease-out). `format` turns the running value into text. */
function countUp(el, target, format = (n) => Math.round(n).toLocaleString('en-US'), ms = 900) {
  if (reducedMotion() || !target) return;
  const started = performance.now();
  el.textContent = format(0);
  const tick = (now) => {
    const k = Math.min(1, (now - started) / ms);
    el.textContent = format(target * (1 - Math.pow(1 - k, 3)));
    if (k < 1) requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}

// Cursor spotlight on cards: CSS reads --mx / --my.
document.addEventListener('pointermove', (e) => {
  const el = e.target instanceof Element && e.target.closest('.feature, .stat');
  if (!el) return;
  const box = el.getBoundingClientRect();
  el.style.setProperty('--mx', `${e.clientX - box.left}px`);
  el.style.setProperty('--my', `${e.clientY - box.top}px`);
}, { passive: true });

// Landing page: reading-progress bar under the navigation.
window.addEventListener('scroll', () => {
  const bar = document.querySelector('.scroll-progress');
  if (!bar) return;
  const max = document.documentElement.scrollHeight - window.innerHeight;
  bar.style.transform = `scaleX(${max > 0 ? Math.min(1, window.scrollY / max) : 0})`;
}, { passive: true });

/** Fades sections in as they scroll into view; siblings are staggered. */
function revealOnScroll(scope) {
  const items = [...scope.querySelectorAll('.section-head, .section .feature, .rule, .cta')];
  if (reducedMotion() || !('IntersectionObserver' in window)) return;
  const observer = new IntersectionObserver((entries) => entries.forEach((entry) => {
    if (!entry.isIntersecting) return;
    const el = entry.target;
    observer.unobserve(el);
    el.classList.add('revealed');
    if (el.onReveal) el.onReveal();
    setTimeout(() => el.classList.remove('reveal', 'revealed'), 1500);   // hand hover transitions back
  }), { threshold: 0.15, rootMargin: '0px 0px -40px 0px' });
  for (const el of items) {
    el.style.setProperty('--i', String([...el.parentNode.children].indexOf(el) % 4));
    el.classList.add('reveal');
    observer.observe(el);
  }
}

/** Hero background: headlights travelling along the grid lines (56px grid, see .hero::before). */
function startTraffic(canvas) {
  if (reducedMotion()) return;
  const GRID = 56;
  const ctx = canvas.getContext('2d');
  let width = 0; let height = 0; let last = 0; let lights = [];
  const spawn = (anywhere) => {
    const horizontal = Math.random() < 0.6;
    const dir = Math.random() < 0.5 ? 1 : -1;
    const length = 60 + Math.random() * 120;
    const span = horizontal ? width : height;
    const lanes = Math.max(1, Math.floor((horizontal ? height : width) / GRID));
    return { horizontal, dir, length, lane: Math.floor(Math.random() * lanes) * GRID + 0.5,
      pos: anywhere ? Math.random() * span : (dir > 0 ? -length : span + length),
      speed: 45 + Math.random() * 120, warm: Math.random() < 0.7, alpha: 0.25 + Math.random() * 0.5 };
  };
  const resize = () => {
    const box = canvas.getBoundingClientRect();
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    width = box.width; height = box.height;
    canvas.width = Math.round(width * ratio); canvas.height = Math.round(height * ratio);
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    lights = Array.from({ length: Math.round(Math.min(22, 8 + width / 110)) }, () => spawn(true));
  };
  const frame = (now) => {
    if (!canvas.isConnected) return;                       // left the landing page: stop
    const dt = Math.min(0.05, (now - last) / 1000); last = now;
    if (!document.hidden && width) {
      ctx.clearRect(0, 0, width, height);
      lights.forEach((l, i) => {
        l.pos += l.dir * l.speed * dt;
        const span = l.horizontal ? width : height;
        if (l.pos < -l.length - 10 || l.pos > span + l.length + 10) { lights[i] = spawn(false); return; }
        const tail = l.pos - l.dir * l.length;
        const [x1, y1, x2, y2] = l.horizontal ? [tail, l.lane, l.pos, l.lane] : [l.lane, tail, l.lane, l.pos];
        const rgb = l.warm ? '245, 184, 61' : '244, 244, 245';
        const gradient = ctx.createLinearGradient(x1, y1, x2, y2);
        gradient.addColorStop(0, `rgba(${rgb}, 0)`);
        gradient.addColorStop(1, `rgba(${rgb}, ${l.alpha})`);
        ctx.strokeStyle = gradient; ctx.lineWidth = 1.5;
        ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
        ctx.fillStyle = `rgba(${rgb}, ${Math.min(1, l.alpha + 0.3)})`;
        ctx.beginPath(); ctx.arc(x2, y2, 1.6, 0, Math.PI * 2); ctx.fill();
      });
    }
    requestAnimationFrame(frame);
  };
  if ('ResizeObserver' in window) new ResizeObserver(resize).observe(canvas); else resize();
  requestAnimationFrame((now) => { last = now; if (!width) resize(); frame(now); });
}

/** Hero card leans towards the pointer. */
function tiltOnPointer(area, target) {
  if (reducedMotion()) return;
  area.addEventListener('pointermove', (e) => {
    const box = area.getBoundingClientRect();
    const x = (e.clientX - box.left) / box.width - 0.5;
    const y = (e.clientY - box.top) / box.height - 0.5;
    target.style.transform = `perspective(1100px) rotateY(${(x * 7).toFixed(2)}deg) rotateX(${(-y * 7).toFixed(2)}deg)`;
  });
  area.addEventListener('pointerleave', () => { target.style.transform = ''; });
}

// ---------------------------------------------------------------- formatting
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const pad = (n) => String(n).padStart(2, '0');
const isArabic = () => I18N.lang === 'ar';

function fmtDate(iso) {                 // "2027-01-31" or a full timestamp -> "31 Jan 2027"
  if (!iso) return '-';
  const [y, m, d] = iso.slice(0, 10).split('-').map(Number);
  // in Arabic a right-to-left mark keeps the day next to its month when a plate comes before the date
  return isArabic() ? `\u200f${d} ${tr(MONTHS[m - 1])} ${y}` : `${d} ${MONTHS[m - 1]} ${y}`;
}
function fmtDateTime(iso) {             // server timestamps are local wall-clock time
  if (!iso) return '-';
  return `${fmtDate(iso)}${isArabic() ? '\u060c' : ','} ${iso.slice(11, 16)}`;
}
function isoDay(date) {
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}
function labelize(value) {
  if (!value) return '-';
  const text = String(value).replace(/_/g, ' ').toLowerCase();
  return text.charAt(0).toUpperCase() + text.slice(1);
}
const money = (n) => `${Number(n || 0).toLocaleString('en-US')} EGP`;
const ROLE_LABEL = { STUDENT: 'Student', FACULTY_STAFF: 'Faculty / Staff', SECURITY_OFFICER: 'Security Officer',
  PARKING_ADMIN: 'Parking Admin', IT_ADMIN: 'IT Admin' };

const TONES = {
  good: ['ACTIVE', 'PAID', 'GRANTED', 'CONFIRMED', 'ACCEPTED', 'RECORDED'],
  warn: ['PENDING', 'PAYMENT_PENDING', 'UNDER_APPEAL', 'UNPAID'],
  serious: ['SUSPENDED', 'UNREGISTERED_VEHICLE'],
  bad: ['OVERDUE', 'REJECTED', 'DENIED', 'FAILED', 'REVOKED'],
};
function badge(status, label) {
  const tone = Object.keys(TONES).find((t) => TONES[t].includes(status));
  return h('span', { class: `badge${tone ? ` tone-${tone}` : ''}` }, label || labelize(status));
}
const listText = (items) => items.map((item) => tr(item)).join(isArabic() ? '\u060c ' : ', ');
const plate = (text) => (text ? h('span', { class: 'plate' }, text) : h('span', { class: 'dim' }, '-'));

// ---------------------------------------------------------------- state + API
const state = { token: sessionStorage.getItem('scp.token') || '', user: null, meta: null };

function setSession(token, user) {
  state.token = token; state.user = user;
  if (token) sessionStorage.setItem('scp.token', token); else sessionStorage.removeItem('scp.token');
}

async function api(method, path, body) {
  const headers = {};
  if (state.token) headers.Authorization = `Bearer ${state.token}`;
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  let res;
  try {
    res = await fetch(`/api${path}`, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  } catch (_) {
    throw new Error('Cannot reach the server. Check that it is still running.');
  }
  let data = null;
  try { data = await res.json(); } catch (_) { /* non-JSON error page */ }
  if (!res.ok) {
    const err = new Error((data && data.error) || `Request failed (${res.status}).`);
    err.status = res.status; err.kind = data && data.kind;
    if (res.status === 401 && err.kind === 'SessionExpired' && state.user) {
      setSession('', null);
      go('#/login');
    }
    throw err;
  }
  return data;
}
const GET = (path) => api('GET', path);
const POST = (path, body = {}) => api('POST', path, body);

// ---------------------------------------------------------------- feedback UI
function toast(message, kind = 'good') {
  const node = h('div', { class: `toast toast-${kind}` }, icon(kind === 'good' ? 'check' : 'alert'), h('span', null, message));
  document.getElementById('toasts').append(node);
  setTimeout(() => { node.classList.add('leaving'); setTimeout(() => node.remove(), 260); }, kind === 'good' ? 3800 : 6000);
}

let closeModal = () => {};
function openModal(title, body, wide = false) {
  closeModal();
  const previous = document.activeElement;
  const backdrop = h('div', { class: 'modal-backdrop', onmousedown: (e) => { if (e.target === backdrop) closeModal(); } },
    h('div', { class: `modal${wide ? ' modal-wide' : ''}`, role: 'dialog', 'aria-modal': 'true', 'aria-label': title },
      h('div', { class: 'modal-head' }, h('h3', null, title), h('span', { class: 'spacer' }),
        h('button', { class: 'btn btn-ghost btn-sm', type: 'button', 'aria-label': 'Close', onclick: () => closeModal() }, icon('x'))),
      h('div', { class: 'modal-body' }, body)));
  const onKey = (e) => { if (e.key === 'Escape') closeModal(); };
  closeModal = () => {
    backdrop.remove(); document.removeEventListener('keydown', onKey); closeModal = () => {};
    if (previous && previous.focus) previous.focus();
  };
  document.addEventListener('keydown', onKey);
  document.body.append(backdrop);
  const first = backdrop.querySelector('input, select, textarea, .modal-body button');
  if (first) first.focus();
}

function errorBox(message) {
  return h('div', { class: 'form-error', role: 'alert' }, icon('alert'), h('span', null, message));
}

/** Builds a form. fields: [{name,label,type,placeholder,options,hint,value,wide,attrs}].
 *  onSubmit(values) may throw: the message is shown inside the form. */
function buildForm({ fields, submit, submitClass = 'btn-primary', onSubmit, cancel, grid = true }) {
  const inputs = {};
  const errorSlot = h('div');
  const button = h('button', { class: `btn ${submitClass}`, type: 'submit' }, submit);
  const fieldNodes = fields.map((f) => {
    const id = `f-${f.name}-${Math.random().toString(36).slice(2, 7)}`;
    const common = { id, name: f.name, class: `input ${f.inputClass || ''}`, placeholder: f.placeholder,
      required: f.required, value: f.value, ...(f.attrs || {}) };
    let input;
    if (f.type === 'select') {
      input = h('select', common, f.options.map((o) => h('option', { value: o.value }, o.label)));
    } else if (f.type === 'textarea') {
      input = h('textarea', { ...common, rows: 3 });
    } else {
      input = h('input', { ...common, type: f.type || 'text', autocomplete: f.autocomplete || 'off' });
    }
    inputs[f.name] = input;
    return h('div', { class: `field${f.wide ? ' wide' : ''}` }, h('label', { for: id }, f.label), input,
      f.hint && h('span', { class: 'hint' }, f.hint));
  });
  const form = h('form', { class: 'form', novalidate: false, onsubmit: async (e) => {
    e.preventDefault();
    const values = {};
    for (const f of fields) {
      const el = inputs[f.name];
      values[f.name] = f.type === 'file' ? (el.files[0] ? el.files[0].name : '') : el.value.trim();
    }
    errorSlot.replaceChildren();
    button.disabled = true;
    try {
      await onSubmit(values, form);
    } catch (err) {
      errorSlot.replaceChildren(errorBox(err.message));
    } finally {
      button.disabled = false;
    }
  } },
  h('div', { class: grid ? 'form-grid' : 'form' }, fieldNodes),
  errorSlot,
  h('div', { class: 'form-actions' },
    cancel && h('button', { class: 'btn btn-ghost', type: 'button', onclick: () => closeModal() }, 'Cancel'), button));
  form.inputs = inputs;
  return form;
}

/** Confirmation dialog whose action can fail: the error stays inside the dialog. */
function confirmDialog({ title, message, confirm, confirmClass = 'btn-primary', fields = [], action }) {
  openModal(title, h('div', { class: 'stack' },
    message && h('p', { class: 'muted' }, message),
    buildForm({ fields, submit: confirm, submitClass: confirmClass, cancel: true, grid: false,
      onSubmit: async (values) => { await action(values); closeModal(); } })));
}

async function runAction(button, fn) {
  button.disabled = true;
  try { await fn(); } catch (err) { toast(err.message, 'bad'); } finally { button.disabled = false; }
}

// ---------------------------------------------------------------- shared components
function card(title, body, { sub, actions, flush = true } = {}) {
  return h('section', { class: 'card' },
    h('div', { class: 'card-head' },
      h('div', null, h('h2', { class: 'card-title' }, title), sub && h('p', { class: 'card-sub' }, sub)),
      h('span', { class: 'spacer' }), actions),
    h('div', { class: `card-body${flush ? ' flush' : ''}` }, body));
}

function stat(label, value, sub, iconName, unit) {
  const figure = h('span', null, typeof value === 'number' ? value.toLocaleString('en-US') : String(value));
  if (typeof value === 'number') countUp(figure, value);
  return h('div', { class: 'stat' },
    h('div', { class: 'stat-label' }, iconName && icon(iconName), label),
    h('div', { class: 'stat-value' }, figure, unit && h('small', null, unit)),
    sub && h('div', { class: 'stat-sub' }, sub));
}

function empty(title, text, iconName = 'info') {
  return h('div', { class: 'empty' }, icon(iconName), h('strong', null, title), text);
}

function table(columns, rows, emptyNode) {
  if (!rows.length) return emptyNode;
  return h('div', { class: 'table-wrap' }, h('table', { class: 'table' },
    h('thead', null, h('tr', null, columns.map((c) => h('th', { class: c.cls, scope: 'col' }, c.label)))),
    h('tbody', null, rows.map((row) => h('tr', null, columns.map((c) => h('td', { class: c.cls }, c.cell(row))))))));
}

const mainSub = (main, sub) => h('div', null, h('div', { class: 'cell-main' }, main), sub && h('div', { class: 'cell-sub' }, sub));

/** Occupancy meter. The fill carries severity and is always paired with a text label. */
function zoneMeter(zone) {
  const pct = Math.max(0, Math.min(100, zone.percent));
  const level = zone.available <= 0 ? 'full' : pct >= 80 ? 'high' : 'ok';
  const word = { full: 'Full', high: 'Almost full', ok: 'Spaces available' }[level];
  const fill = h('div', { class: 'meter-fill' });
  if (reducedMotion()) fill.style.width = `${pct}%`;
  else { fill.style.width = '0%'; setTimeout(() => { fill.style.width = `${pct}%`; }, 90); }
  return h('div', { class: `meter level-${level}` },
    h('div', { class: 'meter-head' }, h('span', { class: 'meter-name' }, zone.name),
      h('span', { class: 'meter-figure' }, h('strong', null, String(zone.available)), ` free of ${zone.capacity}`)),
    h('div', { class: 'meter-track', role: 'meter', 'aria-label': `${zone.name} occupancy`, 'aria-valuemin': '0',
      'aria-valuemax': String(zone.capacity), 'aria-valuenow': String(zone.occupied) }, fill),
    h('div', { class: 'meter-foot' }, h('span', null, word), h('span', null, '·'),
      h('span', null, `${zone.occupied} occupied (${zone.percent}%)`)));
}
const zoneMeters = (zones) => (zones.length ? h('div', null, zones.map(zoneMeter)) : empty('No zones', 'No parking zones are configured.'));

function notificationFeed(notes, limit) {
  const shown = limit ? notes.slice(0, limit) : notes;
  if (!shown.length) return empty('No notifications', 'Messages about permits, fines and gates appear here.', 'bell');
  return h('ul', { class: 'feed' }, shown.map((n) => h('li', null, icon('bell'),
    h('div', null, n.message, h('time', null, fmtDateTime(n.created_at))))));
}

function brand(sub) {
  return h('a', { class: 'brand', href: '#/' }, h('span', { class: 'brand-mark', 'aria-hidden': 'true' }, 'P'),
    h('span', null, 'Smart Campus Parking', sub && h('small', null, sub)));
}

/** Switches the whole interface between English and Arabic (right-to-left). */
function langButton(cls = 'btn btn-ghost btn-sm') {
  const toArabic = I18N.lang !== 'ar';
  return h('button', { class: `${cls} lang-btn`, type: 'button', lang: toArabic ? 'ar' : 'en',
    'aria-label': toArabic ? 'التبديل إلى العربية' : 'Switch to English',
    onclick: () => { I18N.setLang(toArabic ? 'ar' : 'en'); route(); } },
  icon('globe'), toArabic ? 'العربية' : 'English');
}

function pageHead(title, text, actions) {
  return h('header', { class: 'page-head' }, h('div', null, h('h1', null, title), text && h('p', null, text)),
    h('span', { class: 'spacer' }), actions);
}

// ---------------------------------------------------------------- parking guidance
const BAY_WORDS = { yours: 'your bay', taken: 'occupied', free: 'free' };

/** Map of the aisle that holds the reserved bay, with the car driving to it. */
function guidanceView(g, subject) {
  if (!g.spot) {
    return h('div', { class: 'note' }, icon('info'),
      h('span', null, `No numbered bay is reserved for ${subject}. Park in any free bay in ${g.zone}.`));
  }
  const cols = g.bays_per_row;
  const onLeft = g.side === 'left';                 // driving in, the left-hand row is drawn on top
  const x = (g.position - 0.5) * (100 / cols);
  const y = onLeft ? 17 : 83;
  const row = (side) => {
    const offset = side === 'left' ? 0 : cols;
    const el = h('div', { class: `lot-row lot-${side}` }, Array.from({ length: cols }, (_, i) => {
      const bay = g.bays[offset + i];
      if (!bay) return h('div', { class: 'bay bay-none' });
      return h('div', { class: `bay bay-${bay.state}`, title: `${bay.label}: ${BAY_WORDS[bay.state]}` },
        h('span', null, bay.label.split('-').pop()));
    }));
    el.style.setProperty('--cols', String(cols));
    return el;
  };
  const route = document.createElementNS(SVG_NS, 'svg');
  route.setAttribute('viewBox', '0 0 100 100');
  route.setAttribute('preserveAspectRatio', 'none');
  route.setAttribute('class', 'lot-route');
  const path = document.createElementNS(SVG_NS, 'path');
  path.setAttribute('d', `M0 50 H${x} V${y}`);
  path.setAttribute('vector-effect', 'non-scaling-stroke');
  route.append(path);
  const car = h('div', { class: 'lot-car' });
  const lot = h('div', { class: 'lot', role: 'img',
    'aria-label': `Aisle ${g.aisle} of ${g.zone}. Your bay ${g.label} is number ${g.position} on the ${g.side}.` },
  row('left'), h('div', { class: 'lot-lane' }, h('span', null, `${g.gate || 'Entrance'}  \u2192  aisle ${g.aisle}`)), row('right'), route, car);

  const play = () => {
    const turn = onLeft ? -90 : 90;
    const at = (left, top, deg) => ({ left, top, transform: `translate(-50%, -50%) rotate(${deg}deg)` });
    car.animate([
      { ...at('-4%', '50%', 0), offset: 0 },
      { ...at(`${x}%`, '50%', 0), offset: 0.62 },
      { ...at(`${x}%`, '50%', turn), offset: 0.76 },
      { ...at(`${x}%`, `${y}%`, turn), offset: 1 },
    ], { duration: reducedMotion() ? 0 : 2600, easing: 'ease-in-out', fill: 'forwards' });
    lot.classList.remove('playing');
    void lot.offsetWidth;                            // restart the route + bay animations
    lot.classList.add('playing');
  };
  play();

  const swatch = (state, label) => h('span', { class: 'legend-item' }, h('i', { class: `swatch bay-${state}` }), label);
  return h('div', { class: 'stack' },
    h('div', { class: 'guide-head' }, h('span', { class: 'guide-label' }, g.label),
      h('div', null, h('strong', null, g.zone),
        h('div', { class: 'muted' }, `Aisle ${g.aisle} · ${g.side} side · bay ${g.position} of ${cols}`)),
      h('span', { class: 'spacer' }),
      h('button', { class: 'btn btn-sm', type: 'button', onclick: play }, 'Replay')),
    lot,
    h('div', { class: 'legend' }, swatch('yours', 'Your bay'), swatch('free', 'Free'), swatch('taken', 'Occupied')),
    h('ol', { class: 'guide-steps' },
      h('li', null, 'Enter through ', h('strong', null, g.gate || 'the gate'), '.'),
      h('li', null, 'Drive to ', h('strong', null, `aisle ${g.aisle}`), '.'),
      h('li', null, 'Your bay is ', h('strong', null, `number ${g.position} on the ${g.side}`), `, marked ${g.label}.`)));
}

function openGuidance(g, subject) {
  openModal(`Parking guidance · ${subject}`, guidanceView(g, subject), true);
}

// ---------------------------------------------------------------- router
const root = document.getElementById('root');
let renderSeq = 0;

function go(hash) {
  if (location.hash === hash) route(); else location.hash = hash;
}

function parseHash() {
  const raw = location.hash.replace(/^#/, '') || '/';
  const [path, qs] = raw.split('?');
  return { parts: path.split('/').filter(Boolean), params: new URLSearchParams(qs || '') };
}

function route() {
  closeModal();
  const { parts, params } = parseHash();
  const page = parts[0] || 'home';
  if (page === 'login') return state.user ? go('#/app') : renderLogin();
  if (page === 'gate') return renderGate(params);
  if (page === 'app') return state.user ? renderApp(parts[1]) : go('#/login');
  return renderLanding();
}

/** Loads a view into `slot`, ignoring results of navigations that were superseded. */
async function mount(slot, loader, quiet = false) {
  const seq = ++renderSeq;
  if (!quiet) slot.replaceChildren(h('div', { class: 'loading' }, h('span', { class: 'spinner' }), 'Loading...'));
  try {
    const nodes = await loader();
    if (seq !== renderSeq) return;
    slot.classList.toggle('quiet', quiet);
    slot.replaceChildren(...[nodes].flat());
  } catch (err) {
    if (seq !== renderSeq) return;
    slot.replaceChildren(h('div', { class: 'stack' }, errorBox(err.message),
      h('div', null, h('button', { class: 'btn', onclick: () => mount(slot, loader) }, 'Try again'))));
  }
}

// ---------------------------------------------------------------- landing page
const FEATURES = [
  ['permit', 'Digital permits', 'Register up to two vehicles and request a zone permit online. No paper stickers: the permit is linked to the plate.', 'FR1 · FR8'],
  ['camera', 'Plate-recognition gates', 'The gate reads the plate, checks the permit, the zone type and the free spaces, then opens the barrier.', 'FR3'],
  ['qr', 'Visitor QR passes', 'Hosts create single-use, time-bound passes for guests. A pass opens the visitor gate exactly once.', 'FR4'],
  ['alert', 'Violations and fines', 'Officers log violations with photo evidence. Fines follow the tariff and grow for repeat offenders.', 'FR5'],
  ['card', 'Online payment and appeals', 'Members pay fines online or appeal within seven days. Overdue fines suspend permits automatically.', 'FR6 · FR10'],
  ['chart', 'Live dashboard', 'Parking admins watch occupancy per zone, review requests and appeals, and run violation reports.', 'FR2 · FR9'],
];
const STEPS = [
  ['Register', 'A student or staff member signs in and registers a vehicle by plate number.'],
  ['Request', 'They request a permit for a zone that accepts their permit type.'],
  ['Approve', 'The parking admin reviews the request. Approved permits last until the semester ends.'],
  ['Drive in', 'At the gate the plate is recognised and the barrier opens when there is free space.'],
];
const ROLES = [
  ['user', 'Students and staff', 'Vehicles, permits, fines, appeals, visitor passes and live availability.'],
  ['shield', 'Security officers', 'Log violations with photo evidence and check zone availability.'],
  ['chart', 'Parking admins', 'Approve permits, decide appeals, manage zone capacity and read reports.'],
  ['sliders', 'IT admins', 'Open a gate manually when hardware fails and purge old access logs.'],
];

function scrollToSection(id) {
  return () => { const el = document.getElementById(id); if (el) el.scrollIntoView({ behavior: 'smooth' }); };
}

function heroTitle() {
  let index = 0;
  const words = (text) => tr(text).split(' ').map((word) => {
    const span = h('span', { class: 'word' }, word);
    span.style.setProperty('--i', String(index++));
    return [span, ' '];
  });
  return h('h1', { 'aria-label': 'Campus parking that opens the gate for the right car.' },
    words('Campus parking that'), h('em', null, words('opens the gate')), words('for the right car.'));
}

function ruleTile(value, label) {
  const match = /^(\d+)(.*)$/.exec(String(value));
  const figure = h('strong', null, String(value));
  const tile = h('div', { class: 'rule' }, figure, h('span', null, label));
  if (match) tile.onReveal = () => countUp(figure, Number(match[1]), (n) => tr(`${Math.round(n)}${match[2]}`), 1100);
  return tile;
}

function renderLanding() {
  document.title = tr('Smart Campus Parking');
  renderSeq++;
  const r = state.meta && state.meta.rules;
  const appLink = state.user
    ? h('a', { class: 'btn btn-primary', href: '#/app' }, 'Open dashboard', icon('arrow'))
    : h('a', { class: 'btn btn-primary', href: '#/login' }, 'Sign in');
  const navLink = (label, id) => h('a', { href: `#${id}`, onclick: (e) => { e.preventDefault(); scrollToSection(id)(); } }, label);

  const heroCanvas = h('canvas', { class: 'hero-canvas', 'aria-hidden': 'true' });
  root.replaceChildren(h('div', { class: 'landing' },
    h('div', { class: 'scroll-progress', 'aria-hidden': 'true' }),
    h('nav', { class: 'lp-nav', 'aria-label': 'Main' }, h('div', { class: 'container' }, brand(),
      h('div', { class: 'lp-links' }, navLink('Features', 'features'), navLink('How it works', 'how'),
        navLink('Roles', 'roles'), navLink('Rules', 'rules')),
      h('span', { class: 'spacer' }), langButton('btn btn-ghost'),
      h('a', { class: 'btn btn-ghost lp-gate', href: '#/gate' }, icon('gate'), h('span', null, 'Gate simulator')), appLink)),

    h('header', { class: 'hero' }, heroCanvas, h('div', { class: 'container hero-grid' },
      h('div', null,
        h('span', { class: 'eyebrow' }, icon('shield'), 'Permit management for campus parking'),
        heroTitle(),
        h('p', { class: 'lead' }, 'One system for digital permits, plate-recognition gates, visitor passes, violations, ' +
          'fines and live occupancy. Built for students, staff, security and administrators.'),
        h('div', { class: 'hero-cta' },
          h('a', { class: 'btn btn-primary btn-lg', href: state.user ? '#/app' : '#/login' },
            state.user ? 'Open dashboard' : 'Sign in to your account', icon('arrow')),
          h('a', { class: 'btn btn-lg', href: '#/gate' }, icon('gate'), 'Try the gate simulator')),
        r && h('div', { class: 'hero-facts' },
          h('div', null, h('strong', null, `Under ${r.max_response_seconds} s`), h('span', null, 'gate decision target')),
          h('div', null, h('strong', null, `${state.meta.gates.length} gates`), h('span', null, 'configured on this campus')),
          h('div', null, h('strong', null, '5 roles'), h('span', null, 'each with its own workspace')))),
      h('div', { class: 'hero-visual', 'aria-label': 'How a gate decision is made' },
        h('div', { class: 'hv-bar' }, h('span', { class: 'hv-dot' }), 'How a gate decision is made'),
        h('div', { class: 'hv-body' },
          h('div', { class: 'hv-flow' }, [
            ['camera', 'Plate is read', 'The camera at the gate recognises the licence plate.'],
            ['permit', 'Permit is checked', 'Active, not expired, not suspended, valid for this zone.'],
            ['gauge', 'Capacity is checked', 'The zone must have at least one free space.'],
            ['gate', 'Barrier opens', 'Occupancy is updated and the decision is logged.'],
          ].map(([ic, title, text]) => h('div', { class: 'hv-step' }, h('span', { class: 'hv-num' }, icon(ic)),
            h('div', null, h('strong', null, title), h('span', null, text))))),
          h('div', { class: 'hv-caption' }, 'Unknown plates, expired or suspended permits and full zones are denied and logged.'))))),

    h('section', { class: 'section', id: 'features' }, h('div', { class: 'container' },
      h('div', { class: 'section-head' }, h('span', { class: 'kicker' }, 'Features'),
        h('h2', null, 'Everything parking needs, in one place'),
        h('p', null, 'Each feature maps to a functional requirement of the project specification.')),
      h('div', { class: 'grid grid-3' }, FEATURES.map(([ic, title, text, tag]) => h('article', { class: 'feature' },
        h('div', { class: 'feature-icon' }, icon(ic)), h('h3', null, title), h('p', null, text), h('span', { class: 'tag' }, tag)))))),

    h('section', { class: 'section', id: 'how' }, h('div', { class: 'container' },
      h('div', { class: 'section-head' }, h('span', { class: 'kicker' }, 'How it works'),
        h('h2', null, 'From registration to the open barrier'),
        h('p', null, 'Four steps take a member from a new account to driving through the gate.')),
      h('div', { class: 'grid grid-4' }, STEPS.map(([title, text], i) => h('article', { class: 'feature' },
        h('div', { class: 'step-num' }, `0${i + 1}`), h('h3', null, title), h('p', null, text)))))),

    h('section', { class: 'section', id: 'roles' }, h('div', { class: 'container' },
      h('div', { class: 'section-head' }, h('span', { class: 'kicker' }, 'Roles'),
        h('h2', null, 'A workspace for every role'),
        h('p', null, 'Access is role-based: each account only sees the actions its role allows.')),
      h('div', { class: 'grid grid-4' }, ROLES.map(([ic, title, text]) => h('article', { class: 'feature' },
        h('div', { class: 'feature-icon' }, icon(ic)), h('h3', null, title), h('p', null, text)))))),

    r && h('section', { class: 'section', id: 'rules' }, h('div', { class: 'container' },
      h('div', { class: 'section-head' }, h('span', { class: 'kicker' }, 'Business rules'),
        h('h2', null, 'Clear rules, enforced by the system'),
        h('p', null, 'These limits are read live from the running system.')),
      h('div', { class: 'rule-strip' }, [
        [r.max_vehicles, 'vehicles per member'],
        [`${r.max_pass_hours} h`, 'longest visitor pass'],
        [r.max_active_passes, 'active passes per host'],
        [`${r.fine_due_days} days`, 'to pay a fine'],
        [`${r.appeal_window_days} days`, 'to appeal a fine'],
        [r.suspend_after_overdue, 'overdue fines suspend permits'],
        [`${r.log_retention_days} days`, 'access-log retention'],
        [`${r.max_response_seconds} s`, 'gate decision target'],
      ].map(([value, label]) => ruleTile(value, label))))),

    h('section', { class: 'section' }, h('div', { class: 'container' }, h('div', { class: 'cta' },
      h('h2', null, 'Ready to park?'),
      h('p', null, 'Sign in with a demo account, or watch the gate make decisions in the simulator.'),
      h('div', { class: 'hero-cta' },
        h('a', { class: 'btn btn-primary btn-lg', href: state.user ? '#/app' : '#/login' }, state.user ? 'Open dashboard' : 'Sign in'),
        h('a', { class: 'btn btn-lg', href: '#/gate' }, 'Open gate simulator'))))),

    h('footer', { class: 'footer' }, h('div', { class: 'container' }, brand(), h('span', { class: 'spacer' }),
      h('span', null, 'Software Engineering course project · Cairo University (FCAI) · Team T6 · Prototype: payments, cameras and barriers are simulated.')))));
  window.scrollTo(0, 0);
  root.querySelectorAll('.hv-step').forEach((step, i) => step.style.setProperty('--i', String(i)));
  startTraffic(heroCanvas);
  tiltOnPointer(root.querySelector('.hero'), root.querySelector('.hero-visual'));
  revealOnScroll(root);
}

// ---------------------------------------------------------------- sign in
const DEMO_ACCOUNTS = [
  ['Student', 'student@campus.edu', 'student123'],
  ['Faculty / Staff', 'staff@campus.edu', 'staff1234'],
  ['Security Officer', 'security@campus.edu', 'security123'],
  ['Parking Admin', 'admin@campus.edu', 'admin1234'],
  ['IT Admin', 'it@campus.edu', 'itadmin123'],
];

function renderLogin() {
  document.title = tr('Sign in · Smart Campus Parking');
  renderSeq++;
  const form = buildForm({
    grid: false, submit: 'Sign in', submitClass: 'btn-primary btn-block',
    fields: [
      { name: 'email', label: 'Email', type: 'email', placeholder: 'you@campus.edu', required: true, autocomplete: 'username' },
      { name: 'password', label: 'Password', type: 'password', placeholder: 'Your password', required: true, autocomplete: 'current-password' },
    ],
    onSubmit: async ({ email }) => {
      const data = await POST('/login', { email, password: form.inputs.password.value });
      setSession(data.token, data.user);
      go('#/app');
    },
  });
  const fill = (email, password) => () => {
    form.inputs.email.value = email; form.inputs.password.value = password; form.requestSubmit();
  };
  root.replaceChildren(h('div', { class: 'auth-wrap' },
    h('aside', { class: 'auth-side' }, brand(),
      h('h2', null, 'Your campus parking, in one account.'),
      h('p', null, 'Manage vehicles and permits, pay or appeal fines, invite visitors and see free spaces before you leave home.'),
      h('p', { class: 'dim' }, 'Five wrong passwords lock an account for 15 minutes.')),
    h('main', { class: 'auth-main' }, h('div', { class: 'auth-card' },
      h('h1', null, 'Sign in'), h('p', null, 'Use your university account to continue.'),
      form,
      h('div', { class: 'demo' }, h('div', { class: 'demo-title' }, 'Demo accounts (click to sign in)'),
        h('div', { class: 'demo-list' }, DEMO_ACCOUNTS.map(([role, email, password]) => h('button',
          { class: 'demo-btn', type: 'button', onclick: fill(email, password) }, h('strong', null, role), h('span', null, email))))),
      h('div', { class: 'auth-links' }, h('a', { class: 'btn btn-ghost btn-sm', href: '#/' }, 'Back to home'), langButton(),
        h('a', { class: 'btn btn-ghost btn-sm', href: '#/gate' }, icon('gate'), 'Gate simulator'))))));
  form.inputs.email.focus();
}

// ---------------------------------------------------------------- app shell
const NAV = {
  MEMBER: [['overview', 'Overview', 'grid'], ['vehicles', 'Vehicles', 'car'], ['permits', 'Permits', 'permit'],
    ['fines', 'Fines', 'receipt'], ['passes', 'Visitor passes', 'ticket'], ['availability', 'Availability', 'gauge'],
    ['notifications', 'Notifications', 'bell']],
  SECURITY_OFFICER: [['log-violation', 'Log violation', 'alert'], ['my-reports', 'My reports', 'list'],
    ['availability', 'Availability', 'gauge']],
  PARKING_ADMIN: [['dashboard', 'Dashboard', 'grid'], ['requests', 'Permit requests', 'permit'], ['appeals', 'Appeals', 'receipt'],
    ['zones', 'Zones', 'sliders'], ['reports', 'Reports', 'chart'], ['notifications', 'Notifications', 'bell']],
  IT_ADMIN: [['gates', 'Gate control', 'gate'], ['maintenance', 'Maintenance', 'trash'], ['availability', 'Availability', 'gauge']],
};
const navFor = (user) => NAV[user.role] || NAV.MEMBER;
let currentSlot = null;
let currentView = null;
const refresh = () => currentSlot && mount(currentSlot, currentView, true);

function renderApp(section) {
  const user = state.user;
  const nav = navFor(user);
  const entry = nav.find(([id]) => id === section);
  if (!entry) return go(`#/app/${nav[0][0]}`);
  document.title = tr(`${entry[1]} · Smart Campus Parking`);
  const initials = user.name.split(/\s+/).map((w) => w[0]).join('').slice(0, 2).toUpperCase();
  const slot = h('div', { class: 'main-inner' });
  root.replaceChildren(h('div', { class: 'shell' },
    h('aside', { class: 'sidebar' }, brand(ROLE_LABEL[user.role]),
      h('nav', { class: 'nav', 'aria-label': 'Sections' },
        h('div', { class: 'nav-label' }, 'Workspace'),
        nav.map(([id, label, ic]) => h('a', { class: `nav-link${id === section ? ' active' : ''}`, href: `#/app/${id}`,
          'aria-current': id === section ? 'page' : null }, icon(ic), label)),
        h('div', { class: 'nav-label' }, 'Tools'),
        h('a', { class: 'nav-link', href: '#/gate' }, icon('gate'), 'Gate simulator')),
      h('div', { class: 'side-foot' },
        h('div', { class: 'user-chip' }, h('span', { class: 'avatar', 'aria-hidden': 'true' }, initials),
          h('div', null, h('strong', null, user.name), h('span', null, user.email))),
        h('div', { class: 'side-actions' }, langButton(),
          h('button', { class: 'btn btn-ghost btn-sm', type: 'button', onclick: logout }, icon('logout'), 'Sign out')))),
    h('main', { class: 'main' }, slot)));
  currentSlot = slot;
  currentView = VIEWS[section];
  window.scrollTo(0, 0);
  mount(slot, currentView);
}

async function logout() {
  try { await POST('/logout'); } catch (_) { /* session may already be gone */ }
  setSession('', null);
  go('#/');
}

// ---------------------------------------------------------------- member views
async function viewOverview() {
  const [v, p, f, vp, z, n] = await Promise.all([GET('/vehicles'), GET('/permits'), GET('/fines'), GET('/passes'),
    GET('/zones'), GET('/notifications')]);
  const active = p.permits.filter((x) => x.status === 'ACTIVE').length;
  const pending = p.permits.filter((x) => x.status === 'PENDING').length;
  const suspended = p.permits.some((x) => x.status === 'SUSPENDED');
  return [
    pageHead(`Welcome, ${state.user.name.split(' ')[0]}`, 'Your vehicles, permits and fines at a glance.'),
    h('div', { class: 'stack' },
      suspended && h('div', { class: 'form-error' }, icon('alert'),
        h('span', null, 'Your permit is suspended because of overdue fines. Pay them to get it reinstated.')),
      h('div', { class: 'grid grid-4' },
        stat('Vehicles', v.vehicles.length, `of ${v.limit} allowed`, 'car'),
        stat('Active permits', active, pending ? `${pending} awaiting review` : 'No request pending', 'permit'),
        stat('Outstanding fines', f.outstanding, f.overdue ? `${f.overdue} overdue` : 'Nothing overdue', 'receipt', 'EGP'),
        stat('Active visitor passes', vp.active, `of ${vp.limit} allowed`, 'ticket')),
      h('div', { class: 'split' },
        card('Parking availability', zoneMeters(z.zones), { flush: false, sub: 'Live free spaces per zone',
          actions: h('a', { class: 'btn btn-ghost btn-sm', href: '#/app/availability' }, 'Details') }),
        card('Latest notifications', notificationFeed(n.notifications, 4),
          { actions: h('a', { class: 'btn btn-ghost btn-sm', href: '#/app/notifications' }, 'View all') }))),
  ];
}

const findCar = (vehicle) => (e) => runAction(e.currentTarget, async () => {
  const { guidance } = await GET(`/vehicles/${vehicle.id}/guidance`);
  if (!guidance) throw new Error('This vehicle is not on campus right now.');
  openGuidance(guidance, vehicle.plate);
});

/** Sold or replaced a car: removing it frees one of the two vehicle places. */
const removeVehicle = (vehicle) => () => confirmDialog({
  title: `Remove ${vehicle.plate}`, confirm: 'Remove vehicle', confirmClass: 'btn-danger',
  message: 'Use this when you sold or no longer use this car. Its permit is revoked and the plate will no ' +
    'longer open a gate. Fines already issued stay on your account.',
  action: async () => {
    await POST(`/vehicles/${vehicle.id}/remove`);
    toast(`Vehicle ${vehicle.plate} removed.`);
    refresh();
  },
});

async function viewVehicles() {
  const { vehicles, limit } = await GET('/vehicles');
  const form = buildForm({
    submit: 'Register vehicle',
    fields: [
      { name: 'plate', label: 'Plate number', placeholder: 'ABC 1234', required: true, wide: true, hint: '3 to 10 letters or digits.', attrs: { maxlength: 10 } },
      { name: 'make', label: 'Make', placeholder: 'Toyota' },
      { name: 'model', label: 'Model', placeholder: 'Yaris' },
      { name: 'color', label: 'Colour', placeholder: 'White', wide: true },
    ],
    onSubmit: async (values) => {
      const { vehicle } = await POST('/vehicles', values);
      toast(`Vehicle ${vehicle.plate} registered.`);
      refresh();
    },
  });
  return [
    pageHead('Vehicles', `You can register up to ${limit} vehicles. Each plate can belong to one member only.`),
    h('div', { class: 'split' },
      card('My vehicles', table([
        { label: 'Plate', cell: (r) => plate(r.plate) },
        { label: 'Vehicle', cell: (r) => [r.color, r.make, r.model].filter(Boolean).join(' ') || h('span', { class: 'dim' }, 'Not specified') },
        { label: 'Permit', cell: (r) => (r.permit_status ? badge(r.permit_status) : h('span', { class: 'dim' }, 'No permit')) },
        { label: 'Location', cell: (r) => (r.parked_zone
          ? mainSub(badge('ACTIVE', r.parked_label ? `Bay ${r.parked_label}` : 'On campus'), r.parked_zone)
          : h('span', { class: 'dim' }, 'Not on campus')) },
        { label: '', cls: 'actions', cell: (r) => h('div', { class: 'row-actions' },
          r.parked_zone && h('button', { class: 'btn btn-sm', onclick: findCar(r) }, icon('car'), 'Find my car'),
          h('button', { class: 'btn btn-sm btn-ghost btn-remove', onclick: removeVehicle(r),
            title: r.parked_zone ? 'Drive the car out before removing it.' : null }, icon('trash'), 'Remove')) },
      ], vehicles, empty('No vehicles yet', 'Register your first vehicle to request a permit.', 'car')), { sub: `${vehicles.length} of ${limit} registered` }),
      card('Register a vehicle', vehicles.length >= limit
        ? h('div', { class: 'note' }, icon('info'), h('span', null, `You have reached the limit of ${limit} vehicles.`,
          ' ', 'Sold a car? Remove it from the list to register another one.'))
        : form, { flush: false })),
  ];
}

async function viewPermits() {
  const [{ permits }, { vehicles }, { zones }] = await Promise.all([GET('/permits'), GET('/vehicles'), GET('/zones')]);
  const myType = state.user.role === 'STUDENT' ? 'STUDENT' : 'FACULTY_STAFF';
  const form = vehicles.length ? buildForm({
    grid: false, submit: 'Send request',
    fields: [
      { name: 'vehicle_id', label: 'Vehicle', type: 'select', options: vehicles.map((v) => ({ value: v.id, label: v.plate })) },
      { name: 'zone_id', label: 'Zone', type: 'select', hint: 'Zones marked "not eligible" do not accept your permit type.',
        options: zones.map((z) => ({ value: z.id, label: z.allowed_permit_types.includes(myType) ? z.name : `${z.name} (not eligible)` })) },
    ],
    onSubmit: async (values) => {
      await POST('/permits', values);
      toast('Permit request sent for review.');
      refresh();
    },
  }) : h('div', { class: 'note' }, icon('info'), h('span', null, 'Register a vehicle first, then request a permit for it. ',
    h('a', { href: '#/app/vehicles', class: 'btn btn-sm' }, 'Go to vehicles')));
  return [
    pageHead('Permits', 'A permit links one vehicle to one zone until the end of the semester.'),
    h('div', { class: 'split' },
      card('My permits', table([
        { label: 'Vehicle', cell: (r) => plate(r.plate) },
        { label: 'Zone', cell: (r) => r.zone_name },
        { label: 'Status', cell: (r) => mainSub(badge(r.status), r.rejection_reason && `Reason: ${r.rejection_reason}`) },
        { label: 'Requested', cell: (r) => fmtDate(r.requested_at) },
        { label: 'Valid until', cell: (r) => fmtDate(r.expiry_date) },
      ], permits, empty('No permits yet', 'Your permit requests will appear here.', 'permit'))),
      card('Request a permit', form, { flush: false })),
  ];
}

function payDialog(fine) {
  confirmDialog({
    title: 'Pay fine',
    message: `Pay ${money(fine.amount)} for "${labelize(fine.violation && fine.violation.violation_type)}" with InstaPay? ` +
      'The payment gateway is simulated in this prototype: no real money moves.',
    confirm: `Pay ${money(fine.amount)}`,
    action: async () => {
      const { payment } = await POST(`/fines/${fine.id}/pay`);
      if (payment.status === 'CONFIRMED') toast(`Payment confirmed. Receipt ${payment.transaction_ref}.`);
      else toast(`Payment failed: ${payment.failure_reason || 'declined'}. The fine is still unpaid.`, 'bad');
      refresh();
    },
  });
}

function appealDialog(fine) {
  confirmDialog({
    title: 'Appeal fine',
    message: `Explain why the ${money(fine.amount)} fine should be waived. Payment is blocked while the appeal is under review.`,
    confirm: 'Submit appeal',
    fields: [
      { name: 'reason', label: 'Reason', type: 'textarea', required: true, placeholder: 'What happened?' },
      { name: 'evidence', label: 'Evidence (optional)', placeholder: 'Document or photo reference' },
    ],
    action: async (values) => {
      await POST(`/fines/${fine.id}/appeal`, values);
      toast('Appeal submitted.');
      refresh();
    },
  });
}

async function viewFines() {
  const { fines, outstanding, overdue } = await GET('/fines');
  const rules = state.meta.rules;
  return [
    pageHead('Fines', `Fines are due within ${rules.fine_due_days} days and can be appealed for ${rules.appeal_window_days} days.`),
    h('div', { class: 'stack' },
      h('div', { class: 'grid grid-3' },
        stat('Outstanding', outstanding, 'Unpaid and overdue fines', 'receipt', 'EGP'),
        stat('Overdue fines', overdue, `${rules.suspend_after_overdue} overdue fines suspend your permits`, 'alert'),
        stat('Total fines', fines.length, 'Since you joined', 'list')),
      card('My fines', table([
        { label: 'Violation', cell: (r) => mainSub(labelize(r.violation && r.violation.violation_type),
          r.violation && `${r.violation.plate} · ${fmtDateTime(r.violation.timestamp)}`) },
        { label: 'Amount', cls: 'num', cell: (r) => money(r.amount) },
        { label: 'Due', cell: (r) => fmtDate(r.due_date) },
        { label: 'Status', cell: (r) => mainSub(badge(r.status),
          r.appeal && r.appeal.status !== 'PENDING' && `Appeal ${r.appeal.status.toLowerCase()}`) },
        { label: '', cls: 'actions', cell: (r) => [
          r.payable && h('button', { class: 'btn btn-primary btn-sm', onclick: () => payDialog(r) }, 'Pay'),
          r.can_appeal && h('button', { class: 'btn btn-sm', onclick: () => appealDialog(r) }, 'Appeal'),
        ] },
      ], fines, empty('No fines', 'You have a clean record.', 'check')))),
  ];
}

function passTicket(vpass) {
  return h('div', { class: 'stack' },
    h('div', { class: 'ticket' }, h('span', { class: 'muted' }, `Pass for ${vpass.visitor_name}`),
      h('span', { class: 'ticket-token' }, vpass.token),
      h('div', { class: 'row', }, h('span', { class: 'spacer' }),
        h('button', { class: 'btn btn-sm', type: 'button', onclick: async () => {
          try { await navigator.clipboard.writeText(vpass.token); toast('Token copied.'); } catch (_) { toast('Copy failed. Select the token and copy it manually.', 'bad'); }
        } }, icon('copy'), 'Copy token'),
        h('a', { class: 'btn btn-primary btn-sm', href: `#/gate?token=${encodeURIComponent(vpass.token)}` }, icon('gate'), 'Scan at gate'),
        h('span', { class: 'spacer' }))),
    h('p', { class: 'muted' }, `Valid ${fmtDateTime(vpass.valid_from)} to ${fmtDateTime(vpass.valid_to)}. Single use. ` +
      'The token was also sent to the visitor (delivery is simulated in this prototype).'));
}

async function viewPasses() {
  const { passes, active, limit } = await GET('/passes');
  const maxHours = state.meta.rules.max_pass_hours;
  const form = buildForm({
    submit: 'Create pass',
    fields: [
      { name: 'visitor_name', label: 'Visitor name', placeholder: 'Guest Speaker', required: true },
      { name: 'contact', label: 'Phone or e-mail', placeholder: '0101 234 5678', required: true },
      { name: 'hours', label: 'Valid for (hours)', type: 'number', value: '3', required: true, hint: `Starts now. Maximum ${maxHours} hours.`,
        attrs: { min: '0.5', max: String(maxHours), step: '0.5' } },
      { name: 'plate', label: 'Visitor plate (optional)', placeholder: 'XYZ 999', attrs: { maxlength: 10 } },
    ],
    onSubmit: async (values) => {
      const hours = Number(values.hours);
      if (!Number.isFinite(hours) || hours <= 0) throw new Error('Enter how many hours the pass is valid for.');
      const data = await POST('/passes', { ...values, hours });
      toast('Visitor pass created.');
      refresh();
      openModal('Visitor pass created', passTicket(data.pass));
    },
  });
  return [
    pageHead('Visitor passes', `Single-use QR passes for your guests. Up to ${limit} active passes, ${maxHours} hours each.`),
    h('div', { class: 'split' },
      card('My passes', table([
        { label: 'Visitor', cell: (r) => mainSub(r.visitor_name, r.contact) },
        { label: 'Valid', cell: (r) => mainSub(fmtDateTime(r.valid_from), `until ${fmtDateTime(r.valid_to)}`) },
        { label: 'Status', cell: (r) => mainSub(badge(r.status), r.used_at && `Used ${fmtDateTime(r.used_at)}`) },
        { label: '', cls: 'actions', cell: (r) => r.status === 'ACTIVE' &&
          h('button', { class: 'btn btn-sm', onclick: () => openModal('Visitor pass', passTicket(r)) }, icon('qr'), 'Show') },
      ], passes, empty('No visitor passes', 'Create a pass and share the token with your guest.', 'ticket')), { sub: `${active} of ${limit} active` }),
      card('New visitor pass', form, { flush: false })),
  ];
}

async function viewAvailability() {
  const { zones } = await GET('/zones');
  const free = zones.reduce((sum, z) => sum + z.available, 0);
  const capacity = zones.reduce((sum, z) => sum + z.capacity, 0);
  return [
    pageHead('Availability', 'Free spaces update whenever a vehicle passes a gate.',
      h('button', { class: 'btn', onclick: refresh }, 'Refresh')),
    h('div', { class: 'stack' },
      h('div', { class: 'grid grid-3' },
        stat('Free spaces', free, `of ${capacity} across campus`, 'gauge'),
        stat('Zones', zones.length, `${zones.filter((z) => z.available <= 0).length} full`, 'grid'),
        stat('Gates', zones.reduce((sum, z) => sum + z.gates.length, 0), 'Entry and exit points', 'gate')),
      card('Zones', zoneMeters(zones), { flush: false }),
      card('Zone details', table([
        { label: 'Zone', cell: (r) => r.name },
        { label: 'Accepts', cell: (r) => listText(r.allowed_permit_types.map((t) => ROLE_LABEL[t] || labelize(t))) },
        { label: 'Gates', cell: (r) => listText(r.gates.map((g) => `${tr(g.name)} (${g.id})`)) },
        { label: 'Occupied', cls: 'num', cell: (r) => r.occupied },
        { label: 'Free', cls: 'num', cell: (r) => r.available },
        { label: 'Capacity', cls: 'num', cell: (r) => r.capacity },
      ], zones, empty('No zones', 'No parking zones are configured.')))),
  ];
}

async function viewNotifications() {
  const { notifications } = await GET('/notifications');
  return [
    pageHead('Notifications', 'In-app messages about your permits, fines, appeals and gates.'),
    card('All notifications', notificationFeed(notifications), { sub: `${notifications.length} messages` }),
  ];
}

// ---------------------------------------------------------------- security officer views
async function viewLogViolation() {
  const types = state.meta.violation_types;
  const result = h('div');
  const form = buildForm({
    submit: 'Log violation',
    fields: [
      { name: 'plate', label: 'Plate number', placeholder: 'ABC 1234', required: true, attrs: { maxlength: 10 } },
      { name: 'type', label: 'Violation type', type: 'select',
        options: types.map((t) => ({ value: t.value, label: `${labelize(t.value)} (${t.base_fine} EGP base)` })) },
      { name: 'photo_ref', label: 'Photo evidence', type: 'file', wide: true, attrs: { accept: 'image/*' },
        hint: 'A photo is mandatory. Prototype: only the file name is stored, the image is not uploaded.' },
    ],
    onSubmit: async (values, formEl) => {
      const { violation, fine } = await POST('/officer/violations', values);
      formEl.reset();
      toast('Violation recorded.');
      result.replaceChildren(card('Last violation logged', h('div', { class: 'stack' },
        h('div', { class: 'row' }, plate(violation.plate), badge(violation.status), h('span', { class: 'muted' }, labelize(violation.violation_type))),
        fine
          ? h('div', { class: 'note' }, icon('receipt'), h('span', null, `A fine of ${money(fine.amount)} was issued to the owner, due ${fmtDate(fine.due_date)}.`))
          : h('div', { class: 'note' }, icon('info'), h('span', null, 'This plate is not registered. No fine was issued: the case was sent to the Parking Admin.'))),
      { flush: false }));
    },
  });
  return [
    pageHead('Log violation', 'Record a parking violation. Repeat violations in the same semester cost 1.5x, then 2x.'),
    h('div', { class: 'split' },
      h('div', { class: 'stack' }, card('New violation', form, { flush: false }), result),
      card('Fine tariff', table([
        { label: 'Violation', cell: (r) => labelize(r.value) },
        { label: 'Base fine', cls: 'num', cell: (r) => money(r.base_fine) },
      ], types, empty('No tariff', '')))),
  ];
}

const violationColumns = [
  { label: 'When', cls: 'nowrap', cell: (r) => fmtDateTime(r.timestamp) },
  { label: 'Plate', cell: (r) => plate(r.plate) },
  { label: 'Violation', cell: (r) => labelize(r.violation_type) },
  { label: 'Photo', cell: (r) => h('span', { class: 'mono muted' }, r.photo_ref) },
  { label: 'Record', cell: (r) => badge(r.status) },
  { label: 'Fine', cls: 'num', cell: (r) => (r.fine_amount == null ? h('span', { class: 'dim' }, 'None') : money(r.fine_amount)) },
  { label: 'Fine status', cell: (r) => (r.fine_status ? badge(r.fine_status) : h('span', { class: 'dim' }, '-')) },
];

async function viewMyReports() {
  const { violations } = await GET('/officer/violations');
  return [
    pageHead('My reports', 'Violations you have logged.'),
    card('Logged violations', table(violationColumns, violations,
      empty('Nothing logged yet', 'Violations you record will be listed here.', 'list')), { sub: `${violations.length} total` }),
  ];
}

// ---------------------------------------------------------------- parking admin views
const accessColumns = [
  { label: 'When', cls: 'nowrap', cell: (r) => fmtDateTime(r.timestamp) },
  { label: 'Gate', cls: 'nowrap', cell: (r) => r.gate_name },
  { label: 'Plate', cell: (r) => plate(r.plate) },
  { label: 'Method', cell: (r) => (r.method === 'MANUAL_OVERRIDE' ? 'Manual override' : r.method) },
  { label: 'Decision', cell: (r) => badge(r.decision) },
  { label: 'Details', cell: (r) => mainSub(r.reason ? labelize(r.reason) : h('span', { class: 'dim' }, '-'), r.performed_by_name && `by ${r.performed_by_name}`) },
];

async function viewDashboard() {
  const d = await GET('/admin/dashboard');
  const zones = d.occupancy.map((z) => ({ ...z, name: z.zone }));
  return [
    pageHead('Dashboard', 'Live occupancy and today\'s activity.', h('button', { class: 'btn', onclick: refresh }, 'Refresh')),
    h('div', { class: 'stack' },
      h('div', { class: 'grid grid-4' },
        stat('Pending permit requests', d.pending_permits, 'Awaiting your review', 'permit'),
        stat('Pending appeals', d.pending_appeals, 'Awaiting your decision', 'receipt'),
        stat('Violations today', d.today.violations, 'Logged by security officers', 'alert'),
        stat('Fines issued today', d.today.issued, `${money(d.today.paid)} already paid`, 'card', 'EGP')),
      h('div', { class: 'split' },
        card('Recent gate activity', table(accessColumns, d.recent_access,
          empty('No gate activity yet', 'Gate decisions appear here as vehicles arrive.', 'gate')), { sub: 'Latest 12 decisions' }),
        card('Zone occupancy', zoneMeters(zones), { flush: false,
          actions: h('a', { class: 'btn btn-ghost btn-sm', href: '#/app/zones' }, 'Manage') }))),
  ];
}

async function viewRequests() {
  const { permits } = await GET('/admin/permits/pending');
  const approve = (p) => (e) => runAction(e.currentTarget, async () => {
    const data = await POST(`/admin/permits/${p.id}/approve`);
    toast(`Permit approved until ${fmtDate(data.permit.expiry_date)}.`);
    refresh();
  });
  const reject = (p) => () => confirmDialog({
    title: 'Reject permit request', confirm: 'Reject request', confirmClass: 'btn-danger',
    message: `The member is notified with your reason. Request for ${p.plate}, ${p.zone_name}.`,
    fields: [{ name: 'reason', label: 'Reason', type: 'textarea', required: true, placeholder: 'Why is this request rejected?' }],
    action: async (values) => { await POST(`/admin/permits/${p.id}/reject`, values); toast('Request rejected.'); refresh(); },
  });
  const body = permits.length ? h('div', null, permits.map((p) => h('div', { class: 'review' },
    h('div', null,
      h('h4', null, plate(p.plate), p.member_name, h('span', { class: 'badge' }, ROLE_LABEL[p.member_role] || p.member_role)),
      h('dl', null,
        h('div', null, h('dt', null, 'Zone'), h('dd', null, p.zone_name)),
        h('div', null, h('dt', null, 'Vehicle'), h('dd', null, p.vehicle || 'Not specified')),
        h('div', null, h('dt', null, 'Email'), h('dd', null, p.member_email)),
        h('div', null, h('dt', null, 'Requested'), h('dd', null, fmtDateTime(p.requested_at))))),
    h('div', { class: 'review-actions' },
      h('button', { class: 'btn btn-good', onclick: approve(p) }, icon('check'), 'Approve'),
      h('button', { class: 'btn btn-danger', onclick: reject(p) }, icon('x'), 'Reject')))))
    : empty('No pending requests', 'New permit requests will show up here.', 'check');
  return [
    pageHead('Permit requests', 'Approve or reject requests. Approved permits are valid until the end of the semester.'),
    card('Awaiting review', body, { sub: `${permits.length} pending` }),
  ];
}

async function viewAppeals() {
  const { appeals } = await GET('/admin/appeals/pending');
  const decide = (a, accept) => () => confirmDialog({
    title: accept ? 'Accept appeal' : 'Reject appeal',
    confirm: accept ? 'Accept and waive fine' : 'Reject appeal', confirmClass: accept ? 'btn-good' : 'btn-danger',
    message: accept ? `The ${money(a.fine_amount)} fine will be waived.`
      : `The ${money(a.fine_amount)} fine becomes payable again with 3 extra days.`,
    fields: [{ name: 'note', label: 'Decision note (optional)', type: 'textarea', placeholder: 'Note for the record' }],
    action: async ({ note }) => {
      await POST(`/admin/appeals/${a.id}/decide`, { accept, note });
      toast(accept ? 'Appeal accepted. Fine waived.' : 'Appeal rejected.');
      refresh();
    },
  });
  const body = appeals.length ? h('div', null, appeals.map((a) => h('div', { class: 'review' },
    h('div', null,
      h('h4', null, a.violation && plate(a.violation.plate), a.member_name, h('span', { class: 'badge tone-warn' }, money(a.fine_amount))),
      h('dl', null,
        h('div', null, h('dt', null, 'Violation'), h('dd', null, labelize(a.violation && a.violation.violation_type))),
        h('div', null, h('dt', null, 'Logged'), h('dd', null, fmtDateTime(a.violation && a.violation.timestamp))),
        h('div', null, h('dt', null, 'Photo'), h('dd', { class: 'mono' }, (a.violation && a.violation.photo_ref) || '-')),
        h('div', null, h('dt', null, 'Appealed'), h('dd', null, fmtDateTime(a.submitted_at)))),
      h('blockquote', null, a.reason, a.evidence && h('div', { class: 'dim' }, `Evidence: ${a.evidence}`))),
    h('div', { class: 'review-actions' },
      h('button', { class: 'btn btn-good', onclick: decide(a, true) }, icon('check'), 'Accept'),
      h('button', { class: 'btn btn-danger', onclick: decide(a, false) }, icon('x'), 'Reject')))))
    : empty('No pending appeals', 'Appeals submitted by members will show up here.', 'check');
  return [
    pageHead('Appeals', 'Accepting an appeal waives the fine. Rejecting it returns the fine with a 3-day extension.'),
    card('Awaiting decision', body, { sub: `${appeals.length} pending` }),
  ];
}

async function viewZones() {
  const { zones } = await GET('/zones');
  const save = (zone, input) => (e) => runAction(e.currentTarget, async () => {
    const capacity = Number(input.value);
    if (!Number.isInteger(capacity)) throw new Error('Capacity must be a whole number.');
    await POST(`/admin/zones/${zone.id}/capacity`, { capacity });
    toast(`${zone.name} capacity set to ${capacity}.`);
    refresh();
  });
  return [
    pageHead('Zones', 'Change the capacity of a zone. It cannot go below the current occupancy.'),
    h('div', { class: 'stack' },
      card('Capacity', table([
        { label: 'Zone', cell: (r) => mainSub(r.name, listText(r.gates.map((g) => `${tr(g.name)} (${g.id})`))) },
        { label: 'Accepts', cell: (r) => listText(r.allowed_permit_types.map((t) => ROLE_LABEL[t] || labelize(t))) },
        { label: 'Occupied', cls: 'num', cell: (r) => r.occupied },
        { label: 'Free', cls: 'num', cell: (r) => r.available },
        { label: 'Capacity', cls: 'actions', cell: (r) => {
          const input = h('input', { class: 'input input-sm', type: 'number', min: String(Math.max(1, r.occupied)), step: '1',
            value: String(r.capacity), 'aria-label': `Capacity of ${r.name}` });
          return [input, ' ', h('button', { class: 'btn btn-sm btn-primary', onclick: save(r, input) }, 'Save')];
        } },
      ], zones, empty('No zones', 'No parking zones are configured.'))),
      card('Occupancy', zoneMeters(zones), { flush: false })),
  ];
}

async function viewReports() {
  const today = new Date();
  const from = new Date(today); from.setDate(from.getDate() - 30);
  const startInput = h('input', { class: 'input', type: 'date', id: 'rep-start', value: isoDay(from) });
  const endInput = h('input', { class: 'input', type: 'date', id: 'rep-end', value: isoDay(today) });
  const out = h('div', { class: 'stack' });
  const run = async () => {
    out.replaceChildren(h('div', { class: 'loading' }, h('span', { class: 'spinner' }), 'Loading...'));
    try {
      const r = await GET(`/admin/report?start=${encodeURIComponent(startInput.value)}&end=${encodeURIComponent(endInput.value)}`);
      out.replaceChildren(
        h('div', { class: 'grid grid-3' },
          stat('Violations', r.count, `${fmtDate(r.start)} to ${fmtDate(r.end)}`, 'alert'),
          stat('Fines issued', r.total_issued, 'Total amount', 'receipt', 'EGP'),
          stat('Fines paid', r.total_paid, 'Collected so far', 'card', 'EGP')),
        card('By violation type', table([
          { label: 'Type', cell: (x) => labelize(x.type) },
          { label: 'Count', cls: 'num', cell: (x) => x.count },
        ], r.by_type, empty('No violations', 'Nothing was logged in this period.', 'check'))),
        card('Violations in period', table(violationColumns, r.violations,
          empty('No violations', 'Nothing was logged in this period.', 'check'))));
    } catch (err) {
      out.replaceChildren(errorBox(err.message));
    }
  };
  const { overrides } = await GET('/admin/overrides');
  await run();
  return [
    pageHead('Reports', 'Violations and fines for a date range, plus every manual gate override.'),
    h('div', { class: 'stack' },
      card('Violation report', h('form', { class: 'row', onsubmit: (e) => { e.preventDefault(); run(); } },
        h('div', { class: 'field' }, h('label', { for: 'rep-start' }, 'From'), startInput),
        h('div', { class: 'field' }, h('label', { for: 'rep-end' }, 'To'), endInput),
        h('span', { class: 'spacer' }),
        h('button', { class: 'btn btn-primary', type: 'submit' }, 'Run report')), { flush: false }),
      out,
      card('Manual gate overrides', table(accessColumns.filter((c) => !['Plate', 'Method'].includes(c.label)), overrides,
        empty('No overrides', 'Manual gate openings by IT admins are listed here.', 'gate')), { sub: `${overrides.length} recorded` })),
  ];
}

// ---------------------------------------------------------------- IT admin views
async function viewGates() {
  const [{ zones }, { overrides }] = await Promise.all([GET('/zones'), GET('/it/overrides')]);
  const gates = zones.flatMap((z) => z.gates.map((g) => ({ ...g, zone_name: z.name })));
  const override = (g) => () => confirmDialog({
    title: `Open ${g.name} manually`, confirm: 'Open gate', confirmClass: 'btn-primary',
    message: 'The barrier opens once. The override is logged with your name and the Parking Admin is notified.',
    fields: [{ name: 'reason', label: 'Reason', type: 'textarea', required: true, placeholder: 'e.g. camera failure' }],
    action: async ({ reason }) => { await POST('/it/override', { gate_id: g.id, reason }); toast(`${g.name} opened.`); refresh(); },
  });
  return [
    pageHead('Gate control', 'Open a gate manually when the camera or the automatic decision fails.'),
    h('div', { class: 'stack' },
      card('Gates', table([
        { label: 'Gate', cell: (r) => mainSub(r.name, r.id) },
        { label: 'Zone', cell: (r) => r.zone_name },
        { label: 'Camera', cell: (r) => (r.lpr_online ? badge('ACTIVE', 'Online') : badge('FAILED', 'Offline')) },
        { label: 'Barrier', cell: (r) => (r.barrier_responsive ? badge('ACTIVE', 'Responsive') : badge('FAILED', 'Not responding')) },
        { label: '', cls: 'actions', cell: (r) => h('button', { class: 'btn btn-sm btn-primary', onclick: override(r) }, icon('gate'), 'Manual override') },
      ], gates, empty('No gates', 'No gates are configured.'))),
      card('My overrides', table(accessColumns.filter((c) => !['Plate', 'Method'].includes(c.label)), overrides,
        empty('No overrides yet', 'Gates you open manually are listed here.', 'gate')), { sub: `${overrides.length} recorded` })),
  ];
}

async function viewMaintenance() {
  const days = state.meta.rules.log_retention_days;
  const purge = () => confirmDialog({
    title: 'Purge old access logs', confirm: 'Purge logs', confirmClass: 'btn-danger',
    message: `Gate access logs older than ${days} days are deleted permanently. This cannot be undone.`,
    action: async () => {
      const { removed } = await POST('/it/purge');
      toast(removed ? `${removed} log entries removed.` : `Nothing to purge: no log is older than ${days} days.`);
    },
  });
  return [
    pageHead('Maintenance', 'Housekeeping tasks for the system.'),
    card('Access-log retention', h('div', { class: 'stack' },
      h('p', { class: 'muted' }, `Gate access logs are kept for ${days} days. Purging removes every older entry.`),
      h('div', null, h('button', { class: 'btn btn-danger', onclick: purge }, icon('trash'), `Purge logs older than ${days} days`))),
    { flush: false }),
  ];
}

const VIEWS = {
  overview: viewOverview, vehicles: viewVehicles, permits: viewPermits, fines: viewFines, passes: viewPasses,
  availability: viewAvailability, notifications: viewNotifications,
  'log-violation': viewLogViolation, 'my-reports': viewMyReports,
  dashboard: viewDashboard, requests: viewRequests, appeals: viewAppeals, zones: viewZones, reports: viewReports,
  gates: viewGates, maintenance: viewMaintenance,
};

// ---------------------------------------------------------------- gate simulator
const GATE_MODES = [
  ['entry', 'Car arrives', 'camera', 'Plate read by the camera', 'ABC 1234'],
  ['exit', 'Car leaves', 'logout', 'Plate read by the camera', 'ABC 1234'],
  ['scan', 'Visitor scans QR', 'qr', 'QR pass token', 'Paste the pass token'],
];
const gateState = { mode: 'entry', gate: '', history: [] };

function renderGate(params) {
  document.title = tr('Gate simulator · Smart Campus Parking');
  renderSeq++;
  const gates = (state.meta && state.meta.gates) || [];
  const presetToken = params.get('token') || '';
  if (presetToken) { gateState.mode = 'scan'; }
  if (!gates.some((g) => g.id === gateState.gate)) gateState.gate = gates.length ? gates[0].id : '';
  if (presetToken) {
    const visitorGate = gates.find((g) => /visitor/i.test(`${g.name} ${g.zone}`));
    if (visitorGate) gateState.gate = visitorGate.id;
  }

  const resultSlot = h('div');
  const historySlot = h('div');
  const input = h('input', { class: 'input plate-input', id: 'gate-input', autocomplete: 'off', spellcheck: 'false', required: true });
  const inputLabel = h('label', { for: 'gate-input' });
  const modeButtons = h('div', { class: 'seg', role: 'tablist', 'aria-label': 'Event' });
  const gateButtons = h('div', { class: 'gate-picker' });
  const submit = h('button', { class: 'btn btn-primary btn-lg btn-block', type: 'submit' });
  const errorSlot = h('div');

  // The stage is built once so the car and the barrier can animate between states.
  const scene = h('div', { class: 'scene s-idle' },
    h('div', { class: 'road' }), h('div', { class: 'barrier-post' }), h('div', { class: 'gate-cam' }),
    h('div', { class: 'barrier-arm' }), h('div', { class: 'scan-beam' }),
    h('div', { class: 'car' }, h('div', { class: 'car-cabin' }), h('div', { class: 'car-body' }),
      h('div', { class: 'car-light' }), h('div', { class: 'car-wheel w1' }), h('div', { class: 'car-wheel w2' })));
  const lamp = h('div', { class: 'result-lamp' });
  const verdictSlot = h('div', { class: 'result-body' });
  const resultCard = h('div', { class: 'result' }, h('div', { class: 'result-stage', 'aria-hidden': 'true' }, scene, lamp), verdictSlot);
  resultSlot.append(resultCard);

  /** idle | approach | granted | denied. Exits are mirrored: the car leaves from the other side. */
  function setScene(name, mirrored) {
    scene.className = 'scene';
    void scene.offsetWidth;                          // restart the CSS animations
    scene.className = `scene s-${name}${mirrored ? ' mirror' : ''}`;
  }

  function setVerdict(state, lampBadge, iconName, title, text, zone, extra) {
    resultCard.className = `result${state ? ` is-${state}` : ''}`;
    lamp.replaceChildren(lampBadge);
    verdictSlot.replaceChildren(...[
      h('div', { class: 'verdict', role: 'status' }, h('span', { class: 'verdict-icon' }, icon(iconName)),
        h('div', null, h('h3', null, title), h('p', null, text))),
      extra,
      zone && h('div', { class: 'result-meter' }, zoneMeter({ ...zone, occupied: zone.capacity - zone.available })),
    ].filter(Boolean));
  }

  function showResult(res, subject) {
    if (!res) {
      return setVerdict('', badge('', 'Barrier closed'), 'gate', 'Waiting for a vehicle',
        'Choose a gate, enter a plate or token and send the event.');
    }
    const granted = res.decision === 'GRANTED';
    return setVerdict(granted ? 'granted' : 'denied', badge(res.decision, granted ? 'Barrier open' : 'Barrier closed'),
      granted ? 'check' : 'x', granted ? 'Access granted' : 'Access denied',
      `${subject}${res.reason && res.reason !== 'exit' ? ` · ${labelize(res.reason)}` : ''}`, res.zone,
      res.guidance && h('div', { class: 'result-guide' },
        h('button', { class: 'btn btn-primary btn-block', type: 'button', onclick: () => openGuidance(res.guidance, subject) },
          icon('arrow'), res.guidance.label ? `Guide me to my bay ${res.guidance.label}` : 'Where do I park?')));
  }

  function drawHistory() {
    historySlot.replaceChildren(card('This session', table([
      { label: 'Time', cell: (r) => r.time },
      { label: 'Gate', cell: (r) => r.gate },
      { label: 'Event', cell: (r) => r.event },
      { label: 'Plate / token', cell: (r) => (r.isToken ? h('span', { class: 'token-cell', title: r.subject }, r.subject) : plate(r.subject)) },
      { label: 'Decision', cell: (r) => mainSub(badge(r.decision), r.reason && r.reason !== 'exit' && labelize(r.reason)) },
    ], gateState.history, empty('No events yet', 'Decisions made in this browser session are listed here.', 'list')),
    { sub: 'Not stored: the server keeps the official access log' }));
  }

  function draw() {
    const mode = GATE_MODES.find((m) => m[0] === gateState.mode);
    modeButtons.replaceChildren(...GATE_MODES.map(([id, label, ic]) => h('button', { type: 'button', role: 'tab',
      class: `seg-btn${id === gateState.mode ? ' active' : ''}`, 'aria-selected': String(id === gateState.mode),
      onclick: () => { gateState.mode = id; input.value = ''; draw(); input.focus(); } }, icon(ic), label)));
    gateButtons.replaceChildren(...gates.map((g) => h('button', { type: 'button',
      class: `gate-card${g.id === gateState.gate ? ' active' : ''}`, 'aria-pressed': String(g.id === gateState.gate),
      onclick: () => { gateState.gate = g.id; draw(); } }, h('strong', null, `${g.id} · ${g.name}`), h('span', null, g.zone))));
    inputLabel.textContent = tr(mode[3]);
    input.placeholder = tr(mode[4]);
    input.classList.toggle('token', gateState.mode === 'scan');
    submit.replaceChildren(icon(mode[2]), tr(mode[1]));
  }

  const form = h('form', { class: 'form', onsubmit: async (e) => {
    e.preventDefault();
    const mode = GATE_MODES.find((m) => m[0] === gateState.mode);
    const raw = input.value.trim();
    errorSlot.replaceChildren();
    if (!raw) { errorSlot.replaceChildren(errorBox(gateState.mode === 'scan' ? 'Enter the QR token.' : 'Enter a plate number.')); return; }
    const isToken = gateState.mode === 'scan';
    const subject = isToken ? raw : raw.toUpperCase().split(/\s+/).join(' ');
    submit.disabled = true;
    const mirrored = gateState.mode === 'exit';
    setScene('approach', mirrored);
    setVerdict('checking', badge('PENDING', 'Checking'), isToken ? 'qr' : 'camera',
      isToken ? 'Scanning the pass' : 'Reading the plate', 'Waiting for the decision...');
    try {
      // the request and the drive-up run together; the verdict lands when the car reaches the barrier
      const [outcome] = await Promise.all([
        POST(`/gate/${gateState.mode}`, isToken ? { token: raw, gate_id: gateState.gate } : { plate: raw, gate_id: gateState.gate })
          .then((res) => ({ res }), (error) => ({ error })),
        sleep(reducedMotion() ? 0 : 900)]);
      if (outcome.error) {
        setScene('denied', mirrored);
        setVerdict('', badge('', 'Barrier closed'), 'alert', 'No decision', 'The event could not be processed.');
        throw outcome.error;
      }
      const { res } = outcome;
      setScene(res.decision === 'GRANTED' ? 'granted' : 'denied', mirrored);
      showResult(res, isToken ? 'Visitor pass' : subject);
      const now = new Date();
      gateState.history.unshift({ time: `${pad(now.getHours())}:${pad(now.getMinutes())}:${pad(now.getSeconds())}`,
        gate: gateState.gate, event: mode[1], subject, isToken, decision: res.decision, reason: res.reason });
      gateState.history.length = Math.min(gateState.history.length, 20);
      drawHistory();
    } catch (err) {
      errorSlot.replaceChildren(errorBox(err.message));
    } finally {
      submit.disabled = false;
    }
  } },
  h('div', { class: 'field' }, h('label', null, 'Event'), modeButtons),
  h('div', { class: 'field' }, h('label', null, 'Gate'), gateButtons),
  h('div', { class: 'field' }, inputLabel, input),
  errorSlot, submit);

  root.replaceChildren(h('div', { class: 'gate-page' },
    h('nav', { class: 'lp-nav', 'aria-label': 'Main' }, h('div', { class: 'container' }, brand('Gate simulator'), h('span', { class: 'spacer' }), langButton('btn btn-ghost'),
      h('a', { class: 'btn btn-ghost', href: '#/' }, 'Home'),
      state.user ? h('a', { class: 'btn btn-primary', href: '#/app' }, 'Dashboard') : h('a', { class: 'btn btn-primary', href: '#/login' }, 'Sign in'))),
    h('main', { class: 'gate-main' }, h('div', { class: 'container' },
      pageHead('Gate simulator', 'Stands in for the plate-recognition cameras, QR scanners and barriers. Every event is decided by the real system.'),
      gates.length ? h('div', { class: 'stack' },
        h('div', { class: 'gate-grid' }, card('Send an event', form, { flush: false }), resultSlot),
        historySlot)
        : errorBox('No gates are available. Check that the server is running, then reload the page.')))));
  draw();
  showResult(null);
  drawHistory();
  if (presetToken) input.value = presetToken;
  window.scrollTo(0, 0);
}

// ---------------------------------------------------------------- start
async function start() {
  root.replaceChildren(h('div', { class: 'loading' }, h('span', { class: 'spinner' }), 'Loading...'));
  try {
    state.meta = await GET('/meta');
  } catch (err) {
    root.replaceChildren(h('div', { class: 'container' }, h('div', { class: 'loading' }, errorBox(err.message),
      h('button', { class: 'btn', onclick: start }, 'Try again'))));
    return;
  }
  if (state.token) {
    try { state.user = (await GET('/me')).user; } catch (_) { setSession('', null); }
  }
  window.addEventListener('hashchange', route);
  route();
}

start();
