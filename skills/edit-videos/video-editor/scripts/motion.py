"""Motion graphics: one HTML composition per beat, seekable by HyperFrames and by Playwright.
Every component places itself inside the style's graphics zone and takes its look from the style."""
import html, json, pathlib, re, shutil
from common import *
import motion_more as more

FACES = {"Montserrat Black": "Montserrat-Black.ttf", "Montserrat ExtraBold": "Montserrat-ExtraBold.ttf", "Anton": "Anton-Regular.ttf",
         "Bebas Neue": "BebasNeue-Regular.ttf", "DM Serif Display": "DMSerifDisplay-Regular.ttf", "Poppins Black": "Poppins-Black.ttf", "Poppins SemiBold": "Poppins-SemiBold.ttf",
         "Bangers": "Bangers-Regular.ttf", "Permanent Marker": "PermanentMarker-Regular.ttf", "Space Mono Bold": "SpaceMono-Bold.ttf", "Righteous": "Righteous-Regular.ttf", "Abril Fatface": "AbrilFatface-Regular.ttf", "Titan One": "TitanOne-Regular.ttf", "Archivo Black": "ArchivoBlack-Regular.ttf", "VT323": "VT323-Regular.ttf"}

# id -> (name, what it is for, what moves, example props)
COMPONENTS = {
    "hook": ("Opening hook", "First 3 seconds: a tag and a big two-line promise", "Tag drops in, each line rises, all lift away",
             {"tag": "GRADUATE STUDENTS AT WORK", "line1": "Inside a CMU", "line2": "Neuroscience Lab"}),
    "title-card": ("Title card", "A full screen of its own before the footage", "Background wipes in, lines rise in turn",
                   {"tag": "PRESIDENT'S EDITION", "line1": "Who's More", "line2": "Likely To?"}),
    "keyword": ("Keyword punch", "One word or short phrase that the sentence turns on", "Word snaps in with a slight overshoot, underline draws",
                {"text": "Relapse", "on": ""}),
    "stat": ("Number count", "A figure the speaker says", "Number counts up, label rises, bar fills",
             {"value": 200, "prefix": "", "suffix": "+", "label": "examples to learn from", "percent": None}),
    "checklist": ("Checklist", "Tools, steps or tips said one at a time", "Each row slides in as it is said, then ticks",
                  {"title": "Four tools", "items": ["HyperFrames", "faster-whisper", "FFmpeg", "Playwright"]}),
    "steps": ("Step path", "A process with an order", "Dots light up along a line that draws itself",
              {"title": "How it works", "items": ["Record", "Rough cut", "Storyboard", "Edit"]}),
    "question": ("Question card", "Q&A: the question stays on screen", "Card rises and holds",
                 {"tag": "Q1", "lead": "Who's more likely to", "text": "respond to an email at 2 a.m.?"}),
    "lower-third": ("Name tag", "Who is speaking", "Bar slides in from the side, text follows", {"name": "Jonathan Hughes", "role": "Graduate student", "side": "left"}),
    "labels": ("Two name labels", "Two people side by side", "Each slides in from its own edge",
               {"left_small": "Student Body", "left": "President", "right_small": "CMU", "right": "President"}),
    "quote": ("Pull quote", "A line worth reading", "Words light up in reading order", {"text": "There's nature inside the building", "by": ""}),
    "photo": ("Photo", "Show the place or thing being named", "Fades in, holds perfectly still", {"src": "", "caption": ""}),
    "compare": ("This vs that", "Two options against each other", "Both sides slide in, the winner lights up",
                {"left": "One big render", "right": "Beat by beat", "left_note": "Hours", "right_note": "Seconds", "winner": "right"}),
    "bars": ("Bar chart", "Comparing a few amounts", "Bars grow from the baseline, values count",
             {"title": "Minutes to re-render", "items": [{"label": "Whole video", "value": 10}, {"label": "One beat", "value": 1}]}),
    "end-card": ("Logo ending", "Close on a logo or short line", "Logo settles into place, line fades in", {"src": "", "text": "", "bg": True}),
}
COMPONENTS.update(more.COMPONENTS)
CARD_OK = more.CARDS | {"title-card", "end-card", "photo", "stat", "quote", "checklist", "steps", "bars", "compare"}   # may be a beat of its own, with no footage


