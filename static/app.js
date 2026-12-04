"use strict";
// ---------- tiny helpers ----------
const $ = s => document.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const qs = o => new URLSearchParams(o).toString();
const join = (a, b) => a ? a + "/" + b : b;
const CHUNK = 8 * 1024 * 1024;

const P = {  // icon paths (24x24, stroke)
  folder:'<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
  home:'<path d="M3 11l9-7 9 7v8a2 2 0 0 1-2 2h-4v-6H9v6H5a2 2 0 0 1-2-2z"/>',
  users:'<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><circle cx="17" cy="9" r="2.5"/><path d="M16 14.2a5 5 0 0 1 5.5 5.8"/>',
  disk:'<rect x="3" y="4" width="18" height="16" rx="2.5"/><path d="M3 14h18"/><circle cx="17" cy="17" r=".8" fill="currentColor"/>',
  trash:'<path d="M4 7h16M10 11v6M14 11v6M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12M9 7V4h6v3"/>',
  shield:'<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/>',
  gear:'<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',
  upload:'<path d="M12 16V4M7 9l5-5 5 5M4 16v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3"/>',
  download:'<path d="M12 4v12M7 11l5 5 5-5M4 20h16"/>',
  plus:'<path d="M12 5v14M5 12h14"/>',
  edit:'<path d="M4 20h4L19 9l-4-4L4 16z"/>',
  search:'<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/>',
  logout:'<path d="M15 4h3a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-3M10 17l-5-5 5-5M5 12h11"/>',
  x:'<path d="M6 6l12 12M18 6L6 18"/>',
  menu:'<path d="M4 6h16M4 12h16M4 18h16"/>',
  restore:'<path d="M3 12a9 9 0 1 0 3-6.7L3 8M3 3v5h5"/>',
  refresh:'<path d="M20 12a8 8 0 1 1-2.3-5.7L20 8M20 3v5h-5"/>',
  left:'<path d="M15 6l-6 6 6 6"/>', right:'<path d="M9 6l6 6-6 6"/>',
  file:'<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/>',
  usb:'<path d="M9 2h6v6H9zM7 8h10v8a5 5 0 0 1-10 0z"/><path d="M11 4.5h.01M13 4.5h.01"/>',
  chip:'<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',
  gauge:'<path d="M12 14l4-4"/><path d="M3.5 18a9 9 0 1 1 17 0"/>',
  tv:'<rect x="2" y="5" width="20" height="13" rx="2"/><path d="M8 21h8M12 18v3"/>',
  pc:'<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>',
  eject:'<path d="M5 15h14L12 6zM5 19h14"/>',
  link:'<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
  lock:'<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
  backup:'<path d="M12 3a9 9 0 1 0 9 9"/><path d="M12 7v5l3 2"/><path d="M17 3l4 0 0 4"/>',
  grid:'<rect x="4" y="4" width="7" height="7" rx="1.5"/><rect x="13" y="4" width="7" height="7" rx="1.5"/><rect x="4" y="13" width="7" height="7" rx="1.5"/><rect x="13" y="13" width="7" height="7" rx="1.5"/>',
  phone:'<rect x="7" y="2" width="10" height="20" rx="2.5"/><path d="M11 18h2"/>',
  activity:'<path d="M3 12h4l3-8 4 16 3-8h4"/>',
};
const ic = (n, s = 18) => `<svg width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${P[n]}</svg>`;

const KINDS = [
  ["image", "#e0567a", /\.(jpe?g|png|gif|webp|bmp|heic|avif|svg)$/i],
  ["video", "#8b5cf6", /\.(mp4|mov|mkv|webm|avi|m4v|3gp)$/i],
  ["audio", "#f97316", /\.(mp3|wav|m4a|flac|ogg|aac)$/i],
  ["pdf", "#ef4444", /\.pdf$/i],
  ["doc", "#2563eb", /\.(docx?|odt|rtf|txt|md)$/i],
  ["sheet", "#16a34a", /\.(xlsx?|csv|ods)$/i],
  ["slides", "#ea8a0c", /\.(pptx?|odp|key)$/i],
  ["archive", "#a16207", /\.(zip|rar|7z|tar|gz|bz2|xz)$/i],
  ["code", "#0891b2", /\.(py|js|ts|html?|css|json|xml|ya?ml|sh|c|cpp|h|java|ino|ini|log|conf)$/i],
  ["app", "#64748b", /\.(exe|msi|apk|dmg|deb|iso|img|bin)$/i],
];
const kindOf = it => it.dir ? ["folder", "#f5b400"] : (KINDS.find(k => k[2].test(it.name)) || ["file", "#94a3b8"]);
function fileIcon(it) {
  const [k, c] = kindOf(it);
  if (k === "folder") return `<svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true"><path d="M2.5 6.5A2 2 0 0 1 4.5 4.5h4.3l2 2.2h8.7a2 2 0 0 1 2 2v9.8a2 2 0 0 1-2 2h-15a2 2 0 0 1-2-2z" fill="${c}"/><path d="M2.5 9h19v9.5a2 2 0 0 1-2 2h-15a2 2 0 0 1-2-2z" fill="#ffc933"/></svg>`;
  const label = {image:"IMG",video:"VID",audio:"AUD",pdf:"PDF",doc:"DOC",sheet:"XLS",slides:"PPT",archive:"ZIP",code:"</>",app:"APP",file:""}[k];
  return `<svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 2h8.5L20 7.5V20a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z" fill="${c}"/><path d="M14.5 2v5.5H20" fill="#fff" opacity=".45"/><text x="12" y="17.5" font-size="5.6" font-weight="700" text-anchor="middle" fill="#fff" font-family="system-ui,sans-serif">${label}</text></svg>`;
}

function size(n) {
  if (!n) return "0 B";
  const u = ["B", "KB", "MB", "GB", "TB"]; let i = 0;
  while (n >= 1024 && i < 4) { n /= 1024; i++; }
  return (i ? n.toFixed(n < 10 ? 1 : 0) : n) + " " + u[i];
}
function when(ts) {
  if (!ts) return "—";
  const d = new Date(ts * 1000), s = (Date.now() - d) / 1000;
  if (s < 60) return "just now";
  if (s < 3600) return Math.floor(s / 60) + " min ago";
  if (s < 86400 && d.getDate() === new Date().getDate()) return d.toLocaleTimeString([], {hour:"2-digit",minute:"2-digit"});
  return d.toLocaleDateString([], {day:"numeric",month:"short",year: d.getFullYear() === new Date().getFullYear() ? undefined : "numeric"});
}
const fullDate = ts => ts ? new Date(ts * 1000).toLocaleString() : "";
function device(ua) {
  ua = ua || "";
  const os = /Android/.test(ua) ? "Android" : /iPhone|iPad/.test(ua) ? "iPhone/iPad" : /Windows/.test(ua) ? "Windows" : /Mac OS/.test(ua) ? "Mac" : /Linux/.test(ua) ? "Linux" : "Unknown";
  const br = /Edg\//.test(ua) ? "Edge" : /Chrome\//.test(ua) ? "Chrome" : /Firefox\//.test(ua) ? "Firefox" : /Safari\//.test(ua) ? "Safari" : "Browser";
  return br + " on " + os;
}
const COLORS = ["#2563eb","#db2777","#16a34a","#ea580c","#7c3aed","#0891b2","#ca8a04","#dc2626"];
const avatar = name => `background:${COLORS[[...name].reduce((a, c) => a + c.charCodeAt(0), 0) % COLORS.length]}`;

let toastT;
function toast(msg, bad) {
  const t = $("#toast"); t.textContent = msg; t.className = "toast show" + (bad ? " bad" : "");
  clearTimeout(toastT); toastT = setTimeout(() => t.className = "toast", 3200);
}

async function api(path, opt = {}) {
  const o = {method: opt.method || (opt.body !== undefined ? "POST" : "GET"), headers: {"X-NAS": "1"}};
  if (opt.body !== undefined) { o.headers["Content-Type"] = "application/json"; o.body = JSON.stringify(opt.body); }
  const r = await fetch(path, o);
  const j = await r.json().catch(() => ({}));
  if (r.status === 401 && path !== "/api/login") { showLogin(); throw new Error("Session ended, please sign in"); }
  if (!r.ok) { const er = new Error(j.error || ("Error " + r.status)); er.data = j; throw er; }
  return j;
}
const run = fn => async (...a) => { try { await fn(...a); } catch (e) { toast(e.message, true); } };

// dialog: ask({title, text, fields:[{id,label,type,value}], ok, danger}) -> values object or null
function ask({title, text = "", fields = [], ok = "OK", danger = false}) {
  const d = $("#dlg");
  $("#dlgTitle").textContent = title; $("#dlgText").textContent = text;
  $("#dlgFields").innerHTML = fields.map(f => f.type === "checkbox"
    ? `<label style="display:flex;gap:8px;align-items:center;margin-top:14px"><input type="checkbox" id="f_${f.id}" class="ck" ${f.value ? "checked" : ""}> ${esc(f.label)}</label>`
    : `<label style="display:block;margin:14px 0 6px;font-size:13px" for="f_${f.id}">${esc(f.label)}</label>` + (f.type === "select"
      ? `<select id="f_${f.id}">${f.options.map(([v, l]) => `<option value="${esc(v)}" ${v === f.value ? "selected" : ""}>${esc(l)}</option>`).join("")}</select>`
      : `<input id="f_${f.id}" type="${f.type || "text"}" value="${esc(f.value || "")}" ${f.readonly ? "readonly" : ""} ${f.placeholder ? `placeholder="${esc(f.placeholder)}"` : ""} ${f.type === "password" ? 'autocomplete="new-password"' : ""}>`)).join("");
  $("#dlgOk").textContent = ok;
  $("#dlgOk").style.background = $("#dlgOk").style.borderColor = danger ? "var(--danger)" : "";
  d.returnValue = "";
  d.showModal();
  const first = d.querySelector("#dlgFields input:not([type=checkbox])");
  if (first) { first.focus(); const dot = first.readOnly ? -1 : first.value.lastIndexOf("."); first.setSelectionRange(0, dot > 0 ? dot : first.value.length); }
  return new Promise(res => d.addEventListener("close", () => {
    if (d.returnValue !== "ok") return res(null);
    const v = {}; fields.forEach(f => { const el = $("#f_" + f.id); v[f.id] = f.type === "checkbox" ? el.checked : el.value; });
    res(v);
  }, {once: true}));
}

// ---------- state ----------
const S = {me: null, view: "files", root: "home", path: "", items: [], sel: new Set(), sort: ["name", 1], search: null, adminTab: "requests"};
// temporary passwords: easy to read out loud (no 0/O, 1/l/I)
function tempPassword() {
  const abc = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789", r = crypto.getRandomValues(new Uint32Array(10));
  return [...r].map(n => abc[n % abc.length]).join("");
}
async function giveTempPassword(name, send) {
  const v = await ask({title: `Temporary password for ${name}`, text: "They sign in with it once, then must choose their own. Tell them in person or by phone.",
    fields: [{id: "pw", label: "Temporary password", value: tempPassword()}], ok: "Set password"});
  if (!v) return false;
  await send(v.pw);
  await ask({title: "Tell them this password", text: `${name} can now sign in with: ${v.pw}. They'll be asked to choose a new one straight away.`, ok: "Done"});
  return true;
}
const rootName = r => (S.me && S.me.root_names[r]) || ({home: "My Files", shared: "Shared", disk: "Hard Disk"})[r] || "USB drive (not connected)";
const rootIcon = r => ({home: "home", shared: "users", disk: "disk"})[r] || "usb";
const speed = bps => bps >= 1048576 ? (bps / 1048576).toFixed(1) + " MB/s" : Math.round(bps / 1024) + " KB/s";
function eta(s) { if (!isFinite(s) || s <= 0) return ""; if (s < 60) return Math.ceil(s) + " s left"; if (s < 3600) return Math.ceil(s / 60) + " min left"; return (s / 3600).toFixed(1) + " h left"; }

