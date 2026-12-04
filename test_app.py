"""Self-check for the NAS backend. Run: python3 test_app.py"""
import os
import tempfile
from pathlib import Path

tmp = Path(tempfile.mkdtemp())
os.environ["NAS_DISK"] = str(tmp / "disk")
os.environ["NAS_DB"] = str(tmp / "nas.db")
(tmp / "disk").mkdir()
(tmp / "disk" / "old-file.txt").write_text("existing data")

import app as nas  # noqa: E402
import collections  # noqa: E402
import shutil as _shutil  # noqa: E402

nas.HERE = tmp  # keep admin-password.txt out of the source folder
# Pretend the NAS disk is 2 TB with 1.5 TB free, so storage promises don't depend on the test machine's disk.
GB = 1024 ** 3
FAKE = {"free": 1500 * GB}
_real_du = _shutil.disk_usage
_shutil.disk_usage = lambda p: (collections.namedtuple("du", "total used free")(2000 * GB, 2000 * GB - FAKE["free"], FAKE["free"])
                                if Path(p) == Path(os.environ["NAS_DISK"]) else _real_du(p))
nas.init()
ADMIN_PW = (tmp / "admin-password.txt").read_text().strip()
H = {"X-NAS": "1"}


def client(user, pw):
    c = nas.app.test_client()
    r = c.post("/api/login", json={"username": user, "password": pw}, headers=H)
    assert r.status_code == 200, r.get_json()
    return c


anon = nas.app.test_client()
assert anon.get("/api/me").status_code == 401
assert anon.post("/api/login", json={"username": "admin", "password": "nope"}, headers=H).status_code == 401
assert anon.post("/api/login", json={"username": "admin", "password": ADMIN_PW}).status_code == 403  # no CSRF header

admin = client("admin", ADMIN_PW)
me = admin.get("/api/me").get_json()
assert me["is_admin"] and {"home", "shared", "disk"} <= set(me["roots"])  # plus any extra USB drives
assert me["root_names"]["disk"] == "Hard Disk"

# admin sees existing disk files
names = [i["name"] for i in admin.get("/api/list?root=disk&path=").get_json()["items"]]
assert "old-file.txt" in names and ".nas-trash" not in names

# create a normal user
assert admin.post("/api/admin/users", json={"username": "amy", "password": "secret1"}, headers=H).status_code == 200
amy = client("amy", "secret1")
assert amy.get("/api/list?root=disk&path=").status_code == 403
assert amy.get("/api/admin/users").status_code == 403
assert amy.get("/api/admin/system").status_code == 403
assert set(amy.get("/api/me").get_json()["roots"]) == {"home", "shared"}  # no USB drives for members

# system page + speed test
sysinfo = admin.get("/api/admin/system").get_json()
assert "drives" in sysinfo and sysinfo["mem_total"] >= 0
assert len(amy.get("/api/speedtest?mb=2").data) == 2 << 20
assert amy.put("/api/speedtest", data=b"z" * 1000, headers=H).get_json()["bytes"] == 1000

# path traversal is blocked
for bad in ("../admin", "a/../../admin", ".nas-trash"):
    assert amy.get(f"/api/list?root=home&path={bad}").status_code == 400, bad

# chunked upload into a new subfolder, then download
data = b"x" * 10 + b"y" * 5
r = amy.put("/api/upload?root=home&path=docs/a.bin&offset=0&total=15", data=data[:10], headers=H)
assert r.get_json() == {"done": False, "size": 10}
assert amy.put("/api/upload?root=home&path=docs/a.bin&offset=99&total=15", data=b"z", headers=H).status_code == 409
r = amy.put("/api/upload?root=home&path=docs/a.bin&offset=10&total=15", data=data[10:], headers=H)
assert r.get_json()["done"]
assert amy.get("/api/file?root=home&path=docs/a.bin&dl=1").data == data
assert amy.put("/api/upload?root=home&path=x/.evil&offset=0&total=1", data=b"1", headers=H).status_code == 400

# uploaded HTML is never served as HTML
assert amy.put("/api/upload?root=home&path=p.html&offset=0&total=4", data=b"<b>x", headers=H).get_json()["done"]
assert amy.get("/api/file?root=home&path=p.html").mimetype == "text/plain"

