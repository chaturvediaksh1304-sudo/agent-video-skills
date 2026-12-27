"""Ideas from prompt-motion.com: a local index of titles and links, and one prompt at a time when a video needs it.
The gallery's terms do not allow exporting it, so prompts, videos and posters are never stored here."""
import html, urllib.request
from common import *

SITE = "https://prompt-motion.com"
INDEX = SKILL / "gallery" / "prompt-motion.json"
TAGS = ["product-ui", "phone", "charts", "diagrams", "kinetic-type", "shapes", "particles", "characters", "photos", "music", "code"]


def get(url):
    if not re.fullmatch(r"https://prompt-motion\.com/[A-Za-z0-9/_-]*", url): raise VEError("Only prompt-motion.com pages can be opened here.")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (personal reference search)"}), timeout=25) as r: return r.read(3 << 20).decode("utf-8", "replace")
    except Exception as e: raise VEError(f"prompt-motion.com did not answer: {e}")


def entries(page):
    """links to gallery entries with their titles, from a list page"""
    out = {}
    for m in re.finditer(r'<a\b([^>]*href="/([a-z0-9-]+-[0-9a-f]{6,8})"[^>]*)>(.*?)</a>', page, re.S):
        lab = re.search(r'aria-label="([^"]+)"', m[1]) or re.search(r'alt="([^"]+)"', m[3])
        t = html.unescape(lab[1] if lab else re.sub(r"<[^>]+>", " ", m[3])).strip()
        t = " ".join(t.split())
        if t and (m[2] not in out or len(t) > len(out[m[2]])): out[m[2]] = t[:140]
    return out


def refresh():
    old = {e["id"]: e for e in json.loads(INDEX.read_text(encoding="utf-8"))["entries"]} if INDEX.exists() else {}
    found = {}
    for tag in [None] + TAGS:
        for k, t in entries(get(f"{SITE}/tags/{tag}" if tag else SITE + "/")).items():
            e = found.setdefault(k, {"id": k, "title": t, "url": f"{SITE}/{k}", "tags": []})
            if len(t) > len(e["title"]): e["title"] = t
            if tag: e["tags"].append(tag)
        time.sleep(0.5)
    if len(found) < 20: raise VEError("The gallery page looks different now; the index was left as it was.")
    INDEX.write_text(json.dumps({"source": SITE, "updated": time.strftime("%Y-%m-%d"), "entries": sorted(found.values(), key=lambda e: e["title"].lower())}, indent=0, ensure_ascii=False), encoding="utf-8")
    print(f"{len(found)} entries indexed ({len(set(found) - set(old))} new)")


def main(a):
    if not a or a[0] not in ("search", "show", "refresh"): raise VEError("motion search WORDS | show LINK | refresh")
    if a[0] == "refresh": refresh(); return 0
    if a[0] == "search":
        if not INDEX.exists(): refresh()
        q = [w.lower() for w in a[1:]]
        hits = [(sum((w in e["title"].lower()) * 2 + any(w in t for t in e["tags"]) for w in q), e) for e in json.loads(INDEX.read_text(encoding="utf-8"))["entries"]]
        hits = sorted([h for h in hits if h[0]], key=lambda h: -h[0])[:15]
        for _, e in hits: print(f"{e['title']}\n   {e['url']}   [{', '.join(e['tags'])}]")
        if not hits: print("Nothing matched. Tags to try:", ", ".join(TAGS))
        return 0
    url = a[1] if a[1].startswith("http") else f"{SITE}/{a[1]}"
    page = get(url)
    main_ = re.sub(r"<(script|style)\b.*?</\1>", "", page, flags=re.S)
    txt = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"</(p|h\d|li|div|pre)>|<br\s*/?>", "\n", main_)))
    txt = "\n".join(l for l in (" ".join(x.split()) for x in txt.splitlines()) if l)
    i = txt.find("\nPrompt\n"); t = re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S)
    vid = re.search(r'https://media\.prompt-motion\.com/[^"\\]+\.mp4', page)
    print("#", html.unescape(re.sub(r"<[^>]+>", "", t[1])) if t else url, "\n" + url, "\nvideo:", vid[0] if vid else "see page", "\n")
    print((txt[i:] if i >= 0 else txt)[:6000]); return 0