// ---------- login ----------
function loginCard(id) {  // show one of: loginForm, regForm, forgotForm, mustForm
  for (const c of ["loginForm", "regForm", "forgotForm", "mustForm"]) $("#" + c).classList.toggle("hidden", c !== id);
  const first = $("#" + id).querySelector("input"); if (first) first.focus();
}
async function showLogin() {
  $("#app").classList.add("hidden"); $("#login").classList.remove("hidden");
  const info = await fetch("/api/info").then(r => r.json()).catch(() => ({}));
  $("#loginTitle").textContent = info.site_name || "Home NAS"; document.title = info.site_name || "Home NAS";
  $("#loginLogo").innerHTML = `<span style="color:#fff">${ic("disk", 24)}</span>`;
  $("#toReg").classList.toggle("hidden", info.register === "off");
  $("#regForm p").textContent = info.register === "open" ? "Make an account to get your own private storage." : "An admin approves new accounts before you can sign in.";
  loginCard("loginForm");
}
$("#toReg").onclick = () => { $("#regErr").textContent = ""; loginCard("regForm"); };
$("#toForgot").onclick = () => { $("#forgotErr").textContent = ""; $("#fu").value = $("#lu").value; loginCard("forgotForm"); };
document.querySelectorAll("[data-back]").forEach(b => b.onclick = () => loginCard("loginForm"));
// live "passwords match" hint
const matchHint = () => {
  const a = $("#rp").value, b = $("#rp2").value, el = $("#rpMatch");
  el.textContent = !b ? "" : a === b ? "✓ Passwords match" : "✗ Passwords don't match yet";
  el.style.color = !b ? "" : a === b ? "var(--ok)" : "var(--danger)";
};
$("#rp").oninput = $("#rp2").oninput = matchHint;
$("#regForm").addEventListener("submit", async e => {
  e.preventDefault(); const err = $("#regErr"); err.className = "err"; err.textContent = "";
  if ($("#rp").value !== $("#rp2").value) { err.textContent = "The two passwords don't match"; return; }
  try {
    const r = await api("/api/register", {body: {username: $("#ru").value, email: $("#re").value, password: $("#rp").value, password2: $("#rp2").value}});
    $("#lu").value = $("#ru").value; $("#regForm").reset(); matchHint();
    loginCard("loginForm");
    const msg = $("#loginErr"); msg.className = "err ok-msg";
    msg.textContent = r.pending ? "Account created ✓ An admin needs to approve it before you can sign in." : "Account created ✓ You can sign in now.";
  } catch (x) { err.textContent = x.message; }
});
$("#forgotForm").addEventListener("submit", async e => {
  e.preventDefault(); const err = $("#forgotErr");
  try {
    await api("/api/forgot", {body: {login: $("#fu").value}});
    err.className = "err ok-msg";
    err.textContent = "Done ✓ The admin has been asked. They'll give you a temporary password.";
  } catch (x) { err.className = "err"; err.textContent = x.message; }
});
$("#mustForm").addEventListener("submit", async e => {
  e.preventDefault(); const err = $("#mustErr"); err.textContent = "";
  if ($("#mp1").value !== $("#mp2").value) { err.textContent = "The new passwords don't match"; return; }
  try {
    await api("/api/password", {body: {old: $("#mp0").value, new: $("#mp1").value}});
    $("#mustForm").reset(); toast("Password saved ✓"); start();
  } catch (x) { err.textContent = x.message; }
});
$("#loginForm").addEventListener("submit", async e => {
  e.preventDefault(); $("#loginErr").textContent = ""; $("#loginErr").className = "err";
  const needCode = !$("#codeRow").classList.contains("hidden");
  try {
    await api("/api/login", {body: {username: $("#lu").value, password: $("#lp").value, ...(needCode ? {code: $("#lc").value} : {})}});
    $("#lp").value = $("#lc").value = ""; $("#codeRow").classList.add("hidden"); start();
  } catch (err) {
    $("#loginErr").textContent = err.message;
    if (err.data && err.data.need_code) { $("#codeRow").classList.remove("hidden"); $("#lc").value = ""; $("#lc").focus(); }
  }
});

async function start() {
  try { S.me = await api("/api/me"); } catch { return; }
  if (S.me.must_change) {  // temporary password: nothing else works until they choose their own
    $("#app").classList.add("hidden"); $("#login").classList.remove("hidden");
    return loginCard("mustForm");
  }
  $("#login").classList.add("hidden"); $("#app").classList.remove("hidden");
  document.title = S.me.site_name;
  $("#brandName").textContent = S.me.site_name;
  $("#brandLogo").innerHTML = `<span style="color:#fff;display:flex">${ic("disk", 18)}</span>`;
  $("#meName").textContent = S.me.username;
  $("#meRole").textContent = S.me.is_admin ? "Administrator" : "Member";
  $("#meAvatar").textContent = S.me.username[0].toUpperCase(); $("#meAvatar").style = avatar(S.me.username);
  renderStorage();
  go("files", "home", "");
}
// sidebar: your own allowance if you have one, otherwise the whole disk
function renderStorage() {
  const d = S.me.disk, q = S.me.quota;
  const used = q ? S.me.used : d.used, total = q || d.total, pct = Math.min(100, Math.round(used / total * 100));
  $("#storage").innerHTML = `<div style="display:flex;justify-content:space-between"><span>${q ? "Your storage" : "Disk"}</span><span>${pct}%</span></div>
    <div class="bar"><i style="width:${pct}%;${pct > 90 ? "background:var(--danger)" : pct > 75 ? "background:var(--warn)" : ""}"></i></div>
    ${size(used)} of ${size(total)}${q ? ` · <button class="linkbtn" id="moreSpace" style="font-size:12.5px">Get more</button>` : ` · ${size(d.free)} free`}`;
  const m = $("#moreSpace"); if (m) m.onclick = () => go("settings", S.root, "");
}

// ---------- navigation ----------
function renderNav() {
  const items = S.me.roots.map(r => ({id: "files:" + r, label: rootName(r), icon: rootIcon(r)}));
  items.push({id: "links", label: "Shared links", icon: "link"}, {id: "phone", label: "Phone backup", icon: "phone"}, {id: "trash", label: "Trash", icon: "trash"}, {sep: 1});
  if (S.me.is_admin) items.push({id: "admin", label: "Admin", icon: "shield"}, {id: "system", label: "Drives & System", icon: "chip"});
  items.push({id: "settings", label: "Settings", icon: "gear"});
  const cur = S.view === "files" ? "files:" + S.root : S.view;
  $("#nav").innerHTML = items.map(i => i.sep ? '<div class="nav-sep"></div>' :
    `<button class="nav ${i.id === cur ? "active" : ""}" data-nav="${i.id}">${ic(i.icon)}${esc(i.label)}${i.id === "admin" && S.me.open_requests ? `<span class="count" title="Requests waiting for you">${S.me.open_requests}</span>` : ""}</button>`).join("");
}
$("#nav").addEventListener("click", e => {
  const b = e.target.closest("[data-nav]"); if (!b) return;
  const [v, r] = b.dataset.nav.split(":");
  go(v, r || S.root, ""); $("#side").classList.remove("open");
});
$("#menuBtn").innerHTML = ic("menu", 22);
$("#menuBtn").onclick = () => $("#side").classList.toggle("open");
$("#logoutBtn").innerHTML = ic("logout");
$("#logoutBtn").onclick = run(async () => { await api("/api/logout", {body: {}}); location.hash = ""; showLogin(); });
$("#searchIcon").outerHTML = ic("search", 16);

function go(view, root, path) {
  S.view = view; S.root = root; S.path = path; S.sel.clear(); S.search = null; $("#search").value = "";
  clearInterval(S.sysTimer); clearTimeout(S.bkTimer); clearTimeout(S.liveTimer);
  $("#searchBox").classList.toggle("hidden", view !== "files");
  renderNav();
  ({files: loadFiles, trash: loadTrash, admin: loadAdmin, settings: renderSettings, system: openSystem, links: loadLinks, phone: renderPhone})[view]();
}

// ---------- files ----------
const loadFiles = run(async () => {
  const j = S.search
    ? await api("/api/search?" + qs({root: S.root, q: S.search}))
    : await api("/api/list?" + qs({root: S.root, path: S.path}));
  S.items = j.items; S.truncated = j.truncated;
  renderFiles();
});

function renderCrumbs() {
  const parts = S.path ? S.path.split("/") : [];
  let html = `<button data-crumb="">${esc(rootName(S.root))}</button>`;
  parts.forEach((p, i) => html += `<span class="sep">${ic("right", 16)}</span><button data-crumb="${esc(parts.slice(0, i + 1).join("/"))}">${esc(p)}</button>`);
  if (S.search) html += `<span class="sep">${ic("right", 16)}</span><span style="padding:4px 8px">Search: “${esc(S.search)}”</span>`;
  $("#crumbs").innerHTML = html;
}
$("#crumbs").addEventListener("click", e => {
  const b = e.target.closest("[data-crumb]"); if (b && S.view === "files") go("files", S.root, b.dataset.crumb);
});

function sorted() {
  const [k, dir] = S.sort;
  return [...S.items].sort((a, b) => (b.dir - a.dir) ||
    (k === "name" ? a.name.localeCompare(b.name, undefined, {numeric: true, sensitivity: "base"}) : (a[k] - b[k])) * dir);
}
const itemPath = it => it.path ?? join(S.path, it.name);
const THUMB_RE = /\.(jpe?g|png|gif|webp|bmp|mp4|mov|mkv|webm|avi|m4v|3gp)$/i, VIDEO_RE = /\.(mp4|mov|mkv|webm|avi|m4v|3gp)$/i;
const thumbUrl = it => "/api/thumb?" + qs({root: S.root, path: itemPath(it), v: Math.floor(it.mtime)});
const canThumb = it => !it.dir && THUMB_RE.test(it.name);
function prefGet(k, d) { try { return localStorage.getItem(k) || d; } catch { return d; } }
function prefSet(k, v) { try { localStorage.setItem(k, v); } catch {} }
S.layout = prefGet("nas-layout", "list");
// a thumbnail that fails to load is swapped for the normal file icon (no inline onerror: CSP)
$("#view").addEventListener("error", e => {
  const img = e.target;
  if (img.tagName !== "IMG" || !img.dataset.i) return;
  const it = S.list[img.dataset.i]; if (!it) return;
  const span = document.createElement("span"); span.innerHTML = fileIcon(it); img.replaceWith(span.firstChild);
}, true);

// folder sizes are counted on the NAS in the background; show "…" until they arrive
S.dsz = {};
const dsKey = it => S.root + ":" + itemPath(it);
function dsText(v) { return v ? `${size(v.size)}<span class="hide-m" style="opacity:.7"> · ${v.files.toLocaleString()} file${v.files === 1 ? "" : "s"}</span>` : `<span title="Counting…">…</span>`; }
const dirSizeHtml = (it, i) => `<span data-dsize="${i}">${dsText(S.dsz[dsKey(it)])}</span>`;
async function fillDirSizes() {
  const gen = (S.dsGen = (S.dsGen || 0) + 1), root = S.root;
  for (let tries = 0; tries < 120 && gen === S.dsGen; tries++) {
    const dirs = (S.list || []).map((it, i) => [it, i]).filter(([it]) => it.dir);
    if (!dirs.length) return;
    let sizes;
    try { ({sizes} = await api("/api/dirsizes", {body: {root, paths: dirs.map(([it]) => itemPath(it))}})); } catch { return; }
    if (gen !== S.dsGen) return;  // user moved to another folder
    let missing = 0;
    for (const [it, i] of dirs) {
      const v = sizes[itemPath(it)];
      if (!v) { missing++; continue; }
      S.dsz[dsKey(it)] = v; it.size = v.size;  // lets "sort by size" include folders
      const el = document.querySelector(`[data-dsize="${i}"]`); if (el) el.innerHTML = dsText(v);
    }
    if (!missing) return;
    await new Promise(r => setTimeout(r, tries < 10 ? 1000 : 3000));
  }
}

function gridCard(it, i) {
  const p = itemPath(it), sel = S.sel.has(p);
  return `<div class="gi ${sel ? "sel" : ""}" data-i="${i}" draggable="true">
    <input type="checkbox" class="ck gck" data-ck="${i}" ${sel ? "checked" : ""} aria-label="Select ${esc(it.name)}">
    <div class="gacts">
      <button class="icon-btn" data-act="share" data-i="${i}" title="Get share link" aria-label="Get share link">${ic("link", 16)}</button>
      <button class="icon-btn" data-act="dl" data-i="${i}" title="${it.dir ? "Download as zip" : "Download"}" aria-label="Download">${ic("download", 16)}</button>
      <button class="icon-btn" data-act="ren" data-i="${i}" title="Rename" aria-label="Rename">${ic("edit", 16)}</button>
      <button class="icon-btn" data-act="del" data-i="${i}" title="Move to trash" aria-label="Move to trash">${ic("trash", 16)}</button>
    </div>
    <div class="thumb" data-open="${i}">${canThumb(it) ? `<img src="${thumbUrl(it)}" alt="" loading="lazy" data-i="${i}">` : fileIcon(it)}
      ${VIDEO_RE.test(it.name) ? `<span class="play">▶ video</span>` : ""}</div>
    <div class="cap" data-open="${i}"><b title="${esc(it.name)}">${esc(it.name)}</b><span class="muted">${it.dir ? "Folder · " + dirSizeHtml(it, i) : size(it.size) + " · " + when(it.mtime)}</span></div>
  </div>`;
}