# rename, move, search
assert amy.post("/api/mkdir", json={"root": "home", "path": "", "name": "pics"}, headers=H).status_code == 200
assert amy.post("/api/rename", json={"root": "home", "path": "docs/a.bin", "name": "b.bin"}, headers=H).status_code == 200
assert amy.post("/api/move", json={"root": "home", "paths": ["docs/b.bin"], "dest": "pics"}, headers=H).status_code == 200
assert amy.post("/api/move", json={"root": "home", "paths": ["pics"], "dest": "pics"}, headers=H).status_code == 400
assert [i["path"] for i in amy.get("/api/search?root=home&q=b.bi").get_json()["items"]] == ["pics/b.bin"]

# delete -> trash -> restore
assert amy.post("/api/delete", json={"root": "home", "paths": ["pics/b.bin"]}, headers=H).status_code == 200
t = amy.get("/api/trash").get_json()["items"]
assert len(t) == 1 and t[0]["name"] == "b.bin"
assert admin.get("/api/trash").get_json()["items"] == []  # trash is per user
amy.post("/api/trash/restore", json={"ids": [t[0]["id"]]}, headers=H)
assert amy.get("/api/file?root=home&path=pics/b.bin&dl=1").data == data

# top folder can't be deleted
assert amy.post("/api/delete", json={"root": "home", "paths": [""]}, headers=H).status_code == 400

# admin sees users online and can kick a session
users = {u["username"]: u for u in admin.get("/api/admin/users").get_json()["users"]}
assert users["amy"]["online"] and users["amy"]["usage"] > 0
sid = next(s["id"] for s in admin.get("/api/admin/sessions").get_json()["sessions"] if s["username"] == "amy")
assert admin.delete(f"/api/admin/sessions/{sid}", headers=H).status_code == 200
assert amy.get("/api/me").status_code == 401

# last admin can't be demoted; activity log records actions
admin_id = users["admin"]["id"]
assert admin.post(f"/api/admin/users/{admin_id}", json={"is_admin": False}, headers=H).status_code == 400
actions = {e["action"] for e in admin.get("/api/admin/log").get_json()["items"]}
assert {"login", "login failed", "upload", "delete", "restore", "user created"} <= actions

# ---- 2-step verification ----
import base64, io, time, zipfile  # noqa: E401,E402
assert nas.totp_code(base64.b32encode(b"12345678901234567890").decode(), 59) == "287082"  # RFC 6238 vector
bob_admin = admin.post("/api/admin/users", json={"username": "bob", "password": "secret2"}, headers=H)
bob = client("bob", "secret2")
secret = bob.post("/api/2fa/setup", json={}, headers=H).get_json()["secret"]
assert bob.post("/api/2fa/enable", json={"code": "000000"}, headers=H).status_code == 400
assert bob.post("/api/2fa/enable", json={"code": nas.totp_code(secret, time.time())}, headers=H).status_code == 200
c = nas.app.test_client()
r = c.post("/api/login", json={"username": "bob", "password": "secret2"}, headers=H)
assert r.status_code == 401 and r.get_json()["need_code"]
assert c.post("/api/login", json={"username": "bob", "password": "secret2",
                                  "code": nas.totp_code(secret, time.time())}, headers=H).status_code == 200
assert c.get("/api/me").get_json()["totp"]

# ---- account lockout after 10 failures in 15 min ----
with nas.app.app_context():
    for _ in range(10):
        nas.db().execute("INSERT INTO log(ts,username,action) VALUES(?,?,?)", (time.time(), "bob", "login failed"))
    nas.db().commit()
assert nas.app.test_client().post("/api/login", json={"username": "bob", "password": "secret2"},
                                  headers=H).status_code == 429

# ---- zip download ----
z = zipfile.ZipFile(io.BytesIO(admin.get("/api/zip?root=disk&path=NAS").data))
assert any(n.endswith("pics/b.bin") for n in z.namelist())
assert z.read(next(n for n in z.namelist() if n.endswith("pics/b.bin"))) == data

