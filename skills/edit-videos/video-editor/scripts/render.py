"""Step 4: every beat is its own cached clip. A change re-renders only the beats it touches; FFmpeg joins them."""
import concurrent.futures as cf, pathlib, shutil, tempfile, wave
import numpy as np
from common import *
import motion, storyboard

ENGINE = 11            # raise when the look of rendered output changes, so old caches are ignored

# everything is layered in RGB and converted once, so brand colours are identical in every beat
FINAL = "scale=out_chroma_loc=left:out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv"


def out_size(proj, draft=False):
    W, H = proj.meta().get("size") or proj.style()["size"]
    if draft:
        k = 540 / min(W, H); W, H = round(W * k / 2) * 2, round(H * k / 2) * 2
    return W, H


# ------------------------------------------------------------------ captions
def _font(name, px):
    from PIL import ImageFont
    return ImageFont.truetype(str(FONTS / motion.FACES[name]), px)


def caption_groups(words, cap, width):
    merged = []
    for w in words:                              # "self" "-administer" -> "self-administer"
        if merged and w["w"].startswith("-"):
            merged[-1] = {**merged[-1], "w": merged[-1]["w"] + w["w"], "e": w["e"]}
        else:
            merged.append(dict(w))
    f = _font(cap["font"], 100)
    tx = (lambda s: s.upper()) if cap.get("case") == "upper" else (lambda s: s)
    fits = lambda g: f.getlength(tx(" ".join(x["w"] for x in g))) * cap["size"] / 100 <= width
    out, cur = [], []
    for i, w in enumerate(merged):
        cur.append(w)
        nxt = merged[i + 1] if i + 1 < len(merged) else None
        stop = w["w"][-1:] in ".?!," and w["w"].lower() not in storyboard.ABBR
        if nxt is None or len(cur) >= cap.get("max_words", 3) or stop or nxt["s"] - w["e"] > 0.4 or not fits(cur + [nxt]):
            out.append(cur); cur = []
    return out, tx, f


def ass_file(words, st, W, H, dur, path):
    cap = st["captions"]
    k = W / 1080
    col = lambda h: f"&H00{h[5:7]}{h[3:5]}{h[1:3]}&"
    width = cap.get("width", 920)
    groups, tx, f = caption_groups(words, cap, width)
    asc, desc = f.getmetrics()
    fs = cap["size"] * k * (asc + desc) / 100          # libass sizes by line height, CSS by em
    box = cap.get("box")
    bs, ol, oc = (3, cap.get("pad", 16) * k, col(box)) if box else (1, cap.get("outline", 7) * k, col(cap.get("outline_color", "#1B1B1F")))
    L = [f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n"
         "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
         f"Style: Cap,{cap['font']},{fs:.1f},{col(cap['color'])},{col(cap['color'])},{oc},&H8C000000&,0,0,0,0,100,100,{cap.get('spacing', 0) * k},0,{bs},{ol:.1f},{0 if box else cap.get('shadow', 3) * k:.1f},5,0,0,0,1\n\n"
         "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"]
    ts = lambda t: f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"
    clean = lambda s: tx(s).replace("\\", "").replace("{", "(").replace("}", ")")
    pos = f"\\pos({W / 2:.0f},{cap['y'] * k:.0f})"
    hl = cap.get("active") if cap.get("mode", "word") == "word" else None
    for gi, g in enumerate(groups):
        end = min(g[-1]["e"] + 0.45, groups[gi + 1][0]["s"] if gi + 1 < len(groups) else dur)
        wide = f.getlength(clean(" ".join(x["w"] for x in g))) * cap["size"] / 100
        shrink = f"\\fs{fs * width / wide:.1f}" if wide > width else ""
        steps = range(len(g)) if hl else [0]
        for wi in steps:
            a = g[wi]["s"]; b = g[wi + 1]["s"] if hl and wi + 1 < len(g) else end
            if b - a < 0.02: continue
            txt = " ".join((f"{{\\c{col(hl) if n == wi else col(cap['color'])}}}" if hl else "") + clean(x["w"]) for n, x in enumerate(g))
            pop = "\\fscx86\\fscy86\\t(0,110,\\fscx100\\fscy100)" if wi == 0 and cap.get("pop", True) else ""
            L.append(f"Dialogue: 0,{ts(a)},{ts(b)},Cap,,0,0,0,,{{{pos}{shrink}{pop}}}{txt}\n")
    pathlib.Path(path).write_text("".join(L), encoding="utf-8")


