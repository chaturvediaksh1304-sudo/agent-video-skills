"""The style menu: every look, graphic and editing skill, shown moving, each with the words to ask for it."""
import argparse, concurrent.futures as cf, html, pathlib, shutil, tempfile, webbrowser
from common import *
import motion, render, roughcut, storyboard

OUT = SKILL.parent / "style-menu" / "menu"
SAMPLES = CONFIG.get("samples", {})
SHOW = {"maroon-square": ("question", {"tag": "Q2", "lead": "Who's more likely to", "text": "get stopped by students?"}), "clean-fullscreen": ("hook", {"tag": "Graduate students at work", "line1": "Inside a CMU", "line2": "Neuroscience Lab"}),
        "black-band": ("lower-third", {"name": "Study tips", "role": "Around campus"}), "split-explainer": ("steps", {"title": "The study", "items": ["Record", "Compare", "Explain"]}),
        "word-punch": ("none", {}), "boxed-notes": ("none", {}), "cream-editorial": ("hook", {"tag": "", "line1": "A quieter", "line2": "kind of research"}), "stadium": ("hook", {"tag": "Game day", "line1": "Two presidents", "line2": "Ten questions"})}


def sample_project(kind):
    """A few seconds of the user's own footage, transcribed once and kept with the skill."""
    s = SAMPLES.get(kind) or next(iter(SAMPLES.values()), None)
    if not s or not pathlib.Path(s["file"]).exists(): return None
    d = PREVIEWS / "_samples" / kind; pr = Project(d)
    if not pr.p("cutlist.json").exists():
        d.mkdir(parents=True, exist_ok=True); c = d / "clip.mov"
        ff("-ss", str(s["start"]), "-t", str(s["seconds"]), "-i", s["file"], "-map", "0:v:0", "-map", "0:a:0", "-c:v", "libx265", "-crf", "16", "-preset", "fast", "-x265-params", "log-level=error:colorprim=bt2020:transfer=arib-std-b67:colormatrix=bt2020nc" if probe(s["file"])["transfer"] == "arib-std-b67" else "log-level=error", "-pix_fmt", "yuv420p10le", "-c:a", "aac", c)
        roughcut.analyse(pr, [c], CONFIG["default_style"], 30, CONFIG["whisper_model"], "", 9)
        cut = pr.load("cutlist.json"); cut["clips"] = [{"id": "c1", "start": 0, "end": cut["duration"]}]; pr.save("cutlist.json", cut)
        w = pr.load("words.json"); pr.save("storyboard.json", {"beats": [{"id": "b01", "anchor": {"word": 0, "text": ""}, "visual": {"component": "none"}}]})
    return d


def style_preview(st):
    out = PREVIEWS / f"style-{st['id']}.mp4"; key = sha([st, 8, SHOW.get(st["id"]), SAMPLES]); mark = out.with_suffix(".key")
    if out.exists() and mark.exists() and mark.read_text() == key: return False
    fr = st.get("frame"); wide = fr and fr["w"] / fr["h"] > 0.95
    src = sample_project("landscape" if wide else "portrait") or sample_project("portrait")
    if not src: return None
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="vemenu-"))
    try:
        shutil.copytree(src, tmp / "p"); pr = Project(tmp / "p"); m = pr.meta(); m["style"] = st["id"]; m["size"] = None; m["approved"] = {"roughcut": "-", "storyboard": "-"}; pr.save("project.json", m)
        comp, props = st.get("preview") or SHOW.get(st["id"], ("hook", {"tag": st["name"], "line1": "Your next", "line2": "video"}))
        pr.save("storyboard.json", {"beats": [{"id": "b01", "anchor": {"word": 0, "text": ""}, "visual": {"component": comp, "props": props}}]})
        if wide: render.find_focus(pr, lambda *_: None)
        render.render(pr, draft=True, log=lambda *_: None)
        ff("-i", pr.p("preview.mp4"), "-an", "-vf", "scale=432:-2", "-c:v", "libx264", "-crf", "25", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out); mark.write_text(key)
    finally: shutil.rmtree(tmp, ignore_errors=True)
    return True


def graphic_preview(cid):
    st = load_style(CONFIG["default_style"]); st = {**st, "zone": {"x": 70, "y": 520, "w": 940, "h": 700}, "name_y": 860}
    n, use, mv, props = motion.COMPONENTS[cid]; props = dict(props)
    if cid in ("photo", "end-card"): props["src"] = CONFIG.get("sample_image", "")
    out = PREVIEWS / f"graphic-{cid}.mp4"; key = sha([st, props, 9]); mark = out.with_suffix(".key")
    if out.exists() and mark.exists() and mark.read_text() == key: return False
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="vemenu-"))
    try:
        motion.write_project(tmp / "g", cid, props, st, 432, 768, 3.4, 30, bg='<div style="position:absolute;inset:0;background:#6d7f86"></div>')
        hyperframes_render(tmp / "g", tmp / "g.mp4", "mp4", 30, 90)
        ff("-i", tmp / "g.mp4", "-an", "-vf", "crop=iw:iw*1.05", "-c:v", "libx264", "-crf", "24", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out); mark.write_text(key)
    finally: shutil.rmtree(tmp, ignore_errors=True)
    return True