# ---- share links ----
amy = client("amy", "secret1")
tok = amy.post("/api/shares", json={"root": "home", "path": "pics/b.bin", "days": 7}, headers=H).get_json()["token"]
anon = nas.app.test_client()
assert anon.get(f"/api/public/{tok}").get_json()["size"] == len(data)
assert anon.get(f"/api/public/{tok}/file").data == data
assert anon.get("/api/public/AAAAAAAAAAAAAAAAAAAAAA").status_code == 404
# password-protected folder link
tok2 = amy.post("/api/shares", json={"root": "home", "path": "pics", "password": "open1"}, headers=H).get_json()["token"]
assert anon.get(f"/api/public/{tok2}").get_json()["locked"]
assert anon.get(f"/api/public/{tok2}/file?path=b.bin").status_code == 403
assert anon.post(f"/api/public/{tok2}/unlock", json={"password": "nope"}, headers=H).status_code == 401
assert anon.post(f"/api/public/{tok2}/unlock", json={"password": "open1"}, headers=H).status_code == 200
assert anon.get(f"/api/public/{tok2}/file?path=b.bin").data == data
assert anon.get(f"/api/public/{tok2}/file?path=../docs").status_code == 400  # can't escape the shared folder
assert "pics/b.bin" in zipfile.ZipFile(io.BytesIO(anon.get(f"/api/public/{tok2}/zip").data)).namelist()
assert [s["downloads"] for s in amy.get("/api/shares").get_json()["items"] if s["token"] == tok][0] == 1
assert amy.delete(f"/api/shares/{tok}", headers=H).status_code == 200
assert anon.get(f"/api/public/{tok}").status_code == 404
# security headers
assert "script-src 'self'" in anon.get("/api/info").headers["Content-Security-Policy"]

# ---- backup engine (rsync) ----
src, dst = tmp / "bsrc", tmp / "bdst"
(src / "sub").mkdir(parents=True)
(src / "sub" / "keep.txt").write_text("v1")
(src / "gone.txt").write_text("bye")
(src / ".nas-trash").mkdir()
ok, detail = nas.run_backup(src, dst)
assert ok, detail
assert (dst / "NAS-Backup" / "sub" / "keep.txt").read_text() == "v1"
assert not (dst / "NAS-Backup" / ".nas-trash").exists()
(src / "gone.txt").unlink()
time.sleep(1.1)
ok, detail = nas.run_backup(src, dst)
assert ok and not (dst / "NAS-Backup" / "gone.txt").exists()
assert list((dst / "NAS-Backup-old-versions").rglob("gone.txt")), "deleted file must be kept in old versions"
assert not nas.run_backup(src, src / "inside")[0]  # refuses to back up into itself

# ---- thumbnails ----
import shutil, subprocess  # noqa: E401,E402
from PIL import Image  # noqa: E402
home = tmp / "disk" / "NAS" / "users" / "amy"
Image.new("RGB", (1200, 800), "red").save(home / "photo.jpg")
Image.new("RGBA", (300, 300), (0, 0, 255, 0)).save(home / "clear.png")
(home / "broken.jpg").write_bytes(b"not an image")
r = amy.get("/api/thumb?root=home&path=photo.jpg")
assert r.status_code == 200 and r.mimetype == "image/jpeg"
assert max(Image.open(io.BytesIO(r.data)).size) == 360
assert amy.get("/api/thumb?root=home&path=clear.png").status_code == 200
assert amy.get("/api/thumb?root=home&path=broken.jpg").status_code == 404
assert amy.get("/api/thumb?root=home&path=broken.jpg").status_code == 404  # cached failure, no retry
assert amy.get("/api/thumb?root=home&path=pics").status_code == 404        # folders have no thumbnail
assert ".nas-thumbs" not in [i["name"] for i in admin.get("/api/list?root=disk&path=").get_json()["items"]]
if shutil.which("ffmpeg"):
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=duration=1:size=320x240:rate=5",
                    str(home / "clip.mp4")], check=True)
    assert amy.get("/api/thumb?root=home&path=clip.mp4").mimetype == "image/jpeg"

# ---- phone backup: skip files that are already there ----
sizes = amy.post("/api/exists", json={"root": "home", "paths": ["photo.jpg", "nope.jpg"]}, headers=H).get_json()["sizes"]
assert sizes["photo.jpg"] == (home / "photo.jpg").stat().st_size and sizes["nope.jpg"] is None
assert amy.get("/api/qr?text=http://nas.local:8080").mimetype == "image/svg+xml"