STAYS = {"labels", "photo", "title-card", "end-card"}       # these do not fade away at the end of their beat


def settle(comp, P, D, st):
    """Seconds until nothing moves any more: only this much is animated, the rest is a held frame."""
    if comp in more.FULL: return D
    n = len(P.get("items", [])) or 2
    cues = P.get("_cues") or []
    t = lambda i: cues[i] if i < len(cues) and cues[i] is not None else 0.15 + i * min(0.55, D * 0.6 / n)
    last = max([t(i) for i in range(n if comp in more.LISTS | {"checklist", "steps", "bars", "compare"} else 1)])
    s = max(1.0, st.get("speed", 1))
    if comp == "quote": last = 0.2 + min(0.16, D * 0.55 / max(1, len(str(P.get("text", "")).split()))) * len(str(P.get("text", "")).split())
    return min(D, last + (1.45 + more.settle_extra(comp, P)) * s)


def esc(x):
    return html.escape(str(x if x is not None else ""), quote=True)


def body(comp, P, st):
    """returns (html, js). Times in js are seconds from the start of the beat; `cue(i)` gives item times."""
    c = comp
    if c in ("hook", "title-card"):
        l2 = f'<div class="big acc one" id="l2">{esc(P.get("line2"))}</div>' if P.get("line2") else ""
        tag = f'<div class="tag" id="tag">{esc(P["tag"])}</div>' if P.get("tag") else ""
        full = '<div id="cover"></div>' if c == "title-card" else '<div class="scrim" id="scrim"></div>'
        return (f'{full}<div class="zone {"mid full" if c == "title-card" else "low"}" id="z"><div class="stack fit" id="in">{tag}<div class="big one" id="l1">{esc(P.get("line1"))}</div>{l2}</div></div>',
                """if($('#scrim'))tl.fromTo('#scrim',{opacity:0},{opacity:1,duration:.3},0);
if($('#tag'))tl.fromTo('#tag',{y:-30,opacity:0},{y:0,opacity:1,duration:.4*S,ease:E},.12);
tl.fromTo('#l1',{y:60,opacity:0},{y:0,opacity:1,duration:.5*S,ease:E},.26);
if($('#l2'))tl.fromTo('#l2',{y:60,opacity:0},{y:0,opacity:1,duration:.5*S,ease:E},.40);""")
    if c == "keyword":
        return (f'<div class="zone low"><div class="stack fit"><div class="big" id="k">{esc(P.get("text"))}</div><div class="rule" id="r"></div></div></div>',
                "const t=cue(0);tl.fromTo('#k',{scale:.6,opacity:0},{scale:1,opacity:1,duration:.32*S,ease:'back.out(2)'},t);tl.fromTo('#r',{scaleX:0},{scaleX:1,duration:.4*S,ease:E},t+.18);")
    if c == "stat":
        bar = '<div class="track"><div class="fill" id="f"></div></div>' if P.get("percent") is not None else ""
        v = float(P.get("value", 0)); dec = 0 if v == int(v) else len(str(v).split(".")[1])
        return (f'<div class="zone mid"><div class="stack panel fit"><div class="huge"><span>{esc(P.get("prefix"))}</span><span id="n">0</span><span class="acc{" sfx" if len(str(P.get("suffix") or "").strip()) > 2 else ""}">{esc(P.get("suffix"))}</span></div>{bar}<div class="sub" id="lb">{esc(P.get("label"))}</div></div></div>',
                f"""const t=cue(0),o={{v:0}},el=$('#n');const put=()=>el.textContent=o.v.toLocaleString('en-US',{{minimumFractionDigits:{dec},maximumFractionDigits:{dec}}});
tl.fromTo('.panel',{{y:50,opacity:0}},{{y:0,opacity:1,duration:.4*S,ease:E}},Math.max(0,t-.2));tl.fromTo(o,{{v:0}},{{v:{v},duration:Math.min(1.1,D*.45),ease:'power2.out',onUpdate:put}},t);put();
if($('#f'))tl.fromTo('#f',{{scaleX:0}},{{scaleX:{float(P.get("percent") or 0) / 100},duration:1*S,ease:'power2.out'}},t);tl.fromTo('#lb',{{y:20,opacity:0}},{{y:0,opacity:1,duration:.35*S,ease:E}},t+.25);""")
    if c == "checklist":
        rows = "".join(f'<div class="row" id="i{n}"><span class="tick"><svg viewBox="0 0 24 24"><path id="p{n}" pathLength="1000" d="M5 12.5l4.6 4.6L19 7.4"/></svg></span><span>{esc(i["text"])}</span></div>' for n, i in enumerate(P["items"]))
        ttl = f'<div class="tag" id="tag">{esc(P["title"])}</div>' if P.get("title") else ""
        return (f'<div class="zone mid"><div class="stack fit">{ttl}{rows}</div></div>',
                """if($('#tag'))tl.fromTo('#tag',{y:-20,opacity:0},{y:0,opacity:1,duration:.35*S,ease:E},0);
$$('.row').forEach((r,i)=>{const t=cue(i);tl.fromTo(r,{x:-70,opacity:0},{x:0,opacity:1,duration:.38*S,ease:E},t);tl.fromTo('#p'+i,{strokeDashoffset:1000},{strokeDashoffset:0,duration:.28*S,ease:'power2.out'},t+.24)});""")
    if c == "steps":
        rows = "".join(f'<div class="node" id="i{n}"><span class="dot">{n + 1}</span><span>{esc(i["text"])}</span></div>' for n, i in enumerate(P["items"]))
        ttl = f'<div class="tag" id="tag">{esc(P["title"])}</div>' if P.get("title") else ""
        return (f'<div class="zone mid"><div class="stack fit">{ttl}<div class="path"><i id="ln"></i>{rows}</div></div></div>',
                """const N=$$('.node'),L=N.length;if($('#tag'))tl.fromTo('#tag',{y:-20,opacity:0},{y:0,opacity:1,duration:.35*S,ease:E},0);
tl.set('#ln',{scaleY:0},0);N.forEach((n,i)=>{const t=cue(i);tl.fromTo(n,{opacity:.0,x:30},{opacity:1,x:0,duration:.35*S,ease:E},t);tl.fromTo(n.querySelector('.dot'),{scale:.4},{scale:1,duration:.35*S,ease:'back.out(2.4)'},t);if(i)tl.to('#ln',{scaleY:i/(L-1),duration:.3*S,ease:'power2.inOut'},Math.max(0,t-.12))});""")
    if c == "question":
        return (f'<div class="zone low"><div class="stack fit" id="in">{f"""<div class="tag">{esc(P["tag"])}</div>""" if P.get("tag") else ""}<div class="lead">{esc(P.get("lead"))}</div><div class="med">{esc(P.get("text"))}</div></div></div>',
                "tl.fromTo('#in',{y:28,opacity:0},{y:0,opacity:1,duration:.34*S,ease:E},0);")
    if c == "lower-third":
        r = P.get("side") == "right"
        return (f'<div class="lt {"r" if r else ""}" id="b"><b id="nm">{esc(P.get("name"))}</b><small id="rl">{esc(P.get("role"))}</small></div>',
                f"tl.fromTo('#b',{{x:{700 if r else -700},opacity:0}},{{x:0,opacity:1,duration:.5*S,ease:E}},.15);tl.fromTo(['#nm','#rl'],{{opacity:0}},{{opacity:1,duration:.3,stagger:.1}},.42);")
    if c == "labels":
        return (f'<div class="lb l" id="a"><small>{esc(P.get("left_small"))}</small><b>{esc(P.get("left"))}</b></div><div class="lb r" id="b"><small>{esc(P.get("right_small"))}</small><b>{esc(P.get("right"))}</b></div>',
                "if(P.enter!==false){tl.fromTo('#a',{x:-420,opacity:0},{x:0,opacity:1,duration:.45*S,ease:E},.2);tl.fromTo('#b',{x:420,opacity:0},{x:0,opacity:1,duration:.45*S,ease:E},.28);}")
    if c == "quote":
        ws = " ".join(f'<span class="qw">{esc(w)}</span>' for w in str(P.get("text", "")).split())
        by = f'<div class="sub" id="by">{esc(P["by"])}</div>' if P.get("by") else ""
        return (f'<div class="zone mid"><div class="stack panel fit"><div class="med">{ws}</div>{by}</div></div>',
                """tl.fromTo('.panel',{opacity:0,y:30},{opacity:1,y:0,duration:.35*S,ease:E},0);const q=$$('.qw'),sp=Math.min(.16,(D*.55)/q.length);tl.fromTo(q,{opacity:.22},{opacity:1,duration:.2,stagger:sp},.2);
if($('#by'))tl.fromTo('#by',{opacity:0},{opacity:1,duration:.3},.3+sp*q.length);""")
    if c == "photo":
        cap = f'<div class="pc">{esc(P["caption"])}</div>' if P.get("caption") else ""
        return (f'<div class="ph" id="ph"><img src="{esc(P.get("src"))}" alt=""/>{cap}</div>', "const t=cue(0);tl.fromTo('#ph',{opacity:0},{opacity:1,duration:.18},t);")
    if c == "compare":
        w = P.get("winner", "")
        side = lambda k: f'<div class="cp" id="{k[0]}"><b>{esc(P.get(k))}</b><small>{esc(P.get(k + "_note"))}</small></div>'
        return (f'<div class="zone mid"><div class="cmp fit">{side("left")}<div class="vs" id="vs">vs</div>{side("right")}</div></div>',
                f"tl.fromTo('#l',{{x:-160,opacity:0}},{{x:0,opacity:1,duration:.45*S,ease:E}},cue(0));tl.fromTo('#vs',{{scale:0}},{{scale:1,duration:.3*S,ease:'back.out(2)'}},cue(0)+.25);tl.fromTo('#r',{{x:160,opacity:0}},{{x:0,opacity:1,duration:.45*S,ease:E}},cue(1));"
                + (f"tl.to('#{w[0]}',{{backgroundColor:C.accent,color:C.dark,duration:.3}},Math.min(D-.5,cue(1)+.6));" if w in ("left", "right") else ""))
    if c == "bars":
        mx = max([float(i.get("value", 0)) for i in P["items"]] + [1e-6])
        rows = "".join(f'<div class="bar"><span class="bl">{esc(i.get("label", i.get("text")))}</span><span class="bt"><i id="b{n}" data-v="{float(i.get("value", 0)) / mx}"></i></span><span class="bv">{esc(i.get("value"))}{esc(P.get("suffix", ""))}</span></div>' for n, i in enumerate(P["items"]))
        ttl = f'<div class="sub" id="tt">{esc(P["title"])}</div>' if P.get("title") else ""
        return (f'<div class="zone mid"><div class="stack panel wide fit">{ttl}{rows}</div></div>',
                "tl.fromTo('.panel',{opacity:0,y:30},{opacity:1,y:0,duration:.35*S,ease:E},0);$$('.bar').forEach((b,i)=>{const t=cue(i),f=b.querySelector('i');tl.fromTo(f,{scaleX:0},{scaleX:+f.dataset.v,duration:.7*S,ease:'power3.out'},t);tl.fromTo(b.querySelector('.bv'),{opacity:0},{opacity:1,duration:.25},t+.4)});")
    if c == "end-card":
        img = f'<img class="logo" id="lg" src="{esc(P["src"])}" alt=""/>' if P.get("src") else ""
        txt = f'<div class="med" id="tx">{esc(P["text"])}</div>' if P.get("text") else ""
        return (('<div id="cover"></div>' if P.get("bg", True) else "") + f'<div class="zone mid full"><div class="stack fit">{img}{txt}</div></div>',
                "if($('#lg'))tl.fromTo('#lg',{scale:.86,opacity:0},{scale:1,opacity:1,duration:.6*S,ease:'back.out(1.6)'},.05);if($('#tx'))tl.fromTo('#tx',{y:20,opacity:0},{y:0,opacity:1,duration:.4*S,ease:E},.4);")
    if c in more.COMPONENTS: return more.body(c, P, st)
    raise VEError(f"Unknown motion graphic '{c}'. Available: {', '.join(COMPONENTS)}")


