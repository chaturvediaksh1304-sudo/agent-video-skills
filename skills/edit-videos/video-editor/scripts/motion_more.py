"""More motion graphics. Same contract as motion.py: body(...) returns (html, js), cue(i) gives item times."""
import html

e = lambda x: html.escape(str(x if x is not None else ""), quote=True)

COMPONENTS = {
    "kinetic": ("Kinetic lines", "A sentence that deserves the whole screen's energy", "Each line slams in from the other side, sizes alternate",
                {"items": ["You don't", "need more time", "you need", "a better spot"]}),
    "highlight": ("Marker highlight", "One phrase inside a sentence matters most", "Sentence rises, a marker sweeps across the key phrase",
                  {"before": "The best place to study is", "mark": "where the plants are", "after": "", "on": ""}),
    "callout": ("Point at it", "Something in the picture needs pointing out", "A ring draws around the spot, a line runs to the label", {"text": "The test chamber", "x": 45, "y": 52, "on": ""}),
    "chat": ("Chat bubbles", "A back-and-forth, a question people text you", "Bubbles pop up one after another, left then right",
             {"items": ["Where do you study?", "Biosciences. Always.", "Why there?", "Plants and fish!"]}),
    "poll": ("Poll", "Two sides, votes, who won", "Bars push against each other, percentages count up", {"title": "Who gets lost on campus?", "left": "Student", "right": "President", "left_value": 38}),
    "ring": ("Percent ring", "A share or a score", "Ring draws round while the number counts", {"value": 72, "suffix": "%", "label": "study better in groups", "on": ""}),
    "trend": ("Trend line", "Something going up or down over time", "Line draws itself, the last point lands with its value",
              {"title": "Applications", "items": [{"label": "2023", "value": 40}, {"label": "2024", "value": 55}, {"label": "2025", "value": 52}, {"label": "2026", "value": 90}]}),
    "timeline": ("Date timeline", "History or a schedule. Write items as date: event", "Dates light up in order along a line",
                 {"title": "How we got here", "items": ["1920: SGA is founded", "1998: First research lab", "2026: You join"]}),
    "countdown": ("Countdown", "Before a reveal, a race or a start", "Numbers punch in once a second, a ring empties", {"start": 3, "end_text": "Go!"}),
    "search": ("Search bar", "The question your viewer is really asking", "Types itself, then the answer drops in", {"text": "best study spots at CMU", "answer": "Ask a student"}),
    "place": ("Place pin", "Say where you are", "Pin drops and bounces, the name slides out", {"name": "Park Library", "detail": "Central Michigan University"}),
    "ticker": ("Running strip", "News, dates or a chant that keeps moving", "Text runs across the screen without stopping", {"text": "Fire Up Chips", "detail": ""}),
}
CARDS = {"kinetic", "highlight", "chat", "poll", "ring", "trend", "timeline", "countdown", "search"}
TALL = {"chat", "poll", "ring", "trend", "timeline", "countdown"}
LISTS = {"kinetic", "chat", "timeline"}
FULL = {"ticker", "countdown"}


def settle_extra(c, P):
    return {"search": 0.045 * len(str(P.get("text", ""))) + 0.6, "ring": 0.5, "poll": 0.5, "trend": 0.9, "callout": 0.5, "highlight": 0.4}.get(c, 0)


