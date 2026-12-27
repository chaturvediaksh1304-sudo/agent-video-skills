"""Step 5: keep this video's look (fonts, colours, motion, captions) as a style. Footage and notes never go in."""
from common import *


def save(proj, sid, name, about=""):
    sid = slug(sid); f = STYLES / f"{sid}.json"
    if f.exists(): raise VEError(f"A style called '{sid}' exists. Pick another id.")
    st = proj.style(); S = proj.meta().get("settings", {})
    music = {k: v for k, v in {**st.get("music", {}), **S.get("music", {})}.items() if k != "file"}
    st.update(id=sid, name=name, group="My templates", about=about or f"Saved from {proj.meta()['name']}.", music=music, made_for=proj.meta()["name"], size=proj.meta().get("size") or st["size"])
    used = {}
    for b in proj.load("storyboard.json", {"beats": []})["beats"]:
        c = (b.get("visual") or {}).get("component", "none")
        if c != "none": used[c] = used.get(c, 0) + 1
    st["usual_graphics"] = used
    f.write_text(json.dumps(st, indent=1, ensure_ascii=False), encoding="utf-8"); keep(f)
    print(f"Saved style '{sid}'. Rebuild the menu to give it a preview: ve.py menu"); return 0