function renderFiles() {
  renderCrumbs();
  const list = sorted(); S.list = list;
  const n = S.sel.size;
  const arrow = k => S.sort[0] === k ? (S.sort[1] > 0 ? " ↑" : " ↓") : "";
  $("#view").innerHTML = `
  <div class="toolbar">
    ${n ? `<b>${n} selected</b>
      <button class="btn" id="bDl">${ic("download", 16)}Download</button>
      <button class="btn danger" id="bDel">${ic("trash", 16)}Move to trash</button>
      <button class="btn" id="bClr">Clear</button>`
    : S.search ? `<button class="btn" id="bClrSearch">${ic("x", 16)}Clear search</button>`
    : `<button class="btn primary" id="bUp">${ic("upload", 16)}Upload</button>
      <button class="btn" id="bUpDir">${ic("folder", 16)}Upload folder</button>
      <button class="btn" id="bMk">${ic("plus", 16)}New folder</button>`}
    <span class="grow"></span>
    <span class="muted hide-m">${S.truncated ? "Showing the first 300 matches. Type more to narrow it down" : `${list.length} ${S.search ? "match" + (list.length === 1 ? "" : "es") : "item" + (list.length === 1 ? "" : "s")}`}</span>
    <span class="seg" role="group" aria-label="Layout">
      <button id="bList" class="${S.layout === "list" ? "on" : ""}" title="List view" aria-label="List view">${ic("menu", 16)}</button>
      <button id="bGrid" class="${S.layout === "grid" ? "on" : ""}" title="Grid view (thumbnails)" aria-label="Grid view">${ic("grid", 16)}</button></span>
    <button class="icon-btn" id="bRef" title="Refresh" aria-label="Refresh">${ic("refresh")}</button>
  </div>
  <div class="content">${list.length && S.layout === "grid" ? `<div class="grid ${n ? "selecting" : ""}">${list.map(gridCard).join("")}</div>` : list.length ? `
    <div class="files"><table class="ftable">
      <colgroup><col style="width:46px"><col>${S.search ? '<col class="c-loc">' : ""}<col class="c-mod"><col class="c-size"><col class="c-act"></colgroup>
      <thead><tr>
        <th><input type="checkbox" class="ck" id="ckAll" aria-label="Select all" ${n && n === list.length ? "checked" : ""}></th>
        <th class="sort" data-sort="name">Name${arrow("name")}</th>
        ${S.search ? '<th class="hide-m">Location</th>' : ""}
        <th class="sort hide-m" data-sort="mtime">Modified${arrow("mtime")}</th>
        <th class="sort right" data-sort="size">Size${arrow("size")}</th>
        <th></th>
      </tr></thead>
      <tbody>${list.map((it, i) => {
        const p = itemPath(it);
        return `<tr data-i="${i}" draggable="true" class="${S.sel.has(p) ? "sel" : ""}">
        <td><input type="checkbox" class="ck" data-ck="${i}" ${S.sel.has(p) ? "checked" : ""} aria-label="Select ${esc(it.name)}"></td>
        <td class="n"><div class="name" data-open="${i}">${canThumb(it) ? `<img class="th" src="${thumbUrl(it)}" alt="" loading="lazy" data-i="${i}">` : fileIcon(it)}<span title="${esc(it.name)}">${esc(it.name)}</span></div></td>
        ${S.search ? (loc => `<td class="muted hide-m clip" title="${esc(loc)}"><bdi>${esc(loc)}</bdi></td>`)(rootName(S.root) + (p.includes("/") ? " / " + p.slice(0, p.lastIndexOf("/")) : "")) : ""}
        <td class="muted hide-m" title="${esc(fullDate(it.mtime))}">${when(it.mtime)}</td>
        <td class="muted right">${it.dir ? dirSizeHtml(it, i) : size(it.size)}</td>
        <td><div class="row-actions">
          <button class="icon-btn" data-act="share" data-i="${i}" title="Get share link" aria-label="Get share link">${ic("link")}</button>
          <button class="icon-btn" data-act="dl" data-i="${i}" title="${it.dir ? "Download as zip" : "Download"}" aria-label="Download">${ic("download")}</button>
          <button class="icon-btn" data-act="ren" data-i="${i}" title="Rename" aria-label="Rename">${ic("edit")}</button>
          <button class="icon-btn" data-act="del" data-i="${i}" title="Move to trash" aria-label="Move to trash">${ic("trash")}</button>
        </div></td></tr>`;}).join("")}
      </tbody></table></div>`
    : `<div class="empty">${S.search ? ic("search", 56) + "<h3>No matches</h3>" : ic("folder", 64) + "<h3>This folder is empty</h3><p>Drag files here or use Upload.</p>"}</div>`}
  </div>`;
  fillDirSizes();
}

$("#view").addEventListener("click", run(async e => {
  if (S.view !== "files") return;
  const t = e.target;
  if (t.closest("#bUp")) return $("#pickFiles").click();
  if (t.closest("#bUpDir")) return $("#pickFolder").click();
  if (t.closest("#bRef")) return loadFiles();
  if (t.closest("#bList") || t.closest("#bGrid")) { S.layout = t.closest("#bGrid") ? "grid" : "list"; prefSet("nas-layout", S.layout); return renderFiles(); }
  if (t.closest("#bClr")) { S.sel.clear(); return renderFiles(); }
  if (t.closest("#bClrSearch")) { $("#search").value = ""; S.search = null; S.sel.clear(); return loadFiles(); }
  if (t.closest("#bMk")) {
    const v = await ask({title: "New folder", fields: [{id: "name", label: "Folder name", value: "New folder"}], ok: "Create"});
    if (v) { await api("/api/mkdir", {body: {root: S.root, path: S.path, name: v.name}}); toast("Folder created"); loadFiles(); }
    return;
  }
  if (t.closest("#bDel")) return trashItems([...S.sel]);
  if (t.closest("#bDl")) {
    S.list.filter(it => S.sel.has(itemPath(it))).forEach((it, k) => setTimeout(() => download(itemPath(it), it.dir), k * 500));
    return;
  }
  if (t.id === "ckAll") { S.sel = t.checked ? new Set(S.list.map(itemPath)) : new Set(); return renderFiles(); }
  const th = t.closest("[data-sort]");
  if (th) { const k = th.dataset.sort; S.sort = [k, S.sort[0] === k ? -S.sort[1] : 1]; return renderFiles(); }
  if (t.dataset.ck !== undefined) {
    const p = itemPath(S.list[t.dataset.ck]); t.checked ? S.sel.add(p) : S.sel.delete(p); return renderFiles();
  }
  const act = t.closest("[data-act]");
  if (act) {
    const it = S.list[act.dataset.i], p = itemPath(it);
    if (act.dataset.act === "dl") return download(p, it.dir);
    if (act.dataset.act === "share") return shareItem(S.root, p, it.name);
    if (act.dataset.act === "del") return trashItems([p]);
    if (act.dataset.act === "ren") {
      const v = await ask({title: "Rename", fields: [{id: "name", label: "New name", value: it.name}], ok: "Rename"});
      if (v && v.name !== it.name) { await api("/api/rename", {body: {root: S.root, path: p, name: v.name}}); toast("Renamed"); loadFiles(); }
    }
    return;
  }
  const open = t.closest("[data-open]");
  if (open) {
    const it = S.list[open.dataset.open];
    if (it.dir) go("files", S.root, itemPath(it)); else openPreview(S.list.indexOf(it));
  }
}));

async function trashItems(paths) {
  const v = await ask({title: "Move to trash?", text: `${paths.length === 1 ? `“${paths[0].split("/").pop()}”` : paths.length + " items"} will go to Trash. You can restore within 30 days.`, ok: "Move to trash", danger: true});
  if (!v) return;
  await api("/api/delete", {body: {root: S.root, paths}});
  S.sel.clear(); toast("Moved to trash"); loadFiles();
}
const fileUrl = (p, dl) => "/api/file?" + qs({root: S.root, path: p, ...(dl ? {dl: 1} : {})});
function download(p, isDir) {
  const a = document.createElement("a");
  a.href = isDir ? "/api/zip?" + qs({root: S.root, path: p}) : fileUrl(p, 1);
  a.download = ""; document.body.append(a); a.click(); a.remove();
}

// ---------- share links ----------
function copyText(text) {  // navigator.clipboard needs https; this works on plain http too
  const t = document.createElement("textarea"); t.value = text; document.body.append(t); t.select();
  let ok = false; try { ok = document.execCommand("copy"); } catch {} t.remove(); return ok;
}
async function showLink(url) {
  if (await ask({title: "Link ready", text: "Anyone with this link can download it. It works on the home network (and from outside once remote access is set up).",
    fields: [{id: "url", label: "Link", value: url, readonly: true}], ok: "Copy link"})) toast(copyText(url) ? "Link copied" : "Select the link and copy it");
}
async function shareItem(root, path, name) {
  const v = await ask({title: `Share “${name}”`, fields: [
    {id: "days", label: "Link expires", type: "select", value: "7", options: [["1", "After 1 day"], ["7", "After 7 days"], ["30", "After 30 days"], ["90", "After 90 days"], ["0", "Never"]]},
    {id: "pw", label: "Password (optional)", type: "password", placeholder: "Leave empty for no password"}], ok: "Create link"});
  if (!v) return;
  const {token} = await api("/api/shares", {body: {root, path, days: +v.days, password: v.pw}});
  showLink(location.origin + "/s/" + token);
}
const loadLinks = run(async () => {
  $("#crumbs").innerHTML = `<button>Shared links</button>`;
  const {items} = await api("/api/shares");
  $("#view").innerHTML = `<div class="toolbar"><span class="muted">Links you've shared. Click ${ic("link", 14)} next to any file or folder to make one.</span></div>
  <div class="content">${items.length ? `<div class="files"><table>
    <thead><tr><th>Name</th>${S.me.is_admin ? '<th class="hide-m">By</th>' : ""}<th class="hide-m">Created</th><th>Expires</th><th class="right hide-m">Downloads</th><th style="width:200px"></th></tr></thead>
    <tbody>${items.map(s => `<tr style="${s.expired ? "opacity:.55" : ""}">
      <td class="n"><div class="name" style="cursor:default">${fileIcon({name: s.name, dir: s.is_dir})}<span title="${esc(rootName(s.root) + " / " + s.path)}">${esc(s.name)}</span>${s.locked ? `<span class="muted" title="Password protected">${ic("lock", 14)}</span>` : ""}</div></td>
      ${S.me.is_admin ? `<td class="hide-m">${esc(s.username)}</td>` : ""}
      <td class="muted hide-m">${when(s.created)}</td>
      <td class="muted">${s.expired ? "Expired" : s.expires ? new Date(s.expires * 1000).toLocaleDateString() : "Never"}</td>
      <td class="muted right hide-m">${s.downloads}</td>
      <td><div class="row-actions" style="opacity:1">${s.expired ? "" : `<button class="btn sm" data-copy="${esc(s.token)}">${ic("link", 14)}Copy link</button>`}
        <button class="btn sm danger" data-unshare="${esc(s.token)}">Remove</button></div></td></tr>`).join("")}
    </tbody></table></div>` : `<div class="empty">${ic("link", 56)}<h3>No shared links yet</h3><p>Use the ${ic("link", 14)} button on a file or folder.</p></div>`}</div>`;
});
$("#view").addEventListener("click", run(async e => {
  if (S.view !== "links") return;
  const c = e.target.closest("[data-copy]");
  if (c) return showLink(location.origin + "/s/" + c.dataset.copy);
  const u = e.target.closest("[data-unshare]");
  if (u && await ask({title: "Remove this link?", text: "Anyone using it will no longer be able to download.", ok: "Remove", danger: true})) {
    await api("/api/shares/" + u.dataset.unshare, {method: "DELETE"}); toast("Link removed"); loadLinks();
  }
}));

// search
$("#search").addEventListener("keydown", e => {
  if (e.key === "Enter") { const q = e.target.value.trim(); S.search = q || null; S.sel.clear(); loadFiles(); }
  if (e.key === "Escape") { e.target.value = ""; S.search = null; loadFiles(); }
});
$("#search").addEventListener("search", e => { if (!e.target.value && S.search) { S.search = null; loadFiles(); } });

// drag rows onto folders / breadcrumbs to move
let dragPaths = null;
$("#view").addEventListener("dragstart", e => {
  const tr = e.target.closest("[data-i][draggable]"); if (!tr) return;
  const p = itemPath(S.list[tr.dataset.i]);
  dragPaths = S.sel.has(p) ? [...S.sel] : [p];
  e.dataTransfer.setData("text/plain", dragPaths.join("\n")); e.dataTransfer.effectAllowed = "move";
});
$("#view").addEventListener("dragend", () => dragPaths = null);
function moveTarget(e) {
  if (!dragPaths) return null;
  const tr = e.target.closest("[data-i][draggable]");
  if (tr && S.list[tr.dataset.i].dir) return {el: tr, dest: itemPath(S.list[tr.dataset.i])};
  const cb = e.target.closest("[data-crumb]");
  if (cb && cb.dataset.crumb !== S.path) return {el: cb, dest: cb.dataset.crumb};
  return null;
}
for (const el of [$("#view"), $("#crumbs")]) {
  el.addEventListener("dragover", e => {
    const m = moveTarget(e); document.querySelectorAll(".drop-target").forEach(x => x.classList.remove("drop-target"));
    if (m && !dragPaths.includes(m.dest)) { e.preventDefault(); m.el.classList.add("drop-target"); }
  });
  el.addEventListener("drop", run(async e => {
    const m = moveTarget(e); if (!m) return;
    e.preventDefault(); e.stopPropagation();
    const paths = dragPaths; dragPaths = null;
    await api("/api/move", {body: {root: S.root, paths, dest: m.dest}});
    S.sel.clear(); toast(`Moved ${paths.length} item${paths.length > 1 ? "s" : ""}`); loadFiles();
  }));
}