def body(c, P, st):
    I = [i["text"] if "text" in i else i for i in P.get("items", [])]
    fr = st.get("frame") or {"x": 0, "y": 0, "w": 1080, "h": 1920}
    ttl = f'<div class="tag" id="tag">{e(P["title"])}</div>' if P.get("title") else ""
    TT = "if($('#tag'))tl.fromTo('#tag',{y:-20,opacity:0},{y:0,opacity:1,duration:.35*S,ease:E},0);"
    zone = lambda x, k="mid": f'<div class="zone {k}"><div class="stack fit">{x}</div></div>'
    if c == "kinetic":
        return zone("".join(f'<div class="big one kn{" acc" if n % 2 else ""}" style="font-size:{(1.0 if n % 2 else .72) * st.get("big", 104) * 1.12:.0f}px">{e(t)}</div>' for n, t in enumerate(I)), "low"), \
            "$$('.kn').forEach((k,i)=>tl.fromTo(k,{x:i%2?340:-340,opacity:0,skewX:i%2?-14:14},{x:0,opacity:1,skewX:0,duration:.42*S,ease:'power4.out'},cue(i)));"
    if c == "highlight":
        return zone(f'<div class="med hs" id="h">{e(P.get("before"))} <span class="mk"><i id="m"></i><b id="mt">{e(P.get("mark"))}</b></span> {e(P.get("after"))}</div>', "low"), \
            "tl.fromTo('#h',{y:40,opacity:0},{y:0,opacity:1,duration:.4*S,ease:E},0);const t=Math.max(.45,cue(0)+(Q[0]==null?.5:0));tl.fromTo('#m',{scaleX:0},{scaleX:1,duration:.5*S,ease:'power2.inOut'},t);tl.fromTo('#mt',{color:C.ink},{color:C.dark,duration:.3*S},t+.12);"
    if c == "callout":
        x, y = fr["x"] + fr["w"] * float(P.get("x", 50)) / 100, fr["y"] + fr["h"] * float(P.get("y", 50)) / 100
        up = float(P.get("y", 50)) > 45; ly = y - 270 if up else y + 270; lx = min(max(x, fr["x"] + 270), fr["x"] + fr["w"] - 270); a, b = (y - 92, ly + 44) if up else (y + 92, ly - 44)
        return f'<svg class="cs" viewBox="0 0 1080 1920"><circle id="c" pathLength="1000" cx="{x:.0f}" cy="{y:.0f}" r="88" transform="rotate(-90 {x:.0f} {y:.0f})"/><path id="p" pathLength="1000" d="M{x:.0f} {a:.0f}L{lx:.0f} {b:.0f}"/></svg><div class="cl" style="left:{lx:.0f}px;top:{ly:.0f}px"><div class="tag co" id="l">{e(P.get("text"))}</div></div>', \
            "const t=cue(0);tl.fromTo('#c',{strokeDashoffset:1000},{strokeDashoffset:0,duration:.5*S,ease:'power2.inOut'},t);tl.fromTo('#p',{strokeDashoffset:1000},{strokeDashoffset:0,duration:.28*S,ease:'none'},t+.4*S);tl.fromTo('#l',{scale:.5,opacity:0},{scale:1,opacity:1,duration:.32*S,ease:'back.out(2)'},t+.62*S);tl.set('.cs',{opacity:0},0);tl.set('.cs',{opacity:1},t);"
    if c == "chat":
        return zone('<div class="ct">' + "".join(f'<div class="bu {"me" if n % 2 else ""}">{e(t)}</div>' for n, t in enumerate(I)) + "</div>"), \
            "$$('.bu').forEach((b,i)=>tl.fromTo(b,{scale:.4,opacity:0,y:30},{scale:1,opacity:1,y:0,duration:.36*S,ease:'back.out(1.7)'},cue(i)));"
    if c == "poll":
        v = min(100, max(0, float(P.get("left_value", 50))))
        side = lambda k, n, val: f'<div class="ps {k}"><b>{e(n)}</b><span><span class="pn" data-v="{val:.0f}">{val:.0f}</span>%</span></div>'
        return zone(f'<div class="panel wide pl">{f"""<div class="sub">{e(P["title"])}</div>""" if P.get("title") else ""}<div class="pr">{side("l", P.get("left"), v)}{side("r", P.get("right"), 100 - v)}</div><div class="pb"><i id="a"></i><i id="b"></i></div></div>'), \
            f"tl.fromTo('.panel',{{y:40,opacity:0}},{{y:0,opacity:1,duration:.35*S,ease:E}},0);tl.fromTo('#a',{{scaleX:.5}},{{scaleX:{v / 100},duration:1.1*S,ease:'elastic.out(1,.6)'}},.4);tl.fromTo('#b',{{scaleX:.5}},{{scaleX:{1 - v / 100},duration:1.1*S,ease:'elastic.out(1,.6)'}},.4);$$('.pn').forEach(n=>{{const o={{v:50}},f=()=>n.textContent=Math.round(o.v);tl.fromTo(o,{{v:50}},{{v:+n.dataset.v,duration:.9*S,ease:'power2.out',onUpdate:f}},.4);f()}});"
    if c == "ring":
        v = float(P.get("value", 0)); share = min(1, v / 100)
        return zone(f'<div class="panel rg"><svg viewBox="0 0 400 400"><circle cx="200" cy="200" r="165"/><circle id="r" pathLength="1000" cx="200" cy="200" r="165" transform="rotate(-90 200 200)"/></svg><div class="rn"><span id="n">0</span>{e(P.get("suffix"))}</div><div class="sub">{e(P.get("label"))}</div></div>'), \
            f"const t=cue(0),o={{v:0}},f=()=>$('#n').textContent=Math.round(o.v);tl.fromTo('.panel',{{y:40,opacity:0}},{{y:0,opacity:1,duration:.35*S,ease:E}},Math.max(0,t-.2));tl.fromTo('#r',{{strokeDashoffset:1000}},{{strokeDashoffset:{1000 * (1 - share):.0f},duration:1.2*S,ease:'power2.out'}},t);tl.fromTo(o,{{v:0}},{{v:{v},duration:1.2*S,ease:'power2.out',onUpdate:f}},t);f();"
    if c == "trend":
        V = [(i.get("label", ""), float(i.get("value", 0))) for i in P["items"]]; lo, hi = min(v for _, v in V), max(v for _, v in V); n = len(V)
        pt = [(60 + 680 * k / max(1, n - 1), 330 - 250 * ((v - lo) / (hi - lo) if hi > lo else .5)) for k, (_, v) in enumerate(V)]
        d = "M" + "L".join(f"{x:.0f} {y:.0f}" for x, y in pt); val = V[-1][1]; val = int(val) if val == int(val) else val; first, last = V[0][0], V[-1][0]
        return zone(f'{ttl}<div class="panel"><svg class="tr" viewBox="0 0 800 420"><path class="gr" d="M60 350H740"/><path id="p" pathLength="1000" d="{d}"/><circle id="d" cx="{pt[-1][0]:.0f}" cy="{pt[-1][1]:.0f}" r="17"/><text x="60" y="400">{e(first)}</text><text x="740" y="400" text-anchor="end">{e(last)}</text><text id="v" class="tv" x="{pt[-1][0] - 34:.0f}" y="{max(58, pt[-1][1] - 26):.0f}" text-anchor="end">{e(val)}{e(P.get("suffix", ""))}</text></svg></div>'), \
            TT + "tl.fromTo('.panel',{y:40,opacity:0},{y:0,opacity:1,duration:.35*S,ease:E},.05);tl.fromTo('#p',{strokeDashoffset:1000},{strokeDashoffset:0,duration:1.2*S,ease:'power2.inOut'},.4);tl.fromTo('#d',{scale:0,transformOrigin:'50% 50%'},{scale:1,duration:.3*S,ease:'back.out(3)'},.4+1.1*S);tl.fromTo('#v',{opacity:0},{opacity:1,duration:.25},.4+1.15*S);"
    if c == "timeline":
        sp = [(t.split(":", 1) + [""])[:2] if ":" in t else ["", t] for t in I]
        return zone(ttl + '<div class="panel tm"><u id="ln"></u>' + "".join(f'<div class="tw"><i></i><div><b>{e(a.strip())}</b><span>{e(b.strip())}</span></div></div>' for a, b in sp) + "</div>"), \
            TT + "const N=$$('.tw'),L=N.length;tl.fromTo('.tm',{opacity:0,y:30},{opacity:1,y:0,duration:.35*S,ease:E},0);tl.set('#ln',{scaleY:0},0);N.forEach((n,i)=>{const t=cue(i)+.15;tl.fromTo(n.querySelector('i'),{scale:0},{scale:1,duration:.32*S,ease:'back.out(3)'},t);tl.fromTo(n.querySelector('div'),{x:40,opacity:0},{x:0,opacity:1,duration:.35*S,ease:E},t);if(i)tl.to('#ln',{scaleY:i/(L-1),duration:.3*S},Math.max(0,t-.14))});"
    if c == "countdown":
        n = max(1, min(10, int(float(P.get("start", 3))))); seq = [str(k) for k in range(n, 0, -1)] + ([str(P["end_text"])] if P.get("end_text") else [])
        return zone('<div class="cd"><svg viewBox="0 0 400 400"><circle cx="200" cy="200" r="180"/><circle id="r" pathLength="1000" cx="200" cy="200" r="180" transform="rotate(-90 200 200)"/></svg>' + "".join(f'<b class="cn" style="font-size:{210 if len(s) < 3 else 120}px">{e(s)}</b>' for s in seq) + "</div>"), \
            f"const N=$$('.cn'),st=D/N.length;N.forEach((b,i)=>{{tl.fromTo(b,{{scale:1.9,opacity:0}},{{scale:1,opacity:1,duration:Math.min(.24,st*.3),ease:'power3.out'}},i*st);if(i<N.length-1)tl.to(b,{{opacity:0,scale:.7,duration:Math.min(.14,st*.2)}},(i+1)*st-Math.min(.14,st*.2))}});tl.fromTo('#r',{{strokeDashoffset:0}},{{strokeDashoffset:1000,duration:D*{n}/N.length,ease:'none'}},0);"
    if c == "search":
        ch = "".join(f'<span class="sc">{"&nbsp;" if x == " " else e(x)}</span>' for x in str(P.get("text", "")))
        an = f'<div class="tag sa" id="an">{e(P["answer"])}</div>' if P.get("answer") else ""
        return zone(f'<div class="sb" id="sb"><svg viewBox="0 0 24 24"><circle cx="10.500" cy="10.500" r="6.500"/><path d="M15.500 15.500L21 21"/></svg><div class="st">{ch}<u id="ca"></u></div></div>{an}'), \
            "tl.fromTo('#sb',P.instant?{scaleX:.96,opacity:1}:{scaleX:.3,opacity:0},{scaleX:1,opacity:1,duration:.35*S,ease:E},0);const c=$$('.sc');tl.set(c,{display:'none'},0);tl.set(c,{display:'inline',stagger:.045},.4);const t=.4+c.length*.045;tl.set('#ca',{opacity:0},t+.15);if($('#an'))tl.fromTo('#an',{y:-30,opacity:0},{y:0,opacity:1,duration:.35*S,ease:'back.out(1.8)'},t+.25);"
    if c == "place":
        return f'<div class="lt pc2" id="b"><svg id="pin" viewBox="0 0 24 24"><path d="M12 22s7-7.200 7-12.500A7 7 0 0 0 5 9.500C5 14.800 12 22 12 22z"/><circle cx="12" cy="9.500" r="2.600"/></svg><div id="tx"><b>{e(P.get("name"))}</b><small>{e(P.get("detail"))}</small></div></div>', \
            "tl.fromTo('#b',{opacity:0},{opacity:1,duration:.2},.1);tl.fromTo('#pin',{y:-160,opacity:0},{y:0,opacity:1,duration:.7*S,ease:'bounce.out'},.1);tl.fromTo('#tx',{x:-40,opacity:0},{x:0,opacity:1,duration:.4*S,ease:E},.1+.5*S);"
    if c == "ticker":
        one = f'<span>{e(P.get("text"))}</span><i></i>' + (f'<span>{e(P["detail"])}</span><i></i>' if P.get("detail") else "")
        return f'<div class="tk" style="top:{st.get("name_y", 1180) + 10}px"><div id="t">{one * 12}</div></div>', "tl.fromTo('.tk',{scaleY:0},{scaleY:1,duration:.25*S,ease:E},0);tl.fromTo('#t',{x:0},{x:-190*D,duration:D,ease:'none'},0);"


