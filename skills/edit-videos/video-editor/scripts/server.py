"""The local player. Serves this project only, on this computer only."""
import http.server, mimetypes, pathlib, re, threading, traceback, urllib.parse, webbrowser
from common import *
import motion, render, roughcut, storyboard

mimetypes.add_type("text/javascript", ".js")
APP = SKILL / "app"
JOB = {"running": False, "log": [], "done": 0, "total": 0, "error": None, "kind": "", "n": 0}
LOCK = threading.Lock()
_db = {}


def rev(proj):
    out = {}
    for n in ("project", "cutlist", "words", "storyboard", "notes", "stills", "render"):
        f = proj.p(n + ".json"); out[n] = f.stat().st_mtime_ns // 1000000 if f.exists() else 0
    return out


def board_state(proj):
    if not proj.p("storyboard.json").exists(): return {"beats": [], "resolved": [], "issues": {}, "status": {}, "frames": 0}
    b = proj.load("storyboard.json"); st = proj.style(); fps = proj.meta()["fps"]
    try: tl = storyboard.resolve(proj, b)
    except VEError as e: return {"beats": b["beats"], "resolved": [], "issues": {}, "status": {}, "frames": 0, "error": str(e)}
    bad = storyboard.issues(proj, tl); W, H = render.out_size(proj, True); stat = {}
    for r in tl["beats"]:
        if not r["n"]: stat[r["id"]] = "cut"
        elif r["id"] in bad: stat[r["id"]] = "blocked"
        else: stat[r["id"]] = "ready" if render.beat_path(proj, r, st, W, H, fps).exists() else "changed"
    return {"beats": b["beats"], "resolved": [{k: v for k, v in r.items() if k != "beat"} for r in tl["beats"]], "issues": bad, "status": stat, "frames": tl["frames"]}


def state(proj):
    ex = proj.exports
    return {"rev": rev(proj), "meta": proj.meta(), "style": proj.style(), "cut": proj.load("cutlist.json"), "words": proj.load("words.json"), "joins": proj.load("joins.json", []),
            "board": board_state(proj), "notes": proj.load("notes.json", []), "stills": proj.load("stills.json", {}), "render": proj.load("render.json", {}),
            "preview": proj.p("preview.mp4").stat().st_mtime_ns // 1000000 if proj.p("preview.mp4").exists() else 0,
            "exports": [f.name for f in sorted(ex.glob("*.mp4"), key=lambda f: -f.stat().st_mtime)] if ex.exists() else [],
            "components": {k: {"name": v[0], "use": v[1], "moves": v[2], "props": v[3]} for k, v in motion.COMPONENTS.items()},
            "styles": [{"id": s["id"], "name": s["name"], "about": s["about"]} for s in all_styles()], "job": job()}


def job():
    return {k: v for k, v in JOB.items()} | {"log": JOB["log"][-6:]}


def start(kind, fn):
    with LOCK:
        if JOB["running"]: raise VEError("Already working on something. Wait for it to finish.")
        JOB.update(running=True, log=[], done=0, total=0, error=None, kind=kind, n=JOB["n"] + 1)
    def go():
        try: fn(lambda m: JOB["log"].append(str(m)), lambda d, t, m: JOB.update(done=d, total=t))
        except VEError as e: JOB["error"] = str(e)
        except Exception as e: traceback.print_exc(); JOB["error"] = f"{type(e).__name__}: {e}"[:400]
        finally: JOB["running"] = False
    threading.Thread(target=go, daemon=True).start()


def clean_clips(proj, clips):
    cut = proj.load("cutlist.json"); fps, dur = cut["fps"], cut["duration"]; out = []
    edges = [s["offset"] for s in proj.meta()["sources"][1:]]
    for c in clips:
        a, b = round(float(c["start"]) * fps) / fps, round(float(c["end"]) * fps) / fps
        a, b = max(0, a), min(dur, b)
        for e in [e for e in edges if a + 1e-4 < e < b - 1e-4]: out.append([a, e]); a = e       # never span two recordings
        if b - a >= 2 / fps: out.append([a, b])
    if not out: raise VEError("A cut needs at least one clip.")
    srt = sorted(out)
    if any(y[0] < x[1] - 1e-4 for x, y in zip(srt, srt[1:])): raise VEError("Clips overlap.")
    return [{"id": f"c{i + 1}", "start": round(a, 5), "end": round(b, 5)} for i, (a, b) in enumerate(out)]