def looks():
    """HyperFrames' own frame presets (Apache-2.0), photographed from their showcase pages."""
    base = TOOLROOT / "tools/hyperframes/skills/hyperframes/assets/frame-presets"; out = []
    if not base.is_dir(): return out
    todo = [d for d in sorted(base.iterdir()) if (d / "frame-showcase.html").exists()]
    if any(not (PREVIEWS / f"look-{d.name}.jpg").exists() for d in todo):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = browser(p); g = b.new_page(viewport={"width": 1280, "height": 720})
            for d in todo:
                f = PREVIEWS / f"look-{d.name}.jpg"
                if f.exists(): continue
                try: g.goto((d / "frame-showcase.html").as_uri(), timeout=15000); g.wait_for_timeout(700); g.screenshot(path=str(f), type="jpeg", quality=80)
                except Exception as e: print("  look skipped:", d.name, str(e)[:60])
            b.close()
    return [d.name for d in todo if (PREVIEWS / f"look-{d.name}.jpg").exists()]


def skills():
    """Installed skills that edit, make or study video."""
    out = []
    for f in sorted(SKILL.parent.glob("*/SKILL.md")):
        t = f.read_text(encoding="utf-8", errors="replace"); m = re.match(r"---\s*\n(.*?)\n---", t, re.S)
        if not m: continue
        n = re.search(r"^name:\s*(.+)$", m[1], re.M); d = re.search(r"^description:\s*(.+)$", m[1], re.M)
        n, d = (n[1].strip() if n else f.parent.name), (d[1].strip().strip('"') if d else "")
        if re.search(r"\bvideos?\b|\breels?\b", d, re.I): out.append((n, re.split(r"(?<=[.!?])\s", d)[0][:180]))
    return out


def main(args):
    p = argparse.ArgumentParser(prog="ve.py menu"); p.add_argument("--no-open", action="store_true"); p.add_argument("--no-render", action="store_true"); a = p.parse_args(args)
    PREVIEWS.mkdir(exist_ok=True); OUT.mkdir(parents=True, exist_ok=True); sts = all_styles()
    if not a.no_render:
        for k in SAMPLES: sample_project(k)
        t = time.time(); jobs = [(style_preview, s, "style " + s["id"]) for s in sts] + [(graphic_preview, c, "graphic " + c) for c in motion.COMPONENTS]
        with cf.ThreadPoolExecutor(4) as ex:
            fs = {ex.submit(f, x): n for f, x, n in jobs}
            for f in cf.as_completed(fs):
                try:
                    if f.result(): print(f"  {fs[f]}  {time.time() - t:.0f}s", flush=True)
                except Exception as e: print(f"  {fs[f]} FAILED: {str(e)[:300]}", flush=True)
    lk = looks()
    for f in PREVIEWS.glob("*.*"):
        if f.suffix in (".mp4", ".jpg"):
            d = OUT / f.name
            if not d.exists() or d.stat().st_mtime < f.stat().st_mtime: shutil.copy2(f, d)
    for n in ("DMSerifDisplay-Regular.ttf", "Poppins-SemiBold.ttf"): shutil.copy(FONTS / n, OUT)
    idx = SKILL / "gallery/prompt-motion.json"; pm = json.loads(idx.read_text(encoding="utf-8")) if idx.exists() else {"entries": [], "source": "https://prompt-motion.com"}
    data = {"styles": [{"id": s["id"], "name": s["name"], "group": s["group"], "about": s["about"], "best": s.get("best_for", ""), "made": s.get("made_for", ""), "v": f"style-{s['id']}.mp4" if (OUT / f"style-{s['id']}.mp4").exists() else "", "colors": [s["colors"][k] for k in ("bg", "accent", "ink")], "ask": f"Use the video-editor skill to edit this video in the {s['name']} style ({s['id']})."} for s in sts],
            "graphics": [{"id": k, "name": v[0], "about": v[1] + ".", "moves": v[2] + ".", "v": f"graphic-{k}.mp4" if (OUT / f"graphic-{k}.mp4").exists() else "", "ask": f"Use the {v[0]} graphic ({k}) in this video, where: "} for k, v in motion.COMPONENTS.items()],
            "looks": [{"id": n, "name": n.replace("-", " ").title(), "img": f"look-{n}.jpg", "ask": f"Build this video's graphics in HyperFrames with the {n} frame preset."} for n in lk],
            "skills": [{"name": n, "about": d, "ask": "/" + n} for n, d in skills()], "pm": pm["entries"], "picks": json.loads((SKILL / "gallery/picks.json").read_text(encoding="utf-8")) if (SKILL / "gallery/picks.json").exists() else []}
    tpl = (SKILL / "app/menu.html").read_text(encoding="utf-8")
    (OUT / "index.html").write_text(tpl.replace("/*DATA*/null", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")), encoding="utf-8")
    print(f"Style menu: {len(sts)} styles, {len(motion.COMPONENTS)} graphics, {len(lk)} HyperFrames looks, {len(data['skills'])} skills, {len(pm['entries'])} prompt-motion ideas\n{OUT / 'index.html'}")
    if not a.no_open: webbrowser.open((OUT / "index.html").as_uri())
    return 0
