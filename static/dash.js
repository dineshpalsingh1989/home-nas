"use strict";
const $ = s => document.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const TZ = {timeZone: "Asia/Kuala_Lumpur"};
const S = {news: [], filter: "All"};
// WMO weather codes from Open-Meteo: [icon, words, background mood]
const sky = c => c === 0 ? ["☀️", "Clear", ""] : c <= 2 ? ["🌤️", "Partly cloudy", ""] : c === 3 ? ["☁️", "Cloudy", "cloud"]
  : c <= 48 ? ["🌫️", "Hazy / foggy", "cloud"] : c <= 57 ? ["🌦️", "Drizzle", "rain"] : c <= 67 ? ["🌧️", "Rain", "rain"]
  : c <= 82 ? ["🌧️", "Showers", "rain"] : ["⛈️", "Thunderstorms", "storm"];
const dayIcon = t => /^no rain/i.test(t) ? "☀️" : /thunder/i.test(t) ? "⛈️" : /rain/i.test(t) ? "🌧️" : /cloud/i.test(t) ? "☁️" : /hazy/i.test(t) ? "🌫️" : "☀️";
const ago = ts => { const m = Math.round((Date.now() / 1000 - ts) / 60); return m < 60 ? `${Math.max(m, 1)} min ago` : m < 1440 ? `${Math.round(m / 60)} h ago` : `${Math.round(m / 1440)} d ago`; };
const dayName = d => new Date(d + "T12:00:00+08:00").toLocaleDateString("en-MY", {...TZ, weekday: "short", day: "numeric"});
const hue = name => [...name].reduce((h, c) => (h * 31 + c.charCodeAt(0)) % 360, 7);
const srcColor = name => `hsl(${hue(name)} 62% 42%)`;
const tile = name => `<div class="pic" style="background:linear-gradient(135deg,${srcColor(name)},hsl(${(hue(name) + 40) % 360} 60% 28%))">${esc(name)}</div>`;
const safe = u => /^https?:\/\//.test(u || "") ? u : "";

function tick() {
  const now = new Date();
  $("#clock").textContent = now.toLocaleTimeString("en-MY", {...TZ, hour: "numeric", minute: "2-digit"});
  $("#date").textContent = now.toLocaleDateString("en-MY", {...TZ, weekday: "long", day: "numeric", month: "long", year: "numeric"});
}

function weather(w, warnings, place) {
  if (!w) return;
  const [icon, text, mood] = sky(w.code);
  const hour = +new Date().toLocaleString("en-GB", {...TZ, hour: "2-digit", hour12: false});
  const wet = w.hours.find(h => h.rain >= 60);
  $("#weather").className = "bubble sky " + (mood || (hour >= 19 || hour < 7 ? "night" : ""));
  $("#weather").innerHTML = `<p class="label">Weather · ${esc(place)}</p>
    <div class="now"><span class="icon">${icon}</span><div><div class="temp">${Math.round(w.temp)}°</div>
      <div class="desc">${esc(text)} · feels ${Math.round(w.feels)}° · humidity ${w.humidity}%</div></div></div>
    <span class="tip">${wet ? `☔ Rain likely around ${esc(wet.t)}, bring an umbrella` : "🌂 No heavy rain in the next 12 hours"}</span>
    <div class="hours">${w.hours.map(h => `<div class="${h.rain >= 60 ? "wet" : ""}">${esc(h.t)}<b>${sky(h.code)[0]}</b>${h.rain}%</div>`).join("")}</div>
    <div class="days">${w.days.map(d => `<div><b>${dayIcon(d.summary)} ${esc(dayName(d.date))} · ${d.min}–${d.max}°</b>${esc(d.summary)}${d.when && !/^no rain/i.test(d.summary) ? ` (${esc(d.when.toLowerCase())})` : ""}</div>`).join("")}</div>
    ${warnings.map(x => `<div class="warn">⚠️ <b>${esc(x.title)}</b><br>Until ${esc(new Date(x.until + "+08:00").toLocaleString("en-MY", {...TZ, weekday: "short", hour: "numeric", minute: "2-digit"}))} · MET Malaysia</div>`).join("")}
    <div class="src-note">Forecast: MET Malaysia (Petaling) · Now: Open-Meteo</div>`;
}

