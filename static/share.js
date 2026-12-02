"use strict";
// Public page for a share link (/s/<token>). Talks only to /api/public/<token>.
const $ = s => document.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const tok = location.pathname.split("/").pop();
const api = (p, q = {}) => `/api/public/${encodeURIComponent(tok)}${p}?` + new URLSearchParams(q);
let path = "";

function size(n) {
  const u = ["B", "KB", "MB", "GB", "TB"]; let i = 0;
  while (n >= 1024 && i < 4) { n /= 1024; i++; }
  return (i ? n.toFixed(n < 10 ? 1 : 0) : n) + " " + u[i];
}
const show = html => { $("#box").innerHTML = html; };

async function load() {
  const r = await fetch(api("", {path}));
  const j = await r.json().catch(() => ({}));
  if (!r.ok) return show(`<h2>Link not available</h2><p class="muted">${esc(j.error || "This link doesn't exist.")}</p>`);
  $("#site").textContent = j.site_name;
  document.title = j.name + " · " + j.site_name;
  const by = `<p class="muted">Shared by <b>${esc(j.owner)}</b>${j.expires ? " · link expires " + new Date(j.expires * 1000).toLocaleDateString() : ""}</p>`;
  if (j.locked) {
    show(`<h2>${esc(j.name)}</h2>${by}<p>This link is password protected.</p>
      <form id="pf"><input type="password" id="pp" placeholder="Password" required autocomplete="off"><button class="btn primary">Open</button></form><div class="err" id="pe"></div>`);
    $("#pp").focus();
    $("#pf").onsubmit = async e => {
      e.preventDefault();
      const u = await fetch(api("/unlock"), {method: "POST", headers: {"X-NAS": "1", "Content-Type": "application/json"}, body: JSON.stringify({password: $("#pp").value})});
      if (u.ok) return load();
      $("#pe").textContent = (await u.json().catch(() => ({}))).error || "Wrong password";
    };
    return;
  }
  if (!j.is_dir) {
    const view = api("/file"), dl = api("/file", {dl: 1});
    const media = /\.(jpe?g|png|gif|webp|avif|bmp)$/i.test(j.name) ? `<img src="${view}" alt="${esc(j.name)}">`
      : /\.(mp4|webm|m4v|mov)$/i.test(j.name) ? `<video src="${view}" controls></video>`
      : /\.(mp3|m4a|wav|ogg|flac)$/i.test(j.name) ? `<audio src="${view}" controls></audio>` : "";
    return show(`<h2>${esc(j.name)}</h2>${by}<p>${size(j.size)}</p>
      <a class="btn primary" href="${dl}" download>Download</a>${media ? `<div class="media">${media}</div>` : ""}`);
  }
  const parts = path ? path.split("/") : [];
  const crumbs = [`<a data-p="">${esc(j.name)}</a>`, ...parts.map((p, i) => `<a data-p="${esc(parts.slice(0, i + 1).join("/"))}">${esc(p)}</a>`)].join(" / ");
  const items = (j.items || []).sort((a, b) => (b.dir - a.dir) || a.name.localeCompare(b.name, undefined, {numeric: true}));
  const sub = n => path ? path + "/" + n : n;
  show(`<h2>${esc(j.name)}</h2>${by}
    <a class="btn primary" href="${api("/zip", {path})}" download>Download all (zip)</a>
    <div class="crumbs">${crumbs}</div>
    <table>${items.map(it => it.dir
      ? `<tr><td><a data-p="${esc(sub(it.name))}" href="#">📁 ${esc(it.name)}</a></td><td class="right muted">folder</td></tr>`
      : `<tr><td><a href="${api("/file", {path: sub(it.name), dl: 1})}" download>📄 ${esc(it.name)}</a></td><td class="right muted">${size(it.size)}</td></tr>`).join("")
    || '<tr><td class="muted">This folder is empty.</td></tr>'}</table>`);
}
$("#box").addEventListener("click", e => {
  const a = e.target.closest("[data-p]");
  if (a) { e.preventDefault(); path = a.dataset.p; load(); }
});
load();
