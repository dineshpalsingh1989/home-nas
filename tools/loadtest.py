"""Simulate several people using a Home NAS at the same time, and report how fast it answers.

    python3 tools/loadtest.py --url http://192.168.1.50 --user tester 5 10 20

Each simulated person repeatedly browses folders, loads photo thumbnails, opens files and
searches, pausing 0.2-1 s between clicks like a real person. Use a member account without
2-step verification (create one in Admin, delete it afterwards). Only reads; changes nothing.
"""
import argparse
import getpass
import http.cookiejar
import json
import random
import statistics
import threading
import time
import urllib.parse
import urllib.request

THUMB_EXT = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".mp4", ".mov", ".mkv")


def login(base, user, pw):
    jar = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    req = urllib.request.Request(base + "/api/login", json.dumps({"username": user, "password": pw}).encode(),
                                 {"X-NAS": "1", "Content-Type": "application/json"})
    op.open(req, timeout=15).read()
    return op


def get_json(op, base, endpoint, **q):
    with op.open(f"{base}{endpoint}?{urllib.parse.urlencode(q)}", timeout=30) as r:
        return json.loads(r.read())


def discover(op, base, root):
    """Find folders, pictures and small files to click on (two levels deep)."""
    folders, pics, files = [""], [], []
    for folder in ["", *[i["name"] for i in get_json(op, base, "/api/list", root=root, path="")["items"] if i["dir"]][:10]]:
        for it in get_json(op, base, "/api/list", root=root, path=folder)["items"]:
            p = f"{folder}/{it['name']}".strip("/")
            if it["dir"]:
                folders.append(p)
            elif it["name"].lower().endswith(THUMB_EXT):
                pics.append(p)
            elif it["size"] < 20 * 1024 * 1024:
                files.append(p)
    return folders, pics, files


def person(op, base, root, stuff, stop, lat, errs):
    folders, pics, files = stuff
    while not stop.is_set():
        r = random.random()
        if r < 0.45 or not (pics or files):
            kind, url = "browse", "/api/list?" + urllib.parse.urlencode({"root": root, "path": random.choice(folders)})
        elif r < 0.80 and pics:
            kind, url = "thumbnail", "/api/thumb?" + urllib.parse.urlencode({"root": root, "path": random.choice(pics)})
        elif r < 0.95 and files:
            kind, url = "open file", "/api/file?" + urllib.parse.urlencode({"root": root, "path": random.choice(files)})
        else:
            kind, url = "search", "/api/search?" + urllib.parse.urlencode({"root": root, "q": "an"})
        t = time.perf_counter()
        try:
            with op.open(base + url, timeout=60) as resp:
                resp.read()
            lat.append((kind, (time.perf_counter() - t) * 1000))
        except Exception as e:  # a failed click is a result, not a crash
            errs.append(type(e).__name__)
        time.sleep(random.uniform(0.2, 1.0))


def run(args, pw, stuff, n):
    stop, lat, errs = threading.Event(), [], []
    ops = [login(args.url, args.user, pw) for _ in range(n)]
    threads = [threading.Thread(target=person, args=(op, args.url, args.root, stuff, stop, lat, errs)) for op in ops]
    for t in threads:
        t.start()
    time.sleep(args.seconds)
    stop.set()
    for t in threads:
        t.join()
    ms = sorted(v for _, v in lat) or [0]
    pick = lambda q: ms[min(len(ms) - 1, int(len(ms) * q))]
    print(f"{n:>3} people | {len(lat) / args.seconds:5.1f} clicks/s | typical {pick(.5):6.0f} ms | "
          f"slowest 5% {pick(.95):6.0f} ms | errors {len(errs)}")
    by = {}
    for k, v in lat:
        by.setdefault(k, []).append(v)
    print("            " + " · ".join(f"{k} {statistics.median(v):.0f} ms" for k, v in sorted(by.items())))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("people", nargs="*", type=int, default=[5, 10, 20], help="how many people to simulate")
    ap.add_argument("--url", required=True, help="NAS address, e.g. http://192.168.1.50:8080")
    ap.add_argument("--user", required=True)
    ap.add_argument("--password", help="asked for if left out")
    ap.add_argument("--root", default="shared", help="where to click around: shared (default) or home")
    ap.add_argument("--seconds", type=int, default=40, help="length of each round")
    args = ap.parse_args()
    args.url = args.url.rstrip("/")
    pw = args.password or getpass.getpass(f"Password for {args.user}: ")
    stuff = discover(login(args.url, args.user, pw), args.url, args.root)
    print(f"Clicking around {args.root}: {len(stuff[0])} folders, {len(stuff[1])} pictures/videos, {len(stuff[2])} files\n")
    for n in args.people:
        run(args, pw, stuff, n)


if __name__ == "__main__":
    main()
