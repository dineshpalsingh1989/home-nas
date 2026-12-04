"use strict";
const $ = s => document.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const TZ = {timeZone: "Asia/Kuala_Lumpur"};
// WMO weather codes from Open-Meteo
const sky = c => c === 0 ? ["☀️", "Clear"] : c <= 2 ? ["🌤️", "Partly cloudy"] : c === 3 ? ["☁️", "Cloudy"]
  : c <= 48 ? ["🌫️", "Hazy / foggy"] : c <= 57 ? ["🌦️", "Drizzle"] : c <= 67 ? ["🌧️", "Rain"]
  : c <= 82 ? ["🌧️", "Showers"] : ["⛈️", "Thunderstorms"];
const ago = ts => { const m = Math.round((Date.now() / 1000 - ts) / 60); return m < 60 ? `${Math.max(m, 1)} min ago` : m < 1440 ? `${Math.round(m / 60)} h ago` : `${Math.round(m / 1440)} d ago`; };
const dayName = d => new Date(d + "T12:00:00+08:00").toLocaleDateString("en-MY", {...TZ, weekday: "short", day: "numeric"});

function tick() {
  const now = new Date();
  $("#clock").textContent = now.toLocaleTimeString("en-MY", {...TZ, hour: "numeric", minute: "2-digit"});
  $("#date").textContent = now.toLocaleDateString("en-MY", {...TZ, weekday: "long", day: "numeric", month: "long", year: "numeric"});
}

function weather(w, warnings, place) {
  $("#wTitle").textContent = "Weather · " + place;
  if (!w) return;
  const [icon, text] = sky(w.code);
  const wet = w.hours.find(h => h.rain >= 60);
  $("#weather").className = "";
  $("#weather").innerHTML = `<div class="row"><span style="font-size:46px">${icon}</span><div><div class="big">${Math.round(w.temp)}°C</div>
      <div class="muted">${esc(text)} · feels ${Math.round(w.feels)}° · humidity ${w.humidity}%</div></div></div>
    <div style="margin-top:8px">${wet ? `☔ <b>Rain likely around ${esc(wet.t)}</b> (${wet.rain}%)` : "No heavy rain expected in the next 12 hours"}</div>
    <div class="hours">${w.hours.map(h => `<div>${esc(h.t)}<b>${sky(h.code)[0]}</b>${h.rain}%</div>`).join("")}</div>
    ${w.days.map(d => `<div class="day"><b>${esc(dayName(d.date))}</b><span>${esc(d.summary)}${d.when && !/^no rain/i.test(d.summary) ? ` <span class="muted">(${esc(d.when.toLowerCase())})</span>` : ""}</span><span class="muted">${d.min}–${d.max}°</span></div>`).join("")}
    ${warnings.map(x => `<div class="warn">⚠️ <b>${esc(x.title)}</b><br>Until ${esc(new Date(x.until + "+08:00").toLocaleString("en-MY", {...TZ, weekday: "short", hour: "numeric", minute: "2-digit"}))} · MET Malaysia</div>`).join("")}
    <div class="muted" style="font-size:12px;margin-top:8px">Forecast: MET Malaysia (Petaling) · Now: Open-Meteo</div>`;
}

function air(a) {
  if (!a) return;
  const color = {Good: "var(--good)", Moderate: "#ca8a04", Unhealthy: "var(--warn)"}[a.label] || "var(--bad)";
  $("#air").className = "";
  $("#air").innerHTML = `<div class="row"><span class="big">${a.aqi ?? "–"}</span><span class="pill" style="background:${color}">${esc(a.label)}</span><span class="muted">US AQI</span></div>
    <div class="muted">PM2.5 ${a.pm25 ?? "–"} µg/m³${a.aqi > 100 ? " · close windows, limit time outdoors" : ""}</div>`;
}

function net(n) {
  if (n.online === null) return;
  const mins = Math.round((Date.now() / 1000 - n.since) / 60);
  const dur = mins < 60 ? `${mins} min` : mins < 1440 ? `${Math.round(mins / 60)} h` : `${Math.round(mins / 1440)} days`;
  $("#net").className = "";
  $("#net").innerHTML = n.online
    ? `<span class="dot" style="background:var(--good)"></span> <b>Online</b> <span class="muted">· ${n.ms} ms · up for ${dur}</span>`
    : `<span class="dot" style="background:var(--bad)"></span> <b>Offline</b> <span class="muted">· down for ${dur}</span>`;
}

function prayer(p) {
  if (!p) return;
  const now = new Date().toLocaleTimeString("en-GB", {...TZ, hour: "2-digit", minute: "2-digit"});
  const next = p.times.find(([n, t]) => n !== "Syuruk" && t > now);
  $("#prayer").className = "";
  $("#prayer").innerHTML = `<div class="prayer">${p.times.map(([n, t]) => `<div class="${next && next[0] === n ? "next" : ""}">${esc(n)}<b>${esc(t)}</b></div>`).join("")}</div>
    <div class="muted" style="font-size:12px;margin-top:8px">${next ? `Next: <b>${esc(next[0])}</b> at ${esc(next[1])} · ` : ""}JAKIM zone SGR01</div>`;
}

function news(groups, broken) {
  const li = i => `<li><a href="${/^https?:\/\//.test(i.link) ? esc(i.link) : "#"}" target="_blank" rel="noopener noreferrer">${esc(i.title)}</a>${i.ts ? `<small>${ago(i.ts)}</small>` : ""}</li>`;
  $("#news").innerHTML = groups.length ? groups.map(g => `<div class="src"><h3>${esc(g.source)}</h3><ul>${g.items.map(li).join("")}</ul></div>`).join("")
    : `<p class="muted">No headlines yet. They appear within a minute or two.</p>`;
  $("#broken").textContent = broken.length ? `Unavailable right now: ${broken.join(", ")}` : "";
}

async function load() {
  try {
    const d = await (await fetch("/data", {cache: "no-store"})).json();
    weather(d.weather, d.warnings, d.place); air(d.air); net(d.net); prayer(d.prayer); news(d.news, d.broken);
    $("#foot").textContent = `Updated ${d.updated} · refreshes by itself`;
    // still filling in (first start): ask again soon instead of in a minute
    if (!d.weather || !d.air || !d.prayer || d.net.online === null || !d.news.length) return setTimeout(load, 2000);
  } catch {
    $("#foot").textContent = "Can't reach the Pi right now. Trying again…";
    return setTimeout(load, 5000);
  }
  setTimeout(load, 60000);
}

tick(); load();
setInterval(tick, 1000);
