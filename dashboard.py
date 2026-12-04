"""Home dashboard: weather, haze, internet status and news for everyone on the Wi-Fi.

Served on its own port (Settings > Home dashboard), separate from the NAS, with no login and no files.
"""
import html
import json
import re
import socket
import tempfile
import threading
import time
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path

from flask import Flask, jsonify, send_from_directory

HERE = Path(__file__).resolve().parent
# shortcut: the area is fixed to Subang Jaya; make these Settings if the NAS is ever used elsewhere
PLACE = {"name": "Subang Jaya", "lat": 3.0438, "lon": 101.5806, "district": "Petaling", "state": "Selangor"}


def gnews(site):
    return f"https://news.google.com/rss/search?q=site:{site}&hl=en-MY&gl=MY&ceid=MY:en"


# key: (name, language, feed). The Star and Bernama have no working feed of their own, so they go through Google News.
SOURCES = {
    "thestar": ("The Star", "English", gnews("thestar.com.my")),
    "bernama": ("Bernama", "English", gnews("bernama.com")),
    "malaymail": ("Malay Mail", "English", "https://www.malaymail.com/feed/rss/malaysia"),
    "nst": ("New Straits Times", "English", "https://www.nst.com.my/feed"),
    "fmt": ("Free Malaysia Today", "English", "https://cms.freemalaysiatoday.com/feed"),
    "mkini": ("Malaysiakini", "English", "https://www.malaysiakini.com/en/rss/news.rss"),
    "awani": ("Astro Awani", "English", "https://www.astroawani.com/rss/national/public"),
    "rakyatpost": ("The Rakyat Post", "English", "https://www.therakyatpost.com/feed/"),
    "bharian": ("Berita Harian", "Malay", "https://www.bharian.com.my/feed"),
    "hmetro": ("Harian Metro", "Malay", "https://www.hmetro.com.my/feed"),
    "sinar": ("Sinar Harian", "Malay", "https://www.sinarharian.com.my/rssFeed/211"),
    "utusan": ("Utusan Malaysia", "Malay", "https://www.utusan.com.my/feed/"),
    "mkinibm": ("Malaysiakini BM", "Malay", "https://www.malaysiakini.com/my/rss/news.rss"),
    "cna": ("CNA", "International", "https://www.channelnewsasia.com/api/v1/rss-outbound-feed?_format=xml"),
    "bbc": ("BBC Asia", "International", "https://feeds.bbci.co.uk/news/world/asia/rss.xml"),
    "aljazeera": ("Al Jazeera", "International", "https://www.aljazeera.com/xml/rss/all.xml"),
    "soyacincau": ("SoyaCincau", "Tech", "https://soyacincau.com/feed/"),
}
DEFAULT_SOURCES = ["thestar", "bernama", "malaymail", "bharian", "cna"]

CONF = {"sources": list(DEFAULT_SOURCES)}  # set by app.py from the NAS settings
DATA = {"news": {}, "weather": None, "air": None, "warnings": [],
        "net": {"online": None, "ms": None, "since": time.time()}}
_stamp = {}  # when each part was last fetched
_busy = set()  # parts being fetched right now
_wake = threading.Event()
# kept on the USB disk (the service's TMPDIR), so the page is full straight after a restart
CACHE = Path(tempfile.gettempdir()) / "nas-dashboard.json"

# MET Malaysia writes its forecasts in Malay; longest phrases first
MALAY = [("ribut petir", "thunderstorms"), ("hujan menyeluruh", "widespread rain"), ("tiada hujan", "no rain"),
         ("di kebanyakan tempat", "in most places"), ("di beberapa tempat", "in some places"),
         ("di satu dua tempat", "in isolated places"), ("berjerebu", "hazy"), ("berangin", "windy"),
         ("hujan", "rain"), ("pagi", "morning"), ("petang", "afternoon"), ("malam", "night"),
         ("dan", "and"), ("cerah", "clear"), ("berawan", "cloudy")]


def english(text):
    s = (text or "").lower()
    for bm, en in MALAY:
        s = re.sub(rf"\b{bm}\b", en, s)
    return s[:1].upper() + s[1:]