// ---------- preview ----------
function previewKind(it) { const k = kindOf(it)[0]; return ["image", "video", "audio", "pdf"].includes(k) ? k : (/\.(txt|md|csv|log|json|py|js|ts|css|xml|ya?ml|ini|conf|sh|ino|c|cpp|h|java)$/i.test(it.name) ? "text" : null); }
async function openPreview(i) {
  const it = S.list[i], kind = previewKind(it);
  if (!kind) return download(itemPath(it));
  const files = S.list.map((x, k) => [x, k]).filter(([x]) => !x.dir && previewKind(x));
  const pos = files.findIndex(([, k]) => k === i);
  const url = fileUrl(itemPath(it));
  const pv = $("#preview");
  let stage = "";
  if (kind === "image") stage = `<img src="${url}" alt="${esc(it.name)}">`;
  else if (kind === "video") stage = `<video src="${url}" controls autoplay></video>`;
  else if (kind === "audio") stage = `<audio src="${url}" controls autoplay></audio>`;
  else if (kind === "pdf") stage = `<iframe src="${url}" title="${esc(it.name)}"></iframe>`;
  else stage = `<pre>Loading…</pre>`;
  pv.innerHTML = `<div class="bar2"><span class="t">${esc(it.name)}</span><span class="muted" style="color:#aaa">${size(it.size)}</span>
    <button class="icon-btn" data-pv="dl" title="Download" aria-label="Download">${ic("download", 20)}</button>
    <button class="icon-btn" data-pv="close" title="Close" aria-label="Close">${ic("x", 22)}</button></div>
    <div class="stage">${stage}</div>
    ${pos > 0 ? `<button class="nav-arrow" style="left:16px" data-pv="prev" aria-label="Previous">${ic("left", 22)}</button>` : ""}
    ${pos < files.length - 1 ? `<button class="nav-arrow" style="right:16px" data-pv="next" aria-label="Next">${ic("right", 22)}</button>` : ""}`;
  pv.classList.remove("hidden");
  pv.onclick = e => {
    const b = e.target.closest("[data-pv]");
    if (!b) { if (e.target.classList.contains("stage")) closePreview(); return; }
    ({dl: () => download(itemPath(it)), close: closePreview,
      prev: () => openPreview(files[pos - 1][1]), next: () => openPreview(files[pos + 1][1])})[b.dataset.pv]();
  };
  pv.dataset.prev = pos > 0 ? files[pos - 1][1] : ""; pv.dataset.next = pos < files.length - 1 ? files[pos + 1][1] : "";
  if (kind === "text") {
    const r = await fetch(url, {headers: {Range: "bytes=0-1048575"}});
    const txt = await r.text();
    const pre = pv.querySelector("pre"); if (pre) pre.textContent = txt + (it.size > 1048576 ? "\n\n… (first 1 MB shown — download for the full file)" : "");
  }
}
function closePreview() { const pv = $("#preview"); pv.classList.add("hidden"); pv.innerHTML = ""; }
document.addEventListener("keydown", e => {
  const pv = $("#preview"); if (pv.classList.contains("hidden")) return;
  if (e.key === "Escape") closePreview();
  if (e.key === "ArrowLeft" && pv.dataset.prev) openPreview(+pv.dataset.prev);
  if (e.key === "ArrowRight" && pv.dataset.next) openPreview(+pv.dataset.next);
});

// ---------- uploads ----------
// bytes = total queued, sent = uploaded so far; rate is a smoothed bytes/sec for the whole batch
const UP = {queue: [], active: 0, total: 0, done: 0, bytes: 0, sent: 0, rate: 0, start: 0, timer: 0, lastSent: 0, lastT: 0};
$("#upClose").innerHTML = ic("x");
$("#upClose").onclick = () => { if (!UP.active) { $("#uploads").classList.add("hidden"); $("#upList").innerHTML = ""; Object.assign(UP, {total: 0, done: 0, bytes: 0, sent: 0, rate: 0}); } };
function tickSpeed() {
  const now = performance.now(), dt = (now - UP.lastT) / 1000;
  if (dt > 0) { const inst = (UP.sent - UP.lastSent) / dt; UP.rate = UP.rate ? UP.rate * 0.7 + inst * 0.3 : inst; }
  UP.lastSent = UP.sent; UP.lastT = now; updateUpTitle();
}

function enqueue(entries, root = S.root, base = S.path) {  // entries: [{file, rel}]
  if (!entries.length) return;
  $("#uploads").classList.remove("hidden");
  for (const {file, rel} of entries) {
    const row = document.createElement("div"); row.className = "up";
    row.innerHTML = `<div class="t"><span>${esc(rel)}</span><span class="muted pc">waiting</span></div><div class="bar"><i style="width:0"></i></div>`;
    $("#upList").append(row);
    UP.queue.push({file, root, path: join(base, rel), row}); UP.total++; UP.bytes += file.size;
  }
  if (!UP.timer) { UP.start = UP.lastT = performance.now(); UP.lastSent = UP.sent; UP.timer = setInterval(tickSpeed, 1000); }
  pump();
}
function updateUpTitle() {
  if (UP.active || UP.queue.length) {
    $("#upTitle").textContent = `Uploading ${UP.done}/${UP.total}` + (UP.rate ? ` · ${speed(UP.rate)} · ${eta((UP.bytes - UP.sent) / UP.rate)}` : "");
  } else {
    const secs = (performance.now() - UP.start) / 1000;
    $("#upTitle").textContent = `${UP.done} upload${UP.done === 1 ? "" : "s"} done` + (UP.sent && secs > 0.5 ? ` · avg ${speed(UP.sent / secs)}` : "");
  }
}
function pump() {
  while (UP.active < 3 && UP.queue.length) { UP.active++; uploadOne(UP.queue.shift()).finally(() => { UP.active--; pump(); }); }
  if (!UP.active && !UP.queue.length) { clearInterval(UP.timer); UP.timer = 0; }
  updateUpTitle();
}
async function uploadOne(job) {
  const {file, row} = job, bar = row.querySelector("i"), pc = row.querySelector(".pc");
  const t0 = performance.now();
  let offset = 0;
  try {
    do {
      const blob = file.slice(offset, offset + CHUNK);
      let last = 0;
      await new Promise((res, rej) => {
        const x = new XMLHttpRequest();
        x.open("PUT", "/api/upload?" + qs({root: job.root, path: job.path, offset, total: file.size}));
        x.setRequestHeader("X-NAS", "1");
        x.upload.onprogress = e => {
          UP.sent += e.loaded - last; last = e.loaded;
          const done = offset + e.loaded, p = file.size ? done / file.size * 100 : 100;
          bar.style.width = p + "%";
          pc.textContent = Math.floor(p) + "% · " + speed(done / Math.max((performance.now() - t0) / 1000, 0.05));
        };
        x.onload = () => x.status < 300 ? res() : rej(new Error((JSON.parse(x.responseText || "{}").error) || "Upload failed"));
        x.onerror = () => rej(new Error("Network error"));
        x.send(blob);
      });
      UP.sent += blob.size - last;
      offset += blob.size;
    } while (offset < file.size);
    const secs = (performance.now() - t0) / 1000;
    bar.style.width = "100%"; pc.textContent = "✓ " + (file.size > 1048576 ? speed(file.size / secs) : ""); pc.style.color = "var(--ok)"; UP.done++;
    if (S.view === "files" && S.root === job.root && !S.search) refreshSoon();
  } catch (e) {
    UP.bytes -= file.size - offset;  // don't count the failed remainder in the ETA
    row.classList.add("fail"); pc.textContent = e.message;
  }
}
let refreshT; function refreshSoon() { clearTimeout(refreshT); refreshT = setTimeout(loadFiles, 400); }

$("#pickFiles").onchange = e => { enqueue([...e.target.files].map(f => ({file: f, rel: f.name}))); e.target.value = ""; };
$("#pickFolder").onchange = e => { enqueue([...e.target.files].map(f => ({file: f, rel: f.webkitRelativePath || f.name}))); e.target.value = ""; };

// drag files in from the computer
let dragDepth = 0;
const isFileDrag = e => e.dataTransfer && [...e.dataTransfer.types].includes("Files") && !dragPaths;
window.addEventListener("dragenter", e => { if (isFileDrag(e) && S.view === "files" && !S.search) { dragDepth++; $("#drop").classList.remove("hidden"); } });
window.addEventListener("dragleave", e => { if (isFileDrag(e) && --dragDepth <= 0) { dragDepth = 0; $("#drop").classList.add("hidden"); } });
window.addEventListener("dragover", e => { if (isFileDrag(e)) e.preventDefault(); });
window.addEventListener("drop", async e => {
  if (!isFileDrag(e)) return;
  e.preventDefault(); dragDepth = 0; $("#drop").classList.add("hidden");
  if (S.view !== "files" || S.search) return toast("Open a folder to upload into", true);
  const roots = [...e.dataTransfer.items].map(i => i.webkitGetAsEntry && i.webkitGetAsEntry()).filter(Boolean);
  const out = [];
  async function walk(entry, prefix) {
    if (entry.isFile) { const file = await new Promise((r, j) => entry.file(r, j)); out.push({file, rel: prefix + file.name}); return; }
    const reader = entry.createReader();
    for (;;) {  // readEntries returns batches until empty
      const batch = await new Promise((r, j) => reader.readEntries(r, j));
      if (!batch.length) break;
      for (const ch of batch) await walk(ch, prefix + entry.name + "/");
    }
  }
  if (roots.length) { for (const r of roots) await walk(r, ""); }
  else out.push(...[...e.dataTransfer.files].map(f => ({file: f, rel: f.name})));
  enqueue(out);
});
$("#dropIcon").innerHTML = ic("upload", 24);

// ---------- trash ----------
const loadTrash = run(async () => {
  $("#crumbs").innerHTML = `<button>Trash</button>`;
  const j = await api("/api/trash");
  $("#view").innerHTML = `
  <div class="toolbar"><span class="muted">Items are deleted forever after ${j.keep_days} days.</span><span class="grow"></span>
    ${j.items.length ? `<button class="btn danger" id="tEmpty">${ic("trash", 16)}Empty trash</button>` : ""}</div>
  <div class="content">${j.items.length ? `<div class="files"><table>
    <thead><tr><th>Name</th><th class="hide-m">Was in</th><th class="hide-m">Deleted</th><th class="right">Size</th><th style="width:200px"></th></tr></thead>
    <tbody>${j.items.map(it => `<tr>
      <td class="n"><div class="name" style="cursor:default">${fileIcon({name: it.name, dir: it.is_dir})}<span>${esc(it.name)}</span></div></td>
      <td class="muted hide-m">${esc(rootName(it.root))}${it.orig.includes("/") ? " / " + esc(it.orig.slice(0, it.orig.lastIndexOf("/"))) : ""}</td>
      <td class="muted hide-m">${when(it.ts)}</td>
      <td class="muted right">${it.is_dir ? "—" : size(it.size)}</td>
      <td><div class="row-actions" style="opacity:1">
        <button class="btn sm" data-restore="${it.id}">${ic("restore", 14)}Restore</button>
        <button class="btn sm danger" data-purge="${it.id}">Delete forever</button></div></td></tr>`).join("")}
    </tbody></table></div>` : `<div class="empty">${ic("trash", 56)}<h3>Trash is empty</h3></div>`}</div>`;
});
$("#view").addEventListener("click", run(async e => {
  if (S.view !== "trash") return;
  const t = e.target;
  const r = t.closest("[data-restore]");
  if (r) { await api("/api/trash/restore", {body: {ids: [+r.dataset.restore]}}); toast("Restored"); return loadTrash(); }
  const p = t.closest("[data-purge]");
  if (p && await ask({title: "Delete forever?", text: "This cannot be undone.", ok: "Delete forever", danger: true})) {
    await api("/api/trash/purge", {body: {ids: [+p.dataset.purge]}}); toast("Deleted forever"); return loadTrash();
  }
  if (t.closest("#tEmpty") && await ask({title: "Empty trash?", text: "Everything in your trash will be deleted forever.", ok: "Empty trash", danger: true})) {
    await api("/api/trash/purge", {body: {all: true}}); toast("Trash emptied"); loadTrash();
  }
}));