# ---- live activity ----
amy.get("/api/file?root=home&path=pics/b.bin")
amy.put("/api/upload?root=home&path=movie.mp4&offset=0&total=10", data=b"12345", headers=H)
live = {s["username"]: s for s in admin.get("/api/admin/sessions").get_json()["sessions"]}
assert live["amy"]["doing"] == "Uploading movie.mp4 (0%)", live["amy"]
amy.get("/api/list?root=shared&path=")
assert {s["username"]: s for s in admin.get("/api/admin/sessions").get_json()["sessions"]}["amy"]["doing"] == "Browsing Shared"
assert amy.get("/api/admin/smb").status_code == 403
assert isinstance(admin.get("/api/admin/smb").get_json()["sessions"], list)

# ---- folder sizes (background count, then cached; refreshed after changes) ----
def dsize(rel):
    for _ in range(50):
        v = amy.post("/api/dirsizes", json={"root": "home", "paths": [rel]}, headers=H).get_json()["sizes"][rel]
        if v:
            return v
        time.sleep(0.1)
    raise AssertionError("folder size never arrived")


assert dsize("pics") == {"size": len(data), "files": 1}
amy.put("/api/upload?root=home&path=pics/new.bin&offset=0&total=3", data=b"abc", headers=H)
assert dsize("pics") == {"size": len(data) + 3, "files": 2}  # upload cleared the cached size
assert amy.post("/api/dirsizes", json={"root": "home", "paths": ["../x"]}, headers=H).status_code == 400

# ---- the generated first password is deleted once admin changes it ----
assert (tmp / "admin-password.txt").exists()
assert admin.post("/api/password", json={"old": ADMIN_PW, "new": "changed1"}, headers=H).status_code == 200
assert not (tmp / "admin-password.txt").exists()

# ---- installer: create-admin command ----
import sys  # noqa: E402
env = {**os.environ, "NAS_DISK": str(tmp / "disk"), "NAS_DB": str(tmp / "nas.db")}
run_cli = lambda name, pw: subprocess.run([sys.executable, nas.__file__, "create-admin", name], input=pw + "\n",
                                          env=env, capture_output=True, text=True)
assert run_cli("Boss", "secret9").returncode == 0                   # new admin (name lower-cased)
assert client("boss", "secret9").get("/api/me").get_json()["is_admin"]
assert run_cli("amy", "newpass1").returncode == 0                   # existing user: new password + admin
assert client("amy", "newpass1").get("/api/me").get_json()["is_admin"]
assert run_cli("bad name!", "secret9").returncode != 0
assert run_cli("carl", "123").returncode != 0                        # password too short

# ---- rest mode decisions + fair-share limits ----
M = 60
assert nas.rest_action(idle=2 * M, mem_mb=200, busy=False, resting=False) is None        # people still around
assert nas.rest_action(idle=6 * M, mem_mb=60, busy=False, resting=False) == "trim"       # quiet: give memory back
assert nas.rest_action(idle=6 * M, mem_mb=60, busy=False, resting=True) is None          # only once
assert nas.rest_action(idle=31 * M, mem_mb=150, busy=False, resting=True) == "restart"   # long quiet + still big
assert nas.rest_action(idle=31 * M, mem_mb=48, busy=False, resting=True) is None         # already small: leave it
assert nas.rest_action(idle=31 * M, mem_mb=150, busy=True, resting=False) is None        # backup/zip running: never
nas.REST.update(resting=True)
admin.get("/api/me")
assert nas.REST["resting"] is False and time.time() - nas.LAST_ACTIVITY[0] < 5         # any visit wakes it
nas.release_memory()                                                                      # must not crash
assert nas.ZIP_SLOTS._value == 2 and nas.SEARCH_SLOTS._value == 2                        # all slots returned
s = admin.get("/api/admin/system").get_json()
assert s["app_mem"] >= 0 and s["resting"] is False

