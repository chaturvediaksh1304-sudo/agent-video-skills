"""Step 3: split the cut into beats anchored to their opening words, resolve them against the current trims, draw stills."""
import pathlib
from common import *
import motion

ABBR = {"dr.", "mr.", "ms.", "mrs.", "prof.", "st.", "vs."}


def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


def propose(proj, lo=2.2, hi=6.5):
    """First pass: a beat per sentence or thought. Claude then fills in the visuals."""
    words, cut = proj.load("words.json"), proj.load("cutlist.json")
    kept = kept_words(words, cut)
    if not words:
        return {"beats": [{"id": f"b{n + 1:02d}", "clip": c["id"], "anchor": None, "visual": {"component": "none"}, "moves": "", "missing": ""} for n, c in enumerate(cut["clips"])]}
    beats, cur = [], []
    for i, w in enumerate(kept):
        cur.append(w)
        nxt = kept[i + 1] if i + 1 < len(kept) else None
        dur = w["oe"] - cur[0]["os"]
        end = w["w"][-1:] in ".?!" and w["w"].lower() not in ABBR
        soft = w["w"][-1:] in ",;:" or (nxt and nxt["os"] - w["oe"] > 0.25)
        if nxt is None or (end and dur >= lo) or (soft and dur >= hi * 0.75) or dur >= hi * 1.5:
            beats.append(cur); cur = []
    if len(beats) > 1 and beats[-1][-1]["oe"] - beats[-1][0]["os"] < 1.0:
        last = beats.pop(); beats[-1] += last
    return {"beats": [{"id": f"b{n + 1:02d}", "anchor": {"word": b[0]["id"], "text": " ".join(x["w"] for x in b[:4])},
                       "visual": {"component": "none"}, "moves": "", "missing": ""} for n, b in enumerate(beats)]}


def frames_of(cut):
    fps, out, pos = cut["fps"], [], 0
    for c in cut["clips"]:
        a, b = round(c["start"] * fps), round(c["end"] * fps)
        if b > a:
            out.append({"id": c["id"], "a": a, "b": b, "o": pos}); pos += b - a
    return out, pos


def kept_words(words, cut):
    clips, _ = frames_of(cut)
    fps, out = cut["fps"], []
    for c in clips:
        A, B = c["a"] / fps, c["b"] / fps
        for w in words:
            if A <= (w["s"] + w["e"]) / 2 < B and not w.get("hidden"):
                out.append({**w, "clip": c["id"], "os": c["o"] / fps + max(w["s"], A) - A, "oe": c["o"] / fps + min(w["e"], B) - A})
    return out


