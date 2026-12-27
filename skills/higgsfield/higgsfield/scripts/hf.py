"""Guarded front end to the Higgsfield CLI: price first, spend and upload only with an OK.

  hf.py status
  hf.py models [image|video|audio|3d] [search words]
  hf.py price <model> --prompt "..." [--param value ...]
  hf.py make  <model> --prompt "..." [...] --approved <credits> --out <folder> [--name x] [--upload-ok]
  hf.py resume <job id> --out <folder> [--name x]
"""
import json, os, pathlib, re, shutil, subprocess, sys, time, urllib.parse, urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
MEDIA = {"--image", "--video", "--audio", "--start-image", "--end-image",
         "--image-references", "--video-references", "--audio-references"}
UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
EXT = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp", "image/gif": ".gif", "image/svg+xml": ".svg",
       "video/mp4": ".mp4", "video/quicktime": ".mov", "video/webm": ".webm", "audio/mpeg": ".mp3", "audio/wav": ".wav",
       "audio/x-wav": ".wav", "model/gltf-binary": ".glb"}

def stop(msg): sys.exit("STOP: " + msg)

def binary():
    if os.environ.get("HF_BIN"): return json.loads(os.environ["HF_BIN"])        # tests only
    # the real program, not npm's .cmd wrapper: cmd.exe would mangle quotes and % in prompts
    exe = pathlib.Path(os.environ.get("APPDATA", "")) / "npm/node_modules/@higgsfield/cli/vendor/hf.exe"
    found = str(exe) if exe.exists() else shutil.which("hf") or shutil.which("higgsfield")
    if not found: stop("the Higgsfield CLI is not installed. Run: npm i -g @higgsfield/cli")
    return [found]

