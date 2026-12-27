#!/usr/bin/env python3
"""Search Openverse for openly licensed audio and download it with its licence recorded."""
import argparse, json, os, re, sys, urllib.error, urllib.parse, urllib.request
API = "https://api.openverse.org/v1/audio/"
UA = {"User-Agent": "openverse-audio-skill/1.0"}
FREE = {"cc0", "pdm"}
CREDIT = {"by", "by-sa"}
MAX = 60 * 1024 * 1024

def fetch(url, timeout=40):
    if urllib.parse.urlparse(url).scheme != "https":
        sys.exit(f"refusing a non-https address: {url[:120]}")
    try:
        return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout)
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code} from {urllib.parse.urlparse(url).netloc}" + (" (rate limited: Openverse allows about 10 searches a day per network address without a login; try again later, do not loop)" if e.code == 429 else ""))
    except urllib.error.URLError as e:
        sys.exit(f"cannot reach {urllib.parse.urlparse(url).netloc}: {e.reason}")

def clean(s):
    return re.sub(r"[^\w \-.,'()&]", " ", str(s or ""))[:80].strip()

def search(a):
    lic = FREE | (CREDIT if a.allow_attribution else set())
    q = {"q": a.words, "license": ",".join(sorted(lic)), "page_size": 20}
    if a.source: q["source"] = a.source
    res = json.load(fetch(API + "?" + urllib.parse.urlencode(q)))["results"]
    n = 0
    for r in res:
        sec = (r.get("duration") or 0) / 1000
        if a.max_seconds and sec > a.max_seconds: continue
        print(f"{r['id']}  {sec:6.1f}s  {r['license']:5}  {r.get('source','?'):18} {clean(r['title'])}")
        n += 1
        if n >= a.limit: break
    if not n: print("no match: try fewer or different words, or --allow-attribution")

def get(a):
    if not re.fullmatch(r"[0-9a-f-]{36}", a.id): sys.exit("not an Openverse id")
    r = json.load(fetch(API + a.id + "/"))
    if r["license"] not in FREE | CREDIT: sys.exit(f"licence '{r['license']}' is not usable commercially with edits: skipped")
    if os.path.exists(a.out): sys.exit(f"{a.out} already exists")
    data = fetch(r["url"], 90).read(MAX + 1)
    if len(data) > MAX: sys.exit("file is over 60 MB: skipped")
    if data[:200].lstrip()[:1] == b"<": sys.exit("the host returned a web page, not audio")
    d = os.path.dirname(os.path.abspath(a.out)); os.makedirs(d, exist_ok=True)
    open(a.out, "wb").write(data)
    need = "credit required" if r["license"] in CREDIT else "no credit required"
    with open(os.path.join(d, "CREDITS-AUDIO.md"), "a") as f:
        f.write(f"- `{os.path.basename(a.out)}`: \"{clean(r['title'])}\" by {clean(r.get('creator'))}, {r['license'].upper()} {r.get('license_version') or ''} ({need}). {r.get('foreign_landing_url')}\n")
    print(f"saved {a.out} ({len(data)//1024} KB), {r['license']}, {need}")

p = argparse.ArgumentParser(description=__doc__); s = p.add_subparsers(required=True)
x = s.add_parser("search"); x.add_argument("words"); x.add_argument("--max-seconds", type=float); x.add_argument("--limit", type=int, default=10)
x.add_argument("--source"); x.add_argument("--allow-attribution", action="store_true"); x.set_defaults(f=search)
x = s.add_parser("get"); x.add_argument("id"); x.add_argument("-o", "--out", required=True); x.set_defaults(f=get)
a = p.parse_args(); a.f(a)