// ---------- admin ----------
const loadAdmin = run(async () => {
  $("#crumbs").innerHTML = `<button>Admin</button>`;
  const tab = S.adminTab;
  const tabs = `<div class="tabs">${[["requests", "Requests" + (S.me.open_requests ? ` (${S.me.open_requests})` : "")], ["users", "Users"], ["online", "Live activity"], ["log", "History"]].map(([k, l]) =>
    `<button class="tab ${k === tab ? "active" : ""}" data-tab="${k}">${l}</button>`).join("")}</div>`;
  let body = "";
  if (tab === "requests") {
    const {items, capacity: c} = await api("/api/admin/requests");
    const open = items.filter(r => r.status === "open"), done = items.filter(r => r.status !== "open");
    S.me.open_requests = open.length; renderNav();
    const kindTxt = {signup: "🙋 Wants to join", reset: "🔑 Forgot password", storage: "💾 Wants more space"};
    const row = r => {
      const who = `<b>${esc(r.username || "(deleted)")}</b>${r.email ? `<div class="muted" style="font-size:12px">${esc(r.email)}</div>` : ""}`;
      let what = kindTxt[r.kind] || r.kind, acts = "";
      if (r.kind === "storage") {
        // how this approval changes the disk's promises: only space not used yet counts
        const extra = Math.max(0, r.amount - r.usage) - Math.max(0, (r.quota || 0) - r.usage), after = c.room - extra;
        what += `<div style="margin-top:4px">${size(r.usage)} used of ${size(r.quota || 0)} → asks for <b>${size(r.amount)}</b></div>`
          + (r.note ? `<div class="muted" style="font-size:12.5px">“${esc(r.note)}”</div>` : "")
          + `<div style="font-size:12.5px;margin-top:4px;color:${after < 0 ? "var(--danger)" : "var(--ok)"}">${after < 0 ? `✗ Not enough disk space (${size(-after)} short)` : `✓ Fits. ${size(after)} would still be free to give`}</div>`;
        acts = `<button class="btn sm primary" data-req="${r.id}" data-act="approve" data-amount="${Math.round(r.amount / 1073741824)}" ${after < 0 ? "disabled" : ""}>Approve</button>`;
      } else if (r.kind === "signup") {
        what += `<div class="muted" style="font-size:12.5px">Gets ${size(r.amount || 0)} of storage · asked ${when(r.created)}</div>`;
        acts = `<button class="btn sm primary" data-req="${r.id}" data-act="approve" ${c.room < 0 ? "disabled" : ""}>Approve</button>`;
      } else {
        what += `<div class="muted" style="font-size:12.5px">Asked ${when(r.created)}. Set a temporary password and tell them in person.</div>`;
        acts = `<button class="btn sm primary" data-req="${r.id}" data-act="reset" data-name="${esc(r.username)}">Set temporary password</button>`;
      }
      return `<tr><td>${who}</td><td style="white-space:normal">${what}</td><td><div class="row-actions" style="opacity:1">${acts}
        <button class="btn sm danger" data-req="${r.id}" data-act="deny">${r.kind === "signup" ? "Reject" : "Deny"}</button></div></td></tr>`;
    };
    body = `<div class="stats">
      <div class="stat"><span class="muted">Disk size</span><b>${size(c.total)}</b></div>
      <div class="stat"><span class="muted">Free now</span><b>${size(c.free)}</b></div>
      <div class="stat" title="Space people are allowed to use but haven't used yet"><span class="muted">Promised, not used yet</span><b>${size(c.promised)}</b></div>
      <div class="stat" title="Free space minus what's already promised: what you can still give out"><span class="muted">Room to give</span><b style="color:${c.room < 0 ? "var(--danger)" : "var(--ok)"}">${size(Math.max(0, c.room))}</b></div>
      <div class="stat"><span class="muted">People</span><b>${c.people}</b></div></div>
    ${open.length ? `<div class="files"><table><thead><tr><th style="width:24%">Who</th><th>Request</th><th style="width:300px"></th></tr></thead><tbody>${open.map(row).join("")}</tbody></table></div>`
      : `<div class="empty">${ic("shield", 48)}<h3>No requests waiting</h3><p>Sign-ups, forgotten passwords and storage requests show up here.</p></div>`}
    ${done.length ? `<h3 style="margin:22px 0 10px">Recently handled</h3><div class="files"><table><tbody>${done.map(r => `<tr><td><b>${esc(r.username || "(deleted)")}</b></td><td>${kindTxt[r.kind] || r.kind}${r.kind === "storage" ? " · " + size(r.amount) : ""}</td>
      <td><span class="badge" style="${r.status === "denied" ? "background:color-mix(in srgb,var(--danger) 14%,transparent);color:var(--danger)" : ""}">${r.status}</span></td><td class="muted">${esc(r.decided_by || "")} · ${when(r.decided)}</td></tr>`).join("")}</tbody></table></div>` : ""}`;
  } else if (tab === "users") {
    const {users, failed_24h} = await api("/api/admin/users");
    const online = users.filter(u => u.online).length, used = users.reduce((a, u) => a + u.usage, 0);
    body = `<div class="stats">
      <div class="stat"><span class="muted">Users</span><b>${users.length}</b></div>
      <div class="stat"><span class="muted">Online now</span><b style="color:var(--ok)">${online}</b></div>
      <div class="stat"><span class="muted">Used by users</span><b>${size(used)}</b></div>
      <div class="stat"><span class="muted">Disk free</span><b>${size(S.me.disk.free)}</b></div>
      <div class="stat"><span class="muted">Failed sign-ins (24h)</span><b style="${failed_24h > 5 ? "color:var(--danger)" : ""}">${failed_24h}</b></div></div>
    <div class="panel"><h3>Add a user</h3><p class="sub">Each user gets a private “My Files” folder and access to “Shared”.</p>
      <form class="form-row" id="addUser">
        <div><label for="nu">Username</label><input type="text" id="nu" autocapitalize="none" required placeholder="e.g. dinesh"></div>
        <div><label for="np">Password</label><input type="password" id="np" autocomplete="new-password" required minlength="6"></div>
        <label style="display:flex;gap:8px;align-items:center;padding-bottom:9px"><input type="checkbox" class="ck" id="na"> Admin</label>
        <button class="btn primary">${ic("plus", 16)}Add user</button></form></div>
    <div class="files"><table><thead><tr><th>User</th><th>Status</th><th class="hide-m">Last sign-in</th><th class="right hide-m">Storage</th><th style="width:240px"></th></tr></thead>
    <tbody>${users.map(u => `<tr>
      <td><div class="name" style="cursor:default"><span class="avatar" style="${avatar(u.username)};width:28px;height:28px;font-size:13px">${esc(u.username[0].toUpperCase())}</span>
        <span><b>${esc(u.username)}</b> ${u.status === "pending" ? '<span class="badge" style="background:color-mix(in srgb,var(--warn) 20%,transparent);color:#b45309">Waiting for approval</span>' : ""} ${u.must_change ? '<span class="badge" title="Signed in with a temporary password, must choose a new one">Temp password</span>' : ""} ${u.is_admin ? '<span class="badge">Admin</span>' : ""} ${u.tfa ? '<span class="badge" style="background:color-mix(in srgb,var(--ok) 15%,transparent);color:var(--ok)">2-step</span>' : ""} ${u.username === S.me.username ? '<span class="muted">(you)</span>' : ""}</span></div></td>
      <td><span class="dot ${u.online ? "on" : ""}"></span>${u.online ? "Online" : u.last_seen ? "Seen " + when(u.last_seen) : "Never"}</td>
      <td class="muted hide-m" title="${esc(fullDate(u.last_login))}">${when(u.last_login)}</td>
      <td class="right hide-m">${u.quota ? `<div>${size(u.usage)} <span class="muted">of ${size(u.quota)}</span></div><div class="bar" style="margin:4px 0 0 auto;width:110px"><i style="width:${Math.min(100, u.usage / u.quota * 100)}%;${u.usage / u.quota > .9 ? "background:var(--danger)" : ""}"></i></div>` : `${size(u.usage)} <span class="muted">· no limit</span>`}</td>
      <td><div class="row-actions" style="opacity:1">
        <button class="btn sm" data-u="quota" data-id="${u.id}" data-name="${esc(u.username)}" data-quota="${u.quota ? Math.round(u.quota / 1073741824) : 0}">Limit</button>
        <button class="btn sm" data-u="pw" data-id="${u.id}" data-name="${esc(u.username)}">Reset password</button>
        ${u.tfa ? `<button class="btn sm" data-u="tfa" data-id="${u.id}" data-name="${esc(u.username)}" title="Use if they lost their phone">Reset 2-step</button>` : ""}
        ${u.username === S.me.username ? "" : `<button class="btn sm" data-u="role" data-id="${u.id}" data-admin="${u.is_admin}">${u.is_admin ? "Remove admin" : "Make admin"}</button>
        <button class="icon-btn" data-u="del" data-id="${u.id}" data-name="${esc(u.username)}" title="Delete user" aria-label="Delete user">${ic("trash")}</button>`}
      </div></td></tr>`).join("")}</tbody></table></div>`;
  } else if (tab === "online") {
    const [{sessions}, smb] = await Promise.all([api("/api/admin/sessions"), api("/api/admin/smb").catch(() => ({sessions: []}))]);
    const live = sessions.filter(s => s.online), idle = sessions.filter(s => !s.online);
    const row = s => `<tr>
      <td><span class="dot ${s.online ? "on" : ""}"></span><b>${esc(s.username)}</b></td>
      <td style="white-space:normal">${s.doing ? `${esc(s.doing)} <span class="muted">· ${when(s.doing_at)}</span>` : '<span class="muted">—</span>'}</td>
      <td class="hide-m">${esc(device(s.ua))}${s.current ? ' <span class="badge">You</span>' : ""}</td>
      <td class="muted hide-m">${esc(s.ip)}</td>
      <td class="muted">${s.online ? "Active now" : when(s.last_seen)}</td>
      <td class="right">${s.current ? "" : `<button class="btn sm danger" data-kick="${esc(s.id)}">Sign out</button>`}</td></tr>`;
    const head = `<thead><tr><th>User</th><th>Doing</th><th class="hide-m">Device</th><th class="hide-m">IP address</th><th>Last active</th><th></th></tr></thead>`;
    body = `<p class="muted" style="margin:0 0 12px">${ic("activity", 14)} Live: updates every 5 seconds.</p>
    <h3 style="margin:0 0 10px">On the website (${live.length} online)</h3>
    ${live.length ? `<div class="files"><table>${head}<tbody>${live.map(row).join("")}</tbody></table></div>` : `<div class="panel muted">Nobody is using the website right now.</div>`}
    <h3 style="margin:22px 0 10px">${ic("pc", 18)} Windows File Explorer (${smb.sessions.length} connected)</h3>
    ${smb.sessions.length ? `<div class="files"><table><thead><tr><th>User</th><th>Computer</th><th>Folders open</th><th>Files open now</th><th class="hide-m">Security</th></tr></thead><tbody>
      ${smb.sessions.map(c => `<tr><td><span class="dot on"></span><b>${esc(c.user)}</b></td><td class="muted">${esc(c.ip)}</td>
        <td>${esc(c.shares.join(", ") || "—")}</td>
        <td style="white-space:normal">${c.files.length ? c.files.slice(0, 5).map(f => `${f.write ? "✏️" : "📄"} ${esc(f.name.split("/").pop())}`).join("<br>") + (c.files.length > 5 ? `<br><span class="muted">+${c.files.length - 5} more</span>` : "") : '<span class="muted">—</span>'}</td>
        <td class="muted hide-m">${esc(c.dialect)}${c.encryption ? " · 🔒 " + esc(c.encryption) : ""}</td></tr>`).join("")}</tbody></table></div>`
      : `<div class="panel muted">No computers connected through File Explorer.</div>`}
    ${idle.length ? `<h3 style="margin:22px 0 10px">Signed in, not active</h3><div class="files"><table>${head}<tbody>${idle.map(row).join("")}</tbody></table></div>` : ""}`;
    clearTimeout(S.liveTimer);
    S.liveTimer = setTimeout(() => S.view === "admin" && S.adminTab === "online" && loadAdmin(), 5000);
  } else {
    const {users} = await api("/api/admin/users");
    const f = S.logUser || "";
    const {items} = await api("/api/admin/log?" + qs(f ? {user: f} : {}));
    body = `<div class="toolbar" style="padding:0 0 12px"><select id="logUser" style="width:auto"><option value="">All users</option>
      ${users.map(u => `<option ${u.username === f ? "selected" : ""}>${esc(u.username)}</option>`).join("")}</select>
      <span class="muted">Last ${items.length} events</span></div>
    <div class="files"><table><thead><tr><th>When</th><th>User</th><th>Action</th><th class="hide-m">Details</th><th class="hide-m">IP</th></tr></thead>
    <tbody>${items.map(l => `<tr><td class="muted" title="${esc(fullDate(l.ts))}">${when(l.ts)}</td><td><b>${esc(l.username)}</b></td>
      <td><span class="badge" style="${/fail|delete|removed/.test(l.action) ? "background:color-mix(in srgb,var(--danger) 14%,transparent);color:var(--danger)" : ""}">${esc(l.action)}</span></td>
      <td class="muted hide-m" style="white-space:normal;word-break:break-all">${esc(l.detail)}</td><td class="muted hide-m">${esc(l.ip)}</td></tr>`).join("")}</tbody></table></div>`;
  }
  $("#view").innerHTML = tabs + `<div class="content">${body}</div>`;
});
$("#view").addEventListener("click", run(async e => {
  if (S.view !== "admin") return;
  const t = e.target;
  const tb = t.closest("[data-tab]"); if (tb) { S.adminTab = tb.dataset.tab; return loadAdmin(); }
  const k = t.closest("[data-kick]");
  if (k) { await api("/api/admin/sessions/" + k.dataset.kick, {method: "DELETE"}); toast("Signed out"); return loadAdmin(); }
  const rq = t.closest("[data-req]");
  if (rq) {
    const url = "/api/admin/requests/" + rq.dataset.req, act = rq.dataset.act;
    if (act === "reset") {
      if (await giveTempPassword(rq.dataset.name, pw => api(url, {body: {action: "approve", password: pw}}))) toast("Temporary password set");
    } else if (act === "approve") {
      await api(url, {body: {action: "approve", ...(rq.dataset.amount ? {amount_gb: +rq.dataset.amount} : {})}}); toast("Approved ✓");
    } else if (await ask({title: "Deny this request?", ok: "Deny", danger: true})) {
      await api(url, {body: {action: "deny"}}); toast("Denied");
    }
    return loadAdmin();
  }
  const b = t.closest("[data-u]"); if (!b) return;
  const id = b.dataset.id;
  if (b.dataset.u === "pw") {
    if (await giveTempPassword(b.dataset.name, pw => api("/api/admin/users/" + id, {body: {password: pw}}))) { toast("Temporary password set"); loadAdmin(); }
  } else if (b.dataset.u === "quota") {
    const v = await ask({title: `Storage limit for ${b.dataset.name}`, text: "Only what's free on the disk (and not already promised to others) can be given.",
      fields: [{id: "q", label: "Limit", type: "select", value: b.dataset.quota, options: [["0", "No limit"], ...[...new Set([10, 25, 50, 100, 200, 300, 500, 1000, +b.dataset.quota])].filter(Boolean).sort((x, y) => x - y).map(n => [String(n), n + " GB"])]}], ok: "Save"});
    if (v) { await api("/api/admin/users/" + id, {body: {quota_gb: +v.q || null}}); toast("Limit saved"); loadAdmin(); }
  } else if (b.dataset.u === "tfa") {
    if (await ask({title: `Reset 2-step for “${b.dataset.name}”?`, text: "They can then sign in with just their password and set it up again.", ok: "Reset"})) {
      await api("/api/admin/users/" + id, {body: {reset_2fa: true}}); toast("2-step reset"); loadAdmin();
    }
  } else if (b.dataset.u === "role") {
    await api("/api/admin/users/" + id, {body: {is_admin: b.dataset.admin !== "1"}}); toast("Role updated"); loadAdmin();
  } else if (b.dataset.u === "del") {
    if (await ask({title: `Delete user “${b.dataset.name}”?`, text: "Their account is removed. Their files stay on the hard disk (NAS/users/" + b.dataset.name + ").", ok: "Delete user", danger: true})) {
      await api("/api/admin/users/" + id, {method: "DELETE"}); toast("User deleted"); loadAdmin();
    }
  }
}));
$("#view").addEventListener("submit", run(async e => {
  if (e.target.id === "addUser") {
    e.preventDefault();
    await api("/api/admin/users", {body: {username: $("#nu").value, password: $("#np").value, is_admin: $("#na").checked}});
    toast("User added"); loadAdmin();
  } else if (e.target.id === "pwForm") {
    e.preventDefault();
    if ($("#pw2").value !== $("#pw3").value) throw new Error("New passwords don't match");
    await api("/api/password", {body: {old: $("#pw1").value, new: $("#pw2").value}});
    e.target.reset(); toast("Password changed — other devices were signed out");
  } else if (e.target.id === "siteForm") {
    e.preventDefault();
    await api("/api/admin/settings", {body: {site_name: $("#sn").value, register_mode: $("#regMode").value}}); toast("Saved"); start();
  } else if (e.target.id === "askForm") {
    e.preventDefault();
    await api("/api/requests", {body: {amount_gb: +$("#askAmt").value, note: $("#askNote").value}});
    toast("Request sent to the admin"); loadQuota();
  }
}));
$("#view").addEventListener("change", e => { if (e.target.id === "logUser") { S.logUser = e.target.value; loadAdmin(); } });

