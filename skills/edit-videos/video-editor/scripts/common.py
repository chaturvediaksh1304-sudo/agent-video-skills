"""Shared helpers: paths, config, ffmpeg, project files."""
import hashlib, json, os, pathlib, re, signal, subprocess, sys, tempfile, threading, time

SKILL = pathlib.Path(__file__).resolve().parent.parent
CONFIG = json.loads((SKILL / "config.json").read_text(encoding="utf-8"))
TOOLROOT = pathlib.Path(CONFIG.get("toolroot") or "~/video-studio").expanduser()
KEEP = TOOLROOT / "keep"      # copies of downloads and saved templates, so an update of this folder loses nothing


def restore():
    for f in KEEP.rglob("*") if KEEP.exists() else ():
        to = SKILL / f.relative_to(KEEP)
        if f.is_file() and not to.exists(): to.parent.mkdir(parents=True, exist_ok=True); to.write_bytes(f.read_bytes())


def keep(f):
    to = KEEP / f.relative_to(SKILL); to.parent.mkdir(parents=True, exist_ok=True); to.write_bytes(f.read_bytes())


FONTS, STYLES, PREVIEWS, SFX = SKILL / "fonts", SKILL / "styles", SKILL / "previews", SKILL / "sfx"
SR = 48000
VIDEO_EXT = {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi"}
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
for d in (pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/WinGet/Links", pathlib.Path(r"C:\Program Files\nodejs"),
          pathlib.Path("/opt/homebrew/opt/ffmpeg-full/bin"), pathlib.Path("/usr/local/opt/ffmpeg-full/bin"), pathlib.Path(sys.executable).parent):
    if d.is_dir() and str(d) not in os.environ["PATH"]:
        os.environ["PATH"] = str(d) + os.pathsep + os.environ["PATH"]


_hf = threading.Semaphore(2)          # more than two HyperFrames renders at once can jam the browser they share


def stop_tree(p):
    if os.name == "nt": subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True, creationflags=NOWIN)
    else:
        try: os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError: pass


def browser(p):
    """Chrome if it is installed, else Playwright's own Chromium."""
    try: return p.chromium.launch(channel="chrome")
    except Exception: return p.chromium.launch()


def hyperframes_render(folder, out, fmt="mov", fps=30, limit=240):
    cli = TOOLROOT / "node_modules/hyperframes/bin/hyperframes.mjs"
    cmd = ["node", str(cli), "render", str(folder), "--format", fmt, "--fps", str(fps), "--output", str(out)]
    with _hf:
        for attempt in range(2):
            with tempfile.TemporaryFile() as log:
                p = subprocess.Popen(cmd, cwd=str(TOOLROOT), stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, creationflags=NOWIN, start_new_session=os.name != "nt")
                try: code = p.wait(limit)
                except subprocess.TimeoutExpired:
                    stop_tree(p); p.wait(20); code = "timeout"
                log.seek(0); text = log.read().decode("utf-8", "replace")
            if code == 0 and pathlib.Path(out).exists(): return out
    raise VEError(f"HyperFrames could not render this graphic ({code}): {text[-900:]}")


class VEError(Exception):
    pass


def run(cmd, cwd=None, capture=True, binary=False):
    for attempt in range(4):
        p = subprocess.run([str(c) for c in cmd], cwd=str(cwd) if cwd else None, creationflags=NOWIN,
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE if capture else None, stderr=subprocess.PIPE)
        # this Windows build of ffprobe/ffmpeg crashes at random now and then ("stack smashing"): that is not an answer, ask again
        if p.returncode and (p.returncode > 0xC0000000 or p.returncode < 0 or b"stack smashing" in p.stderr or p.returncode in (127, 134)) and attempt < 3:
            time.sleep(0.2); continue
        break
    if p.returncode:
        raise VEError(f"{pathlib.Path(str(cmd[0])).name} failed: " + p.stderr.decode("utf-8", "replace")[-1800:])
    return p.stdout if binary else (p.stdout or b"").decode("utf-8", "replace")


def ff(*args, cwd=None):
    return run(["ffmpeg", "-v", "error", "-nostdin", "-y", *args], cwd=cwd)


def probe(path):
    d = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path]))
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    out = {"duration": float(d["format"].get("duration", 0) or 0), "audio": any(s["codec_type"] == "audio" for s in d["streams"]),
           "width": 0, "height": 0, "fps": 30.0, "transfer": "", "frames": 0}
    if v:
        w, h = int(v["width"]), int(v["height"])
        rot = next((int(float(s["rotation"])) for s in v.get("side_data_list", []) if "rotation" in s), 0)
        if abs(rot) % 180 == 90:
            w, h = h, w
        n, m = (v.get("avg_frame_rate") or "30/1").split("/")
        out.update(width=w, height=h, fps=float(n) / float(m or 1) if float(m or 0) else 30.0,
                   transfer=v.get("color_transfer", ""), frames=int(v.get("nb_frames", 0) or 0),
                   vduration=float(v.get("duration", 0) or 0))
    return out


def color_filter(transfer):
    """iPhone HDR -> SDR. npl=203 + hable is the user-approved setting: brighter ones wash faces out."""
    if transfer in ("arib-std-b67", "smpte2084"):
        return (f"zscale=tin={transfer}:min=bt2020nc:pin=bt2020:rin=tv:t=linear:npl=203,format=gbrpf32le,"
                "zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,"
                "eq=contrast=1.06:saturation=1.08:gamma=1.04")
    return "format=yuv420p"


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "project"


def sha(obj):
    return hashlib.sha1(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]


def stamp(path):
    st = pathlib.Path(path).stat()
    return [str(path), st.st_size, int(st.st_mtime)]


_wlock = threading.RLock()


class Project:
    """A folder with raw/ references/ B-roll/ (footage, never modified) and work/ exports/ (ours)."""

    def __init__(self, root):
        self.root = pathlib.Path(root).resolve()
        self.work, self.exports = self.root / "work" / "edit", self.root / "exports"
        self.beats = self.work / "beats"

    def p(self, name):
        return self.work / name

    def load(self, name, default=None):
        f = self.p(name)
        with _wlock:
            if not f.exists():
                if default is None:
                    raise VEError(f"{name} is missing in {self.work}. Run the earlier step first.")
                return json.loads(json.dumps(default))
            return json.loads(f.read_text(encoding="utf-8"))

    def save(self, name, data):
        with _wlock:
            self.work.mkdir(parents=True, exist_ok=True)
            tmp = self.p(name + ".tmp")
            tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False, default=lambda o: o.item()), encoding="utf-8")
            for i in range(20):          # OneDrive can hold a file for a moment
                try:
                    os.replace(tmp, self.p(name)); return
                except PermissionError:
                    time.sleep(0.1)
            raise VEError(f"could not write {name}: the file is locked")

    def meta(self):
        return self.load("project.json")

    def style(self):
        return load_style(self.meta()["style"])


def load_style(sid):
    f = STYLES / f"{sid}.json"
    if not f.exists():
        raise VEError(f"Unknown style '{sid}'. Available: " + ", ".join(sorted(x.stem for x in STYLES.glob('*.json'))))
    return json.loads(f.read_text(encoding="utf-8"))


def all_styles():
    return [json.loads(f.read_text(encoding="utf-8")) for f in sorted(STYLES.glob("*.json"))]
