"""Home NAS: a small Google-Drive-style file server for the Raspberry Pi.

Run:  python3 app.py   (serves on :8080, files on /mnt/nas)
First start creates user "admin" and writes its password to admin-password.txt.
"""
import base64
import hashlib
import hmac
import io
import json
import os
import re
import secrets
import shutil
import socket
import sqlite3
import struct
import subprocess
import sys
import tempfile
import threading
import time
import zipfile
from pathlib import Path
from urllib.parse import quote

from flask import Flask, abort, g, jsonify, request, send_file, send_from_directory
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash

import dashboard

HERE = Path(__file__).resolve().parent
DISK = Path(os.environ.get("NAS_DISK", "/mnt/nas"))
HOMES = DISK / "NAS" / "users"
SHARED = DISK / "NAS" / "shared"
TRASH = DISK / ".nas-trash"
DB_PATH = os.environ.get("NAS_DB", str(HERE / "nas.db"))
HIDDEN = {"$RECYCLE.BIN", "System Volume Information"}
BAD_CHARS = set('/\\:*?"<>|')
USER_RE = re.compile(r"^[a-z0-9_-]{2,32}$")
ONLINE_SECS = 300
SESSION_SECS = 30 * 86400
TRASH_DAYS = 30
INLINE_OK = ("image/", "video/", "audio/", "application/pdf")

app = Flask(__name__, static_folder=None)

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, pw TEXT NOT NULL,
  is_admin INTEGER NOT NULL DEFAULT 0, created REAL, last_login REAL);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id INTEGER NOT NULL, created REAL,
  last_seen REAL, ip TEXT, ua TEXT);