# ---- updates (the test folder isn't a git checkout, so updating must be refused) ----
u = admin.get("/api/admin/update?check=1").get_json()
# "running" isn't checked: these tests themselves run inside an update when the Pi updates itself
assert u["current"] and u["is_git"] is False and isinstance(u["running"], bool)
assert admin.post("/api/admin/update", json={}, headers=H).status_code == 400
assert c.get("/api/admin/update").status_code == 403  # c = bob, a member (amy was just made admin)

# ---- sign-up (needs admin approval by default) ----
nas._fails.clear()
anon = nas.app.test_client()
reg = lambda **kw: anon.post("/api/register", json={"username": "newbie", "email": "new@home.lan", "password": "longpass1",
                                                     "password2": "longpass1", **kw}, headers=H)
assert reg(password2="different1").status_code == 400                     # passwords must match
assert reg(password="short", password2="short").status_code == 400        # at least 8
assert reg(email="not-an-email").status_code == 400
r = reg()
assert r.status_code == 200 and r.get_json()["pending"] is True
assert reg().status_code == 409                                           # username taken
assert reg(username="other").status_code == 409                           # email taken
nas._fails.clear()
r = anon.post("/api/login", json={"username": "newbie", "password": "longpass1"}, headers=H)
assert r.status_code == 403 and "approve" in r.get_json()["error"]       # not before approval
admin = client("boss", "secret9")                                          # (amy changed it; boss is an admin)
reqs = admin.get("/api/admin/requests").get_json()
signup = next(x for x in reqs["items"] if x["kind"] == "signup" and x["username"] == "newbie")
assert reqs["capacity"]["room"] > 0
assert admin.post(f"/api/admin/requests/{signup['id']}", json={"action": "approve"}, headers=H).status_code == 200
newbie = client("new@home.lan", "longpass1")                              # sign in with the email
me = newbie.get("/api/me").get_json()
assert me["username"] == "newbie" and me["quota"] == 50 * GB and not me["is_admin"]

# sign-up can be switched off, or made open
admin.post("/api/admin/settings", json={"register_mode": "off"}, headers=H)
assert anon.post("/api/register", json={"username": "x1", "password": "longpass1", "password2": "longpass1"}, headers=H).status_code == 403
admin.post("/api/admin/settings", json={"register_mode": "open"}, headers=H)
assert anon.post("/api/register", json={"username": "x2", "password": "longpass1", "password2": "longpass1"}, headers=H).get_json()["pending"] is False
admin.post("/api/admin/settings", json={"register_mode": "approval"}, headers=H)
assert anon.get("/api/info").get_json()["register"] == "approval"

# ---- forgot password -> admin sets a temporary one -> must choose a new one ----
nas._fails.clear()
assert anon.post("/api/forgot", json={"login": "nobody-here"}, headers=H).get_json() == {"ok": True}  # same answer
assert anon.post("/api/forgot", json={"login": "new@home.lan"}, headers=H).status_code == 200
anon.post("/api/forgot", json={"login": "newbie"}, headers=H)                                        # no duplicate
resets = [x for x in admin.get("/api/admin/requests").get_json()["items"] if x["kind"] == "reset" and x["status"] == "open"]
assert len(resets) == 1 and resets[0]["username"] == "newbie"
assert admin.post(f"/api/admin/requests/{resets[0]['id']}", json={"action": "approve", "password": "Temp12345"}, headers=H).status_code == 200
assert newbie.get("/api/me").status_code == 401                          # old sessions signed out
nas._fails.clear()
newbie = client("newbie", "Temp12345")
assert newbie.get("/api/me").get_json()["must_change"] is True
assert newbie.get("/api/list?root=home&path=").status_code == 403         # nothing else until changed
assert newbie.post("/api/password", json={"old": "Temp12345", "new": "Temp12345"}, headers=H).status_code == 400
assert newbie.post("/api/password", json={"old": "Temp12345", "new": "mine-now-1"}, headers=H).status_code == 200
assert newbie.get("/api/list?root=home&path=").status_code == 200
assert newbie.get("/api/me").get_json()["must_change"] is False

# ---- storage limit is enforced on upload ----
with nas.app.app_context():
    nas.db().execute("UPDATE users SET quota=1000 WHERE username='newbie'")
    nas.db().commit()