// ---------- drives & system ----------
const mbps = b => Math.round(b * 8 / 1e6) + " Mbps";
function upFor(s) { const d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600); return d ? `${d}d ${h}h` : `${h}h ${Math.floor(s % 3600 / 60)}m`; }
const okDot = on => `<span class="dot ${on ? "on" : ""}" style="${on ? "" : "background:var(--danger)"}"></span>${on ? "Running" : "Not running"}`;

function openSystem() { loadSystem(); S.sysTimer = setInterval(() => S.view === "system" && loadSystem(), 10000); }
const loadSystem = run(async () => {
  $("#crumbs").innerHTML = `<button>Drives &amp; System</button>`;
  const s = await api("/api/admin/system");
  const host = s.ips[0] || location.hostname, memUsed = s.mem_total - s.mem_avail;
  const load = Math.min(100, Math.round(s.load / s.cpus * 100));
  const drive = d => {
    const usb3 = d.speed >= 5000, h = d.health;
    return `<div class="panel">
      <div style="display:flex;gap:12px;align-items:flex-start;flex-wrap:wrap">
        <span style="color:var(--accent);margin-top:2px">${ic("usb", 26)}</span>
        <div style="flex:1;min-width:200px">
          <h3>${esc(d.model)} ${d.main ? '<span class="badge">Main NAS disk</span>' : ""}</h3>
          <div class="muted">${size(d.size)} · /dev/${esc(d.dev)}</div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:8px">
            ${d.speed ? `<span class="badge" style="${usb3 ? "background:color-mix(in srgb,var(--ok) 15%,transparent);color:var(--ok)" : "background:color-mix(in srgb,var(--warn) 18%,transparent);color:#b45309"}">${usb3 ? "USB 3" : "USB 2"} · ${d.speed >= 1000 ? d.speed / 1000 + " Gbps" : d.speed + " Mbps"}</span>` : ""}
            ${h && h.sleeping ? `<span class="badge" style="background:color-mix(in srgb,#6366f1 15%,transparent);color:#6366f1" title="The disk spun down because nobody is using it. It wakes up by itself when needed.">💤 Asleep (saving power)</span>` : ""}
            ${h && h.ok !== undefined ? `<span class="badge" style="${h.ok ? "background:color-mix(in srgb,var(--ok) 15%,transparent);color:var(--ok)" : "background:color-mix(in srgb,var(--danger) 15%,transparent);color:var(--danger)"}">${h.ok ? "Health: good" : "Health: FAILING — back up now"}</span>
              ${h.temp ? `<span class="badge">${h.temp}°C</span>` : ""}${h.hours ? `<span class="badge">Used ${h.hours > 8760 ? (h.hours / 8760).toFixed(1) + " years" : Math.round(h.hours / 24) + " days"}</span>` : ""}`
            : h && h.sleeping ? "" : '<span class="badge" style="background:var(--hover);color:var(--muted)">Health: not reported by this drive</span>'}
          </div>
          ${d.speed && !usb3 ? `<p style="margin:10px 0 0;color:#b45309">This drive is in a USB 2 port. Move it to a <b>blue</b> USB 3 port on the Pi for about 3–4× faster transfers.</p>` : ""}
        </div>
        ${d.main ? "" : `<button class="btn" data-eject="${esc(d.dev)}">${ic("eject", 16)}Eject</button>`}
      </div>
      ${d.parts.map(p => {
        const pct = p.size && p.used != null ? Math.round(p.used / p.size * 100) : 0;
        return `<div style="display:flex;gap:14px;align-items:center;margin-top:14px;padding-top:14px;border-top:1px solid var(--line);flex-wrap:wrap">
          <div style="flex:1;min-width:200px"><b>${esc(p.label || p.name)}</b> <span class="muted">${esc(p.fs || "unknown format")}</span>
            ${p.mount ? `<div class="bar" style="margin-top:8px"><i style="width:${pct}%;${pct > 90 ? "background:var(--danger)" : ""}"></i></div>
              <div class="muted" style="font-size:12.5px">${size(p.used)} used · ${size(p.free)} free of ${size(p.size)}</div>`
              : `<div class="muted" style="font-size:12.5px;margin-top:4px">Not mounted${p.fs ? "" : " (format not recognised)"}</div>`}</div>
          ${p.root ? `<button class="btn sm" data-openroot="${esc(p.root)}">${ic("folder", 14)}Open files</button>` : ""}</div>`;
      }).join("")}
    </div>`;
  };
  $("#view").innerHTML = `<div class="content" style="padding-top:18px;max-width:980px">
    <div class="stats">
      <div class="stat"><span class="muted">Pi temperature</span><b style="${s.temp > 75 ? "color:var(--danger)" : s.temp > 65 ? "color:#b45309" : ""}">${s.temp.toFixed(0)}°C</b></div>
      <div class="stat"><span class="muted">CPU load</span><b>${load}%</b></div>
      <div class="stat"><span class="muted">Memory</span><b>${size(memUsed)}</b><span class="muted" style="font-size:12px">of ${size(s.mem_total)}</span></div>
      <div class="stat" title="When nobody uses the NAS for 5 minutes it hands unused memory back to the Pi. After 30 quiet minutes it restarts small if needed. It wakes instantly on the next visit."><span class="muted">NAS app</span><b>${s.app_mem} MB</b><span class="muted" style="font-size:12px">${s.resting ? `💤 resting${s.freed_mb ? `, freed ${s.freed_mb} MB` : ""}` : "active"}</span></div>
      <div class="stat"><span class="muted">Running for</span><b>${upFor(s.uptime)}</b></div>
      <div class="stat"><span class="muted">Address</span><b style="font-size:17px">${esc(host)}</b></div>
    </div>
    <h3 style="margin:22px 0 10px">USB drives (${s.drives.length})</h3>
    ${s.drives.length ? s.drives.map(drive).join("") : '<div class="panel muted">No USB drives connected.</div>'}
    <p class="muted" style="margin:-4px 0 22px;font-size:12.5px">Plug in another USB drive and it appears here and in the sidebar after a few seconds. Updates every 10 seconds.</p>

    <div class="panel"><h3>${ic("gauge", 18)} Connection speed</h3>
      <p class="sub">Measures how fast this device can send and receive files over your network to the NAS.</p>
      <div style="display:flex;gap:12px;align-items:center;flex-wrap:wrap">
        <button class="btn primary" id="spBtn" ${S.speedBusy ? "disabled" : ""}>${S.speedBusy ? "Testing…" : "Run speed test"}</button>
        <span id="spRes">${S.speedRes || ""}</span></div></div>

    <div class="panel"><h3>${ic("pc", 18)} Open from a Windows PC (File Explorer)</h3>
      <p class="sub">Windows sharing: ${okDot(s.services.smb)}. Drag and drop like a normal drive. Windows shows the copy speed itself.</p>
      <ol style="margin:0;padding-left:20px;line-height:1.9">
        <li>Open <b>File Explorer</b>, click the address bar, type <code>\\\\${esc(host)}</code> and press Enter.</li>
        <li>Sign in with your <b>NAS username and password</b> (the same as this website).</li>
        <li>You'll see <b>My Files</b>, <b>Shared</b>${S.me.is_admin ? " and <b>Hard Disk</b> (admins only)" : ""}. Right-click one → <b>Map network drive</b> to give it a drive letter.</li>
      </ol>
      <p class="muted" style="margin:10px 0 0;font-size:12.5px">New users can use Windows sharing after they sign in to this website once.</p></div>

    <div class="panel"><h3>${ic("tv", 18)} Watch on your TV</h3>
      <p class="sub">TV streaming (DLNA): ${okDot(s.services.dlna)}</p>
      <ol style="margin:0;padding-left:20px;line-height:1.9">
        <li>Put movies, music or photos in <b>Shared</b> (there is a <b>Movies</b> folder ready).</li>
        <li>On the TV, open its media app: <i>Media Player</i>, <i>Source → Media</i>, <i>USB/Network</i> or <i>DLNA</i> (it depends on the brand). VLC or Kodi on a TV box works too.</li>
        <li>Choose <b>${esc(S.me.site_name)}</b>. New files show up after a minute.</li>
      </ol></div>
  </div>`;
});
$("#view").addEventListener("click", run(async e => {
  if (S.view !== "system") return;
  const o = e.target.closest("[data-openroot]");
  if (o) return go("files", o.dataset.openroot, "");
  const ej = e.target.closest("[data-eject]");
  if (ej) {
    if (!await ask({title: "Eject this drive?", text: "Wait for any copies to finish first. After ejecting you can unplug it safely.", ok: "Eject"})) return;
    await api("/api/admin/eject", {body: {dev: ej.dataset.eject}});
    toast("Ejected — safe to unplug"); await refreshMe(); return loadSystem();
  }
  if (e.target.closest("#spBtn")) speedTest();
}));
async function refreshMe() { S.me = await api("/api/me"); renderNav(); }

async function speedTest() {
  const out = html => { S.speedRes = html; const el = $("#spRes"); if (el) el.innerHTML = html; };
  const btn = () => { const b = $("#spBtn"); if (b) { b.disabled = S.speedBusy; b.textContent = S.speedBusy ? "Testing…" : "Run speed test"; } };
  S.speedBusy = true; btn();
  try {
    out("Testing download…");
    let t0 = performance.now(), got = 0;
    const r = await fetch("/api/speedtest?mb=100", {cache: "no-store"});
    if (!r.ok) throw new Error("Error " + r.status);
    const rd = r.body.getReader();
    for (;;) { const {done, value} = await rd.read(); if (done) break; got += value.length; }
    const down = got / ((performance.now() - t0) / 1000);
    out(`Download: <b>${speed(down)}</b> · testing upload…`);
    const n = 32 << 20;
    t0 = performance.now();
    await new Promise((res, rej) => {
      const x = new XMLHttpRequest(); x.open("PUT", "/api/speedtest"); x.setRequestHeader("X-NAS", "1");
      x.onload = () => x.status < 300 ? res() : rej(new Error("Error " + x.status)); x.onerror = () => rej(new Error("Network error"));
      x.send(new Blob([new Uint8Array(n)]));
    });
    const up = n / ((performance.now() - t0) / 1000);
    out(`NAS → this device: <b>${speed(down)}</b> <span class="muted">(${mbps(down)})</span> &nbsp;·&nbsp; This device → NAS: <b>${speed(up)}</b> <span class="muted">(${mbps(up)})</span>`);
  } catch (e) { out(`<span style="color:var(--danger)">Test failed: ${esc(e.message)}</span>`); }
  S.speedBusy = false; btn();
}

// ---------- phone backup ----------
const isIOS = /iPhone|iPad/.test(navigator.userAgent), isAndroid = /Android/.test(navigator.userAgent);
function renderPhone() {
  $("#crumbs").innerHTML = `<button>Phone backup</button>`;
  const host = location.hostname, dev = prefGet("nas-device", isIOS ? "iPhone" : isAndroid ? "Android phone" : "My phone");
  const smbUrl = `smb://${host}`;
  const kv = rows => `<dl class="kv">${rows.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join("")}</dl>`;
  const android = `<div class="panel"><h3>🤖 Android: fully automatic</h3>
    <p class="sub">The free app <b>FolderSync</b> copies new photos to the NAS by itself whenever the phone is on the home Wi-Fi.</p>
    <ol class="steps">
      <li>Install <b>FolderSync</b> from the Play Store.</li>
      <li><b>Accounts → + → SMB</b> and enter:${kv([["Server", host], ["Username", S.me.username], ["Password", "your NAS password"], ["Share", "My Files"], ["SMB version", "SMB3 (auto)"]])}</li>
      <li><b>Folderpairs → +</b>: Local folder <b>DCIM/Camera</b> → Remote folder <b>/Phone Backup/Android</b>.</li>
      <li>Sync type <b>To remote folder</b>, schedule <b>every hour</b>, tick <b>Only on Wi-Fi</b>. Don't tick "delete source files".</li>
    </ol></div>`;
  const ios = `<div class="panel"><h3>🍎 iPhone: automatic</h3>
    <p class="sub">The app <b>PhotoSync</b> can send new photos to the NAS automatically. The built-in <b>Files</b> app works for copying by hand.</p>
    <ol class="steps">
      <li>Install <b>PhotoSync</b> from the App Store → <b>Settings → Configure → SMB → Add new</b>:${kv([["Server", host], ["Login", S.me.username], ["Password", "your NAS password"], ["Directory", "/My Files/Phone Backup/iPhone"]])}</li>
      <li>Turn on <b>Autotransfer</b> (needs PhotoSync Premium) to send new photos when you get home.</li>
      <li><b>Free option, by hand:</b> Files app → <b>⋯ → Connect to Server</b> → <code>${esc(smbUrl)}</code> → sign in → copy photos into <b>My Files</b>.</li>
    </ol></div>`;
  $("#view").innerHTML = `<div class="content" style="padding-top:18px;max-width:860px">
    <div class="panel"><h3>${ic("upload", 18)} Back up now, from this device</h3>
      <p class="sub">Choose your photos and videos (you can select all). Ones already on the NAS are <b>skipped automatically</b>, so run it as often as you like. They're saved in <b>My Files → Phone Backup → ${esc(dev)} → year-month</b>.</p>
      <div class="form-row"><div><label for="devName">This device's name</label><input type="text" id="devName" value="${esc(dev)}" maxlength="40"></div>
        <button class="btn primary" id="pbGo">${ic("upload", 16)}Choose photos & videos</button></div>
      <div id="pbRes" style="margin-top:12px"></div>
      <input type="file" id="pbPick" multiple accept="image/*,video/*" hidden></div>
    <div class="panel" style="display:flex;gap:20px;align-items:center;flex-wrap:wrap">
      <img src="/api/qr?${qs({text: location.origin})}" alt="QR code to open the NAS" width="140" height="140" style="background:#fff;border-radius:10px;padding:6px">
      <div style="flex:1;min-width:220px"><h3>${ic("phone", 18)} Open the NAS on your phone</h3>
        <p class="sub" style="margin:0">Scan this with the phone camera (on the home Wi-Fi). Then use <b>Share → Add to Home Screen</b> (iPhone) or <b>⋮ → Add to Home screen</b> (Android) to get an app icon.</p></div></div>
    ${isIOS ? ios + android : android + ios}
  </div>`;
}
$("#view").addEventListener("click", e => {
  if (S.view !== "phone" || !e.target.closest("#pbGo")) return;
  prefSet("nas-device", $("#devName").value.trim() || "My phone");
  $("#pbPick").click();
});
$("#view").addEventListener("change", run(async e => {
  if (e.target.id !== "pbPick") return;
  const files = [...e.target.files].filter(f => !f.name.startsWith(".")); e.target.value = "";
  if (!files.length) return;
  const dev = (prefGet("nas-device", "My phone").replace(/[\\/:*?"<>|]/g, "-").replace(/^\.+/, "") || "My phone");
  const month = f => { const d = new Date(f.lastModified || Date.now()); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`; };
  const jobs = files.map(f => ({file: f, rel: `Phone Backup/${dev}/${month(f)}/${f.name.replace(/[\\/:*?"<>|]/g, "_")}`}));
  $("#pbRes").textContent = `Checking ${jobs.length} files…`;
  const sizes = {};
  for (let i = 0; i < jobs.length; i += 1000) {
    Object.assign(sizes, (await api("/api/exists", {body: {root: "home", paths: jobs.slice(i, i + 1000).map(j => j.rel)}})).sizes);
  }
  const todo = jobs.filter(j => sizes[j.rel] !== j.file.size);
  $("#pbRes").innerHTML = `<b>${todo.length} new</b> to upload · <span class="muted">${jobs.length - todo.length} already backed up</span>`;
  if (todo.length) enqueue(todo, "home", "");
  else toast("Everything is already backed up 🎉");
}));

// ---------- settings ----------
function renderSettings() {
  $("#crumbs").innerHTML = `<button>Settings</button>`;
  $("#view").innerHTML = `<div class="content" style="padding-top:18px;max-width:760px">
    <div class="panel"><h3>Your account</h3><p class="sub">Signed in as <b>${esc(S.me.username)}</b> · ${S.me.is_admin ? "Administrator" : "Member"}</p>
      <form id="pwForm" class="form-row">
        <div><label for="pw1">Current password</label><input type="password" id="pw1" autocomplete="current-password" required></div>
        <div><label for="pw2">New password</label><input type="password" id="pw2" autocomplete="new-password" required minlength="6"></div>
        <div><label for="pw3">Repeat new password</label><input type="password" id="pw3" autocomplete="new-password" required minlength="6"></div>
        <button class="btn primary">Change password</button></form></div>
    <div class="panel"><h3>${ic("disk", 18)} Your storage</h3><div id="quotaBox" class="muted">Loading…</div></div>
    ${S.me.is_admin ? `<div class="panel"><h3>NAS name &amp; sign-up</h3><p class="sub">The name shows on the sign-in page and in the sidebar.</p>
      <form id="siteForm" class="form-row"><div><label for="sn">Name</label><input type="text" id="sn" value="${esc(S.me.site_name)}" maxlength="40" required></div>
      <div><label for="regMode">Who can create an account</label><select id="regMode">
        <option value="approval">Anyone, but an admin must approve (recommended)</option>
        <option value="open">Anyone, no approval</option>
        <option value="off">Nobody, admins add people</option></select></div>
      <button class="btn primary">Save</button></form></div>` : ""}
    <div class="panel"><h3>${ic("shield", 18)} 2-step verification</h3><div id="tfaBox"></div></div>
    ${S.me.is_admin ? `<div class="panel"><h3>${ic("refresh", 18)} Updates</h3><div id="updBox" class="muted">Loading…</div></div>` : ""}
    ${S.me.is_admin ? `<div class="panel"><h3>Home dashboard</h3><p class="sub">A page with the weather, haze, prayer times, internet status and news for everyone on the home Wi-Fi. It needs no sign-in and shows no files.</p><div id="dashBox" class="muted">Loading…</div></div>` : ""}
    ${S.me.is_admin ? `<div class="panel"><h3>${ic("backup", 18)} Backup</h3><p class="sub">Keeps a second copy of your files on another USB drive, in case the main disk fails.</p><div id="bkBox" class="muted">Loading…</div></div>` : ""}
    <div class="panel"><h3>Connect from other devices</h3><p class="sub">Open this address in any browser on the home Wi-Fi:</p>
      <code style="font-size:15px">${esc(location.origin)}</code></div>
  </div>`;
  renderTfa();
  loadQuota();
  if (S.me.is_admin) {
    loadBackup(); loadUpdates(false); loadDash();
    fetch("/api/info").then(r => r.json()).then(i => { const s = $("#regMode"); if (s) s.value = i.register || "approval"; });
  }
}

// ---------- your storage + asking for more ----------
const loadQuota = run(async () => {
  const box = $("#quotaBox"); if (!box) return;
  S.me = await api("/api/me"); renderStorage();
  const q = S.me.quota;
  if (!q) { box.className = ""; box.innerHTML = `<p style="margin:0">You have <b>no limit</b>. You're using ${size(S.me.used)} in My Files.</p>`; return; }
  const {items} = await api("/api/requests");
  const waiting = items.find(r => r.status === "open"), pct = Math.min(100, Math.round(S.me.used / q * 100));
  const tiers = [100, 200, 300, 500, 1000].filter(n => n * 1073741824 > q);
  box.className = "";
  box.innerHTML = `<div style="display:flex;justify-content:space-between"><span><b>${size(S.me.used)}</b> used of ${size(q)}</span><span class="muted">${size(Math.max(0, q - S.me.used))} left</span></div>
    <div class="bar" style="height:10px"><i style="width:${pct}%;${pct > 90 ? "background:var(--danger)" : pct > 75 ? "background:var(--warn)" : ""}"></i></div>
    <p class="muted" style="font-size:12.5px;margin:6px 0 14px">Counts what's in your My Files. Shared and Trash don't count.</p>
    ${waiting ? `<p style="margin:0">⏳ You asked for <b>${size(waiting.amount)}</b> ${when(waiting.created)}. Waiting for the admin.</p>`
      : tiers.length ? `<form id="askForm" class="form-row">
        <div style="max-width:200px"><label for="askAmt">Ask for</label><select id="askAmt">${tiers.map(n => `<option value="${n}">${n} GB</option>`).join("")}</select></div>
        <div><label for="askNote">Why? (optional)</label><input type="text" id="askNote" maxlength="300" placeholder="e.g. phone photo backup"></div>
        <button class="btn primary">Request more space</button></form>
        <p class="muted" style="font-size:12.5px;margin:8px 0 0">An admin approves it if the disk has room for everyone.</p>` : ""}
    ${items.filter(r => r.status !== "open").slice(0, 3).map(r => `<p class="muted" style="font-size:12.5px;margin:8px 0 0">${r.status === "approved" ? "✅" : "❌"} ${size(r.amount)} request ${r.status} ${when(r.decided)}</p>`).join("")}`;
});

// ---------- updates from GitHub ----------
async function loadUpdates(check) {
  const box = $("#updBox"); if (!box) return;
  if (check) box.innerHTML = `<span class="muted">Checking GitHub…</span>`;
  let u;
  try { u = await api("/api/admin/update" + (check ? "?check=1" : "")); } catch (e) { box.textContent = e.message; return; }
  const lastLog = u.log ? `<details style="margin-top:12px"><summary class="muted" style="cursor:pointer">Last update log</summary><pre style="white-space:pre-wrap;font-size:12px;max-height:240px;overflow:auto;background:var(--hover);padding:10px;border-radius:8px">${esc(u.log)}</pre></details>` : "";
  let status = "";
  if (!u.is_git) status = `<p style="margin:8px 0 0">Automatic updates need the NAS to be installed with <code>git clone</code> (see the README).</p>`;
  else if (u.running) status = `<p style="margin:8px 0 0"><b>Updating…</b> downloading, testing and restarting. This takes 1–3 minutes, and the page reloads by itself.</p><div class="bar"><i style="width:60%;animation:none"></i></div>`;
  else if (check && u.fetched === false) status = `<p style="margin:8px 0 0;color:var(--danger)">Couldn't reach GitHub. Is the Pi online?</p>`;
  else if (check && !u.behind) status = `<p style="margin:8px 0 0">✅ You're up to date.</p>`;
  else if (check) status = `<p style="margin:8px 0 6px"><b>New version available: ${esc(u.latest)}</b> (${u.behind} change${u.behind === 1 ? "" : "s"})</p>
      <ul style="margin:0 0 12px;padding-left:20px">${u.changes.map(c => `<li>${esc(c)}</li>`).join("")}</ul>
      <button class="btn primary" id="updNow">${ic("download", 16)}Update now</button>
      <span class="muted" style="font-size:12.5px;margin-left:8px">If the new version fails its tests, the NAS goes back to the current one by itself.</span>`;
  box.className = "";
  box.innerHTML = `<div style="display:flex;gap:12px;align-items:center;flex-wrap:wrap">
      <span>Version <b>${esc(u.current)}</b></span>
      ${u.is_git && !u.running ? `<button class="btn sm" id="updCheck">Check for updates</button>` : ""}
      <a class="muted" style="font-size:12.5px" href="https://github.com/dineshpalsingh1989/home-nas/releases" target="_blank" rel="noopener">What's new</a></div>
    ${status}${u.running ? "" : lastLog}`;
  if (u.running) waitForUpdate();
}
async function waitForUpdate() {
  if (S.updWaiting) return;
  S.updWaiting = true;
  // the NAS restarts during the update, so failed requests are expected for a short while
  for (let i = 0; i < 120; i++) {
    await new Promise(r => setTimeout(r, 3000));
    let u;
    try { u = await api("/api/admin/update"); } catch { continue; }
    if (u.running) continue;
    S.updWaiting = false;
    if (/UPDATE OK/.test(u.log)) { toast("Updated to " + u.current + " 🎉"); setTimeout(() => location.reload(), 1200); }
    else { toast("Update failed, still on " + u.current, true); if (S.view === "settings") loadUpdates(false); }
    return;
  }
  S.updWaiting = false;
}
$("#view").addEventListener("click", run(async e => {
  if (S.view !== "settings") return;
  if (e.target.closest("#updCheck")) return loadUpdates(true);
  if (e.target.closest("#updNow") && await ask({title: "Update the NAS now?", text: "The NAS restarts for about a minute. Uploads in progress will stop, so wait for them to finish first.", ok: "Update now"})) {
    await api("/api/admin/update", {body: {}});
    toast("Update started");
    loadUpdates(false);
  }
}));

function renderTfa(setup) {
  const box = $("#tfaBox"); if (!box) return;
  if (S.me.totp) box.innerHTML = `<p class="sub"><span class="dot on"></span><b>On.</b> Signing in needs your password and a code from your phone.</p><button class="btn danger" id="tfaOff">Turn off</button>`;
  else if (setup) box.innerHTML = `<p class="sub">1. Install <b>Google Authenticator</b> or <b>Microsoft Authenticator</b> on your phone. 2. Tap + and scan this code (or type the key). 3. Enter the 6-digit code it shows.</p>
    <div style="display:flex;gap:20px;flex-wrap:wrap;align-items:center">
      ${setup.qr ? `<div class="qr" style="background:#fff;padding:6px;border-radius:10px;width:200px;height:200px">${setup.qr}</div>` : ""}
      <div style="flex:1;min-width:220px"><div class="muted" style="font-size:12.5px">Setup key</div>
        <div style="font-family:ui-monospace,Consolas,monospace;word-break:break-all;margin-bottom:12px">${esc(setup.secret.match(/.{1,4}/g).join(" "))}</div>
        <form id="tfaForm" class="form-row"><div><label for="tfaCode">6-digit code</label><input type="text" id="tfaCode" inputmode="numeric" autocomplete="one-time-code" maxlength="7" required></div>
        <button class="btn primary">Turn on</button></form></div></div>`;
  else box.innerHTML = `<p class="sub">A code from your phone is needed at sign-in, so a stolen password alone isn't enough. Strongly recommended for admins, and before using the NAS from outside the house.</p>
    <button class="btn primary" id="tfaOn">${ic("shield", 16)}Set up 2-step verification</button>`;
}

const loadDash = run(async () => {
  const d = await api("/api/admin/dashboard");
  const box = $("#dashBox"); if (!box) return;
  const url = `http://${location.hostname}:${d.port}`;
  const groups = [...new Set(d.all_sources.map(s => s.lang))];
  box.className = "";
  box.innerHTML = `<form id="dashForm">
    <div class="form-row" style="align-items:center">
      <label style="display:flex;gap:8px;align-items:center;margin:0"><input type="checkbox" id="dashOn" ${d.enabled ? "checked" : ""}> <b>Turn on</b></label>
      <div style="max-width:140px"><label for="dashPort">Port</label><input type="number" id="dashPort" min="1024" max="65535" value="${d.port}" required></div>
      <button class="btn primary">Save</button></div>
    <p style="margin:12px 0 4px">${d.running ? `<span class="dot on"></span><b>On</b> at <a href="${esc(url)}" target="_blank" rel="noopener">${esc(url)}</a>. Set it as the start page on phones, tablets and laptops.`
      : d.error ? `<b style="color:var(--danger)">Not running: ${esc(d.error)}</b>` : `<span class="muted">Off. The NAS keeps its own port (${esc(location.port || "80")}); the dashboard uses a different one.</span>`}</p>
    <p class="muted" style="font-size:12.5px;margin:0 0 12px">Weather, haze and prayer times are for ${esc(d.place)}.</p>
    <label>News sources</label>
    ${groups.map(g => `<div style="margin:6px 0 10px"><div class="muted" style="font-size:12.5px">${esc(g)}</div><div style="display:flex;flex-wrap:wrap;gap:4px 16px">
      ${d.all_sources.filter(s => s.lang === g).map(s => `<label style="display:flex;gap:6px;align-items:center;margin:0;font-weight:400"><input type="checkbox" name="dashSrc" value="${esc(s.key)}" ${d.sources.includes(s.key) ? "checked" : ""}> ${esc(s.name)}</label>`).join("")}</div></div>`).join("")}
    </form>`;
});

const loadBackup = run(async () => {
  if (S.view !== "settings" || !$("#bkBox")) return;
  const b = await api("/api/admin/backup");
  const box = $("#bkBox"); if (!box) return;
  const last = b.history[0], st = b.state, tgt = b.targets.find(t => t.root === b.target);
  const sel = (id, opts, cur) => `<select id="${id}">${opts.map(([v, l]) => `<option value="${esc(v)}" ${String(v) === String(cur) ? "selected" : ""}>${esc(l)}</option>`).join("")}</select>`;
  const status = st.running
    ? `<div style="display:flex;justify-content:space-between"><b>Backing up… ${st.pct}%</b><span class="muted">${esc(st.speed)}</span></div><div class="bar"><i style="width:${st.pct}%"></i></div>`
    : last ? `<p style="margin:0"><span class="dot ${last.ok ? "on" : ""}" style="${last.ok ? "" : "background:var(--danger)"}"></span><b>${last.ok ? "Last backup OK" : "Last backup FAILED"}</b> <span class="muted">· ${when(last.finished)} · ${esc(last.detail)}</span></p>`
    : `<p style="margin:0;color:#b45309"><b>No backup yet.</b> Right now the hard disk is the only copy of your files.</p>`;
  box.className = "";
  box.innerHTML = status + (b.targets.length ? `
    <form id="bkForm" class="form-row" style="margin-top:16px">
      <div><label for="bkT">Backup drive</label>${sel("bkT", [["", "— choose —"], ...b.targets.map(t => [t.root, `${t.label} (${size(t.free)} free of ${size(t.size)})`])], b.target)}</div>
      <div><label for="bkW">What</label>${sel("bkW", [["all", `Everything on the Hard Disk (${size(b.source_used)})`], ["nas", "Only My Files + Shared"]], b.what)}</div>
      <div><label for="bkS">Automatic</label>${sel("bkS", [["off", "Off"], ["daily", "Every day"], ["weekly", "Every week"]], b.schedule)}</div>
      <div style="max-width:110px"><label for="bkH">At</label>${sel("bkH", [...Array(24).keys()].map(h => [h, String(h).padStart(2, "0") + ":00"]), b.hour)}</div>
      <button class="btn">Save</button></form>
    ${tgt && b.what === "all" && tgt.size < b.source_used ? `<p style="color:var(--danger);margin:10px 0 0">This drive is smaller than the data to back up.</p>` : ""}
    <div style="margin-top:14px;display:flex;gap:10px;align-items:center;flex-wrap:wrap">
      <button class="btn primary" id="bkRun" ${st.running || !b.connected ? "disabled" : ""}>${ic("backup", 16)}Back up now</button>
      <span class="muted" style="font-size:12.5px">Files go to <b>NAS-Backup</b> on that drive. Changed or deleted files are kept in <b>NAS-Backup-old-versions</b>.</span></div>`
    : `<p style="margin:14px 0 0">Plug a <b>second USB drive</b> into the Pi (same size or bigger, ideally in a blue USB 3 port). It will appear here. Then choose it and turn on automatic backup.</p>`)
    + (b.history.length ? `<details style="margin-top:14px"><summary class="muted" style="cursor:pointer">Backup history</summary><table style="margin-top:8px">${b.history.map(h =>
      `<tr><td class="muted">${esc(fullDate(h.started))}</td><td>${h.ok ? "✓" : "✗"}</td><td class="muted">${esc(h.by)}</td><td class="muted" style="white-space:normal">${esc(h.detail)}</td></tr>`).join("")}</table></details>` : "");
  clearTimeout(S.bkTimer);
  if (st.running) S.bkTimer = setTimeout(loadBackup, 2000);
});

$("#view").addEventListener("click", run(async e => {
  if (S.view !== "settings") return;
  if (e.target.closest("#tfaOn")) return renderTfa(await api("/api/2fa/setup", {body: {}}));
  if (e.target.closest("#tfaOff")) {
    const v = await ask({title: "Turn off 2-step verification?", text: "Your account will be protected by the password only.", fields: [{id: "pw", label: "Your password", type: "password"}], ok: "Turn off", danger: true});
    if (v) { await api("/api/2fa/disable", {body: {password: v.pw}}); S.me.totp = false; renderTfa(); toast("2-step verification is off"); }
    return;
  }
  if (e.target.closest("#bkRun")) { await api("/api/admin/backup/run", {body: {}}); toast("Backup started"); loadBackup(); }
}));
$("#view").addEventListener("submit", run(async e => {
  if (e.target.id === "tfaForm") {
    e.preventDefault();
    await api("/api/2fa/enable", {body: {code: $("#tfaCode").value}});
    S.me.totp = true; renderTfa(); toast("2-step verification is on");
  } else if (e.target.id === "dashForm") {
    e.preventDefault();
    await api("/api/admin/dashboard", {body: {enabled: $("#dashOn").checked, port: +$("#dashPort").value,
      sources: [...document.querySelectorAll("input[name=dashSrc]:checked")].map(c => c.value)}});
    toast("Dashboard settings saved"); loadDash();
  } else if (e.target.id === "bkForm") {
    e.preventDefault();
    await api("/api/admin/backup", {body: {target: $("#bkT").value, what: $("#bkW").value, schedule: $("#bkS").value, hour: +$("#bkH").value}});
    toast("Backup settings saved"); loadBackup();
  }
}));

start().catch(showLogin);