def css(st):
    F = st["fonts"]
    return f""".hs{{line-height:1.32;max-width:900px}}.mk{{position:relative;display:inline-block;padding:0 14px;white-space:nowrap}}.mk i{{position:absolute;inset:8% 0 4%;background:var(--a);border-radius:6px;transform-origin:0 50%}}.mk b{{position:relative;font-weight:400;text-shadow:none}}
.cs{{position:absolute;left:0;top:0;width:1080px;height:1920px}}.cs *{{fill:none;stroke:var(--a);stroke-width:9;stroke-dasharray:1000;stroke-linecap:round}}.cl{{position:absolute;width:0;height:0;display:flex;align-items:center;justify-content:center}}.co{{text-transform:none;letter-spacing:0;font-size:42px;padding:20px 32px;flex:none}}
.ct{{width:820px;display:flex;flex-direction:column;gap:20px}}.bu{{align-self:flex-start;max-width:680px;background:var(--p);padding:24px 36px;border-radius:44px 44px 44px 8px;font:400 46px/1.2 '{F["body"]}';text-align:left;transform-origin:0 100%}}.bu.me{{align-self:flex-end;background:var(--a);color:var(--d);border-radius:44px 44px 8px 44px;transform-origin:100% 100%}}
.pl{{display:flex;flex-direction:column;gap:26px;text-align:center}}.pr{{display:flex;justify-content:space-between}}.ps{{display:flex;flex-direction:column;text-align:left;font:400 66px/1.1 '{F["display"]}';font-variant-numeric:tabular-nums}}.ps b{{font:400 36px/1.3 '{F["body"]}'}}.ps.r{{text-align:right}}.ps.l>span{{color:var(--a)}}.pb{{position:relative;height:66px;border-radius:33px;overflow:hidden;background:var(--p)}}.pb i{{position:absolute;inset:0;background:var(--a);transform-origin:0 50%}}.pb #b{{background:{st["colors"]["ink"]};transform-origin:100% 50%}}
.rg{{position:relative;display:flex;flex-direction:column;align-items:center;gap:22px;max-width:760px}}.rg svg,.cd svg{{width:380px;height:380px}}.rg circle,.cd circle{{fill:none;stroke:rgba(128,128,128,.32);stroke-width:36}}.rg #r,.cd #r{{stroke:var(--a);stroke-dasharray:1000;stroke-linecap:butt}}.rn{{position:absolute;top:44px;height:380px;display:flex;align-items:center;font:400 112px/1 '{F["display"]}';font-variant-numeric:tabular-nums}}
.tr{{width:760px}}.tr path{{fill:none;stroke:var(--a);stroke-width:14;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:1000}}.tr .gr{{stroke:rgba(128,128,128,.45);stroke-width:4;stroke-dasharray:none}}.tr circle{{fill:var(--a)}}.tr text{{fill:currentColor;font:400 34px '{F["body"]}'}}.tr .tv{{font:400 76px '{F["display"]}'}}
.tm{{position:relative;display:flex;flex-direction:column;gap:36px;text-align:left;min-width:640px}}.tm u{{position:absolute;left:70px;top:78px;bottom:96px;width:8px;background:var(--a);transform-origin:50% 0}}.tw{{position:relative;display:flex;gap:34px;align-items:flex-start}}.tw i{{flex:none;width:40px;height:40px;margin-top:12px;border-radius:50%;background:var(--a);border:9px solid var(--p);box-shadow:0 0 0 4px var(--a)}}.tw b{{display:block;font:400 52px/1.15 '{F["display"]}';color:var(--a)}}.tw span{{font:400 42px/1.2 '{F["body"]}'}}
.cd{{position:relative;width:440px;height:440px;display:grid;place-items:center;background:var(--p);border-radius:50%}}.cd svg{{position:absolute;width:420px;height:420px}}.cd circle{{stroke-width:22}}.cn{{position:absolute;font:400 210px/1 '{F["display"]}'}}
.sb{{width:900px;display:flex;align-items:center;gap:24px;background:#fff;color:#1c1f23;border-radius:60px;padding:30px 42px;box-shadow:0 12px 34px rgba(0,0,0,.3)}}.sb svg{{flex:none;width:56px;fill:none;stroke:#5b636b;stroke-width:2.6;stroke-linecap:round}}.st{{height:62px;display:flex;align-items:center;font:400 44px/1.3 '{F["body"]}';white-space:nowrap}}.st u{{width:4px;height:52px;background:#1c1f23;margin-left:4px}}.sa{{text-transform:none;letter-spacing:0;font-size:46px;padding:22px 38px}}
.pc2{{display:flex;align-items:center;gap:22px;border-left:0;border-radius:var(--r)}}.pc2 svg{{width:92px;fill:var(--a)}}.pc2 circle{{fill:var(--p)}}.tk{{position:absolute;left:0;width:1080px;height:104px;background:var(--a);color:var(--d);overflow:hidden}}.tk div{{display:flex;align-items:center;gap:36px;height:100%;width:max-content;font:400 52px/1 '{F["display"]}';text-transform:uppercase;white-space:nowrap}}.tk i{{width:16px;height:16px;border-radius:50%;background:var(--d)}}"""
