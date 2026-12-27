"""Step 2: transcribe with word timings, propose a cut (dead air, false starts, repeats), check every join."""
import difflib, os, pathlib, re, shutil, subprocess, sys, tempfile
import numpy as np
from common import *

EMPH = {"very", "really", "so", "no", "yes", "many", "much", "bye", "ha", "go", "wait", "far", "more", "long"}
FILLER = {"um", "uh", "uhm", "umm", "erm", "hmm", "mm"}
PRE, POST = 0.09, 0.14            # breathing room kept around speech


def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


def transcribe(wav, model="medium.en", language=None):
    """In a process of its own: faster-whisper and torch each bring a CUDA library and crash when they share one."""
    out = pathlib.Path(tempfile.mkdtemp(prefix="vewords-")) / "w.json"
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    p = subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve()), str(wav), model, language or "", str(out)], env=env, creationflags=NOWIN, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if not out.exists():                       # a hard GPU crash: do it on the processor instead
        p = subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve()), str(wav), model, language or "", str(out), "cpu"], env=env, creationflags=NOWIN, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if not out.exists(): raise VEError("Transcription failed: " + p.stderr.decode("utf-8", "replace")[-600:])
    d = json.loads(out.read_text(encoding="utf-8")); shutil.rmtree(out.parent, ignore_errors=True)
    return d["words"], d["device"]