def resolve(proj, board=None, cut=None, words=None):
    """Turn storyboard + cut list into exact frames. Beats whose words were all trimmed come back as 'cut'."""
    board = board or proj.load("storyboard.json", {"beats": []}); cut = cut or proj.load("cutlist.json"); words = words or proj.load("words.json")
    fps = cut["fps"]
    clips, total = frames_of(cut)
    kept = kept_words(words, cut)
    beats = board["beats"]
    speech = [b for b in beats if b.get("type") != "card"]
    runs = []                                       # (beat, start frame on the cut)
    if words and kept:
        order = sorted(speech, key=lambda b: b["anchor"]["word"])
        def owner(wid):
            r = None
            for b in order:
                if b["anchor"]["word"] <= wid: r = b
            return r or (order[0] if order else None)
        firsts = {}
        for c in clips:
            f = next((w for w in kept if w["clip"] == c["id"]), None)
            if f: firsts[f["id"]] = c["o"]
        prev = None
        for i, w in enumerate(kept):
            b = owner(w["id"])
            if b is None: break
            if prev is None or b["id"] != prev["id"]:
                if not runs: f0 = 0
                elif w["id"] in firsts: f0 = firsts[w["id"]]
                else:
                    gap = max(0, w["os"] - kept[i - 1]["oe"])
                    f0 = int((w["os"] - min(0.06, gap / 2)) * fps)
                if any(r[0]["id"] == b["id"] for r in runs):
                    raise VEError(f"Beat {b['id']} is split by the clip order. Give the later part its own beat.")
                runs.append((b, f0)); prev = b
    else:
        byc = {c["id"]: c for c in clips}
        runs = [(b, byc[b["clip"]]["o"]) for b in speech if b.get("clip") in byc]
    spans = {b["id"]: (f0, runs[i + 1][1] if i + 1 < len(runs) else total) for i, (b, f0) in enumerate(runs)}
    out, pos, cards = [], 0, []
    seq = {b["id"]: i for i, (b, _) in enumerate(runs)}
    ordered, pend = [], []
    for b in beats:                                 # cards travel with the beat that follows them
        if b.get("type") == "card": pend.append(b)
        else: ordered.append((seq.get(b["id"], 1e9), pend + [b])); pend = []
    ordered.sort(key=lambda x: x[0])
    for b in [x for _, g in ordered for x in g] + pend:
        if b.get("type") == "card":
            n = max(1, round(float(b.get("duration", 2.5)) * fps))
            out.append({"id": b["id"], "beat": b, "card": True, "f0": pos, "n": n, "segs": [], "words": [], "line": ""}); pos += n
            continue
        sp = spans.get(b["id"])
        if not sp or sp[1] <= sp[0]:
            out.append({"id": b["id"], "beat": b, "cut": True, "f0": pos, "n": 0, "segs": [], "words": [], "line": b.get("anchor", {}).get("text", "") if b.get("anchor") else ""})
            continue
        f0, f1 = sp
        segs = [[max(f0, c["o"]) - c["o"] + c["a"], min(f1, c["o"] + c["b"] - c["a"]) - max(f0, c["o"])] for c in clips if c["o"] < f1 and c["o"] + c["b"] - c["a"] > f0]
        t0 = f0 / fps
        ws = [{"id": w["id"], "w": w["w"], "s": round(max(0, w["os"] - t0), 3), "e": round(min((f1 - f0) / fps, w["oe"] - t0), 3)} for w in kept if f0 - 1 <= w["os"] * fps + .5 and w["os"] * fps < f1 - 0.5]
        ws = [w for w in ws if w["e"] > w["s"]]
        out.append({"id": b["id"], "beat": b, "f0": pos, "n": f1 - f0, "segs": segs, "words": ws, "line": " ".join(w["w"] for w in ws)}); pos += f1 - f0
    return {"fps": fps, "frames": pos, "beats": out}


def cues(r, fps):
    """Item times: `on` is a word or phrase spoken in this beat, `at` is seconds."""
    P = r["beat"]["visual"].get("props") or {}
    toks, last, warn = [(norm(w["w"]), w["s"]) for w in r["words"]], 0, []
    def find(phrase):
        nonlocal last
        ph = [norm(x) for x in str(phrase).split() if norm(x)]
        for k in range(last, len(toks) - len(ph) + 1):
            if ph and all(toks[k + j][0] == ph[j] for j in range(len(ph))):
                last = k + 1
                return max(0, round(toks[k][1] - 0.08, 3))
        warn.append(f'"{phrase}" is not spoken in this beat')
        return None
    src = P["items"] if "items" in P else ([{"on": P.get("on"), "at": P.get("at")}, {"on": P.get("on2"), "at": P.get("at2")}])
    out = []
    for i in src:
        i = i if isinstance(i, dict) else {"text": i}
        out.append(find(i["on"]) if i.get("on") else i.get("at"))
    return out, warn


def issues(proj, tl):
    """Things to flag on the board: missing footage, cues that no longer match, unknown graphics."""
    out = {}
    for r in tl["beats"]:
        b, why = r["beat"], []
        v = b.get("visual") or {}
        if b.get("missing"): why.append("Missing footage: " + b["missing"])
        c = v.get("component", "none")
        if c != "none" and c not in motion.COMPONENTS: why.append(f"Unknown graphic: {c}")
        elif c != "none":
            for w in cues(r, tl["fps"])[1]: why.append(w)
            if r.get("card") and c not in motion.CARD_OK | {"hook", "keyword", "question"}: why.append(f"{c} needs footage behind it")
        for s in filter(None, [(v.get("props") or {}).get("src"), (b.get("broll") or {}).get("src")]):
            try: motion.asset(s, proj.root)
            except VEError: why.append(f"Missing footage: {s}")
        if c == "photo" and not (v.get("props") or {}).get("src"): why.append("Missing footage: no photo chosen")
        if r.get("card") and c == "none": why.append("Empty card: choose a graphic")
        if why: out[r["id"]] = why
    return out