def css(st, W, H):
    k = W / 1080
    C, F, z = st["colors"], st["fonts"], st["zone"]
    fr = st.get("frame") or {"x": 0, "y": 0, "w": 1080, "h": round(H / k)}
    up = "uppercase" if st.get("caps") else "none"
    sh = "0 6px 22px rgba(0,0,0,.45)" if st.get("shadow", True) else "none"
    faces = "".join(f"@font-face{{font-family:'{n}';src:url('assets/{f}')}}" for n, f in FACES.items() if n in F.values())
    return f"""{faces}*{{margin:0;padding:0;box-sizing:border-box}}html,body{{width:{W}px;height:{H}px;overflow:hidden;background:transparent}}
#root{{position:relative;width:{W}px;height:{H}px;overflow:hidden}}#k{{}}
#s{{position:absolute;left:0;top:0;width:1080px;height:{round(H / k)}px;transform:scale({k});transform-origin:0 0;font-family:'{F["body"]}',sans-serif;color:{C["ink"]};--a:{C["accent"]};--d:{C["dark"]};--p:{C["panel"]};--r:{st.get("radius", 24)}px}}
.zone{{position:absolute;left:{z["x"]}px;top:{z["y"]}px;width:{z["w"]}px;height:{z["h"]}px;display:flex;justify-content:center;align-items:center;text-align:center}}
.zone.low{{align-items:flex-end}}.zone.full{{left:80px;top:200px;width:920px;height:{round(H / k) - 400}px}}
.stack{{display:flex;flex-direction:column;align-items:center;gap:18px;transform-origin:50% 100%}}.zone.mid .stack,.cmp{{transform-origin:50% 50%}}
.tag{{background:var(--a);color:var(--d);font:400 32px/1 '{F["body"]}';letter-spacing:.12em;padding:14px 26px;border-radius:calc(var(--r)*.6);text-transform:uppercase;white-space:nowrap}}
.big,.huge,.med,.lead,.sub{{font-weight:400;text-wrap:balance;text-shadow:{sh}}}
.big{{font:400 {st.get("big", 104)}px/1.04 '{F["display"]}';text-transform:{up};letter-spacing:{st.get("tracking", "-.01em")}}}.sfx{{font-size:.36em;margin-left:.25em}}.huge{{white-space:nowrap;font:400 190px/1 '{F["display"]}';font-variant-numeric:tabular-nums}}
.med{{font:400 {st.get('med', 62)}px/1.14 '{F["display"]}'}}.lead{{font:400 {st.get('lead', 40)}px/1.2 '{F["body"]}';opacity:.86}}.sub{{font:400 42px/1.25 '{F["body"]}'}}.acc{{color:var(--a)}}.one{{white-space:nowrap}}
.rule{{height:12px;width:100%;background:var(--a);border-radius:6px;transform-origin:0 50%}}
.panel{{background:var(--p);padding:44px 54px;border-radius:var(--r);text-shadow:none}}.panel *{{text-shadow:none}}.wide{{width:900px;align-items:stretch}}
.track{{width:620px;height:26px;border-radius:13px;background:rgba(128,128,128,.35);overflow:hidden}}.fill{{height:100%;background:var(--a);transform-origin:0 50%}}
.row{{width:760px;display:flex;align-items:center;gap:26px;background:var(--p);border-radius:var(--r);padding:22px 30px;font:400 46px/1.15 '{F["body"]}';text-align:left}}
.tick{{flex:none;width:58px;height:58px;border-radius:50%;background:var(--a);display:grid;place-items:center}}.tick svg{{width:40px}}.tick path{{fill:none;stroke:var(--d);stroke-width:3.4;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:1000}}
.path{{position:relative;display:flex;flex-direction:column;gap:34px;background:var(--p);border-radius:var(--r);padding:40px 60px 40px 44px}}#ln{{position:absolute;left:77px;top:76px;bottom:76px;width:8px;background:var(--a);transform-origin:50% 0}}
.node{{position:relative;display:flex;align-items:center;gap:30px;font:400 48px/1.1 '{F["body"]}';text-align:left}}.dot{{flex:none;width:74px;height:74px;border-radius:50%;background:var(--a);color:var(--d);display:grid;place-items:center;font:400 36px '{F["display"]}'}}
.lt{{position:absolute;left:{fr["x"] + 40}px;top:{st.get("name_y", 1180)}px;background:var(--p);border-left:14px solid var(--a);padding:22px 40px 24px 30px;border-radius:0 var(--r) var(--r) 0}}.lt.r{{left:auto;right:{fr["x"] + 40}px;border-left:0;border-right:14px solid var(--a);border-radius:var(--r) 0 0 var(--r);text-align:right}}.lt b{{display:block;font:400 54px/1.1 '{F["display"]}'}}.lt small{{font:400 34px/1.3 '{F["body"]}';color:var(--a)}}
.lb{{position:absolute;top:{st.get("name_y", 1180)}px;background:var(--p);border:4px solid var(--a);border-radius:calc(var(--r)*.8);padding:12px 26px 14px;text-transform:uppercase}}.lb.l{{left:{fr["x"] + 24}px}}.lb.r{{right:{fr["x"] + 24}px;text-align:right}}.lb small{{display:block;font:400 24px/1.3 '{F["body"]}';letter-spacing:.14em;color:var(--a)}}.lb b{{font:400 40px/1.05 '{F["display"]}'}}
.ph{{position:absolute;left:{fr["x"]}px;top:{fr["y"]}px;width:{fr["w"]}px;height:{fr["h"]}px;background:{st.get("photo_bg", "#000")};display:flex;align-items:center;justify-content:center;border-radius:{fr.get("radius", 0)}px;overflow:hidden}}.ph img{{width:100%;height:100%;object-fit:contain}}.pc{{position:absolute;bottom:40px;background:var(--p);padding:14px 28px;border-radius:var(--r);font:400 40px '{F["body"]}'}}
.cmp{{display:flex;align-items:center}}.cp{{width:400px;min-height:300px;background:var(--p);border-radius:var(--r);padding:40px 26px;display:flex;flex-direction:column;justify-content:center;gap:18px}}.cp b{{font:400 52px/1.1 '{F["display"]}'}}.cp small{{font:400 36px/1.2 '{F["body"]}';opacity:.85}}.vs{{z-index:2;flex:none;width:104px;height:104px;margin:0 -26px;border-radius:50%;background:var(--a);color:var(--d);display:grid;place-items:center;font:400 40px '{F["display"]}'}}
.bar{{display:grid;grid-template-columns:250px 1fr 120px;gap:22px;align-items:center;font:400 38px/1.15 '{F["body"]}';text-align:left}}.bt{{height:56px;background:rgba(128,128,128,.25);border-radius:12px;overflow:hidden}}.bt i{{display:block;height:100%;background:var(--a);transform-origin:0 50%}}.bv{{text-align:right;font-variant-numeric:tabular-nums}}
.logo{{width:620px;max-height:900px;object-fit:contain}}#cover{{position:absolute;inset:0;background:{C["bg"]}}}
.scrim{{position:absolute;left:-60px;right:-60px;top:{z["y"] - 160}px;height:{z["h"] + 300}px;background:radial-gradient(ellipse 60% 50% at 50% 55%,rgba(0,0,0,{st.get("scrim", 0.5)}),transparent)}}""" + more.css(st)


