"""Video editor command line. Run `ve.py help` for the steps."""
import argparse, pathlib, shutil, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import *

HELP = """The steps, in order:
  setup [--no-torch]                download the tools, fonts and sounds into ~/video-studio (once per computer)
  doctor [--clip FILE]              check every tool; with a clip, also test the whole chain on it
  new NAME [--at FOLDER]            make a project: raw/ references/ B-roll/ work/ exports/
  roughcut PROJECT FILES...         transcribe and propose the cut   (--style --hook "text" --max-pause S --size WxH --fps N --language xx)
  storyboard PROJECT                split the cut into beats (keeps an existing board; --reset starts over)
  stills PROJECT [IDS...]           redraw the board's pictures
  show PROJECT                      print beats, lines, visuals, problems and open notes
  serve PROJECT                     open the player: Cut, Storyboard, Editor
  approve PROJECT roughcut|storyboard|final
  render PROJECT [--draft] [--only b03,b04] [--force]
  template PROJECT ID "Name"        save this video's look as a reusable style
  watch LINK [options]              study a reference video (claude-video)
  motion search WORDS | show LINK | refresh     prompt-motion.com ideas
  menu                              build and open the style menu
  components | styles | sfx         list what is available"""


def doctor(a):
    import importlib.util as iu
    ok = True
    def line(n, good, note=""):
        nonlocal ok; ok &= bool(good); print(f"  {'ok ' if good else 'NO '} {n:<16} {note}")
    for t in ("ffmpeg", "ffprobe", "node", "yt-dlp"):
        p = shutil.which(t)
        line(t, p, "" if p else "missing")
    try: line("HyperFrames", True, run(["node", TOOLROOT / "node_modules/hyperframes/bin/hyperframes.mjs", "--version"], cwd=TOOLROOT).strip())
    except Exception as e: line("HyperFrames", False, str(e)[:80])
    for m in ("faster_whisper", "playwright", "numpy", "PIL"): line(m, iu.find_spec(m))
    print("  " + ("ok " if iu.find_spec("torchvision") else "--  optional:"), "people finder")
    line("fonts", len(list(FONTS.glob("*.ttf"))) >= 7); line("styles", len(all_styles()))
    if a.clip:
        import roughcut, motion, tempfile
        t = pathlib.Path(tempfile.mkdtemp(prefix="vedoc-")); ff("-t", "6", "-i", a.clip, "-c", "copy", t / "c.mov")
        ff("-i", t / "c.mov", "-vn", "-ac", "1", "-ar", "16000", t / "c.wav"); w, dev = roughcut.transcribe(t / "c.wav", "tiny.en"); line("word timings", True, f"{len(w)} words ({dev})")
        st = load_style(CONFIG["default_style"]); f = motion.write_project(t / "g", "keyword", {"text": "It works"}, st, 540, 960, 1, 30)
        hyperframes_render(f, t / "g.mov"); line("title render", (t / "g.mov").exists())
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = browser(p); g = b.new_page(viewport={"width": 540, "height": 960}); g.goto((f / "index.html").as_uri()); g.wait_for_function("!!(window.__timelines&&window.__timelines.main)"); g.evaluate("()=>{window.__timelines.main.seek(.6)}"); g.screenshot(path=str(t / "frame.png")); b.close()
        line("test frame", True, str(t / "frame.png"))
    print("All good" if ok else "Something is missing"); return 0 if ok else 1


def new(a):
    base = pathlib.Path(a.at) if a.at else TOOLROOT / a.name
    for d in ("raw", "references", "B-roll", "work", "exports"): (base / d).mkdir(parents=True, exist_ok=True)
    print(base)