CREATE TABLE IF NOT EXISTS log(id INTEGER PRIMARY KEY, ts REAL, username TEXT, action TEXT, detail TEXT, ip TEXT);
CREATE TABLE IF NOT EXISTS trash(id INTEGER PRIMARY KEY, user_id INTEGER, root TEXT, orig TEXT, stored TEXT,
  name TEXT, is_dir INTEGER, size INTEGER, ts REAL);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS shares(token TEXT PRIMARY KEY, user_id INTEGER, root TEXT, path TEXT, name TEXT,
  is_dir INTEGER, created REAL, expires REAL, pw TEXT, downloads INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS backups(id INTEGER PRIMARY KEY, started REAL, finished REAL, ok INTEGER, target TEXT,
  detail TEXT, by TEXT);
CREATE TABLE IF NOT EXISTS requests(id INTEGER PRIMARY KEY, user_id INTEGER, kind TEXT, amount INTEGER, note TEXT,
  status TEXT NOT NULL DEFAULT 'open', created REAL, decided REAL, decided_by TEXT);
"""
GB = 1024 ** 3
DEFAULT_QUOTA = 50 * GB
EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$")


def init(default_admin=True, make_dirs=True):
    if make_dirs:
        for d in (HOMES, SHARED, TRASH):
            d.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.execute("PRAGMA journal_mode=WAL")
    con.executescript(SCHEMA)
    for col in ("totp TEXT", "totp_pending TEXT", "email TEXT", "quota INTEGER",  # added after first release
                "status TEXT NOT NULL DEFAULT 'active'", "must_change INTEGER NOT NULL DEFAULT 0"):
        try:
            con.execute(f"ALTER TABLE users ADD COLUMN {col}")
        except sqlite3.OperationalError:
            pass
    con.execute("CREATE UNIQUE INDEX IF NOT EXISTS users_email ON users(email) WHERE email IS NOT NULL")
    if not con.execute("SELECT 1 FROM settings WHERE key='quotas_v1'").fetchone():
        # first time with storage limits: members get the 50 GB default, admins stay unlimited
        con.execute("UPDATE users SET quota=? WHERE is_admin=0 AND quota IS NULL", (DEFAULT_QUOTA,))
        con.execute("INSERT INTO settings VALUES('quotas_v1','1')")
    con.execute("INSERT OR IGNORE INTO settings VALUES('secret',?)", (secrets.token_hex(32),))
    if default_admin and not con.execute("SELECT 1 FROM users").fetchone():
        pw = secrets.token_urlsafe(9)
        con.execute("INSERT INTO users(username,pw,is_admin,created) VALUES('admin',?,1,?)",
                    (generate_password_hash(pw), time.time()))
        (HOMES / "admin").mkdir(exist_ok=True)
        f = HERE / "admin-password.txt"
        f.write_text(pw + "\n")
        os.chmod(f, 0o600)
    con.commit()
    con.close()


# ---------- helpers ----------

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH, timeout=15)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def _close_db(_):
    con = g.pop("db", None)
    if con:
        con.close()


def ip():
    return request.remote_addr or "?"


def log(action, detail="", username=None):
    db().execute("INSERT INTO log(ts,username,action,detail,ip) VALUES(?,?,?,?,?)",
                 (time.time(), username or g.user["username"], action, detail, ip()))
    db().commit()


def body():
    return request.get_json(force=True, silent=True) or {}


def setting(key, default=""):
    row = db().execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return row["value"] if row else default


def clean_name(name):
    name = (name or "").strip()
    if not name or name.startswith(".") or len(name) > 255 or BAD_CHARS & set(name):
        abort(400, "Invalid name (no / \\ : * ? \" < > | and must not start with a dot)")
    return name


MAIN_ROOTS = {"home": "My Files", "shared": "Shared", "disk": "Hard Disk"}
_drives_cache = {"t": 0, "v": []}


def usb_speed(dev):
    """Link speed in Mbps of the USB device behind /dev/<dev> (480 = USB 2, 5000+ = USB 3)."""
    for q in Path(f"/sys/block/{dev}").resolve().parents:
        f = q / "speed"
        if f.exists():
            try:
                return int(f.read_text().strip())
            except (OSError, ValueError):
                return None
    return None


def drives():
    """USB drives and their partitions from lsblk, cached for 5 s."""
    if time.time() - _drives_cache["t"] < 5:
        return _drives_cache["v"]
    try:
        out = subprocess.run(["lsblk", "-J", "-b", "-o", "NAME,SIZE,FSTYPE,LABEL,UUID,MOUNTPOINT,TRAN,MODEL,VENDOR"],
                             capture_output=True, text=True, timeout=5).stdout
        devs = json.loads(out)["blockdevices"]
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired):
        devs = []
    res = []
    for d in devs:
        if d.get("tran") != "usb":
            continue
        parts = []
        for p in d.get("children") or [d]:  # a disk without a partition table is its own partition
            mp = p.get("mountpoint")
            main = mp == str(DISK)
            part = {"name": p["name"], "label": p.get("label") or "", "fs": p.get("fstype") or "",
                    "size": p.get("size") or 0, "mount": mp,
                    "root": "disk" if main else ("usb-" + re.sub(r"[^A-Za-z0-9]", "", p.get("uuid") or p["name"])
                                                 if mp else None)}
            if mp:
                try:
                    du = shutil.disk_usage(mp)
                    part.update(used=du.used, free=du.free, size=du.total)
                except OSError:
                    pass
            parts.append(part)
        res.append({"dev": d["name"], "model": " ".join(filter(None, [(d.get("vendor") or "").strip(),
                                                                      (d.get("model") or "").strip()])) or d["name"],
                    "size": d.get("size") or 0, "speed": usb_speed(d["name"]),
                    "main": any(p["root"] == "disk" for p in parts), "parts": parts})
    _drives_cache.update(t=time.time(), v=res)
    return res


def usb_roots():
    """Extra USB partitions (not the main disk) that are mounted: {root_key: (path, display name)}."""
    return {p["root"]: (Path(p["mount"]), p["label"] or d["model"])
            for d in drives() for p in d["parts"] if p["root"] and p["root"] != "disk"}


def roots(user):
    r = {"home": HOMES / user["username"], "shared": SHARED}
    if user["is_admin"]:
        r["disk"] = DISK
        r.update({k: v[0] for k, v in usb_roots().items()})
    return r


def root_names(user):
    names = {k: MAIN_ROOTS[k] for k in roots(user) if k in MAIN_ROOTS}
    if user["is_admin"]:
        names.update({k: v[1] for k, v in usb_roots().items()})
    return names


def trash_dir(root):
    """Trash lives on the same drive as the file, so delete is an instant rename."""
    if root in MAIN_ROOTS:
        return TRASH
    u = usb_roots().get(root)
    return u[0] / ".nas-trash" if u else None


def resolve(root, rel, allow_root=True, user=None):
    """Map (root, relative path) to a real path inside that root, or abort."""
    base = roots(user or g.user).get(root)
    if base is None:
        abort(403, "No access to that location (is the drive still connected?)")
    if root in ("home", "shared"):
        base.mkdir(parents=True, exist_ok=True)
    elif not base.is_dir():
        abort(404, "Drive not available")
    parts = [p for p in (rel or "").replace("\\", "/").split("/") if p not in ("", ".")]
    if any(p == ".." or p.startswith(".") for p in parts):
        abort(400, "Bad path")
    if not parts and not allow_root:
        abort(400, "Cannot change the top folder")
    p = base.joinpath(*parts)
    rb, rp = base.resolve(), p.resolve()
    if rp != rb and rb not in rp.parents:
        abort(400, "Bad path")
    return p


def entry(path, rel=None):
    st = path.stat()
    isdir = path.is_dir()
    d = {"name": path.name, "dir": isdir, "size": 0 if isdir else st.st_size, "mtime": st.st_mtime}
    if rel is not None:
        d["path"] = rel
    return d


def tree_size(path):
    total = 0
    for dp, _, files in os.walk(path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(dp, f))
            except OSError:
                pass
    return total


def forget_first_password(username):
    """The generated first password is no longer valid once "admin" changes it, so stop keeping it around."""
    f = HERE / "admin-password.txt"
    if username == "admin" and f.exists():
        f.unlink()


def admin_only():
    if not g.user["is_admin"]:
        abort(403, "Admins only")


def smb_sync(*args, pw=""):
    """Mirror a web account into Samba (Windows network drive) in the background."""
    if os.environ.get("NAS_SMB_SYNC") != "1":  # off in tests / dev
        return

    def work():
        try:
            subprocess.run(["sudo", "-n", "/usr/local/sbin/nas-smbuser", *args], input=pw + "\n",
                           text=True, capture_output=True, timeout=30)
        except (OSError, subprocess.TimeoutExpired):
            pass
    threading.Thread(target=work, daemon=True).start()


# ---------- login rate limit (in memory) ----------

_fails, _fails_lock = {}, threading.Lock()


def too_many_fails(addr):
    now = time.time()
    with _fails_lock:
        recent = [t for t in _fails.get(addr, []) if now - t < 300]
        _fails[addr] = recent
        return len(recent) >= 8


def note_fail(addr):
    with _fails_lock:
        _fails.setdefault(addr, []).append(time.time())


# ---------- live activity: what each signed-in device is doing right now ----------

ACTIVE = {}  # session token -> {"t": time, "what": text}; in memory only
VIDEO_EXT = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".3gp"}
AUDIO_EXT = {".mp3", ".m4a", ".wav", ".flac", ".ogg", ".aac"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}


def describe():
    a, p = request.args, request.path
    name = (a.get("path") or "").rsplit("/", 1)[-1]
    loc = lambda: (MAIN_ROOTS.get(a.get("root")) or "USB drive") + (" / " + a["path"] if a.get("path") else "")
    if p == "/api/list":
        return "Browsing " + loc()
    if p == "/api/file":
        ext = Path(name).suffix.lower()
        if a.get("dl"):
            return "Downloading " + name
        return ("Watching " if ext in VIDEO_EXT else "Listening to " if ext in AUDIO_EXT else "Viewing ") + name
    if p == "/api/upload":
        try:
            pct = int(a.get("offset", 0)) * 100 // max(int(a.get("total", 1)), 1)
        except ValueError:
            pct = 0
        return f"Uploading {name} ({pct}%)"
    if p == "/api/zip":
        return "Downloading folder " + (name or loc())
    if p == "/api/search":
        return f"Searching for “{a.get('q', '')}”"
    if p == "/api/trash":
        return "Looking at trash"
    if p == "/api/shares" and request.method == "POST":
        return "Creating a share link"
    if p == "/api/speedtest":
        return "Running a speed test"
    if p.startswith("/api/admin"):
        return "In the admin panel"
    return None  # thumbnails, polling etc. don't change what someone is "doing"


# ---------- fair sharing + rest mode ----------

# Heavy jobs take turns, so one person searching the whole disk or zipping a huge folder
# can't slow everyone else down. Extra requests wait their turn instead of failing.
SEARCH_SLOTS = threading.BoundedSemaphore(2)
ZIP_SLOTS = threading.BoundedSemaphore(2)

LAST_ACTIVITY = [time.time()]
REST = {"resting": False, "since": None, "freed_mb": 0}
REST_TRIM_AFTER = int(os.environ.get("NAS_REST_TRIM", 5 * 60))        # quiet 5 min: hand unused memory back
REST_RESTART_AFTER = int(os.environ.get("NAS_REST_RESTART", 30 * 60))  # quiet 30 min + still big: restart fresh
REST_RESTART_MB = int(os.environ.get("NAS_REST_RESTART_MB", 64))  # a fresh start is ~44 MB
REST_CHECK = int(os.environ.get("NAS_REST_CHECK", 60))


def rss_mb():
    for line in read("/proc/self/status").splitlines():
        if line.startswith("VmRSS:"):
            return int(line.split()[1]) // 1024
    return 0


def rest_action(idle, mem_mb, busy, resting):
    """What rest mode should do now. Pure function so it's easy to test."""
    if busy or idle < REST_TRIM_AFTER:
        return None
    if idle >= REST_RESTART_AFTER and mem_mb > REST_RESTART_MB:
        return "restart"
    return None if resting else "trim"


def release_memory():
    import ctypes
    import gc
    gc.collect()
    try:
        ctypes.CDLL("libc.so.6").malloc_trim(0)  # glibc keeps freed memory unless asked to return it
    except (OSError, AttributeError):
        pass


def rest_loop():
    while True:
        time.sleep(REST_CHECK)
        try:
            busy = BK["running"] or bool(_ds_queue) or ZIP_SLOTS._value < 2 or SEARCH_SLOTS._value < 2
            act = rest_action(time.time() - LAST_ACTIVITY[0], rss_mb(), busy, REST["resting"])
            if act == "trim":
                before = rss_mb()
                release_memory()
                REST.update(resting=True, since=time.time(), freed_mb=max(0, before - rss_mb()))
            elif act == "restart":
                # sessions, shares and settings live in the database, so nobody is signed out
                os._exit(0)  # nas.service has Restart=always: back in ~3 s at its small starting size
        except Exception:  # rest mode must never take the NAS down by accident
            pass


@app.before_request
def note_activity():
    LAST_ACTIVITY[0] = time.time()
    if REST["resting"]:
        REST.update(resting=False, since=None)


# ---------- request guard ----------

PUBLIC = {"/api/login", "/api/info", "/api/register", "/api/forgot"}
# with a temporary password, only these work until a new password is chosen
MUST_CHANGE_OK = {"/api/me", "/api/password", "/api/logout"}


@app.before_request
def guard():
    if not request.path.startswith("/api/"):
        return
    # CSRF: browsers can't add custom headers cross-site without CORS, which we never allow.
    if request.method not in ("GET", "HEAD") and request.headers.get("X-NAS") != "1":
        abort(403, "Missing X-NAS header")
    if request.path in PUBLIC or request.path.startswith("/api/public/"):
        return
    tok = request.cookies.get("nas_session", "")
    row = db().execute("SELECT s.last_seen AS seen, u.* FROM sessions s JOIN users u ON u.id=s.user_id "
                       "WHERE s.token=?", (tok,)).fetchone() if tok else None
    now = time.time()
    if not row or now - row["seen"] > SESSION_SECS:
        abort(401, "Please log in")
    g.user, g.token = row, tok
    if row["status"] != "active":
        abort(403, "Your account is waiting for an admin to approve it")
    if row["must_change"] and request.path not in MUST_CHANGE_OK:
        abort(403, "Choose a new password first")
    what = describe()
    if what:
        ACTIVE[tok] = {"t": now, "what": what}
    if now - row["seen"] > 30:
        db().execute("UPDATE sessions SET last_seen=?, ip=? WHERE token=?", (now, ip(), tok))
        db().commit()


@app.after_request
def headers(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "SAMEORIGIN"
    resp.headers["Referrer-Policy"] = "same-origin"
    resp.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    # only our own script files may run; blocks injected <script> even if a bug lets HTML through
    resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
        "media-src 'self' blob:; frame-ancestors 'self'; base-uri 'none'; form-action 'self'; object-src 'none'")
    return resp


@app.errorhandler(HTTPException)
def http_error(e):
    if request.path.startswith("/api/"):
        return jsonify(error=e.description if e.code < 500 else "Server error"), e.code
    return e


@app.errorhandler(OSError)
def os_error(e):
    msg = "The disk is full" if e.errno == 28 else f"Disk error: {e.strerror}"
    return jsonify(error=msg), 507 if e.errno == 28 else 500


# ---------- pages ----------

@app.get("/")
def index():
    return send_from_directory(HERE / "static", "index.html", max_age=0)


@app.get("/static/<path:name>")
def static_file(name):
    return send_from_directory(HERE / "static", name, max_age=0)


@app.get("/s/<tok>")
def share_page(tok):
    return send_from_directory(HERE / "static", "share.html", max_age=0)


# ---------- 2-step verification (TOTP, works with Google/Microsoft Authenticator) ----------

def totp_code(secret, t):
    h = hmac.new(base64.b32decode(secret), struct.pack(">Q", int(t // 30)), hashlib.sha1).digest()
    o = h[-1] & 15
    return f"{(struct.unpack('>I', h[o:o + 4])[0] & 0x7FFFFFFF) % 1000000:06d}"


def totp_ok(secret, code):
    code = re.sub(r"\D", "", str(code or ""))
    now = time.time()
    return len(code) == 6 and any(hmac.compare_digest(totp_code(secret, now + d * 30), code) for d in (-1, 0, 1))


def qr_svg(text):
    try:
        import qrcode
        import qrcode.image.svg
    except ImportError:
        return ""
    buf = io.BytesIO()
    qrcode.make(text, image_factory=qrcode.image.svg.SvgPathImage, box_size=8, border=2).save(buf)
    return buf.getvalue().decode()


@app.post("/api/2fa/setup")
def tfa_setup():
    secret = base64.b32encode(secrets.token_bytes(20)).decode()
    db().execute("UPDATE users SET totp_pending=? WHERE id=?", (secret, g.user["id"]))
    db().commit()
    site = quote(setting("site_name", "Home NAS"))
    uri = f"otpauth://totp/{site}:{quote(g.user['username'])}?secret={secret}&issuer={site}"
    return jsonify(secret=secret, qr=qr_svg(uri))


@app.post("/api/2fa/enable")
def tfa_enable():
    pending = db().execute("SELECT totp_pending FROM users WHERE id=?", (g.user["id"],)).fetchone()[0]
    if not pending or not totp_ok(pending, body().get("code")):
        abort(400, "That code doesn't match. Check the phone's clock is right and try the newest code.")
    db().execute("UPDATE users SET totp=totp_pending, totp_pending=NULL WHERE id=?", (g.user["id"],))
    log("2-step turned on")
    return jsonify(ok=True)


@app.post("/api/2fa/disable")
def tfa_disable():
    if not check_password_hash(g.user["pw"], body().get("password") or ""):
        abort(400, "Password is wrong")
    db().execute("UPDATE users SET totp=NULL WHERE id=?", (g.user["id"],))
    log("2-step turned off")
    return jsonify(ok=True)


# ---------- auth ----------

@app.get("/api/info")
def api_info():
    return jsonify(site_name=setting("site_name", "Home NAS"), register=setting("register_mode", "approval"))


# ---------- storage limits ----------

_usage = {}


def usage_of(name, fresh=False):
    """Bytes in someone's My Files (cached 60 s: walking a big folder is slow)."""
    hit = _usage.get(name)
    if hit and not fresh and time.time() - hit[0] < 60:
        return hit[1]
    v = tree_size(HOMES / name)
    _usage[name] = (time.time(), v)
    return v


def gb(n):
    return f"{n / GB:.0f} GB" if n >= 10 * GB else f"{n / GB:.1f} GB"


def capacity(override=None, extra=0):
    """Can the disk keep every promise? room = free space minus space promised to people but not used yet.
    override = {username: new_limit} to try a change; extra = a new account's limit."""
    du = shutil.disk_usage(DISK)
    promised, people = extra, 1 if extra else 0
    for u in db().execute("SELECT username, quota FROM users"):
        people += 1
        q = (override or {}).get(u["username"], u["quota"])
        if q:
            promised += max(0, q - usage_of(u["username"]))
    return {"total": du.total, "used": du.used, "free": du.free, "promised": promised,
            "room": du.free - promised, "people": people}


def check_room(override=None, extra=0):
    c = capacity(override, extra)
    if c["room"] < 0:
        abort(409, f"Not enough disk space to promise that: {gb(c['free'])} is free, but people would be "
                   f"promised {gb(c['promised'])} more than they use now. Lower someone's limit, free up space, "
                   f"or add a bigger disk.")
    return c


def close_requests(uid, kind, status="done"):
    db().execute("UPDATE requests SET status=?, decided=?, decided_by=? WHERE user_id=? AND kind=? AND status='open'",
                 (status, time.time(), g.user["username"], uid, kind))


@app.post("/api/register")
def api_register():
    mode = setting("register_mode", "approval")
    if mode == "off":
        abort(403, "Sign-up is turned off. Ask the admin to make you an account.")
    addr = ip()
    if too_many_fails(addr):
        abort(429, "Too many attempts. Wait 5 minutes and try again.")
    note_fail(addr)  # every sign-up counts toward the per-device limit, so nobody can mass-create accounts
    j = body()
    name = (j.get("username") or "").strip().lower()
    email = (j.get("email") or "").strip().lower() or None
    pw = j.get("password") or ""
    if not USER_RE.match(name):
        abort(400, "Username: 2-32 characters, a-z 0-9 _ - only")
    if email and not EMAIL_RE.match(email):
        abort(400, "That email address doesn't look right")
    if len(pw) < 8:
        abort(400, "Password must be at least 8 characters")
    if pw != (j.get("password2") or ""):
        abort(400, "The two passwords don't match")
    if db().execute("SELECT 1 FROM users WHERE username=?", (name,)).fetchone():
        abort(409, "That username is taken")
    if email and db().execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
        abort(409, "That email is already used by another account")
    pending = mode == "approval"
    if not pending:
        check_room(extra=DEFAULT_QUOTA)
    cur = db().execute("INSERT INTO users(username,pw,is_admin,created,email,quota,status) VALUES(?,?,0,?,?,?,?)",
                       (name, generate_password_hash(pw), time.time(), email, DEFAULT_QUOTA,
                        "pending" if pending else "active"))
    if pending:
        db().execute("INSERT INTO requests(user_id,kind,amount,created) VALUES(?,?,?,?)",
                     (cur.lastrowid, "signup", DEFAULT_QUOTA, time.time()))
    else:
        (HOMES / name).mkdir(parents=True, exist_ok=True)
    log("signed up", "waiting for approval" if pending else "", username=name)
    return jsonify(ok=True, pending=pending)


@app.post("/api/forgot")
def api_forgot():
    addr = ip()
    if too_many_fails(addr):
        abort(429, "Too many attempts. Wait 5 minutes and try again.")
    note_fail(addr)
    who = (body().get("login") or "").strip().lower()
    u = db().execute("SELECT id, username FROM users WHERE username=? OR email=?", (who, who)).fetchone() if who else None
    if u and not db().execute("SELECT 1 FROM requests WHERE user_id=? AND kind='reset' AND status='open'",
                              (u["id"],)).fetchone():
        db().execute("INSERT INTO requests(user_id,kind,created) VALUES(?,?,?)", (u["id"], "reset", time.time()))
        log("asked for password reset", "", username=u["username"])
    # the same answer either way, so nobody can use this to find out which accounts exist
    return jsonify(ok=True)


@app.post("/api/login")
def api_login():
    addr = ip()
    if too_many_fails(addr):
        abort(429, "Too many attempts. Wait 5 minutes and try again.")
    j = body()
    name = (j.get("username") or "").strip().lower()
    # per-account lockout stops slow guessing spread across many addresses
    recent = db().execute("SELECT COUNT(*) FROM log WHERE username=? AND action='login failed' AND ts>?",
                          (name, time.time() - 900)).fetchone()[0]
    if recent >= 10:
        abort(429, "This account is locked for 15 minutes after too many failed sign-ins.")
    u = db().execute("SELECT * FROM users WHERE username=? OR email=?", (name, name)).fetchone() if name else None
    if not u or not check_password_hash(u["pw"], j.get("password") or ""):
        note_fail(addr)
        log("login failed", "", username=name or "?")
        abort(401, "Wrong username or password")
    if u["status"] != "active":
        abort(403, "Your account is waiting for an admin to approve it")
    if u["totp"]:
        if not j.get("code"):
            return jsonify(error="Enter the 6-digit code from your authenticator app", need_code=True), 401
        if not totp_ok(u["totp"], j["code"]):
            note_fail(addr)
            log("login failed", "wrong 2-step code", username=name)
            return jsonify(error="Wrong code, try the newest one", need_code=True), 401
    tok, now = secrets.token_urlsafe(32), time.time()
    db().execute("INSERT INTO sessions VALUES(?,?,?,?,?,?)",
                 (tok, u["id"], now, now, addr, request.user_agent.string[:200]))
    db().execute("UPDATE users SET last_login=? WHERE id=?", (now, u["id"]))
    log("login", "", username=u["username"])
    smb_sync("set", u["username"], str(u["is_admin"]), pw=j.get("password"))  # only moment we have the plain password
    resp = jsonify(ok=True)
    resp.set_cookie("nas_session", tok, max_age=SESSION_SECS, httponly=True, samesite="Strict")
    return resp


@app.post("/api/logout")
def api_logout():
    db().execute("DELETE FROM sessions WHERE token=?", (g.token,))
    ACTIVE.pop(g.token, None)
    log("logout")
    resp = jsonify(ok=True)
    resp.delete_cookie("nas_session")
    return resp


@app.get("/api/me")
def api_me():
    du = shutil.disk_usage(DISK)
    names = root_names(g.user)
    out = dict(username=g.user["username"], is_admin=bool(g.user["is_admin"]), totp=bool(g.user["totp"]),
               roots=list(names), root_names=names, site_name=setting("site_name", "Home NAS"),
               disk={"total": du.total, "used": du.used, "free": du.free}, email=g.user["email"],
               must_change=bool(g.user["must_change"]), quota=g.user["quota"],
               used=usage_of(g.user["username"]) if not g.user["must_change"] else 0)
    if g.user["is_admin"]:
        out["open_requests"] = db().execute("SELECT COUNT(*) FROM requests WHERE status='open'").fetchone()[0]
    return jsonify(out)


@app.post("/api/password")
def api_password():
    j = body()
    if not check_password_hash(g.user["pw"], j.get("old") or ""):
        abort(400, "Current password is wrong")
    new = j.get("new") or ""
    if len(new) < 6:
        abort(400, "New password must be at least 6 characters")
    if g.user["must_change"] and check_password_hash(g.user["pw"], new):
        abort(400, "Choose a password that's different from the temporary one")
    db().execute("UPDATE users SET pw=?, must_change=0 WHERE id=?", (generate_password_hash(new), g.user["id"]))
    db().execute("DELETE FROM sessions WHERE user_id=? AND token<>?", (g.user["id"], g.token))
    log("password changed")
    forget_first_password(g.user["username"])
    smb_sync("set", g.user["username"], str(g.user["is_admin"]), pw=new)
    return jsonify(ok=True)


@app.get("/api/speedtest")
def speed_down():
    """Stream random bytes so the browser can measure download speed from the NAS."""
    mb = max(1, min(request.args.get("mb", 50, type=int), 500))
    block = os.urandom(1 << 20)
    return app.response_class((block for _ in range(mb)), mimetype="application/octet-stream",
                              headers={"Cache-Control": "no-store", "Content-Length": str(mb << 20)})


@app.put("/api/speedtest")
def speed_up():
    n = 0
    while chunk := request.stream.read(1 << 20):
        n += len(chunk)
    return jsonify(bytes=n)


# ---------- files ----------

@app.get("/api/list")
def api_list():
    d = resolve(request.args.get("root"), request.args.get("path"))
    if not d.is_dir():
        abort(404, "Folder not found")
    items = []
    with os.scandir(d) as it:
        for e in it:
            if e.name.startswith(".") or e.name in HIDDEN:
                continue
            try:
                items.append(entry(Path(e.path)))
            except OSError:
                pass
    return jsonify(items=items)


@app.get("/api/search")
def api_search():
    root, q = request.args.get("root"), (request.args.get("q") or "").strip().lower()
    base = resolve(root, "")
    if len(q) < 2:
        abort(400, "Type at least 2 letters")
    found = []
    with SEARCH_SLOTS:  # walking a big disk is heavy: at most 2 searches at once, others wait
        for dp, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in HIDDEN]
            for n in dirs + files:
                if q in n.lower() and not n.startswith("."):
                    p = Path(dp) / n
                    try:
                        found.append(entry(p, p.relative_to(base).as_posix()))
                    except OSError:
                        continue
                    if len(found) >= 300:
                        return jsonify(items=found, truncated=True)
    return jsonify(items=found, truncated=False)


@app.get("/api/file")
def api_file():
    return serve_file(resolve(request.args.get("root"), request.args.get("path"), allow_root=False))


class _ZipPipe:
    """Write-only buffer so zipfile can stream a zip without a temp file."""
    def __init__(self):
        self.buf = bytearray()

    def write(self, b):
        self.buf += b
        return len(b)

    def flush(self):
        pass

    def take(self):
        out = bytes(self.buf)
        self.buf.clear()
        return out


def zip_response(folder):
    def gen():
        ZIP_SLOTS.acquire()  # at most 2 zip downloads at once; released even if the download is cancelled
        try:
            pipe = _ZipPipe()
            with zipfile.ZipFile(pipe, "w", zipfile.ZIP_STORED, allowZip64=True) as z:
                for dp, dirs, files in os.walk(folder):
                    dirs[:] = [d for d in dirs if not d.startswith(".") and d not in HIDDEN]
                    for f in files:
                        if f.startswith("."):
                            continue
                        full = Path(dp) / f
                        try:
                            info = zipfile.ZipInfo.from_file(full, full.relative_to(folder.parent).as_posix())
                            with full.open("rb") as src, z.open(info, "w", force_zip64=True) as dst:
                                while chunk := src.read(1 << 20):
                                    dst.write(chunk)
                                    yield pipe.take()
                        except OSError:
                            continue
                        yield pipe.take()
            yield pipe.take()
        finally:
            ZIP_SLOTS.release()
    name = quote(folder.name + ".zip")
    return app.response_class(gen(), mimetype="application/zip", headers={
        "Content-Disposition": f"attachment; filename*=UTF-8''{name}", "Cache-Control": "no-store"})


@app.get("/api/zip")
def api_zip():
    d = resolve(request.args.get("root"), request.args.get("path"))
    if not d.is_dir():
        abort(404, "Folder not found")
    log("download zip", f"{request.args.get('root')}:{request.args.get('path') or '/'}")
    return zip_response(d)


# ---------- thumbnails ----------

THUMBS = DISK / ".nas-thumbs"
_thumb_slots = threading.Semaphore(2)  # the Pi has 4 cores; leave room for everything else


def make_thumb(src, out, video):
    """Write a ~360px JPEG preview of an image or video to `out`. Returns False if not possible."""
    tmp = out.with_name(out.stem + ".tmp.jpg")
    try:
        if video:
            for seek in (["-ss", "3"], []):  # 3 s in avoids black intros; short clips fall back to frame 0
                subprocess.run(["ffmpeg", "-v", "error", "-y", *seek, "-i", str(src), "-frames:v", "1",
                                "-vf", "scale=360:-2", str(tmp)], capture_output=True, timeout=60)
                if tmp.exists() and tmp.stat().st_size:
                    break
            else:
                return False
        else:
            from PIL import Image, ImageOps
            with Image.open(src) as im:
                im.draft("RGB", (720, 720))  # JPEGs decode straight at reduced size: much faster
                im = ImageOps.exif_transpose(im)  # phone photos come out the right way up
                im.thumbnail((360, 360))
                if im.mode in ("RGBA", "LA", "P"):
                    rgba = im.convert("RGBA")
                    bg = Image.new("RGB", im.size, "white")
                    bg.paste(rgba, mask=rgba.split()[-1])
                    im = bg
                im.convert("RGB").save(tmp, "JPEG", quality=80)
        os.replace(tmp, out)
        return True
    except Exception:  # broken/odd files (or huge "decompression bomb" images) just get an icon
        if tmp.exists():
            tmp.unlink()
        return False


@app.get("/api/thumb")
def api_thumb():
    p = resolve(request.args.get("root"), request.args.get("path"), allow_root=False)
    ext = p.suffix.lower()
    if not p.is_file() or ext not in IMAGE_EXT | VIDEO_EXT:
        abort(404, "No preview")
    st = p.stat()
    key = hashlib.sha1(f"{p.resolve()}|{st.st_mtime}|{st.st_size}".encode()).hexdigest()
    out = THUMBS / key[:2] / f"{key}.jpg"
    failed = out.with_suffix(".fail")
    if not out.exists():
        if failed.exists():
            abort(404, "No preview")
        out.parent.mkdir(parents=True, exist_ok=True)
        with _thumb_slots:
            if not out.exists() and not make_thumb(p, out, ext in VIDEO_EXT):
                failed.touch()  # don't retry a file that can't be previewed
                abort(404, "No preview")
    # shortcut: old thumbnails are never cleaned up (tiny files); add a sweep if the cache gets big
    return send_file(out, mimetype="image/jpeg", max_age=30 * 86400, conditional=True)


# ---------- folder sizes (calculated in the background, remembered for 10 minutes) ----------

_dirsize, _dirsize_queued, _ds_lock = {}, set(), threading.Lock()
_ds_queue = []
_ds_wake = threading.Event()
DIRSIZE_TTL = 600


def _dirsize_worker():
    """One worker so a big disk isn't hammered by many walks at once."""
    while True:
        _ds_wake.wait()
        with _ds_lock:
            key = _ds_queue.pop(0) if _ds_queue else None
            if not _ds_queue:
                _ds_wake.clear()
        if not key:
            continue
        total = files = 0
        for dp, dirs, fs in os.walk(key):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in HIDDEN]
            for f in fs:
                if f.startswith("."):  # half-finished uploads etc. aren't shown, so don't count them
                    continue
                try:
                    total += os.path.getsize(os.path.join(dp, f))
                    files += 1
                except OSError:
                    pass
        with _ds_lock:
            _dirsize[key] = (time.time(), total, files)
            _dirsize_queued.discard(key)


threading.Thread(target=_dirsize_worker, daemon=True).start()


def dirsize_forget(path):
    """A file changed: drop cached sizes of every folder that contains it."""
    s = str(Path(path).resolve())
    with _ds_lock:
        for k in [k for k in _dirsize if s == k or s.startswith(k.rstrip(os.sep) + os.sep)]:
            del _dirsize[k]


@app.post("/api/dirsizes")
def api_dirsizes():
    j, out, now = body(), {}, time.time()
    for rel in (j.get("paths") or [])[:500]:
        key = str(resolve(j.get("root"), rel, allow_root=False).resolve())
        with _ds_lock:
            hit = _dirsize.get(key)
            if (not hit or now - hit[0] > DIRSIZE_TTL) and key not in _dirsize_queued:
                _dirsize_queued.add(key)
                _ds_queue.append(key)
                _ds_wake.set()
        out[rel] = {"size": hit[1], "files": hit[2]} if hit else None  # None = still counting
    return jsonify(sizes=out)


@app.post("/api/exists")
def api_exists():
    """Sizes of files that already exist, so phone backup can skip photos it already uploaded."""
    j = body()
    paths = (j.get("paths") or [])[:5000]
    out = {}
    for rel in paths:
        p = resolve(j.get("root"), rel, allow_root=False)
        out[rel] = p.stat().st_size if p.is_file() else None
    return jsonify(sizes=out)


@app.get("/api/qr")
def api_qr():
    text = (request.args.get("text") or "")[:300]
    svg = qr_svg(text) if text else ""
    if not svg:
        abort(404, "QR not available")
    return app.response_class(svg, mimetype="image/svg+xml", headers={"Cache-Control": "max-age=86400"})


def serve_file(p):
    if not p.is_file():
        abort(404, "File not found")
    resp = send_file(p, as_attachment=True, download_name=p.name, conditional=True, max_age=0)
    mime = resp.mimetype or ""
    if request.args.get("dl") != "1":
        if mime.startswith(INLINE_OK) and mime != "image/svg+xml":
            resp.headers["Content-Disposition"] = "inline"
        elif mime.startswith("text/") or mime in ("application/json", "application/javascript"):
            # shown as plain text so uploaded HTML/JS can never run in the NAS page
            resp.mimetype = "text/plain"
            resp.headers["Content-Disposition"] = "inline"
    return resp


@app.put("/api/upload")
def api_upload():
    """Chunked upload: the browser sends a file in pieces with ?offset=&total=."""
    a = request.args
    dest = resolve(a.get("root"), a.get("path"), allow_root=False)
    for part_name in dest.relative_to(roots(g.user)[a.get("root")]).parts:
        clean_name(part_name)
    try:
        offset, total = int(a.get("offset", 0)), int(a.get("total", 0))
    except ValueError:
        abort(400, "Bad offset")
    part = dest.with_name("." + dest.name + ".part")  # hidden until complete
    quota, me = g.user["quota"], g.user["username"]
    if offset == 0 and a.get("root") == "home" and quota:
        # shortcut: usage is cached 60 s, so many uploads started at once can go slightly over; fine for a family
        left = quota - usage_of(me)
        if total > left:
            abort(413, f"Not enough room in your {gb(quota)}: {gb(max(left, 0))} left. "
                       f"Ask for more in Settings ➜ Your storage.")
    if offset == 0:
        dest.parent.mkdir(parents=True, exist_ok=True)
        mode = "wb"
    elif not part.exists() or part.stat().st_size != offset:
        abort(409, "Upload got out of sync, please retry")
    else:
        mode = "ab"
    with open(part, mode) as f:
        while chunk := request.stream.read(1 << 20):
            f.write(chunk)
    size = part.stat().st_size
    if size < total:
        return jsonify(done=False, size=size)
    if dest.is_dir():
        part.unlink()
        abort(409, "A folder with that name already exists")
    os.replace(part, dest)
    dirsize_forget(dest)
    if a.get("root") == "home":
        _usage.pop(me, None)
    log("upload", f"{a.get('root')}:{a.get('path')}")
    return jsonify(done=True, size=size)


# ---------- requests: more storage (members ask, admins decide) ----------

@app.get("/api/requests")
def my_requests():
    rows = db().execute("SELECT id,kind,amount,note,status,created,decided FROM requests WHERE user_id=? "
                        "AND kind='storage' ORDER BY id DESC LIMIT 10", (g.user["id"],)).fetchall()
    return jsonify(items=[dict(r) for r in rows])


@app.post("/api/requests")
def ask_storage():
    j = body()
    try:
        want = int(j.get("amount_gb")) * GB
    except (TypeError, ValueError):
        abort(400, "Choose how much space you need")
    if g.user["quota"] is None:
        abort(400, "You don't have a limit")
    if want <= g.user["quota"] or want > 100_000 * GB:
        abort(400, "Ask for more than your current limit")
    if db().execute("SELECT 1 FROM requests WHERE user_id=? AND kind='storage' AND status='open'",
                    (g.user["id"],)).fetchone():
        abort(409, "You already have a request waiting for the admin")
    db().execute("INSERT INTO requests(user_id,kind,amount,note,created) VALUES(?,?,?,?,?)",
                 (g.user["id"], "storage", want, (j.get("note") or "").strip()[:300], time.time()))
    log("asked for more storage", gb(want))
    return jsonify(ok=True)


@app.post("/api/mkdir")
def api_mkdir():
    j = body()
    d = resolve(j.get("root"), j.get("path")) / clean_name(j.get("name"))
    if d.exists():
        abort(409, "Something with that name already exists")
    d.mkdir()
    log("new folder", f"{j.get('root')}:{j.get('path') or ''}/{d.name}")
    return jsonify(ok=True)


@app.post("/api/rename")
def api_rename():
    j = body()
    src = resolve(j.get("root"), j.get("path"), allow_root=False)
    if not src.exists():
        abort(404, "Not found")
    new = src.with_name(clean_name(j.get("name")))
    if new.exists() and new.name.lower() != src.name.lower():
        abort(409, "Something with that name already exists")
    dirsize_forget(src)
    os.rename(src, new)
    log("rename", f"{j.get('root')}:{j.get('path')} -> {new.name}")
    return jsonify(ok=True)


@app.post("/api/move")
def api_move():
    j = body()
    root = j.get("root")
    dest_dir = resolve(root, j.get("dest"))
    if not dest_dir.is_dir():
        abort(404, "Destination folder not found")
    for rel in j.get("paths") or []:
        src = resolve(root, rel, allow_root=False)
        target = dest_dir / src.name
        if src == dest_dir or src in dest_dir.parents:
            abort(400, "Cannot move a folder into itself")
        if target.exists():
            abort(409, f"'{src.name}' already exists there")
        dirsize_forget(src)
        os.rename(src, target)
        dirsize_forget(target)
        log("move", f"{root}:{rel} -> {j.get('dest') or '/'}")
    return jsonify(ok=True)


@app.post("/api/delete")
def api_delete():
    """Delete = move to trash on the same disk (instant, restorable for 30 days)."""
    j = body()
    root = j.get("root")
    for rel in j.get("paths") or []:
        p = resolve(root, rel, allow_root=False)
        if not p.exists():
            continue
        isdir = p.is_dir()
        size = 0 if isdir else p.stat().st_size
        stored = f"{int(time.time() * 1000)}_{secrets.token_hex(4)}"
        td = trash_dir(root)
        td.mkdir(exist_ok=True)
        dirsize_forget(p)
        os.rename(p, td / stored)
        db().execute("INSERT INTO trash(user_id,root,orig,stored,name,is_dir,size,ts) VALUES(?,?,?,?,?,?,?,?)",
                     (g.user["id"], root, rel, stored, p.name, int(isdir), size, time.time()))
        log("delete", f"{root}:{rel}")
    return jsonify(ok=True)


# ---------- share links ----------

SHARE_RE = re.compile(r"^[A-Za-z0-9_-]{16,64}$")


@app.post("/api/shares")
def share_create():
    j = body()
    root, rel = j.get("root"), j.get("path")
    p = resolve(root, rel, allow_root=False)
    if not p.exists():
        abort(404, "Not found")
    days = j.get("days") or 0
    if days not in (0, 1, 7, 30, 90):
        abort(400, "Bad expiry")
    pw = j.get("password") or ""
    if pw and len(pw) < 4:
        abort(400, "Link password must be at least 4 characters")
    tok, now = secrets.token_urlsafe(16), time.time()
    db().execute("INSERT INTO shares VALUES(?,?,?,?,?,?,?,?,?,0)",
                 (tok, g.user["id"], root, rel, p.name, int(p.is_dir()), now, now + days * 86400 if days else None,
                  generate_password_hash(pw) if pw else None))
    log("share link created", f"{root}:{rel}" + (" (password)" if pw else ""))
    return jsonify(token=tok)


@app.get("/api/shares")
def share_list():
    sql = ("SELECT s.token,s.root,s.path,s.name,s.is_dir,s.created,s.expires,s.pw IS NOT NULL AS locked,"
           "s.downloads,u.username FROM shares s JOIN users u ON u.id=s.user_id")
    rows = (db().execute(sql + " ORDER BY s.created DESC") if g.user["is_admin"] else
            db().execute(sql + " WHERE s.user_id=? ORDER BY s.created DESC", (g.user["id"],)))
    now = time.time()
    return jsonify(items=[{**dict(r), "expired": bool(r["expires"] and r["expires"] < now)} for r in rows])


@app.delete("/api/shares/<tok>")
def share_delete(tok):
    s = db().execute("SELECT * FROM shares WHERE token=?", (tok,)).fetchone()
    if not s or (s["user_id"] != g.user["id"] and not g.user["is_admin"]):
        abort(404, "Link not found")
    db().execute("DELETE FROM shares WHERE token=?", (tok,))
    log("share link removed", s["name"])
    return jsonify(ok=True)


def public_share(tok):
    s = db().execute("SELECT s.*, u.username, u.is_admin FROM shares s JOIN users u ON u.id=s.user_id "
                     "WHERE s.token=?", (tok,)).fetchone() if SHARE_RE.match(tok) else None
    if not s or (s["expires"] and s["expires"] < time.time()):
        abort(404, "This link has expired or was removed")
    return s


def share_cookie(tok):
    return "sh_" + tok[:10], hmac.new(setting("secret").encode(), tok.encode(), hashlib.sha256).hexdigest()


def share_unlocked(s):
    name, val = share_cookie(s["token"])
    return not s["pw"] or hmac.compare_digest(request.cookies.get(name, ""), val)


def share_target(s, sub=""):
    """Path inside a share. The creator's access is re-checked, so a removed user's links stop working."""
    if not share_unlocked(s):
        abort(403, "This link needs a password")
    owner = {"username": s["username"], "is_admin": s["is_admin"]}
    base = resolve(s["root"], s["path"], allow_root=False, user=owner)
    if not sub:
        return base
    if not s["is_dir"]:
        abort(400, "Bad path")
    p = resolve(s["root"], f"{s['path']}/{sub}", allow_root=False, user=owner)
    if p != base and base not in p.parents:
        abort(400, "Bad path")
    return p


def share_log(s, what):
    db().execute("UPDATE shares SET downloads=downloads+1 WHERE token=?", (s["token"],))
    log("link download", what, username=f"link by {s['username']}")


@app.get("/api/public/<tok>")
def public_info(tok):
    s = public_share(tok)
    out = {"name": s["name"], "is_dir": bool(s["is_dir"]), "owner": s["username"], "expires": s["expires"],
           "site_name": setting("site_name", "Home NAS"), "locked": not share_unlocked(s)}
    if not out["locked"]:
        p = share_target(s, request.args.get("path", ""))
        if p.is_dir():
            out["items"] = [entry(Path(e.path)) for e in os.scandir(p)
                            if not e.name.startswith(".") and e.name not in HIDDEN]
        else:
            out["size"] = p.stat().st_size
    return jsonify(out)


@app.post("/api/public/<tok>/unlock")
def public_unlock(tok):
    s, addr = public_share(tok), ip()
    if too_many_fails(addr):
        abort(429, "Too many attempts. Wait 5 minutes.")
    if not s["pw"] or not check_password_hash(s["pw"], body().get("password") or ""):
        note_fail(addr)
        abort(401, "Wrong password")
    name, val = share_cookie(tok)
    resp = jsonify(ok=True)
    resp.set_cookie(name, val, max_age=86400, httponly=True, samesite="Lax", path="/")
    return resp


@app.get("/api/public/<tok>/file")
def public_file(tok):
    s = public_share(tok)
    p = share_target(s, request.args.get("path", ""))
    if "Range" not in request.headers or request.headers["Range"].startswith("bytes=0-"):
        share_log(s, p.name)
    return serve_file(p)


@app.get("/api/public/<tok>/zip")
def public_zip(tok):
    s = public_share(tok)
    p = share_target(s, request.args.get("path", ""))
    if not p.is_dir():
        abort(404, "Folder not found")
    share_log(s, p.name + ".zip")
    return zip_response(p)


# ---------- trash ----------

def purge(row):
    td = trash_dir(row["root"])
    # shortcut: if that USB drive is unplugged its trash file stays on it; fine for a home NAS
    p = td / row["stored"] if td else None
    if p and p.is_dir():
        shutil.rmtree(p, ignore_errors=True)
    elif p and p.exists():
        p.unlink()
    db().execute("DELETE FROM trash WHERE id=?", (row["id"],))


@app.get("/api/trash")
def api_trash():
    for row in db().execute("SELECT * FROM trash WHERE ts<?", (time.time() - TRASH_DAYS * 86400,)).fetchall():
        purge(row)
    db().commit()
    rows = db().execute("SELECT id,root,orig,name,is_dir,size,ts FROM trash WHERE user_id=? ORDER BY ts DESC",
                        (g.user["id"],)).fetchall()
    return jsonify(items=[dict(r) for r in rows], keep_days=TRASH_DAYS)


def my_trash(ids):
    marks = ",".join("?" * len(ids)) or "NULL"
    return db().execute(f"SELECT * FROM trash WHERE user_id=? AND id IN ({marks})",
                        (g.user["id"], *ids)).fetchall()


@app.post("/api/trash/restore")
def api_trash_restore():
    for row in my_trash(body().get("ids") or []):
        td = trash_dir(row["root"])
        if not td:
            abort(404, "That USB drive is not connected")
        target = resolve(row["root"], row["orig"], allow_root=False)
        if target.exists():
            target = target.with_name(f"{target.stem} (restored){target.suffix}")
        target.parent.mkdir(parents=True, exist_ok=True)
        os.rename(td / row["stored"], target)
        dirsize_forget(target)
        db().execute("DELETE FROM trash WHERE id=?", (row["id"],))
        log("restore", f"{row['root']}:{row['orig']}")
    return jsonify(ok=True)


@app.post("/api/trash/purge")
def api_trash_purge():
    j = body()
    rows = (db().execute("SELECT * FROM trash WHERE user_id=?", (g.user["id"],)).fetchall()
            if j.get("all") else my_trash(j.get("ids") or []))
    for row in rows:
        purge(row)
    db().commit()
    log("empty trash" if j.get("all") else "delete forever", f"{len(rows)} item(s)")
    return jsonify(ok=True)


# ---------- admin ----------

@app.get("/api/admin/users")
def admin_users():
    admin_only()
    now = time.time()
    out = []
    for u in db().execute("SELECT id,username,is_admin,created,last_login,totp IS NOT NULL AS tfa,email,quota,"
                          "status,must_change FROM users ORDER BY username"):
        seen = db().execute("SELECT MAX(last_seen) AS s, COUNT(*) AS n FROM sessions WHERE user_id=?",
                            (u["id"],)).fetchone()
        out.append({**dict(u), "last_seen": seen["s"], "online": bool(seen["s"] and now - seen["s"] < ONLINE_SECS),
                    "sessions": seen["n"], "usage": usage_of(u["username"])})
    failed = db().execute("SELECT COUNT(*) FROM log WHERE action='login failed' AND ts>?", (now - 86400,)).fetchone()[0]
    return jsonify(users=out, failed_24h=failed, capacity=capacity())


@app.get("/api/admin/requests")
def admin_requests():
    admin_only()
    rows = db().execute("SELECT r.*, u.username, u.email, u.quota FROM requests r LEFT JOIN users u ON u.id=r.user_id "
                        "WHERE r.status='open' OR r.decided>? ORDER BY r.status='open' DESC, r.id DESC LIMIT 60",
                        (time.time() - 14 * 86400,)).fetchall()
    items = [{**dict(r), "usage": usage_of(r["username"]) if r["username"] else 0} for r in rows]
    return jsonify(items=items, capacity=capacity())


@app.post("/api/admin/requests/<int:rid>")
def admin_decide(rid):
    """Approve or deny a sign-up, a password reset or a storage request."""
    admin_only()
    r = db().execute("SELECT * FROM requests WHERE id=? AND status='open'", (rid,)).fetchone()
    if not r:
        abort(404, "That request was already handled")
    u, j = target_user(r["user_id"]), body()
    yes = j.get("action") == "approve"
    if r["kind"] == "signup":
        if yes:
            check_room()  # the pending account's 50 GB is already counted, so this just confirms there's room
            db().execute("UPDATE users SET status='active' WHERE id=?", (u["id"],))
            (HOMES / u["username"]).mkdir(parents=True, exist_ok=True)
        else:
            db().execute("DELETE FROM users WHERE id=?", (u["id"],))
        log("approved sign-up" if yes else "rejected sign-up", u["username"])
    elif r["kind"] == "storage":
        if yes:
            amount = int(j.get("amount_gb") or r["amount"] / GB) * GB
            check_room({u["username"]: amount})
            db().execute("UPDATE users SET quota=? WHERE id=?", (amount, u["id"]))
        log("approved more storage" if yes else "denied more storage", f"{u['username']} {gb(r['amount'])}")
    elif r["kind"] == "reset":
        if yes:
            set_temp_password(u, j.get("password") or "")
        log("reset password" if yes else "ignored reset request", u["username"])
    db().execute("UPDATE requests SET status=?, decided=?, decided_by=? WHERE id=?",
                 ("approved" if yes else "denied", time.time(), g.user["username"], rid))
    db().commit()
    return jsonify(ok=True)


def set_temp_password(u, pw):
    """Admin-chosen passwords are temporary: the person must pick their own at the next sign-in."""
    if len(pw) < 6:
        abort(400, "Password must be at least 6 characters")
    must = int(u["id"] != g.user["id"])
    db().execute("UPDATE users SET pw=?, must_change=? WHERE id=?", (generate_password_hash(pw), must, u["id"]))
    db().execute("DELETE FROM sessions WHERE user_id=?", (u["id"],))
    forget_first_password(u["username"])
    smb_sync("set", u["username"], str(u["is_admin"]), pw=pw)


@app.post("/api/admin/users")
def admin_create_user():
    admin_only()
    j = body()
    name, pw = (j.get("username") or "").strip().lower(), j.get("password") or ""
    if not USER_RE.match(name):
        abort(400, "Username: 2-32 characters, a-z 0-9 _ - only")
    if len(pw) < 6:
        abort(400, "Password must be at least 6 characters")
    if db().execute("SELECT 1 FROM users WHERE username=?", (name,)).fetchone():
        abort(409, "That username is taken")
    quota = None if j.get("is_admin") else DEFAULT_QUOTA
    if quota:
        check_room(extra=quota)
    db().execute("INSERT INTO users(username,pw,is_admin,created,quota) VALUES(?,?,?,?,?)",
                 (name, generate_password_hash(pw), int(bool(j.get("is_admin"))), time.time(), quota))
    (HOMES / name).mkdir(parents=True, exist_ok=True)
    log("user created", name)
    smb_sync("set", name, str(int(bool(j.get("is_admin")))), pw=pw)
    return jsonify(ok=True)


def target_user(uid):
    u = db().execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not u:
        abort(404, "User not found")
    return u


def admin_count():
    return db().execute("SELECT COUNT(*) FROM users WHERE is_admin=1").fetchone()[0]


@app.post("/api/admin/users/<int:uid>")
def admin_update_user(uid):
    admin_only()
    u, j = target_user(uid), body()
    if "password" in j:
        set_temp_password(u, j["password"] or "")
        close_requests(uid, "reset")
        log("password reset", u["username"])
    if "quota_gb" in j:
        quota = None if j["quota_gb"] in (None, "", 0) else int(j["quota_gb"]) * GB
        if quota:
            check_room({u["username"]: quota})
        db().execute("UPDATE users SET quota=? WHERE id=?", (quota, uid))
        log("storage limit changed", f"{u['username']}: {gb(quota) if quota else 'no limit'}")
    if j.get("reset_2fa"):
        db().execute("UPDATE users SET totp=NULL, totp_pending=NULL WHERE id=?", (uid,))
        log("2-step reset", u["username"])
    if "is_admin" in j:
        make = int(bool(j["is_admin"]))
        if not make and u["is_admin"] and admin_count() <= 1:
            abort(400, "There must be at least one admin")
        db().execute("UPDATE users SET is_admin=? WHERE id=?", (make, uid))
        log("made admin" if make else "removed admin", u["username"])
        smb_sync("role", u["username"], str(make))
    db().commit()
    return jsonify(ok=True)


@app.delete("/api/admin/users/<int:uid>")
def admin_delete_user(uid):
    admin_only()
    u = target_user(uid)
    if uid == g.user["id"]:
        abort(400, "You cannot delete yourself")
    db().execute("DELETE FROM sessions WHERE user_id=?", (uid,))
    db().execute("DELETE FROM users WHERE id=?", (uid,))
    db().execute("UPDATE requests SET status='denied' WHERE user_id=? AND status='open'", (uid,))
    log("user deleted", f"{u['username']} (files kept in NAS/users/{u['username']})")
    smb_sync("del", u["username"])
    return jsonify(ok=True)


_smart = {}


def smart(dev):
    """Disk health from SMART (cached 5 min). None if the USB enclosure doesn't pass it through."""
    hit = _smart.get(dev)
    if hit and time.time() - hit[0] < (60 if hit[1] and hit[1].get("sleeping") else 300):
        return hit[1]
    info = None
    for extra in ([], ["-d", "sat"]):
        try:
            # -n standby: if the disk is asleep, leave it asleep instead of spinning it up just to check
            out = subprocess.run(["sudo", "-n", "smartctl", "-j", "-n", "standby", "-H", "-A", *extra, f"/dev/{dev}"],
                                 capture_output=True, text=True, timeout=20).stdout
            j = json.loads(out)
        except (OSError, ValueError, subprocess.TimeoutExpired):
            continue
        msgs = " ".join(m.get("string", "") for m in (j.get("smartctl") or {}).get("messages") or [])
        if "SLEEP" in msgs.upper() or "STANDBY" in msgs.upper():
            last = (_smart.get(dev) or (0, None))[1] or {}
            info = {**{k: v for k, v in last.items() if k != "sleeping"}, "sleeping": True}
            break
        if "smart_status" in j:
            info = {"ok": j["smart_status"].get("passed"), "temp": (j.get("temperature") or {}).get("current"),
                    "hours": (j.get("power_on_time") or {}).get("hours"), "sleeping": False}
            break
    _smart[dev] = (time.time(), info)
    return info


def read(path, default=""):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return default


@app.get("/api/admin/system")
def admin_system():
    admin_only()
    mem = {}
    for line in read("/proc/meminfo").splitlines():
        k, _, v = line.partition(":")
        mem[k] = int(v.split()[0]) * 1024 if v.split() else 0

    def active(svc):
        try:
            return subprocess.run(["systemctl", "is-active", svc], capture_output=True, text=True,
                                  timeout=5).stdout.strip() == "active"
        except (OSError, subprocess.TimeoutExpired):
            return False
    try:
        ips = [a for a in subprocess.run(["hostname", "-I"], capture_output=True, text=True,
                                         timeout=5).stdout.split() if ":" not in a]
    except (OSError, subprocess.TimeoutExpired):
        ips = []
    return jsonify(
        hostname=socket.gethostname(), ips=ips,
        temp=int(read("/sys/class/thermal/thermal_zone0/temp", "0") or 0) / 1000,
        load=os.getloadavg()[0] if hasattr(os, "getloadavg") else 0, cpus=os.cpu_count(),
        mem_total=mem.get("MemTotal", 0), mem_avail=mem.get("MemAvailable", 0),
        uptime=float((read("/proc/uptime", "0").split() or ["0"])[0]),
        services={"smb": active("smbd"), "dlna": active("minidlna")},
        app_mem=rss_mb(), resting=REST["resting"], freed_mb=REST["freed_mb"],
        idle_secs=int(time.time() - LAST_ACTIVITY[0]),
        drives=[{**d, "health": smart(d["dev"])} for d in drives()])


@app.post("/api/admin/eject")
def admin_eject():
    admin_only()
    name = body().get("dev")
    d = next((d for d in drives() if d["dev"] == name), None)
    if not d:
        abort(404, "Drive not found")
    if d["main"]:
        abort(400, "This is the main NAS disk. Shut the Pi down before unplugging it.")
    for p in d["parts"]:
        if p["mount"]:
            r = subprocess.run(["sudo", "-n", "umount", f"/dev/{p['name']}"], capture_output=True, timeout=60)
            if r.returncode:
                abort(409, f"Could not eject {p['label'] or p['name']}: a file on it may still be open")
    subprocess.run(["sudo", "-n", "udisksctl", "power-off", "-b", f"/dev/{name}"], capture_output=True, timeout=30)
    _drives_cache["t"] = 0
    log("eject drive", d["model"])
    return jsonify(ok=True)


@app.get("/api/admin/sessions")
def admin_sessions():
    admin_only()
    now = time.time()
    rows = db().execute("SELECT s.token,s.created,s.last_seen,s.ip,s.ua,u.username FROM sessions s "
                        "JOIN users u ON u.id=s.user_id ORDER BY s.last_seen DESC").fetchall()
    def doing(tok):
        a = ACTIVE.get(tok)
        return (a["what"], a["t"]) if a and now - a["t"] < 600 else (None, None)
    return jsonify(sessions=[{**{k: r[k] for k in ("created", "last_seen", "ip", "ua", "username")},
                              "id": r["token"][:12], "online": now - r["last_seen"] < ONLINE_SECS,
                              "current": r["token"] == g.token,
                              "doing": doing(r["token"])[0], "doing_at": doing(r["token"])[1]} for r in rows])


@app.get("/api/admin/smb")
def admin_smb():
    """Who is connected through Windows File Explorer right now, and which files they have open."""
    admin_only()
    try:
        j = json.loads(subprocess.run(["sudo", "-n", "smbstatus", "--json"], capture_output=True, text=True,
                                      timeout=10).stdout or "{}")
    except (OSError, ValueError, subprocess.TimeoutExpired):
        j = {}
    sess = {}
    try:
        for s in (j.get("sessions") or {}).values():
            sess[s["server_id"]["pid"]] = {"user": s.get("username"), "ip": s.get("remote_machine"),
                                           "dialect": s.get("session_dialect"),
                                           "encryption": (s.get("encryption") or {}).get("cipher") or "",
                                           "shares": set(), "files": []}
        for t in (j.get("tcons") or {}).values():
            pid = t["server_id"]["pid"]
            if pid in sess and t.get("service") != "IPC$":
                sess[pid]["shares"].add(t["service"])
        for f in (j.get("open_files") or {}).values():
            if f.get("filename") in (".", "", None):
                continue
            for o in (f.get("opens") or {}).values():
                pid = o["server_id"]["pid"]
                if pid in sess:
                    sess[pid]["files"].append({"name": f["filename"],
                                               "write": bool((o.get("access_mask") or {}).get("WRITE_DATA"))})
    except (KeyError, TypeError, AttributeError):
        pass  # smbstatus format changed: show what we managed to read
    return jsonify(sessions=[{**v, "shares": sorted(v["shares"])} for v in sess.values()])


@app.delete("/api/admin/sessions/<sid>")
def admin_kick(sid):
    admin_only()
    rows = db().execute("SELECT s.token,u.username FROM sessions s JOIN users u ON u.id=s.user_id").fetchall()
    for r in rows:
        if r["token"][:12] == sid:
            db().execute("DELETE FROM sessions WHERE token=?", (r["token"],))
            ACTIVE.pop(r["token"], None)
            log("signed out user", r["username"])
            return jsonify(ok=True)
    abort(404, "Session not found")


@app.get("/api/admin/log")
def admin_log():
    admin_only()
    user = request.args.get("user")
    sql, args = "SELECT ts,username,action,detail,ip FROM log", []
    if user:
        sql, args = sql + " WHERE username=?", [user]
    rows = db().execute(sql + " ORDER BY id DESC LIMIT 500", args).fetchall()
    return jsonify(items=[dict(r) for r in rows])


@app.post("/api/admin/settings")
def admin_settings():
    admin_only()
    j = body()
    if "site_name" in j:
        name = (j.get("site_name") or "").strip()[:40]
        if not name:
            abort(400, "Name cannot be empty")
        db().execute("INSERT OR REPLACE INTO settings VALUES('site_name',?)", (name,))
        log("settings changed", f"site name = {name}")
    if "register_mode" in j:
        if j["register_mode"] not in ("off", "approval", "open"):
            abort(400, "Bad sign-up setting")
        db().execute("INSERT OR REPLACE INTO settings VALUES('register_mode',?)", (j["register_mode"],))
        log("settings changed", f"sign-up = {j['register_mode']}")
    db().commit()
    return jsonify(ok=True)


# ---------- backup to a second USB drive ----------

BK = {"running": False, "pct": 0, "speed": "", "started": 0, "by": ""}
_bk_lock = threading.Lock()
BK_EXCLUDES = [".nas-tmp/", ".nas-trash/", ".nas-thumbs/", ".nas-smb-recycle/", ".*.part", "$RECYCLE.BIN/",
               "System Volume Information/"]


def run_backup(src, dest_root, progress=lambda pct, speed: None):
    """Mirror src into <dest_root>/NAS-Backup. Changed or deleted files are moved to
    NAS-Backup-old-versions/<date> instead of being lost. Returns (ok, detail)."""
    dest_root = Path(dest_root)
    if dest_root.resolve() == Path(src).resolve() or Path(src).resolve() in dest_root.resolve().parents:
        return False, "Backup drive cannot be the same as the source"
    dest = dest_root / "NAS-Backup"
    dest.mkdir(parents=True, exist_ok=True)
    a = b = None
    try:  # user accounts and settings too
        a, b = sqlite3.connect(DB_PATH), sqlite3.connect(dest_root / "NAS-Backup-accounts.db")
        a.backup(b)
    except sqlite3.Error:
        pass
    finally:
        for c in (a, b):
            if c:
                c.close()
    versions = dest_root / "NAS-Backup-old-versions" / time.strftime("%Y-%m-%d_%H%M")
    cmd = ["rsync", "-rt", "--modify-window=2", "--delete", "--backup", f"--backup-dir={versions}",
           "--info=progress2", "--no-inc-recursive", *[f"--exclude={e}" for e in BK_EXCLUDES],
           f"{src}/", f"{dest}/"]
    with tempfile.TemporaryFile("w+") as err:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=err, text=True)
        for line in proc.stdout:  # text mode turns rsync's \r progress updates into lines
            m = re.search(r"(\d+)%\s+(\S+/s)", line)
            if m:
                progress(int(m[1]), m[2])
        rc = proc.wait()
        err.seek(0)
        tail = err.read()[-400:].strip()
    if rc == 0:
        return True, "Completed"
    if rc == 24:
        return True, "Completed (some files changed while copying)"
    if rc == 23:
        return False, "Some files could not be copied: " + tail
    return False, f"rsync error {rc}: {tail}"


def backup_target():
    key = setting("backup_target")
    hit = usb_roots().get(key) if key else None
    return hit[0] if hit else None


def _backup_job(by):
    with app.app_context():
        started, ok, detail = time.time(), False, ""
        try:
            dst = backup_target()
            if not dst:
                raise RuntimeError("The backup drive is not connected")
            src = DISK if setting("backup_what", "all") == "all" else DISK / "NAS"
            ok, detail = run_backup(src, dst, lambda pct, spd: BK.update(pct=pct, speed=spd))
        except Exception as e:  # report every failure in the UI rather than losing it
            detail = str(e)
        db().execute("INSERT INTO backups(started,finished,ok,target,detail,by) VALUES(?,?,?,?,?,?)",
                     (started, time.time(), int(ok), setting("backup_target"), detail[:500], by))
        db().execute("INSERT INTO log(ts,username,action,detail,ip) VALUES(?,?,?,?,?)",
                     (time.time(), by, "backup ok" if ok else "backup FAILED", detail[:200], "-"))
        db().commit()
        BK.update(running=False)


def start_backup(by):
    with _bk_lock:
        if BK["running"]:
            return False
        BK.update(running=True, pct=0, speed="", started=time.time(), by=by)
    threading.Thread(target=_backup_job, args=(by,), daemon=True).start()
    return True


def backup_scheduler():
    while True:
        time.sleep(60)
        try:
            with app.app_context():
                sched = setting("backup_schedule", "off")
                if sched == "off" or BK["running"] or time.localtime().tm_hour != int(setting("backup_hour", "2")):
                    continue
                last = db().execute("SELECT MAX(started) FROM backups WHERE by='schedule'").fetchone()[0] or 0
                if time.time() - last > (86400 if sched == "daily" else 7 * 86400) - 3600:
                    start_backup("schedule")
        except Exception:  # the scheduler must never die
            pass


@app.get("/api/admin/backup")
def admin_backup():
    admin_only()
    targets = [{"root": k, "label": v[1], "free": shutil.disk_usage(v[0]).free, "size": shutil.disk_usage(v[0]).total}
               for k, v in usb_roots().items()]
    hist = db().execute("SELECT started,finished,ok,detail,by FROM backups ORDER BY id DESC LIMIT 10").fetchall()
    return jsonify(target=setting("backup_target"), schedule=setting("backup_schedule", "off"),
                   hour=int(setting("backup_hour", "2")), what=setting("backup_what", "all"),
                   connected=bool(backup_target()), targets=targets, source_used=shutil.disk_usage(DISK).used,
                   state=BK, history=[dict(h) for h in hist])


@app.post("/api/admin/backup")
def admin_backup_save():
    admin_only()
    j = body()
    if j.get("target") and j["target"] not in usb_roots():
        abort(400, "That drive is not connected")
    if j.get("schedule") not in ("off", "daily", "weekly") or j.get("what") not in ("all", "nas"):
        abort(400, "Bad schedule")
    hour = int(j.get("hour", 2))
    if not 0 <= hour <= 23:
        abort(400, "Bad hour")
    for k, v in (("backup_target", j.get("target") or ""), ("backup_schedule", j["schedule"]),
                 ("backup_hour", str(hour)), ("backup_what", j["what"])):
        db().execute("INSERT OR REPLACE INTO settings VALUES(?,?)", (k, v))
    log("backup settings", f"{j['schedule']} at {hour}:00 -> {j.get('target') or 'no drive'}")
    return jsonify(ok=True)


@app.post("/api/admin/backup/run")
def admin_backup_run():
    admin_only()
    if not backup_target():
        abort(400, "Choose a connected backup drive first")
    if not start_backup(g.user["username"]):
        abort(409, "A backup is already running")
    return jsonify(ok=True)


# ---------- home dashboard (weather + news on its own port) ----------

DASH = {"server": None, "port": None, "error": ""}
_dash_lock = threading.Lock()


def nas_port():
    return int(os.environ.get("NAS_PORT", "8080"))


def dash_apply():
    """Start, stop or move the dashboard's web server to match the settings. Returns an error message or ""."""
    from waitress import create_server
    on, port = setting("dash_enabled") == "1", int(setting("dash_port", "8081"))
    dashboard.set_sources(json.loads(setting("dash_sources", "null")) or dashboard.DEFAULT_SOURCES)
    with _dash_lock:
        old = DASH["server"]
        if on and DASH["port"] != port:
            try:  # open the new port first, so a busy port leaves the running dashboard alone
                srv = create_server(dashboard.app, host="0.0.0.0", port=port, threads=4)
            except OSError:
                DASH["error"] = f"Port {port} is already used by something else on the Pi"
                return DASH["error"]
            threading.Thread(target=srv.run, daemon=True).start()
            DASH.update(server=srv, port=port)
        elif not on:
            DASH.update(server=None, port=None)
        else:
            old = None
        if old:
            old.close()
            old.task_dispatcher.shutdown()
        DASH["error"] = ""
    return ""


@app.get("/api/admin/dashboard")
def admin_dashboard():
    admin_only()
    return jsonify(enabled=setting("dash_enabled") == "1", port=int(setting("dash_port", "8081")),
                   sources=json.loads(setting("dash_sources", "null")) or dashboard.DEFAULT_SOURCES,
                   all_sources=[{"key": k, "name": v[0], "lang": v[1]} for k, v in dashboard.SOURCES.items()],
                   running=DASH["server"] is not None, error=DASH["error"], place=dashboard.PLACE["name"])


@app.post("/api/admin/dashboard")
def admin_dashboard_save():
    admin_only()
    j = body()
    try:
        port = int(j.get("port"))
    except (TypeError, ValueError):
        abort(400, "Port must be a number")
    if not 1024 <= port <= 65535 or port == nas_port():
        abort(400, f"Choose a port from 1024 to 65535, other than the NAS's own ({nas_port()})")
    sources = j.get("sources")
    if not isinstance(sources, list) or not sources or any(k not in dashboard.SOURCES for k in sources):
        abort(400, "Choose at least one news source")
    old = {k: setting(k) for k in ("dash_enabled", "dash_port", "dash_sources")}
    new = {"dash_enabled": "1" if j.get("enabled") else "0", "dash_port": str(port), "dash_sources": json.dumps(sources)}
    for k, v in new.items():
        db().execute("INSERT OR REPLACE INTO settings VALUES(?,?)", (k, v))
    db().commit()
    err = dash_apply()
    if err:  # put the old settings back so a restart doesn't keep failing; the running dashboard was left alone
        for k, v in old.items():
            db().execute("INSERT OR REPLACE INTO settings VALUES(?,?)", (k, v))
        db().commit()
        dashboard.set_sources(json.loads(setting("dash_sources", "null")) or dashboard.DEFAULT_SOURCES)
        abort(409, err)
    log("dashboard settings", f"{'on' if j.get('enabled') else 'off'}, port {port}, {len(sources)} news sources")
    return jsonify(ok=True)


# ---------- updates from GitHub ----------

def git(*args, timeout=30):
    try:
        r = subprocess.run(["git", "-C", str(HERE), *args], capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def update_running():
    try:
        return subprocess.run(["systemctl", "is-active", "nas-update"], capture_output=True, text=True,
                              timeout=5).stdout.strip() in ("active", "activating")
    except (OSError, subprocess.TimeoutExpired):
        return False


@app.get("/api/admin/update")
def admin_update_status():
    admin_only()
    is_git = git("rev-parse", "HEAD") is not None
    out = {"current": git("describe", "--tags", "--always") or "unknown", "is_git": is_git,
           "running": update_running(), "log": read(HERE / "update.log")[-3000:]}
    if request.args.get("check") and is_git:
        out["fetched"] = git("fetch", "-q", "--tags", "origin", timeout=60) is not None
        out["latest"] = git("describe", "--tags", "--always", "origin/main")
        out["behind"] = int(git("rev-list", "--count", "HEAD..origin/main") or 0)
        out["changes"] = (git("log", "--format=%s", "HEAD..origin/main") or "").splitlines()[:30]
    return jsonify(out)


@app.post("/api/admin/update")
def admin_update_start():
    """Runs update.sh in its own systemd unit, so it survives this app being restarted by the update."""
    admin_only()
    if git("rev-parse", "HEAD") is None:
        abort(400, "This NAS wasn't installed with git clone, so it can't update itself")
    if update_running():
        abort(409, "An update is already running")
    import pwd
    import shlex
    me = pwd.getpwuid(os.getuid())
    script = f"bash {shlex.quote(str(HERE / 'update.sh'))} > {shlex.quote(str(HERE / 'update.log'))} 2>&1"
    r = subprocess.run(["sudo", "-n", "systemd-run", "--unit=nas-update", "--collect", "--quiet",
                        f"--uid={me.pw_uid}", f"--gid={me.pw_gid}", f"--setenv=HOME={me.pw_dir}",
                        "/bin/bash", "-c", script], capture_output=True, text=True, timeout=30)
    if r.returncode:
        abort(500, "Could not start the update: " + (r.stderr.strip() or "unknown error")[:200])
    log("update started", git("describe", "--tags", "--always") or "")
    return jsonify(ok=True)


def create_admin_cli(name):
    """`python3 app.py create-admin <name>` with the password on stdin. Used by the installer.
    Creates the account, or resets its password and makes it an admin if it already exists."""
    name, pw = name.strip().lower(), sys.stdin.readline().rstrip("\n")
    if not USER_RE.match(name):
        sys.exit("Username: 2-32 characters, a-z 0-9 _ - only")
    if len(pw) < 6:
        sys.exit("Password must be at least 6 characters")
    init(default_admin=False, make_dirs=False)  # folders are made by the service, which can write to the disk
    con = sqlite3.connect(DB_PATH)
    if con.execute("SELECT 1 FROM users WHERE username=?", (name,)).fetchone():
        con.execute("UPDATE users SET pw=?, is_admin=1 WHERE username=?", (generate_password_hash(pw), name))
    else:
        con.execute("INSERT INTO users(username,pw,is_admin,created) VALUES(?,?,1,?)",
                    (name, generate_password_hash(pw), time.time()))
    con.execute("INSERT INTO log(ts,username,action,detail,ip) VALUES(?,?,?,?,?)",
                (time.time(), name, "admin account set", "by installer", "-"))
    con.commit()
    con.close()
    print(f"Admin account '{name}' is ready")


if __name__ == "__main__":
    if sys.argv[1:2] == ["create-admin"] and len(sys.argv) == 3:
        create_admin_cli(sys.argv[2])
        sys.exit(0)
    init()
    threading.Thread(target=backup_scheduler, daemon=True).start()
    threading.Thread(target=rest_loop, daemon=True).start()
    with app.app_context():
        dash_apply()
    threading.Thread(target=dashboard.loop, args=(lambda: DASH["server"] is not None,), daemon=True).start()
    from waitress import serve
    serve(app, host="0.0.0.0", port=nas_port(), threads=16,
          max_request_body_size=64 << 20)