def _transcribe(wav, model, language, only_cpu=False):
    import importlib.util
    spec = importlib.util.find_spec("torch")
    if spec:                       # ctranslate2 can borrow torch's CUDA libraries
        lib = str(pathlib.Path(spec.origin).parent / "lib")
        os.environ["PATH"] = lib + os.pathsep + os.environ["PATH"]
        try: os.add_dll_directory(lib)
        except Exception: pass
    from faster_whisper import WhisperModel
    def go(dev, ct):
        m = WhisperModel(model, device=dev, compute_type=ct, cpu_threads=min(16, os.cpu_count() or 8))
        segs, _ = m.transcribe(str(wav), word_timestamps=True, beam_size=5, language=language, condition_on_previous_text=False,
                               initial_prompt="Um, uh, so I, I was... false starts and repeats are kept verbatim.")
        pack = lambda segs, t0=0.0: [{"w": w.word.strip(), "s": t0 + float(w.start), "e": t0 + float(w.end), "p": round(float(w.probability), 2)} for s in segs for w in s.words if w.word.strip()]
        words = pack(segs)
        # second listen: loud stretches that came back without words are often someone off-mic
        from faster_whisper import decode_audio
        a = decode_audio(str(wav), sampling_rate=16000)
        db = 20 * np.log10(np.sqrt((a[: len(a) // 160 * 160].reshape(-1, 160) ** 2).mean(1)) + 1e-6); thr = speech_threshold(db)
        solid = [w for w in words if w["e"] - w["s"] < 1.3]            # a word that lasts seconds is hiding something
        edge = [0.0] + [x for w in solid for x in (w["s"], w["e"])] + [len(a) / 16000]
        for g0, g1 in [(edge[i], edge[i + 1]) for i in range(0, len(edge), 2)]:
            if g1 - g0 < 0.9 or (db[int(g0 * 100): int(g1 * 100)] > thr).mean() < 0.12: continue
            x0 = max(0, g0 - 0.05); part = a[int(x0 * 16000): int((g1 + 0.05) * 16000)]
            part = part * min(12, 0.5 / (np.abs(part).max() + 1e-4))         # bring a quiet voice up
            found, _ = m.transcribe(part, word_timestamps=True, beam_size=5, language=language, condition_on_previous_text=False)
            new = [w for w in pack([q for q in found if q.no_speech_prob < 0.6 and q.avg_logprob > -1.0 and not re.search(r"for watching|subscribe|see you (in the )?next|thank you\.?$", q.text.strip(), re.I)], x0) if g0 - 0.05 <= (w["s"] + w["e"]) / 2 <= g1 + 0.05 and w["p"] > 0.25]
            old = [w for w in words if w not in solid and g0 - 0.01 <= (w["s"] + w["e"]) / 2 <= g1 + 0.01]
            if len(new) >= max(2, len(old)) or (not old and any(w["p"] > 0.8 for w in new)):
                words = [w for w in words if w not in old] + [{**w, "second": True} for w in new]
        return sorted(words, key=lambda w: w["s"])
    try:
        if only_cpu: raise RuntimeError("processor only")
        return go("cuda", "float16"), "gpu"
    except Exception as e:
        print("  GPU transcription unavailable, using CPU:", str(e)[:100])
        return go("cpu", "int8"), "cpu"


def envelope(wav, hop=0.01):
    raw = np.frombuffer(ff_pcm(wav, 16000), np.int16).astype(np.float32) / 32768
    n = int(16000 * hop)
    raw = raw[: len(raw) // n * n].reshape(-1, n)
    return 20 * np.log10(np.sqrt((raw ** 2).mean(1)) + 1e-6)


def ff_pcm(path, sr):
    return run(["ffmpeg", "-v", "error", "-nostdin", "-i", path, "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"], binary=True)


def speech_threshold(db):
    lo, hi = np.percentile(db, 10), np.percentile(db, 92)
    return float(lo + 0.38 * (hi - lo))


def tighten(words, db, thr):
    """Whisper stretches a word over the pause next to it: pull long words back to where sound is."""
    for w in words:
        if w["e"] - w["s"] < 0.45:
            continue
        a, b = int(w["s"] * 100), int(w["e"] * 100)
        loud = np.where(db[a:b] > thr)[0]
        if len(loud) < 4:
            continue
        runs = np.split(loud, np.where(np.diff(loud) > 22)[0] + 1)     # pieces split by >0.22 s of quiet
        best = max(runs, key=len)
        w["s"], w["e"] = max(w["s"], (a + best[0]) / 100 - 0.03), min(w["e"], (a + best[-1]) / 100 + 0.05)
    return words


def motion_curve(proxy, fps=5):
    raw = run(["ffmpeg", "-v", "error", "-nostdin", "-i", proxy, "-vf", f"fps={fps},scale=48:48,format=gray", "-f", "rawvideo", "-"], binary=True)
    f = np.frombuffer(raw, np.uint8).reshape(-1, 48, 48).astype(np.float32)
    return np.concatenate([[0], np.abs(np.diff(f, axis=0)).mean((1, 2))]) if len(f) > 1 else np.zeros(1)


def utterances(words):
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        nxt = words[i + 1] if i + 1 < len(words) else None
        if nxt is None or w["w"][-1:] in ".?!" or nxt["s"] - w["e"] > 0.7 or nxt["src"] != w["src"]:
            out.append(cur); cur = []
    return out


def find_bad_takes(words, keep_text=""):
    """Returns [(i0, i1, kind, reason, uncertain)] as inclusive word-index ranges."""
    out, T = [], [norm(w["w"]) for w in words]
    U = utterances(words)
    keep = [norm(x) for x in keep_text.split() if norm(x)]
    dead = set()
    for a in range(len(U)):
        ta = [T[i] for i in U[a] if T[i]]
        if len(ta) < 2 or a in dead:
            continue
        for b in range(a + 1, min(a + 4, len(U))):
            tb = [T[i] for i in U[b] if T[i]]
            if len(tb) < 2:
                continue
            ratio = difflib.SequenceMatcher(None, ta, tb).ratio()
            same = next((k for k, (x, y) in enumerate(zip(ta, tb)) if x != y), min(len(ta), len(tb)))
            false_start = same >= 2 and same >= 0.75 * len(ta) and len(tb) > len(ta)
            repeat = ratio >= 0.74 and len(ta) >= 4
            if not (false_start or repeat):
                continue
            is_hook = keep and difflib.SequenceMatcher(None, ta, keep).ratio() > 0.7
            kind = "false_start" if false_start and len(ta) < len(tb) * 0.8 else "repeat"
            txt = " ".join(words[i]["w"] for i in U[a])
            if is_hook:                                   # the user asked to keep this take: drop the later one instead
                out.append((U[b][0], U[b][-1], "repeat", "Later take of the hook you asked to keep", False)); dead.add(b)
            else:
                # everything between the bad take and its better version goes too (e.g. "sorry, again")
                mid = [i for k in range(a, b) for i in U[k]]
                sure = ratio >= 0.86 or false_start
                out.append((mid[0], mid[-1], kind, f'Said again right after: "{txt[:70]}"', not sure or b - a > 1))
                dead.update(range(a, b))
            break
    covered = {i for r in out for i in range(r[0], r[1] + 1)}
    real = [i for i in range(len(T)) if T[i] and T[i] not in FILLER]        # restarts without a pause: "so I'm working on so I'm working on"
    RT = [T[i] for i in real]
    k = 0
    while k < len(RT) - 5:
        for g in range(3, min(17, (len(RT) - k) // 2 + 1)):
            A, B = RT[k:k + g], RT[k + g:k + 2 * g]
            if A[:3] == B[:3] and difflib.SequenceMatcher(None, A, B).ratio() >= 0.74 and words[real[k + g]]["s"] - words[real[k]]["s"] < 12 \
                    and not covered & set(range(real[k], real[k + g])):
                out.append((real[k], real[k + g] - 1, "false_start", f'Started over: "{" ".join(words[i]["w"] for i in range(real[k], real[k + g]))[:70]}"', g > 10))
                covered |= set(range(real[k], real[k + g])); k += g - 1
                break
        k += 1
    i = 0
    while i < len(words):                                  # stutters inside a line
        hit = False
        for n in (4, 3, 2, 1):
            A, B = T[i:i + n], T[i + n:i + 2 * n]
            if len(B) == n and all(A) and A == B and not covered & set(range(i, i + 2 * n)):
                if n == 1 and (A[0] in EMPH or A[0].isdigit()):
                    break
                out.append((i, i + n - 1, "false_start", f'Stutter: "{" ".join(w["w"] for w in words[i:i + 2 * n])}"', n == 1))
                i += n; hit = True
                break
        i += 0 if hit else 1
    for i, t in enumerate(T):
        if t in FILLER and i not in covered:
            out.append((i, i, "filler", f'Filler word "{words[i]["w"]}"', False))
    return out


def quietest(db, lo, hi, near):
    """The quietest instant between lo and hi (seconds), preferring points close to `near`."""
    a, b = max(0, int(lo * 100)), min(len(db), int(hi * 100) + 1)
    if b - a < 1: return near
    t = np.arange(a, b) / 100
    return float(t[np.argmin(db[a:b] + 25 * np.abs(t - near))])


def build_cut(words, db, thr, motion, sources, fps, max_pause=0.55, keep_text=""):
    total = sources[-1]["offset"] + sources[-1]["duration"]
    drop = [False] * len(words)
    sugg = []
    for a, b, kind, why, unsure in find_bad_takes(words, keep_text):
        if kind == "filler" or b - a < 2:            # a short cut inside running speech: only if it can be clean
            x0 = quietest(db, (words[a - 1]["e"] if a else words[a]["s"]) - .06, words[a]["s"] + .06, words[a]["s"])
            x1 = quietest(db, words[b]["e"] - .06, (words[b + 1]["s"] if b + 1 < len(words) else words[b]["e"]) + .06, words[b]["e"])
            if x1 - x0 < 0.1 or max(db[min(int(x0 * 100), len(db) - 1)], db[min(int(x1 * 100), len(db) - 1)]) > thr + 6:
                sugg.append({"start": words[a]["s"], "end": words[b]["e"], "kind": kind + "_kept", "reason": why + " (kept: it runs into the next word)", "uncertain": True, "words": [a, b]})
                continue
        sugg.append({"start": words[a]["s"], "end": words[b]["e"], "kind": kind, "reason": why, "uncertain": unsure, "words": [a, b]})
        for i in range(a, b + 1):
            drop[i] = True
    speech_motion = np.median([motion[min(int((w["s"] + w["e"]) / 2 * 5), len(motion) - 1)] for w in words]) if words else 0
    q = lambda t: round(round(t * fps) / fps, 5)
    clips, flags = [], []
    kept = [i for i in range(len(words)) if not drop[i]]
    for src in sources:
        S0, S1 = src["offset"], src["offset"] + src["duration"]
        idx = [i for i in kept if words[i]["src"] == src["i"]]
        if not idx:                                        # no speech: keep it whole and say so
            clips.append([S0, S1]); flags.append({"start": S0, "end": S1, "kind": "no_speech", "reason": "No speech found: kept whole", "uncertain": True}); continue
        cur = [max(S0, words[idx[0]]["s"] - PRE), None]
        for x, y in zip(idx, idx[1:]):
            wx, wy = words[x], words[y]
            gap = wy["s"] - wx["e"]
            if y == x + 1:
                if gap <= max_pause:
                    continue
                a, b = int(wx["e"] * 100) + 8, int(wy["s"] * 100) - 5
                noisy = b > a and bool(float((db[a:b] > thr).mean()) > 0.35)
                m = motion[int(wx["e"] * 5): int(wy["s"] * 5) + 1]
                moving = bool(gap > 1.0 and len(m) and speech_motion and float(np.mean(m)) > 1.5 * speech_motion + 0.4)
                asked = gap > 0.9 and wx["w"].endswith("?")       # the answer may be a gesture: people point, nod, laugh
                if noisy or moving or asked:                         # laughter, a gesture, an answer without words: keep and ask
                    flags.append({"start": wx["e"], "end": wy["s"], "kind": "pause_kept", "uncertain": True,
                                  "reason": "Kept: a pause after a question (an answer without words?)" if asked else "Kept: " + ("sound" if noisy else "movement") + " here without words (reaction or gesture?)"})
                    continue
                sugg.append({"start": wx["e"] + POST, "end": wy["s"] - PRE, "kind": "dead_air", "reason": f"{gap:.1f} s of silence", "uncertain": gap > 3.0})
                cur[1] = wx["e"] + POST
                clips.append(cur); cur = [wy["s"] - PRE, None]
            else:                                           # words were removed between x and y
                nx, py = words[x + 1], words[y - 1]
                end = quietest(db, wx["e"] - 0.05, min(wx["e"] + POST, max(wx["e"] + 0.02, nx["s"] + 0.04)), wx["e"] + 0.03)
                start = quietest(db, max(wy["s"] - PRE, min(wy["s"] - 0.02, py["e"] - 0.04)), wy["s"] + 0.03, wy["s"] - 0.03)
                cur[1] = end
                clips.append(cur); cur = [start, None]
        last = words[idx[-1]]
        cur[1] = min(S1, last["e"] + (2.5 if last["w"].endswith("?") else 0.30))
        clips.append(cur)
        head, tail = words[idx[0]]["s"] - PRE - S0, S1 - cur[1]
        if head > 0.3 and not any(x['start'] <= S0 + .5 and x['end'] >= S0 + head - .3 for x in sugg): sugg.append({"start": S0, "end": S0 + head, "kind": "dead_air", "reason": "Before the first word", "uncertain": False})
        if tail > 0.3: sugg.append({"start": cur[1], "end": S1, "kind": "dead_air", "reason": "After the last word", "uncertain": False})
    out = [{"id": f"c{n + 1}", "start": q(a), "end": min(q(b), total)} for n, (a, b) in enumerate(clips) if b - a > 0.08]
    for s in sugg + flags:
        s["start"], s["end"] = round(s["start"], 3), round(s["end"], 3)
    return out, sorted(sugg + flags, key=lambda s: s["start"])


def check_joins(clips, words, db, thr):
    """Look at both sides of every cut: is a word sliced, or is it cut while someone is still talking?"""
    out = []
    for k, (a, b) in enumerate(zip(clips, clips[1:])):
        why = []
        for t, side in ((a["end"], "end"), (b["start"], "start")):
            for w in words:
                if w["s"] + 0.05 < t < w["e"] - 0.05:
                    why.append(f'cuts through "{w["w"]}"')
            i = int(t * 100)
            near, around = db[max(0, i - 1): i + 2], db[max(0, i - 60): i + 60]
            voiced = around[around > thr]
            if len(near) and len(voiced) > 10 and near.max() > np.median(voiced) - 3:      # as loud as the middle of a word
                why.append("chops a sound at the " + ("end of the first clip" if side == "end" else "start of the second clip"))
        out.append({"after": a["id"], "before": b["id"], "ok": not why, "why": "; ".join(dict.fromkeys(why))})
    return out


def analyse(proj, recordings, style, fps, model, keep_text, max_pause, language=None, size=None):
    proj.work.mkdir(parents=True, exist_ok=True)
    sources, off = [], 0.0
    for i, r in enumerate(recordings):
        info = probe(r)
        d = min(info["duration"], info.get("vduration") or info["duration"])
        d = int(d * fps) / fps
        sources.append({"i": i, "file": str(pathlib.Path(r).resolve()), "offset": round(off, 5), "duration": round(d, 5), **{k: info[k] for k in ("width", "height", "transfer", "audio")}})
        off += d
    print(f"1/4 Making a light preview copy of {len(sources)} recording(s), {off:.0f} s")
    inp, fc, lab = [], [], ""
    pw, ph = (540, 960) if sources[0]["height"] > sources[0]["width"] else (960, 540)
    for s in sources:
        inp += ["-i", s["file"]]
        i = s["i"]
        fc.append(f"[{i}:v]fps={fps},trim=duration={s['duration']},setpts=PTS-STARTPTS,scale={pw}:{ph}:force_original_aspect_ratio=decrease,"
                  f"{color_filter(s['transfer'])},pad={pw}:{ph}:(ow-iw)/2:(oh-ih)/2,setsar=1[v{i}]")
        fc.append((f"[{i}:a]aresample={SR}:async=1:first_pts=0,aformat=channel_layouts=stereo,apad,atrim=duration={s['duration']}[a{i}]") if s["audio"]
                  else f"anullsrc=r={SR}:cl=stereo,atrim=duration={s['duration']}[a{i}]")
        lab += f"[v{i}][a{i}]"
    fc.append(f"{lab}concat=n={len(sources)}:v=1:a=1[v][a];[a]asplit[a1][a2]")
    ff(*inp, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a1]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-g", str(int(fps // 2)),
       "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(proj.p("proxy.mp4")),
       "-map", "[a2]", "-c:a", "pcm_s16le", str(proj.p("source.wav")))
    print("2/4 Transcribing with word timings")
    words, dev = transcribe(proj.p("source.wav"), model, language)
    db = envelope(proj.p("source.wav")); thr = speech_threshold(db)
    joined = []
    for w in words:                                        # "self" "-administer" -> "self-administer"
        if joined and w["w"].startswith("-") and len(w["w"]) > 1:
            joined[-1].update(w=joined[-1]["w"] + w["w"], e=w["e"])
        else: joined.append(w)
    words = tighten(joined, db, thr)
    for i, w in enumerate(words):
        w["id"], w["s"], w["e"] = i, round(w["s"], 3), round(max(w["e"], w["s"] + 0.04), 3)
        w["src"] = next((s["i"] for s in reversed(sources) if (w["s"] + w["e"]) / 2 >= s["offset"]), 0)
    print(f"    {len(words)} words on the {dev}")
    extra = [w for w in words if w.get("second")]
    if extra: print("    heard on a second listen (quiet or off-mic, check the wording): " + " ".join(w["w"] for w in extra))
    print("3/4 Finding dead air, false starts and repeated takes")
    clips, sugg = build_cut(words, db, thr, motion_curve(proj.p("proxy.mp4")), sources, fps, max_pause, keep_text)
    peaks = np.interp(np.arange(0, off, 0.01), np.arange(len(db)) * 0.01, np.clip((db - np.percentile(db, 5)) / (np.percentile(db, 99.5) - np.percentile(db, 5) + 1e-6), 0, 1))
    proj.save("peaks.json", {"step": 0.01, "peaks": [round(float(x), 2) for x in peaks]})
    proj.save("words.json", words)
    proj.save("cutlist.json", {"fps": fps, "duration": round(off, 5), "clips": clips, "suggestions": sugg})
    proj.save("project.json", {"name": proj.root.name, "style": style, "fps": fps, "size": size, "sources": sources, "approved": {}, "threshold": thr, "settings": {}})
    print("4/4 Checking every join")
    joins = check_joins(clips, words, db, thr)
    proj.save("joins.json", joins)
    kept = sum(c["end"] - c["start"] for c in clips)
    print(f"\nRough cut: {off:.1f} s -> {kept:.1f} s in {len(clips)} clips")
    for s in sugg:
        print(f"  {'?' if s['uncertain'] else '-'} {s['start']:7.2f}-{s['end']:7.2f}  {s['kind']:<12} {s['reason']}")
    bad = [j for j in joins if not j["ok"]]
    print(f"Joins checked: {len(joins)}, to review: {len(bad)}")
    for j in bad:
        print(f"  ! {j['after']} -> {j['before']}: {j['why']}")


if __name__ == "__main__":
    a = sys.argv[1:]; w, dev = _transcribe(a[0], a[1], a[2] or None, len(a) > 4)
    pathlib.Path(a[3]).write_text(json.dumps({"words": w, "device": dev}), encoding="utf-8"); os._exit(0)