def cli(*args, timeout=120):
    r = subprocess.run([*binary(), *args], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    if r.returncode:
        msg = (r.stderr or r.stdout).strip()
        if re.search(r"expired|not authenticated|unauthori", msg, re.I): stop("signed out of Higgsfield. The user runs: higgsfield auth login")
        stop(msg[:900])
    return r.stdout

def credits():
    d = json.loads(cli("account", "status", "--json"))
    for k in ("credits", "available_credits", "balance"):
        if isinstance(d.get(k), (int, float)): return d[k], d
    stop("could not read the credit balance: keys " + ", ".join(d))

def take(args, flag, value=True):
    if flag not in args: return None
    i = args.index(flag)
    if not value: args.pop(i); return True
    if i + 1 >= len(args): stop(flag + " needs a value")
    v = args[i + 1]; del args[i:i + 2]; return v

def media(args):
    """Local files among the media flags, and the arguments without any media."""
    files, rest, i = [], [], 0
    while i < len(args):
        flag, eq, val = args[i].partition("=")
        if flag in MEDIA:
            if not eq:
                i += 1
                if i >= len(args): stop(flag + " needs a file or id")
                val = args[i]
            if not re.fullmatch(UUID, val, re.I):
                if not pathlib.Path(val).is_file(): stop("no such file: " + val)
                files.append(val)
        else: rest.append(args[i])
        i += 1
    return files, rest

def price(model, args):
    # `generate cost` uploads local files, so price without them
    d = json.loads(cli("generate", "cost", model, *media(args)[1], "--json"))
    if not isinstance(d.get("credits"), (int, float)): stop("no price returned: " + json.dumps(d)[:300])
    return d["credits"]

def free(folder, stem, ext):
    n = 1
    while (folder / f"{stem}-{n}{ext}").exists(): n += 1
    return folder / f"{stem}-{n}{ext}"

def result_urls(o):
    """Finished files only: skip inputs, previews and thumbnails."""
    out = []
    def walk(x, key=""):
        if isinstance(x, dict):
            for k, v in x.items():
                if not re.search(r"param|input|reference|thumb|preview|avatar|prompt|min_", k, re.I): walk(v, k)
        elif isinstance(x, list): [walk(v, key) for v in x]
        elif isinstance(x, str) and x.startswith("https://") and re.search(r"url|result|raw|output|asset", key, re.I): out.append(x)
    walk(o); return list(dict.fromkeys(out))

def fetch(job, folder, stem):
    print("waiting for", job, flush=True)
    raw = cli("generate", "wait", job, "--json", "--quiet", "--timeout", "30m", timeout=1900)
    try: data = json.loads(raw)
    except ValueError: data = {"result": re.findall(r"https://\S+", raw)}
    log = folder / "higgsfield-jobs"; log.mkdir(exist_ok=True)
    (log / f"{job}.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
    urls = result_urls(data)
    if not urls: stop(f"job {job} returned no file. Details: {log / (job + '.json')}. Do not run it again; it may have been charged.")
    for u in urls:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=300) as r:
            ext = pathlib.PurePosixPath(urllib.parse.urlparse(u).path).suffix.lower() or EXT.get(r.headers.get_content_type(), ".bin")
            p = free(folder, stem, ext); part = p.with_name(p.name + ".part")
            with open(part, "wb") as f: shutil.copyfileobj(r, f)
            part.rename(p)
        print("saved", p)

def main(a):
    if not a or a[0] in ("-h", "--help"): print(__doc__); return
    cmd, a = a[0], a[1:]
    if cmd == "status":
        c, d = credits(); print(f"signed in, {d.get('plan') or d.get('plan_type') or d.get('subscription_plan_type') or 'unknown'} plan, {c:g} credits"); return
    if cmd == "models":
        kind = [f"--{a.pop(0)}"] if a and a[0] in ("image", "video", "audio", "3d", "text") else []
        for l in cli("model", "list", *kind).splitlines():
            if all(w.lower() in l.lower() for w in a): print(l)
        return
    if not a: stop("which " + ("job" if cmd == "resume" else "model") + "?")
    target, a = a[0], a[1:]
    if cmd == "price":
        files, _ = media(a); p = price(target, a); c, _ = credits()
        print(f"{target}: {p:g} credits, balance {c:g}" + ("" if c >= p else f" (short by {p - c:g})"))
        if files: print("would upload to Higgsfield: " + ", ".join(files) + "\n(priced without them; the final price can differ)")
        return
    if cmd not in ("make", "resume"): stop("unknown command " + cmd)
    ok, out, name, up = take(a, "--approved"), take(a, "--out"), take(a, "--name"), take(a, "--upload-ok", False)
    if not out: stop("--out <folder> is needed")
    folder = pathlib.Path(out)
    if not folder.is_dir(): stop("no such folder: " + out)
    stem = re.sub(r"[^a-z0-9]+", "-", (name or target).lower()).strip("-") or "higgsfield"
    if cmd == "resume":
        if not re.fullmatch(UUID, target, re.I): stop("not a job id: " + target)
        fetch(target, folder, stem); return
    if ok is None: stop("the user has not approved a price. Run `price`, tell them, and pass --approved <credits> after their yes.")
    try: ok = float(ok)
    except ValueError: stop("--approved takes a number of credits")
    files, _ = media(a)
    if files and not up: stop("this uploads " + ", ".join(files) + ". Ask the user, then pass --upload-ok.")
    p = price(target, a); c, _ = credits()
    if p > ok: stop(f"the price is {p:g} credits, more than the {ok:g} approved. Ask again.")
    if c < p: stop(f"needs {p:g} credits, the account has {c:g}. The user adds credits at higgsfield.ai.")
    raw = cli("generate", "create", target, *a, "--json", timeout=600)       # started once, never retried
    log = folder / "higgsfield-jobs"; log.mkdir(exist_ok=True)
    (log / f"started-{time.strftime('%Y%m%d-%H%M%S')}.json").write_text(raw, encoding="utf-8")
    try: d = json.loads(raw)
    except ValueError: d = raw
    items = d if isinstance(d, list) else (d.get("jobs") or d.get("job_ids") or d.get("ids") or [d]) if isinstance(d, dict) else re.findall(UUID, raw)
    jobs = [i if isinstance(i, str) else i.get("id") or i.get("job_id") for i in items]
    jobs = [j for j in jobs if j and re.fullmatch(UUID, j, re.I)]
    if not jobs: stop(f"started, but no job id was found in {log}. Do not run it again; check `higgsfield generate list`.")
    print("started", *jobs, flush=True)
    for j in jobs: fetch(j, folder, stem)
    print(f"balance now {credits()[0]:g} credits")

if __name__ == "__main__": main(sys.argv[1:])