def show(proj):
    import storyboard
    tl = storyboard.resolve(proj); bad = storyboard.issues(proj, tl); m = proj.meta(); fps = tl["fps"]
    print(f"{m['name']}  style={m['style']}  {tl['frames'] / fps:.1f} s  approved={list(m.get('approved', {})) or 'nothing yet'}")
    for r in tl["beats"]:
        v = r["beat"].get("visual", {}); b = r["beat"]
        print(f"{r['id']} {'CARD' if r.get('card') else 'CUT ' if r.get('cut') else ''} {r['f0'] / fps:6.2f}s +{r['n'] / fps:.2f}  [{v.get('component', 'none')}{' +broll' if b.get('broll') else ''}]  {r['line']}")
        if b.get("moves"): print("       moves:", b["moves"])
        for w in bad.get(r["id"], []): print("       !", w)
    for n in proj.load("notes.json", []):
        if not n.get("done"): print(f"NOTE {n['id']} at {n['t']:.1f}s on {n['beat']}: {n['text']}")


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("help", "-h", "--help"): print(HELP); return 0
    cmd, rest = sys.argv[1], sys.argv[2:]
    if cmd == "setup":
        import setup_tools; return setup_tools.main(rest)
    restore()
    py = TOOLROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if py.exists() and pathlib.Path(sys.prefix).resolve() != (TOOLROOT / ".venv").resolve():      # always use our own Python
        return subprocess.run([str(py), str(pathlib.Path(__file__).resolve()), *sys.argv[1:]]).returncode
    if not py.exists() and cmd != "doctor": raise VEError("The tools are not set up on this computer yet. Ask the user, then run: ve.py setup")
    if cmd == "watch":
        import watch_bridge; return watch_bridge.main(rest)
    if cmd == "motion":
        import promptmotion; return promptmotion.main(rest)
    if cmd == "menu":
        import style_menu; return style_menu.main(rest)
    p = argparse.ArgumentParser(prog="ve.py " + cmd)
    P = lambda: p.add_argument("project")
    if cmd == "doctor": p.add_argument("--clip"); return doctor(p.parse_args(rest))
    if cmd == "new": p.add_argument("name"); p.add_argument("--at"); return new(p.parse_args(rest))
    if cmd == "styles":
        for s in all_styles(): print(f"{s['id']:<18} {s['name']:<18} {s['about']}")
        return 0
    if cmd == "sfx":
        print(", ".join(sorted(f.stem for f in SFX.glob("*.*") if f.suffix in (".mp3", ".wav")))); return 0
    if cmd == "components":
        import motion
        for k, (n, use, mv, ex) in motion.COMPONENTS.items(): print(f"{k:<13} {use}\n{'':<13} moves: {mv}\n{'':<13} props: {json.dumps(ex, ensure_ascii=False)}")
        return 0
    P()
    if cmd == "roughcut":
        p.add_argument("files", nargs="+"); p.add_argument("--style", default=CONFIG["default_style"]); p.add_argument("--hook", default=""); p.add_argument("--max-pause", type=float, default=0.55)
        p.add_argument("--size"); p.add_argument("--fps", type=int, default=30); p.add_argument("--language"); p.add_argument("--model", default=CONFIG["whisper_model"]); p.add_argument("--replace", action="store_true")
        a = p.parse_args(rest); import roughcut
        pr = Project(a.project); st = load_style(a.style)
        if pr.p("cutlist.json").exists() and not a.replace: raise VEError("This project already has a cut. Use --replace to start over (the old one is kept as cutlist.old.json).")
        if a.replace:
            for n in ("cutlist", "storyboard", "words"):
                if pr.p(n + ".json").exists(): shutil.copy(pr.p(n + ".json"), pr.p(n + ".old.json"))
            pr.p("storyboard.json").unlink(missing_ok=True)
        files = [f for x in a.files for f in ([pathlib.Path(x)] if pathlib.Path(x).is_file() else [pr.root / x, pr.root / "raw" / x]) if f.is_file()]
        if len(files) != len(a.files): raise VEError("A recording was not found: " + ", ".join(a.files))
        roughcut.analyse(pr, files, a.style, a.fps, a.model.replace(".en", "") if a.language and a.language != "en" else a.model, a.hook, a.max_pause, a.language, [int(v) for v in a.size.lower().split("x")] if a.size else None)
        return 0
    if cmd == "storyboard":
        p.add_argument("--reset", action="store_true"); a = p.parse_args(rest); import storyboard, render
        pr = Project(a.project)
        if a.reset or not pr.p("storyboard.json").exists(): pr.save("storyboard.json", storyboard.propose(pr))
        try: render.find_focus(pr)
        except Exception as e: print("  (could not look for people:", str(e)[:120] + ")")
        render.stills(pr); show(pr); return 0
    if cmd == "stills":
        p.add_argument("ids", nargs="*"); a = p.parse_args(rest); import render; render.stills(Project(a.project), a.ids or None); return 0
    if cmd == "show": show(Project(p.parse_args(rest).project)); return 0
    if cmd == "approve":
        p.add_argument("what", choices=["roughcut", "storyboard", "final"]); a = p.parse_args(rest); pr = Project(a.project); m = pr.meta(); m.setdefault("approved", {})[a.what] = time.strftime("%Y-%m-%d %H:%M"); pr.save("project.json", m); print("approved", a.what); return 0
    if cmd == "render":
        p.add_argument("--draft", action="store_true"); p.add_argument("--only"); p.add_argument("--force", action="store_true"); a = p.parse_args(rest); import render
        return 0 if render.render(Project(a.project), a.draft, a.force, a.only.split(",") if a.only else None)["ok"] else 1
    if cmd == "serve":
        p.add_argument("--port", type=int, default=CONFIG["port"]); p.add_argument("--no-open", action="store_true"); a = p.parse_args(rest); import server; return server.serve(Project(a.project), a.port, not a.no_open)
    if cmd == "template":
        p.add_argument("id"); p.add_argument("name"); p.add_argument("--about", default=""); a = p.parse_args(rest); import template; return template.save(Project(a.project), a.id, a.name, a.about)
    print(HELP); return 2


if __name__ == "__main__":
    try: sys.exit(main() or 0)
    except VEError as e: print("Stopped:", e, file=sys.stderr); sys.exit(1)