function air(a) {
  if (!a) return;
  const color = {Good: "#16a34a", Moderate: "#ca8a04", Unhealthy: "#ea580c", "Very unhealthy": "#dc2626"}[a.label] || "#7f1d1d";
  const advice = {Good: "Great day to be outside 🌿", Moderate: "Fine for most people"}[a.label] || "Close windows, limit time outdoors 😷";
  $("#air").className = "center";
  $("#air").innerHTML = `<div class="ring" style="--p:${Math.min(100, (a.aqi || 0) / 3)};--c:${color}"><div><div><b>${a.aqi ?? "–"}</b><br><span>US AQI</span></div></div></div>
    <span class="pill" style="background:${color}">${esc(a.label)}</span>
    <p style="margin:10px 0 2px">${advice}</p><div class="muted" style="font-size:13px">PM2.5 ${a.pm25 ?? "–"} µg/m³</div>`;
}

function net(n) {
  if (n.online === null) return;
  const mins = Math.round((Date.now() / 1000 - n.since) / 60);
  const dur = mins < 60 ? `${mins} min` : mins < 1440 ? `${Math.round(mins / 60)} h` : `${Math.round(mins / 1440)} days`;
  $("#net").innerHTML = n.online
    ? `<span class="dot" style="background:#16a34a"></span><b>Internet OK</b><span class="muted">${n.ms} ms · up ${dur}</span>`
    : `<span class="dot" style="background:#dc2626"></span><b>Internet down</b><span class="muted">for ${dur}</span>`;
}

// "All" takes the sites in turn, newest first from each, so one busy site doesn't fill the page
function mixed(groups) {
  const out = [];
  for (let i = 0; out.length < 24 && groups.some(g => g.items[i]); i++)
    for (const g of groups) if (g.items[i] && out.length < 24) out.push({...g.items[i], source: g.source});
  return out;
}

function card(i, big) {
  const pic = safe(i.img) ? `<img src="${esc(i.img)}" alt="" loading="lazy" referrerpolicy="no-referrer">` : tile(i.source);
  return `<a class="card${big ? " big" : ""}" href="${esc(safe(i.link) || "#")}" target="_blank" rel="noopener noreferrer">${pic}
    <div class="body"><h3>${esc(i.title)}</h3><div class="meta"><span class="pill" style="background:${srcColor(i.source)}">${esc(i.source)}</span>${i.ts ? ago(i.ts) : ""}</div></div></a>`;
}

function news() {
  const groups = S.news;
  $("#chips").innerHTML = groups.length > 1 ? ["All", ...groups.map(g => g.source)].map(n => `<button class="${n === S.filter ? "on" : ""}" data-src="${esc(n)}">${esc(n)}</button>`).join("") : "";
  const g = groups.find(x => x.source === S.filter);
  const items = g ? g.items.map(i => ({...i, source: g.source})) : mixed(groups);
  const first = items.findIndex(i => safe(i.img));  // the first story with a picture gets the big spot
  if (first > 0) items.unshift(items.splice(first, 1)[0]);
  $("#news").innerHTML = items.length ? items.map((i, n) => card(i, n === 0 && first >= 0)).join("")
    : `<p class="muted">No headlines yet. They appear within a minute or two.</p>`;
  // a picture that fails to load becomes the coloured tile
  $("#news").querySelectorAll("img").forEach(img => img.addEventListener("error", () => {
    img.outerHTML = tile(img.closest(".card").querySelector(".pill").textContent);
  }, {once: true}));
}

$("#chips").addEventListener("click", e => {
  const b = e.target.closest("button"); if (!b) return;
  S.filter = b.dataset.src; news();
});

async function load() {
  try {
    const d = await (await fetch("/data", {cache: "no-store"})).json();
    weather(d.weather, d.warnings, d.place); air(d.air); net(d.net);
    if (!d.news.some(g => g.source === S.filter)) S.filter = "All";
    if (JSON.stringify(d.news) !== JSON.stringify(S.news)) { S.news = d.news; news(); }
    $("#broken").textContent = d.broken.length ? `Unavailable right now: ${d.broken.join(", ")}` : "";
    $("#foot").textContent = `Updated ${d.updated} · refreshes by itself`;
    // still filling in (first start): ask again soon instead of in a minute
    if (!d.weather || !d.air || d.net.online === null || !d.news.length) return setTimeout(load, 2000);
  } catch {
    $("#foot").textContent = "Can't reach the Pi right now. Trying again…";
    return setTimeout(load, 5000);
  }
  setTimeout(load, 60000);
}

tick(); load();
setInterval(tick, 1000);