def put(proj, what, d):
    m = proj.meta()
    def unapprove(*names):
        ap = m.get("approved", {})
        if any(ap.pop(n, None) for n in names): m["approved"] = ap; proj.save("project.json", m)
    if what == "cutlist":
        cut = proj.load("cutlist.json"); new = clean_clips(proj, d["clips"])
        if new != cut["clips"]:
            cut["clips"] = new; proj.save("cutlist.json", cut); unapprove("roughcut", "final")
            k = proj.p("source.wav").stat().st_mtime
            if k not in _db: _db.clear(); _db[k] = roughcut.envelope(proj.p("source.wav"))
            proj.save("joins.json", roughcut.check_joins(new, proj.load("words.json"), _db[k], m["threshold"]))
    elif what == "storyboard":
        ids = [b["id"] for b in d["beats"]]
        if len(ids) != len(set(ids)) or not all(re.fullmatch(r"[a-z][a-z0-9_]{1,24}", i) for i in ids): raise VEError("Beat ids must be unique and simple.")
        storyboard.resolve(proj, {"beats": d["beats"]})
        look = lambda bs: [{k: v for k, v in b.items() if k not in ("moves",)} for b in bs]
        if look(proj.load("storyboard.json", {"beats": []})["beats"]) != look(d["beats"]): unapprove("final")
        proj.save("storyboard.json", {"beats": d["beats"]})
    elif what == "words":
        ws = proj.load("words.json"); by = {w["id"]: w for w in ws}
        for k, v in d["text"].items():
            t = " ".join(str(v).split())[:60]
            if t: by[int(k)]["w"] = t; by[int(k)].pop("hidden", None)
            else: by[int(k)]["hidden"] = True               # still spoken, just left out of the captions
        proj.save("words.json", ws)
    elif what == "notes":
        proj.save("notes.json", [{"id": str(n["id"])[:20], "t": round(float(n["t"]), 2), "beat": str(n.get("beat", ""))[:24], "text": str(n["text"])[:2000], "done": bool(n.get("done"))} for n in d["notes"]])
    elif what == "style":
        load_style(d["style"]); m["style"] = d["style"]; m.get("approved", {}).pop("final", None); proj.save("project.json", m)
    elif what == "approve":
        ap = m.setdefault("approved", {})
        if d["what"] not in ("roughcut", "storyboard", "final"): raise VEError("Unknown checkpoint")
        if d.get("on", True): ap[d["what"]] = time.strftime("%Y-%m-%d %H:%M")
        else: ap.pop(d["what"], None)
        proj.save("project.json", m)
    elif what == "propose":
        proj.save("storyboard.json", storyboard.propose(proj))
    else: raise VEError("Unknown request")


def handler(proj, port):
    class H(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        def log_message(self, *a): pass
        def ok_host(self): return self.headers.get("Host", "") in (f"127.0.0.1:{port}", f"localhost:{port}")
        def js(self, d, code=200):
            b = json.dumps(d, ensure_ascii=False, default=lambda o: o.item()).encode(); self.send_response(code); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(b))); self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(b)
        def file(self, f):
            if not f.is_file(): return self.js({"error": "not found"}, 404)
            size = f.stat().st_size; a, b, code = 0, size - 1, 200
            m = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
            if m and (m[1] or m[2]):
                if m[1]: a = int(m[1]); b = min(int(m[2]), b) if m[2] else b
                else: a = max(0, size - int(m[2]))
                if a > b: self.send_response(416); self.send_header("Content-Range", f"bytes */{size}"); self.send_header("Content-Length", "0"); return self.end_headers()
                code = 206
            self.send_response(code); self.send_header("Content-Type", mimetypes.guess_type(f.name)[0] or "application/octet-stream"); self.send_header("Accept-Ranges", "bytes"); self.send_header("Content-Length", str(b - a + 1)); self.send_header("Cache-Control", "no-cache")
            if code == 206: self.send_header("Content-Range", f"bytes {a}-{b}/{size}")
            self.end_headers()
            try:
                with open(f, "rb") as h:
                    h.seek(a); n = b - a + 1
                    while n > 0 and (c := h.read(min(1 << 18, n))): self.wfile.write(c); n -= len(c)
            except (ConnectionError, OSError): self.close_connection = True
        def do_GET(self):
            if not self.ok_host(): return self.js({"error": "forbidden"}, 403)
            p = urllib.parse.unquote(urllib.parse.urlparse(self.path).path)
            try:
                if p == "/api/state": return self.js(state(proj))
                if p == "/api/rev": return self.js({"rev": rev(proj), "job": job()})
                if p == "/api/peaks": return self.file(proj.p("peaks.json"))
                for pre, base in (("/media/", proj.work), ("/stills/", proj.work / "stills"), ("/exports/", proj.exports), ("/fonts/", FONTS), ("/", APP)):
                    if p.startswith(pre):
                        f = (base / (p[len(pre):] or "index.html")).resolve()
                        return self.file(f) if base.resolve() in f.parents else self.js({"error": "forbidden"}, 403)
            except VEError as e: self.js({"error": str(e)}, 400)
            except Exception as e: traceback.print_exc(); self.js({"error": str(e)}, 500)
        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0); raw = self.rfile.read(min(n, 8 << 20))
            if not self.ok_host() or self.headers.get("X-VE") != "1": return self.js({"error": "forbidden"}, 403)
            try:
                d = json.loads(raw or b"{}"); what = self.path.removeprefix("/api/")
                if what == "render": start("export" if not d.get("draft") else "preview", lambda log, pr: render.render(proj, bool(d.get("draft")), False, None, log, pr))
                elif what == "stills":
                    def go(log, pr):
                        if not proj.meta().get("settings", {}).get("focus"):
                            try: render.find_focus(proj, log)
                            except Exception as e: log(f"Could not look for people: {e}")
                        render.stills(proj, d.get("ids"), log)
                    start("stills", go)
                else:
                    with LOCK:
                        key = {"cutlist": "cutlist", "storyboard": "storyboard", "words": "words", "notes": "notes"}.get(what)
                        if key and "rev" in d and d["rev"] != rev(proj)[key]: return self.js({"error": "changed", "message": "This was changed somewhere else. Reloading the newer version."}, 409)
                        put(proj, what, d)
                return self.js(state(proj))
            except VEError as e: self.js({"error": str(e)}, 400)
            except Exception as e: traceback.print_exc(); self.js({"error": f"{type(e).__name__}: {e}"}, 500)
    return H


def serve(proj, port, open_it=True):
    proj.meta()
    class S(http.server.ThreadingHTTPServer): daemon_threads = True; allow_reuse_address = False
    for p in range(port, port + 20):
        try: s = S(("127.0.0.1", p), handler(proj, p)); break
        except OSError: continue
    else: raise VEError("No free port for the player")
    url = f"http://127.0.0.1:{p}/"; print("Player:", url, flush=True)
    if open_it: webbrowser.open(url)
    try: s.serve_forever()
    except KeyboardInterrupt: pass