def get(url, limit=3 << 20):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (home-nas dashboard)"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.read(limit)


def safe_link(url):
    url = (url or "").strip()
    return url if url.startswith(("https://", "http://")) else ""


MEDIA, CONTENT = "{http://search.yahoo.com/mrss/}", "{http://purl.org/rss/1.0/modules/content/}"


def image_of(it):
    """The story's picture: media:thumbnail / media:content, an image enclosure, or the first <img> in the text."""
    for tag in ("thumbnail", "content"):
        for m in it.iter(MEDIA + tag):
            if m.get("medium", "image") == "image" and safe_link(m.get("url")):
                return safe_link(m.get("url"))
    for e in it.findall("enclosure"):
        if (e.get("type") or "image/").startswith("image/") and safe_link(e.get("url")):
            return safe_link(e.get("url"))
    text = (it.findtext("description") or "") + (it.findtext(CONTENT + "encoded") or "")
    m = re.search(r"""<img[^>]+src=["']([^"']+)""", text)
    return safe_link(html.unescape(m[1])) if m else ""


def parse_feed(raw, source_name):
    items = []
    for it in ET.fromstring(raw).iter("item"):
        title = re.sub(r"\s+", " ", it.findtext("title") or "").strip()
        title = re.sub(rf"\s+-\s+{re.escape(source_name)}.*$", "", title)  # Google News adds " - The Star"
        link = safe_link(it.findtext("link"))
        try:
            ts = parsedate_to_datetime(it.findtext("pubDate") or "").timestamp()
        except (TypeError, ValueError):
            ts = 0
        if title and link:
            items.append({"title": title[:300], "link": link, "ts": ts, "img": image_of(it)[:1000]})
    items.sort(key=lambda x: -x["ts"])
    return items[:10]


def fetch_source(key):
    name = SOURCES[key][0]
    try:
        return key, {"name": name, "items": parse_feed(get(SOURCES[key][2]), name), "ok": True}
    except Exception:  # one broken site must not hide the others
        return key, {**(DATA["news"].get(key) or {"name": name, "items": []}), "ok": False}


def fetch_news():
    with ThreadPoolExecutor(8) as pool:  # all sites at once: as slow as the slowest, not the sum
        DATA["news"] = dict(pool.map(fetch_source, CONF["sources"]))


def fetch_weather():
    p = PLACE
    om = json.loads(get(
        f"https://api.open-meteo.com/v1/forecast?latitude={p['lat']}&longitude={p['lon']}"
        "&current=temperature_2m,apparent_temperature,relative_humidity_2m,weather_code"
        "&hourly=precipitation_probability,weather_code&forecast_hours=12&timezone=Asia/Kuala_Lumpur"))
    days = json.loads(get(
        f"https://api.data.gov.my/weather/forecast/?contains={p['district']}@location__location_name&limit=10"))
    today = time.strftime("%Y-%m-%d")
    days = sorted((d for d in days if d["location"]["location_name"] == p["district"] and d["date"] >= today),
                  key=lambda d: d["date"])[:4]
    c = om["current"]
    DATA["weather"] = {
        "temp": c["temperature_2m"], "feels": c["apparent_temperature"], "humidity": c["relative_humidity_2m"],
        "code": c["weather_code"],
        "hours": [{"t": t[-5:], "rain": r, "code": w} for t, r, w in zip(
            om["hourly"]["time"], om["hourly"]["precipitation_probability"], om["hourly"]["weather_code"])],
        "days": [{"date": d["date"], "summary": english(d["summary_forecast"]), "when": english(d["summary_when"]),
                  "min": d["min_temp"], "max": d["max_temp"]} for d in days]}
    try:
        now = time.strftime("%Y-%m-%dT%H:%M:%S")
        DATA["warnings"] = [{"title": w["warning_issue"]["title_en"], "until": w["valid_to"]}
                            for w in json.loads(get("https://api.data.gov.my/weather/warning/?limit=20"))
                            if w.get("valid_to", "") > now and p["state"].lower() in (w.get("text_en") or "").lower()]
    except Exception:
        pass