def compose(comp, props, style, W, H, dur, bg="", only=None):
    st = style
    if comp in more.TALL | {"checklist", "steps", "bars", "stat", "compare"} and st["zone"]["h"] < 480 and st.get("frame"):      # too shallow a header: use the top of the picture
        f = st["frame"]; st = {**st, "zone": {"x": f["x"] + 40, "y": f["y"] + 40, "w": f["w"] - 80, "h": round(f["h"] * 0.52)}}
    if (props or {}).get("_card"):                    # a screen of its own: use the middle of it
        st = {**st, "zone": {"x": 70, "y": 520, "w": 940, "h": 880}}
    P = dict(props or {})
    if "items" in P:
        P["items"] = [i if isinstance(i, dict) else {"text": i} for i in P["items"]]
    markup, js = body(comp, P, st)
    n = len(P.get("items", [])) or 2
    cues = P.get("_cues") or []
    data = {k: v for k, v in P.items() if k not in ("_cues", "_card")}
    return f"""<!doctype html><html><head><meta charset="utf-8"><script src="assets/gsap.min.js"></script><style>{css(st, W, H)}</style></head>
<body><div id="root" data-composition-id="main" data-start="0" data-duration="{only or dur:.4f}" data-width="{W}" data-height="{H}">{bg}<div id="s">{markup}</div></div>
<script>window.__timelines=window.__timelines||{{}};const $=q=>document.querySelector(q),$$=q=>[...document.querySelectorAll(q)];
const D={dur:.4f},P={json.dumps(data, ensure_ascii=False).replace("</", "<" + chr(92) + "/")},S={st.get("speed", 1)},E={json.dumps(st.get("ease", "power3.out"))},C={json.dumps(st["colors"])},Q={json.dumps(cues)};
const cue=i=>{{const v=Q[i];return v==null?Math.min(.15+i*Math.min(.55,(D*.6)/{n}),Math.max(0,D-.5)):Math.max(0,Math.min(v,D-.3))}};
document.fonts.ready.then(async()=>{{await Promise.all([...new Set({json.dumps(list(st["fonts"].values()))})].map(f=>document.fonts.load("40px '"+f+"'")));await Promise.all([...document.images].map(i=>i.decode().catch(()=>0)));
$$('.fit').forEach(f=>{{const z=f.closest('.zone'),r=Math.min(1,z.clientWidth/f.scrollWidth,z.clientHeight/f.scrollHeight);if(r<1){{const w=document.createElement('div');f.parentNode.insertBefore(w,f);w.appendChild(f);w.style.zoom=r}}}});
const tl=gsap.timeline({{paused:true}});{js}tl.set({{}},{{}},D);window.__timelines["main"]=tl;tl.seek(0)}});</script></body></html>"""