# ------------------------------------------------------------------ picture
def frame_box(st, W, H):
    k = W / 1080
    f = st.get("frame")
    if not f: return 0, 0, W, H, 0, 0
    e = lambda v: int(round(v * k / 2)) * 2
    return e(f["x"]), e(f["y"]), e(f["w"]), e(f["h"]), f.get("radius", 0) * k, f.get("border", 0) * k


def frame_png(proj, st, W, H):
    """Background colour with a rounded window, plus the border: laid over the footage."""
    x, y, w, h, r, b = frame_box(st, W, H)
    if not r and not b: return None
    C = st["colors"]; p = proj.work / "cache" / f"frame-{sha([st.get('frame'), C, W, H])}.png"
    if not p.exists():
        from PIL import Image, ImageDraw
        p.parent.mkdir(parents=True, exist_ok=True); S = 3
        hole = Image.new("L", (W * S, H * S), 255); ImageDraw.Draw(hole).rounded_rectangle([x * S, y * S, (x + w) * S - 1, (y + h) * S - 1], r * S, fill=0)
        im = Image.new("RGBA", (W, H), C["bg"]); im.putalpha(hole.resize((W, H), Image.LANCZOS))
        if b:
            ring = Image.new("L", (W * S, H * S), 0); d = ImageDraw.Draw(ring); o = b * S / 2
            d.rounded_rectangle([x * S - o, y * S - o, (x + w) * S + o, (y + h) * S + o], r * S + o, outline=255, width=int(b * S))
            im = Image.composite(Image.new("RGBA", (W, H), C["accent"]), im, ring.resize((W, H), Image.LANCZOS))
        im.save(p)
    return p


def fit_filter(w, h, fx, fy, zoom=1.0, contain=False, bg="black"):
    if contain:
        return f"scale={w}:{h}:force_original_aspect_ratio=decrease:flags=lanczos,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color={bg}"
    zw, zh = round(w * zoom / 2) * 2, round(h * zoom / 2) * 2
    return f"scale={zw}:{zh}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h}:(iw-{w})*{fx:.4f}:(ih-{h})*{fy:.4f}"


def focus_of(proj, beat):
    fx = beat.get("focus")
    if fx is None: fx = proj.meta().get("settings", {}).get("focus", {}).get(beat["id"], 0.5)
    return min(1, max(0, float(fx)))