nas._usage.clear()
r = newbie.put("/api/upload?root=home&path=big.bin&offset=0&total=2000", data=b"x" * 2000, headers=H)
assert r.status_code == 413 and "Not enough room" in r.get_json()["error"]
assert newbie.put("/api/upload?root=home&path=small.bin&offset=0&total=500", data=b"x" * 500, headers=H).status_code == 200
assert newbie.put("/api/upload?root=shared&path=nb.bin&offset=0&total=2000", data=b"x" * 2000, headers=H).status_code == 200  # Shared doesn't count
with nas.app.app_context():
    nas.db().execute("UPDATE users SET quota=? WHERE username='newbie'", (50 * GB,))
    nas.db().commit()

# ---- asking for more space; approved only if the disk can keep every promise ----
assert newbie.post("/api/requests", json={"amount_gb": 10}, headers=H).status_code == 400     # must be more than now
assert newbie.post("/api/requests", json={"amount_gb": 200, "note": "photos"}, headers=H).status_code == 200
assert newbie.post("/api/requests", json={"amount_gb": 300}, headers=H).status_code == 409    # one at a time
ask = next(x for x in admin.get("/api/admin/requests").get_json()["items"] if x["kind"] == "storage" and x["status"] == "open")
FAKE["free"] = 100 * GB                                                   # disk nearly full now
r = admin.post(f"/api/admin/requests/{ask['id']}", json={"action": "approve"}, headers=H)
assert r.status_code == 409 and "Not enough disk space" in r.get_json()["error"]
nid = next(u["id"] for u in admin.get("/api/admin/users").get_json()["users"] if u["username"] == "newbie")
assert admin.post(f"/api/admin/users/{nid}", json={"quota_gb": 500}, headers=H).status_code == 409
FAKE["free"] = 1500 * GB
assert admin.post(f"/api/admin/requests/{ask['id']}", json={"action": "approve"}, headers=H).status_code == 200
assert newbie.get("/api/me").get_json()["quota"] == 200 * GB
assert newbie.get("/api/requests").get_json()["items"][0]["status"] == "approved"
assert admin.post(f"/api/admin/users/{nid}", json={"quota_gb": None}, headers=H).status_code == 200  # no limit
assert newbie.post("/api/requests", json={"amount_gb": 300}, headers=H).status_code == 400

# ---- home dashboard: settings, its own port, and safe news parsing ----
import dashboard  # noqa: E402
import json as _json  # noqa: E402
import socket as _socket  # noqa: E402
import urllib.request as _ur  # noqa: E402

def free_port():
    with _socket.socket() as sk:
        sk.bind(("127.0.0.1", 0))
        return sk.getsockname()[1]

d = admin.get("/api/admin/dashboard").get_json()
assert d["enabled"] is False and d["port"] == 8081 and d["sources"] == dashboard.DEFAULT_SOURCES
assert newbie.get("/api/admin/dashboard").status_code == 403
bad = {"enabled": True, "sources": ["thestar"]}
assert admin.post("/api/admin/dashboard", json={**bad, "port": 8080}, headers=H).status_code == 400   # the NAS's port
assert admin.post("/api/admin/dashboard", json={**bad, "port": 80}, headers=H).status_code == 400
assert admin.post("/api/admin/dashboard", json={**bad, "port": "x"}, headers=H).status_code == 400
assert admin.post("/api/admin/dashboard", json={"enabled": True, "port": 9000, "sources": []}, headers=H).status_code == 400
assert admin.post("/api/admin/dashboard", json={"enabled": True, "port": 9000, "sources": ["evil"]}, headers=H).status_code == 400
port = free_port()
assert admin.post("/api/admin/dashboard", json={"enabled": True, "port": port, "sources": ["bbc", "cna"]}, headers=H).status_code == 200
assert admin.get("/api/admin/dashboard").get_json()["running"] is True
page = _ur.urlopen(f"http://127.0.0.1:{port}/", timeout=5)
assert b"dash.js" in page.read() and "script-src 'self'" in page.headers["Content-Security-Policy"]
j = _json.loads(_ur.urlopen(f"http://127.0.0.1:{port}/data", timeout=5).read())
assert j["place"] == "Subang Jaya" and j["news"] == []  # nothing fetched in tests
try:  # NAS pages and files are not on the dashboard port
    _ur.urlopen(f"http://127.0.0.1:{port}/api/list?root=home", timeout=5)
    raise AssertionError("NAS API reachable on dashboard port")