def write_project(folder, comp, props, style, W, H, dur, fps, bg="", root=None, only=None):
    """Write a HyperFrames project for one graphic. Files named in props are copied in, so nothing points outside."""
    folder = pathlib.Path(folder); a = folder / "assets"
    a.mkdir(parents=True, exist_ok=True)
    shutil.copy(SKILL / "vendor/gsap.min.js", a)
    for n in set(style["fonts"].values()):
        shutil.copy(FONTS / FACES[n], a)
    props = dict(props or {})
    if props.get("src"):
        f = asset(props["src"], root)
        shutil.copy(f, a / ("media" + f.suffix.lower())); props["src"] = "assets/media" + f.suffix.lower()
    (folder / "index.html").write_text(compose(comp, props, style, W, H, dur, bg, only), encoding="utf-8")
    (folder / "hyperframes.json").write_text(json.dumps({"$schema": "https://hyperframes.heygen.com/schema/hyperframes.json", "paths": {"assets": "assets"}}), encoding="utf-8")
    (folder / "meta.json").write_text(json.dumps({"id": folder.name, "name": folder.name}), encoding="utf-8")
    return folder


def asset(src, root):
    p = pathlib.Path(src)
    for c in ([p] if p.is_absolute() else [pathlib.Path(root) / p, pathlib.Path(root) / "B-roll" / p, pathlib.Path(root) / "references" / p] if root else [p]):
        if c.is_file():
            return c
    raise VEError(f"File not found: {src}")