def fetch_air():
    a = json.loads(get(f"https://air-quality-api.open-meteo.com/v1/air-quality?latitude={PLACE['lat']}"
                       f"&longitude={PLACE['lon']}&current=pm2_5,us_aqi&timezone=Asia/Kuala_Lumpur"))["current"]
    DATA["air"] = {"aqi": a["us_aqi"], "pm25": a["pm2_5"], "label": air_label(a["us_aqi"])}


def air_label(aqi):
    """US EPA AQI bands (the scale Open-Meteo gives)."""
    for top, label in ((50, "Good"), (100, "Moderate"), (200, "Unhealthy"), (300, "Very unhealthy")):
        if aqi is not None and aqi <= top:
            return label
    return "Hazardous" if aqi is not None else ""


def check_net():
    ms = None
    for host in ("1.1.1.1", "8.8.8.8"):
        t = time.time()
        try:
            socket.create_connection((host, 443), timeout=3).close()
            ms = round((time.time() - t) * 1000)
            break
        except OSError:
            pass
    n = DATA["net"]
    DATA["net"] = {"online": ms is not None, "ms": ms,
                   "since": n["since"] if (ms is not None) == n["online"] else time.time()}


# part: (fetch, seconds between fetches, also refetch when the date changes)
JOBS = {"net": (check_net, 60, False), "weather": (fetch_weather, 1800, True), "air": (fetch_air, 1800, False),
        "news": (fetch_news, 900, False)}


def save():
    try:
        CACHE.write_text(json.dumps({"data": DATA, "stamp": _stamp}))
    except (OSError, TypeError, ValueError, RuntimeError):
        pass


def load():
    try:
        c = json.loads(CACHE.read_text())
    except (OSError, ValueError):
        return
    DATA.update({k: v for k, v in c["data"].items() if k in DATA and k != "net"})
    DATA["news"] = {k: v for k, v in DATA["news"].items() if k in CONF["sources"]}
    _stamp.update({k: tuple(v) for k, v in c["stamp"].items() if k in JOBS and k != "net"})


def _job(name, fn, day):
    try:
        fn()
    except Exception:  # keep the last good data; try again next round
        pass
    _stamp[name] = (time.time(), day)
    _busy.discard(name)
    save()


def refresh(force=False):
    """Start every part that is due, each in its own thread, so a slow site never holds up the rest."""
    day = time.strftime("%Y-%m-%d")
    for name, (fn, every, daily) in JOBS.items():
        last = _stamp.get(name)
        if name not in _busy and (force or not last or time.time() - last[0] > every or (daily and last[1] != day)):
            _busy.add(name)
            threading.Thread(target=_job, args=(name, fn, day), daemon=True).start()


def loop(running):
    """Background fetcher; running() says whether the dashboard is switched on."""
    load()
    while True:
        if running():
            refresh()
        _wake.wait(2)  # cheap: refresh() only starts parts that are due
        _wake.clear()


def set_sources(keys):
    CONF["sources"] = [k for k in keys if k in SOURCES]
    DATA["news"] = {k: v for k, v in DATA["news"].items() if k in CONF["sources"]}
    if any(k not in DATA["news"] for k in CONF["sources"]):
        _stamp.pop("news", None)  # a newly ticked site: fetch now
    _wake.set()


app = Flask(__name__, static_folder=None)


@app.after_request
def headers(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; "
        "frame-ancestors 'none'; base-uri 'none'; form-action 'none'; object-src 'none'")
    return resp


@app.get("/")
def page():
    return send_from_directory(HERE / "static", "dash.html", max_age=0)


@app.get("/dash.js")
def script():
    return send_from_directory(HERE / "static", "dash.js", max_age=0)


@app.get("/data")
def data():
    news = [{"source": DATA["news"][k]["name"], "items": DATA["news"][k]["items"]}
            for k in CONF["sources"] if DATA["news"].get(k, {}).get("items")]
    return jsonify(place=PLACE["name"], now=time.time(), weather=DATA["weather"], air=DATA["air"],
                   warnings=DATA["warnings"], net=DATA["net"], news=news,
                   broken=[DATA["news"][k]["name"] for k in CONF["sources"]
                           if k in DATA["news"] and not DATA["news"][k]["ok"]],
                   updated=datetime.now().strftime("%H:%M"))