def graph(proj, r, st, W, H, fps, overlay, ass, n=None, only_frame=None):
    """ffmpeg inputs + filter for one beat (or for one frame of it, used for stills)."""
    b, C = r["beat"], st["colors"]
    x, y, w, h, rad, bor = frame_box(st, W, H)
    n = n or r["n"]
    hexc = C["bg"].replace("#", "0x")
    inp, fc, src = [], [], proj.meta()["sources"]
    fy = float(b.get("focus_y", st.get("focus_y", 0.42)))
    br = b.get("broll")
    segs = r["segs"]
    if only_frame is not None and segs:
        k = only_frame
        for a, m in segs:
            if k < m: segs = [[a + k, 1]]; break
            k -= m
        else: segs = [[segs[-1][0] + segs[-1][1] - 1, 1]]
        n = 1
    if r.get("card") or not segs:
        fc.append(f"color=c={hexc}:s={W}x{H}:r={fps},trim=end_frame={n},format=gbrp,setsar=1[base]")
    else:
        if br and br.get("src"):
            f = motion.asset(br["src"], proj.root)
            if f.suffix.lower() in VIDEO_EXT:
                pi = probe(f); inp += ["-ss", f"{float(br.get('start', 0)) + (only_frame or 0) / fps:.5f}", "-i", f]
                pre = f"[0:v]fps={fps},tpad=stop_mode=clone:stop={n},trim=end_frame={n},setpts=PTS-STARTPTS,{color_filter(pi['transfer'])},"
            else:
                inp += ["-loop", "1", "-framerate", str(fps), "-t", f"{n / fps + .1:.4f}", "-i", f]; pre = f"[0:v]trim=end_frame={n},setpts=PTS-STARTPTS,"
            fc.append(pre + fit_filter(w, h, float(br.get("focus", 0.5)), 0.5, 1, br.get("fit", "cover") == "contain", st.get("photo_bg", "#000000").replace("#", "0x")) + ",format=gbrp,setsar=1[pic]")
        else:
            for i, (a, m) in enumerate(segs):
                s = next(z for z in reversed(src) if a >= round(z["offset"] * fps))
                t = a / fps - s["offset"]
                inp += ["-ss", f"{max(0, t):.5f}", "-t", f"{m / fps + 0.5:.4f}", "-i", s["file"]]
                fc.append(f"[{i}:v]fps={fps}:start_time=0,tpad=stop_mode=clone:stop={m},trim=end_frame={m},setpts=PTS-STARTPTS,{color_filter(s['transfer'])},"
                          + fit_filter(w, h, focus_of(proj, b), fy, float(b.get("zoom", 1)), b.get("fit") == "contain", hexc) + f",format=gbrp,setsar=1[s{i}]")
            fc.append("".join(f"[s{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=0[pic]")
        fc.append(f"[pic]pad={W}:{H}:{x}:{y}:color={hexc}[base]" if (w, h) != (W, H) else "[pic]null[base]")
    cur = "base"
    def lay(path, opts, pre=""):
        nonlocal cur
        i = sum(1 for z in inp if z == "-i")
        inp.extend([*opts, "-i", path])
        fc.append(f"[{i}:v]scale={W}:{H}:flags=lanczos,format=rgba,setpts=PTS-STARTPTS,{pre}null[o{i}];[{cur}][o{i}]overlay=0:0:eof_action=repeat:format=gbrp[m{i}]"); cur = f"m{i}"
    fp = frame_png(proj, st, W, H)
    if fp and not r.get("card"): lay(fp, [])
    if overlay:
        D = n / fps                                  # the file stops once everything has landed: hold it, then fade
        leave = only_frame is None and not (b["visual"].get("props") or {}).get("hold", b["visual"]["component"] in motion.STAYS)
        lay(overlay, [], f"tpad=stop_mode=clone:stop_duration={D:.3f}," + (f"fade=t=out:st={max(0, D - 0.26):.3f}:d=0.24:alpha=1," if leave else "") if only_frame is None else "")
    tail = []
    if ass:
        shift = f"setpts=PTS+{only_frame / fps:.5f}/TB," if only_frame is not None else ""
        tail.append(f"{shift}subtitles={ass}:fontsdir=fonts")
    if only_frame is None:
        for kind, at in (("in", b.get("fade_in")), ("out", b.get("fade_out"))):
            if at: tail.append(f"fade=t={kind}:st={0 if kind == 'in' else n / fps - float(at):.3f}:d={float(at)}")
    fc.append(f"[{cur}]{','.join(tail + [f'fps={fps}', f'trim=end_frame={n}', FINAL if only_frame is None else 'format=yuvj420p'])}[v]")
    return inp, ";".join(fc)


def fonts_dir(proj):
    d = proj.work / "cache" / "fonts"
    if not d.exists(): shutil.copytree(FONTS, d)
    return d.parent


# ------------------------------------------------------------------ graphics (HyperFrames)
def visual(r, st, fps):
    v = r["beat"].get("visual") or {}
    c = v.get("component", "none")
    if c == "none": return None
    return c, {**(v.get("props") or {}), "_cues": storyboard.cues(r, fps)[0], **({"_card": True} if r.get("card") else {})}


def graphic_key(proj, r, st, gW, gH, fps):
    v = visual(r, st, fps)
    if not v: return None
    src = v[1].get("src")
    look = {k: st.get(k) for k in ("med", "lead", "colors", "fonts", "zone", "frame", "big", "tracking", "caps", "radius", "speed", "ease", "scrim", "shadow", "name_y", "photo_bg")}
    return sha([ENGINE, v, look, gW, gH, r["n"], fps, stamp(motion.asset(src, proj.root)) if src else 0])


def render_graphic(proj, r, st, gW, gH, fps):
    key = graphic_key(proj, r, st, gW, gH, fps)
    if not key: return None
    out = proj.work / "cache" / "graphics" / f"{key}.mov"
    if out.exists(): return out
    out.parent.mkdir(parents=True, exist_ok=True)
    c, P = visual(r, st, fps)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="vegfx-"))          # outside OneDrive: faster and never half-synced
    try:
        motion.write_project(tmp / "g", c, P, st, gW, gH, r["n"] / fps, fps, root=proj.root, only=motion.settle(c, P, r["n"] / fps, st))
        hyperframes_render(tmp / "g", tmp / "g.mov", "mov", fps, 120 + r["n"])
        part = out.with_suffix(".part"); shutil.copy(tmp / "g.mov", part); part.replace(out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return out


# ------------------------------------------------------------------ beats
def beat_key(proj, r, st, W, H, fps):
    b = r["beat"]; gW, gH = gsize(W, H)
    br = b.get("broll") or {}
    srcs = [stamp(s["file"]) for s in proj.meta()["sources"]] if r["segs"] else []
    caps = [st["captions"], [[w["w"], w["s"], w["e"]] for w in r["words"]]] if b.get("captions", True) and st["captions"].get("on", True) else 0
    return sha([ENGINE, r["segs"], r["n"], srcs, W, H, fps, st.get("frame"), st["colors"], st.get("photo_bg"), caps, graphic_key(proj, r, st, gW, gH, fps), br,
                stamp(motion.asset(br["src"], proj.root)) if br.get("src") else 0, focus_of(proj, b), b.get("focus_y", st.get("focus_y", 0.42)), b.get("zoom", 1), b.get("fit"), b.get("fade_in"), b.get("fade_out")])


def gsize(W, H):
    k = min(1, 1080 / min(W, H))
    return round(W * k / 2) * 2, round(H * k / 2) * 2


def beat_path(proj, r, st, W, H, fps):
    return proj.beats / f"{r['id']}-{beat_key(proj, r, st, W, H, fps)}.mp4"


def make_ass(proj, r, st, W, H, fps, tag):
    if not (r["words"] and r["beat"].get("captions", True) and st["captions"].get("on", True)): return None
    name = f"cap-{r['id']}-{tag}.ass"
    ass_file(r["words"], st, W, H, r["n"] / fps, fonts_dir(proj) / name)
    return name


def render_beat(proj, r, st, W, H, fps, draft=False):
    out = beat_path(proj, r, st, W, H, fps)
    if out.exists(): return out, False
    out.parent.mkdir(parents=True, exist_ok=True)
    g = render_graphic(proj, r, st, *gsize(W, H), fps)
    key = out.stem.split("-")[-1]
    ass = make_ass(proj, r, st, W, H, fps, key)
    inp, fc = graph(proj, r, st, W, H, fps, g, ass)
    part = out.with_suffix(".part.mp4")
    ff(*inp, "-filter_complex", fc, "-map", "[v]", "-an", "-frames:v", str(r["n"]), "-c:v", "libx264", "-preset", "veryfast" if draft else "slow", "-crf", "23" if draft else "16", "-profile:v", "high",
       "-pix_fmt", "yuv420p", "-x264-params", "open-gop=0:stitchable=1:keyint=60", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-chroma_sample_location", "left", "-video_track_timescale", "90000", part, cwd=fonts_dir(proj))
    got = int(run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", part]).strip().strip(","))
    if got != r["n"]:
        raise VEError(f"Beat {r['id']} came out {got} frames long instead of {r['n']}")
    part.replace(out)
    if ass: (fonts_dir(proj) / ass).unlink(missing_ok=True)
    for old in proj.beats.glob(f"{r['id']}-*.mp4"):              # keep the three newest versions of a beat, for undo
        pass
    for old in sorted(proj.beats.glob(f"{r['id']}-*.mp4"), key=lambda p: p.stat().st_mtime)[:-4]: old.unlink(missing_ok=True)
    return out, True


# ------------------------------------------------------------------ sound
def read_wav(p):
    with wave.open(str(p)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels())


def write_wav(p, a):
    with wave.open(str(p), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(a.astype(np.int16).tobytes())


def loud(p):
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(p), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, creationflags=NOWIN).stderr.decode("utf-8", "replace")
    return json.loads(e[e.rindex("{"): e.rindex("}") + 1])


def build_audio(proj, tl, st):
    fps, spf = tl["fps"], SR / tl["fps"]
    src = read_wav(proj.p("source.wav"))
    N = round(tl["frames"] * spf)
    out = np.zeros((N, 2), np.float32)
    nf = int(0.006 * SR)
    for r in tl["beats"]:
        o = r["f0"]
        for a, m in r["segs"]:
            i0, j0, L = round(a * spf), round(o * spf), round((o + m) * spf) - round(o * spf)
            x = src[i0:i0 + L].astype(np.float32).copy()
            if len(x) > 2 * nf:
                ramp = np.linspace(0, 1, nf)[:, None]; x[:nf] *= ramp; x[-nf:] *= ramp[::-1]
            if not r["beat"].get("mute"): out[j0:j0 + len(x)] = x
            o += m
    voice = proj.p("cache/voice.wav"); voice.parent.mkdir(parents=True, exist_ok=True); write_wav(voice, out)
    dur = tl["frames"] / fps
    S = proj.meta().get("settings", {})
    mu = {**st.get("music", {}), **S.get("music", {})}
    inp, fc = ["-i", voice], []
    has_voice = np.abs(out).max() > 200
    clean = "highpass=f=75,afftdn=nf=-28:tn=1,atrim=start_sample=1440,asetpts=PTS-STARTPTS,acompressor=threshold=-20dB:ratio=2.5:attack=15:release=200:makeup=2,loudnorm=I=-16:TP=-2:LRA=9,"
    fc.append(f"[0:a]{clean if has_voice else ''}aresample={SR},apad,atrim=duration={dur:.5f},asplit[vo][key]")
    mix, k = ["[vo]"], 1
    if mu.get("file"):
        f = motion.asset(mu["file"], proj.root)
        inp += ["-stream_loop", "-1", "-i", f]
        fo = float(mu.get("fade_out", 1.8))
        soft = "acompressor=threshold=-26dB:ratio=3:attack=2:release=150:makeup=1,lowpass=f=9000," if mu.get("smooth", True) else ""
        fc.append(f"[{k}:a]aresample={SR},aformat=channel_layouts=stereo,atrim=duration={dur:.5f},asetpts=PTS-STARTPTS,loudnorm=I=-20:TP=-3,aresample={SR},{soft}volume={float(mu.get('gain_db', -9))}dB,"
                  f"afade=t=in:d=0.6,afade=t=out:st={max(0, dur - fo):.3f}:d={fo}[m0]")
        if mu.get("duck"): fc.append("[m0][key]sidechaincompress=threshold=0.03:ratio=4:attack=60:release=600[mus]")
        else: fc.append("[key]anullsink;[m0]anull[mus]")
        mix.append("[mus]"); k += 1
    else: fc.append("[key]anullsink")
    for r in tl["beats"]:
        for s in r["beat"].get("sfx") or []:
            f = SFX / (s["name"] + (".wav" if (SFX / (s["name"] + ".wav")).exists() else ".mp3"))
            if not f.exists(): raise VEError(f"Unknown sound effect '{s['name']}'")
            ms = max(0, round((r["f0"] / fps + float(s.get("at", 0))) * 1000))
            inp += ["-i", f]; fc.append(f"[{k}:a]aresample={SR},aformat=channel_layouts=stereo,volume={float(s.get('gain_db', -10))}dB,adelay={ms}|{ms}[x{k}]"); mix.append(f"[x{k}]"); k += 1
    fc.append(f"{''.join(mix)}amix=inputs={len(mix)}:duration=first:normalize=0,alimiter=limit=0.89:level=disabled[a]")
    pre, fin = proj.p("cache/mix.wav"), proj.p("cache/final.wav")
    ff(*inp, "-filter_complex", ";".join(fc), "-map", "[a]", "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", pre)
    m = loud(pre)
    if float(m["input_i"]) < -60: shutil.copy(pre, fin)
    else:
        ff("-i", pre, "-af", f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample={SR},apad,atrim=duration={dur:.5f}", "-c:a", "pcm_s16le", fin)
    return fin


def check_sync(proj, final, tl):
    """Compare what was joined with what was planned, at every beat: frame count and sound position."""
    v = int(run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", final]).strip().strip(","))
    rep = {"frames": v, "expected": tl["frames"], "beats": [], "ok": v == tl["frames"]}
    raw = lambda p: np.frombuffer(run(["ffmpeg", "-v", "error", "-nostdin", "-i", p, "-vn", "-ac", "1", "-ar", "8000", "-af", "highpass=f=150,lowpass=f=3000", "-f", "s16le", "-"], binary=True), np.int16).astype(np.float32)
    A, B = raw(final), raw(proj.p("cache/voice.wav"))
    pad = 1200                                                # +-150 ms
    for r in tl["beats"]:
        if r["n"] == 0: continue
        t = int(r["f0"] / tl["fps"] * 8000)
        e = {"id": r["id"], "at": round(r["f0"] / tl["fps"], 2), "lag_ms": None}
        x = B[t:t + min(16000, int(r["n"] / tl["fps"] * 8000))]
        if len(x) > 3000 and np.sqrt((x ** 2).mean()) > 120:
            y = A[max(0, t - pad): t + len(x) + pad]; lead = min(t, pad)
            if len(y) > len(x):
                nfft = 1 << (len(y) + len(x)).bit_length()
                c = np.fft.irfft(np.fft.rfft(y, nfft) * np.conj(np.fft.rfft(x, nfft)), nfft)[: len(y) - len(x) + 1]
                e["lag_ms"] = round((int(np.argmax(np.abs(c))) - lead) / 8, 1)
                if abs(e["lag_ms"]) > 1000 / tl["fps"]: e["bad"] = True; rep["ok"] = False
        rep["beats"].append(e)
    return rep


def render(proj, draft=False, force=False, only=None, log=print, progress=None):
    meta = proj.meta(); st = proj.style(); fps = meta["fps"]
    ap = meta.get("approved", {})
    need = [n for n in ("roughcut", "storyboard") if not ap.get(n)]
    if need and not force:
        raise VEError(f"Not approved yet: {' and '.join(need)}. Approve in the player first (or ask Claude to go ahead without it).")
    tl = storyboard.resolve(proj)
    if not tl["frames"]: raise VEError("Nothing to render: the storyboard has no beats with footage.")
    bad = storyboard.issues(proj, tl)
    if bad: raise VEError("Fix these beats first: " + "; ".join(f"{k}: {', '.join(v)}" for k, v in bad.items()))
    W, H = out_size(proj, draft)
    live = [r for r in tl["beats"] if r["n"]]
    todo = [r for r in live if (not only or r["id"] in only)]
    miss = [r for r in todo if not beat_path(proj, r, st, W, H, fps).exists()]
    log(f"{len(live)} beats, {len(live) - len(miss)} already rendered, {len(miss)} to render at {W}x{H}, {fps} fps")
    t0, done, paths = time.time(), 0, {}
    fonts_dir(proj)
    with cf.ThreadPoolExecutor(3) as ex:
        futs = {ex.submit(render_beat, proj, r, st, W, H, fps, draft): r for r in todo}
        for f in cf.as_completed(futs):
            r = futs[f]; paths[r["id"]], new = f.result(); done += 1
            if new: log(f"  {r['id']} rendered ({r['n'] / fps:.1f} s)")
            if progress: progress(done, len(todo) + 1, f"Beat {r['id']}")
    if only and len(only) < len(live):
        for r in live:
            if r["id"] not in paths: paths[r["id"]], _ = render_beat(proj, r, st, W, H, fps, draft)
    log("Joining beats and mixing sound")
    lst = proj.p("cache/join.txt"); lst.write_text("".join(f"file '{paths[r['id']].as_posix()}'\n" for r in live), encoding="utf-8")
    wav = build_audio(proj, tl, st)
    if draft: out = proj.p("preview.mp4")
    else:
        proj.exports.mkdir(exist_ok=True); v = 1
        while (out := proj.exports / f"{slug(meta['name'])}-v{v}.mp4").exists(): v += 1
    part = out.with_name(out.stem + ".part.mp4")
    ff("-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", str(SR), "-movflags", "+faststart", part)
    rep = check_sync(proj, part, tl)
    os.replace(part, out)
    m = loud(out)
    lags = [abs(b["lag_ms"]) for b in rep["beats"] if b["lag_ms"] is not None]
    rep.update(file=str(out), size=[W, H], seconds=round(tl["frames"] / fps, 2), lufs=float(m["input_i"]), rendered=[r["id"] for r in miss], took=round(time.time() - t0, 1), max_lag_ms=max(lags, default=None), draft=draft)
    proj.save("render.json", rep)
    log(f"{out}\n  {rep['seconds']} s, {rep['frames']}/{rep['expected']} frames, sound within {rep['max_lag_ms']} ms at every beat, {rep['lufs']:.1f} LUFS, rendered {len(miss)} beat(s) in {rep['took']} s" + ("" if rep["ok"] else "\n  SYNC PROBLEM: " + str([b for b in rep["beats"] if b.get("bad")])))
    return rep


# ------------------------------------------------------------------ stills (Playwright)
def stills(proj, only=None, log=print):
    from playwright.sync_api import sync_playwright
    st, fps = proj.style(), proj.meta()["fps"]
    W, H = out_size(proj, draft=True)
    tl = storyboard.resolve(proj); d = proj.work / "stills"; d.mkdir(parents=True, exist_ok=True)
    bad, idx, jobs = storyboard.issues(proj, tl), {}, []
    for r in tl["beats"]:
        if not r["n"]: continue
        key = beat_key(proj, r, st, W, H, fps) if r["id"] not in bad else sha([r["segs"], r["beat"], ENGINE])
        name = f"{r['id']}-{key}.jpg"; idx[r["id"]] = name
        if not (d / name).exists() and (not only or r["id"] in only): jobs.append((r, name))
    if jobs:
        fonts_dir(proj)
        with sync_playwright() as p, tempfile.TemporaryDirectory(prefix="vestill-", ignore_cleanup_errors=True) as tmp:
            br = browser(p); pg = br.new_page(viewport={"width": W, "height": H})
            for r, name in jobs:
                v, png = visual(r, st, fps), None
                at = min(r["n"] - 1, int(r["n"] * 0.72))
                if v and r["id"] not in bad:
                    f = motion.write_project(pathlib.Path(tmp) / r["id"], *v, st, W, H, r["n"] / fps, fps, root=proj.root)
                    pg.goto((f / "index.html").as_uri()); pg.wait_for_function("!!(window.__timelines&&window.__timelines.main)", timeout=8000)
                    pg.evaluate("t=>{window.__timelines.main.seek(t,false)}", max(0, min(at / fps, r["n"] / fps - 0.3)))
                    png = pathlib.Path(tmp) / f"{r['id']}.png"; pg.screenshot(path=str(png), omit_background=True)
                ass = make_ass(proj, r, st, W, H, fps, "still")
                rr = r if r["id"] not in bad else {**r, "beat": {**r["beat"], "broll": None}}
                inp, fc = graph(proj, rr, st, W, H, fps, png, ass, only_frame=at)
                ff(*inp, "-filter_complex", fc, "-map", "[v]", "-frames:v", "1", "-q:v", "4", d / name, cwd=fonts_dir(proj))
            br.close()
    for f in d.glob("*.jpg"):
        if f.name not in idx.values() and time.time() - f.stat().st_mtime > 3600: f.unlink(missing_ok=True)
    old = proj.load("stills.json", {}) if only else {}
    proj.save("stills.json", {**old, **idx})
    log(f"{len(idx)} stills ({len(jobs)} redrawn)")
    return idx


def find_focus(proj, log=print):
    """Where people stand in each beat, so a narrower frame is centred on them."""
    import torch, torchvision
    st = proj.style(); tl = storyboard.resolve(proj); fps = tl["fps"]
    x, y, w, h, *_ = frame_box(st, *out_size(proj)); srcs = proj.meta()["sources"]
    if all(s["width"] / s["height"] <= w / h * 1.05 for s in srcs): return {}
    wt = torchvision.models.detection.FasterRCNN_ResNet50_FPN_V2_Weights.DEFAULT
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    net = torchvision.models.detection.fasterrcnn_resnet50_fpn_v2(weights=wt).to(dev).eval(); out = {}
    for r in tl["beats"]:
        cs = []
        for q in (0.15, 0.4, 0.65, 0.9):
            if not r["segs"]: break
            k = int(r["n"] * q)
            for a, m in r["segs"]:
                if k < m: break
                k -= m
            raw = run(["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{(a + min(k, m - 1)) / fps:.3f}", "-i", proj.p("proxy.mp4"), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], binary=True)
            s = next(z for z in reversed(srcs) if a >= round(z["offset"] * fps))
            pw, ph = (540, 960) if srcs[0]["height"] > srcs[0]["width"] else (960, 540)
            if len(raw) != pw * ph * 3: continue
            im = torch.from_numpy(np.frombuffer(raw, np.uint8).reshape(ph, pw, 3).copy()).permute(2, 0, 1).float().div(255).to(dev)
            with torch.no_grad(): o = net([im])[0]
            bx = [b.tolist() for b, l, c in zip(o["boxes"], o["labels"], o["scores"]) if l == 1 and c > 0.7]
            if not bx: continue
            area = lambda b: (b[2] - b[0]) * (b[3] - b[1]); top = max(map(area, bx)); bx = [b for b in bx if area(b) > top * 0.35]
            vw = min(pw, ph * s["width"] / s["height"]); off = (pw - vw) / 2
            cs.append(((min(b[0] for b in bx) + max(b[2] for b in bx)) / 2 - off) / vw)
        if cs:
            s = next(z for z in reversed(srcs) if r["segs"][0][0] >= round(z["offset"] * fps))
            vis = min(1, (w / h) / (s["width"] / s["height"])); c = float(np.median(cs))
            out[r["id"]] = round(min(1, max(0, (c - vis / 2) / max(1e-6, 1 - vis))), 3) if vis < 0.98 else 0.5
    m = proj.meta(); m.setdefault("settings", {})["focus"] = out; proj.save("project.json", m)
    log(f"Centred the frame on people in {len(out)} beats")
    return out