except _ur.HTTPError as e:
    assert e.code == 404
assert dashboard.CONF["sources"] == ["bbc", "cna"]
# a port that's taken: refused, and the working settings are kept
busy = _socket.socket()
busy.bind(("0.0.0.0", 0))
busy.listen()
r = admin.post("/api/admin/dashboard", json={"enabled": True, "port": busy.getsockname()[1], "sources": ["bbc"]}, headers=H)
assert r.status_code == 409 and "already used" in r.get_json()["error"], r.get_json()
d = admin.get("/api/admin/dashboard").get_json()
assert d["port"] == port and d["running"] is True and d["sources"] == ["bbc", "cna"]
busy.close()
assert admin.post("/api/admin/dashboard", json={"enabled": False, "port": port, "sources": ["bbc"]}, headers=H).status_code == 200
assert admin.get("/api/admin/dashboard").get_json()["running"] is False
try:
    _ur.urlopen(f"http://127.0.0.1:{port}/data", timeout=3)
    raise AssertionError("dashboard still running after turning it off")
except OSError:
    pass

rss = b"""<?xml version="1.0"?><rss><channel>
<item><title>Old story - The Star</title><link>https://example.com/a</link><pubDate>Mon, 01 Dec 2026 01:00:00 GMT</pubDate></item>
<item><title>New   story - The Star</title><link>https://example.com/b</link><pubDate>Thu, 03 Dec 2026 01:00:00 GMT</pubDate></item>
<item><title>Bad link</title><link>javascript:alert(1)</link></item>
<item xmlns:media="http://search.yahoo.com/mrss/"><title>With thumb</title><link>https://example.com/t</link><media:thumbnail url="https://img.example.com/t.jpg"/></item>
<item><title>With enclosure</title><link>https://example.com/e</link><enclosure url="https://img.example.com/e.jpg" type="image/jpeg"/></item>
<item><title>With img</title><link>https://example.com/i</link><description>&lt;p&gt;&lt;img src="https://img.example.com/i.jpg?a=1&amp;amp;b=2"&gt;&lt;/p&gt;</description></item>
<item><title>Bad img</title><link>https://example.com/x</link><description>&lt;img src="javascript:alert(1)"&gt;</description></item>
<item><title></title><link>https://example.com/empty</link></item>
</channel></rss>"""
items = dashboard.parse_feed(rss, "The Star")
assert [i["title"] for i in items][:2] == ["New story", "Old story"], items
assert "Bad link" not in [i["title"] for i in items]
pics = {i["title"]: i["img"] for i in items}
assert pics == {"New story": "", "Old story": "", "With thumb": "https://img.example.com/t.jpg",
                "With enclosure": "https://img.example.com/e.jpg", "With img": "https://img.example.com/i.jpg?a=1&b=2",
                "Bad img": ""}, pics
assert dashboard.english("Ribut petir di beberapa tempat") == "Thunderstorms in some places"
assert dashboard.english("Petang dan Malam") == "Afternoon and night"
assert dashboard.english("Tiada Hujan") == "No rain"
# the cache brings back the last data after a restart (but never the internet status, which goes stale)
dashboard.CACHE = tmp / "dash-cache.json"
dashboard.DATA["air"] = {"aqi": 42}
dashboard.DATA["news"] = {"bbc": {"name": "BBC Asia", "items": items, "ok": True}, "nst": {"name": "NST", "items": [], "ok": True}}
dashboard._stamp["air"] = (1.0, "2026-01-01")
dashboard.save()
dashboard.DATA["air"] = None
dashboard.CONF["sources"] = ["bbc"]
dashboard.load()
assert dashboard.DATA["air"] == {"aqi": 42} and list(dashboard.DATA["news"]) == ["bbc"]  # unticked sites dropped
assert dashboard._stamp["air"] == (1.0, "2026-01-01")
assert [dashboard.air_label(v) for v in (20, 50, 51, 150, 250, 400, None)] ==     ["Good", "Good", "Moderate", "Unhealthy", "Very unhealthy", "Hazardous", ""]

print("ALL TESTS PASSED")
