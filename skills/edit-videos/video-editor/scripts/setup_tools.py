"""Get what the editor needs: Python packages, HyperFrames, browsers, fonts and sounds. Safe to run again."""
import argparse, hashlib, platform, shutil, ssl, urllib.request
from common import *

WIN = os.name == "nt"; problems = []


def problem(s): problems.append(s); print("  PROBLEM:", s, flush=True)


def sh(what, cmd, cwd=None):
    print("-", what, flush=True)
    try: r = subprocess.run([str(c) for c in cmd], cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except OSError as e: problem(f"{what}: {e}"); return None
    out = r.stdout.decode("utf-8", "replace")
    if r.returncode: problem(f"{what}: " + out.strip()[-500:]); return None
    return out


def main(args):
    p = argparse.ArgumentParser(prog="ve.py setup"); p.add_argument("--no-torch", action="store_true"); a = p.parse_args(args)
    if sys.version_info < (3, 10): raise VEError("Python 3.10 or newer is needed (3.11 or 3.12 is safest). This is " + platform.python_version())
    want = json.loads((SKILL / "downloads.json").read_text(encoding="utf-8")); home = TOOLROOT; home.mkdir(parents=True, exist_ok=True)
    py = home / ".venv" / ("Scripts/python.exe" if WIN else "bin/python")
    if not py.exists(): sh("Python environment", [sys.executable, "-m", "venv", home / ".venv"])
    if not py.exists(): raise VEError("Could not make a Python environment. On Debian or Ubuntu: sudo apt install python3-venv")
    pip = [py, "-m", "pip", "install", "-q", "--disable-pip-version-check"]
    sh("Python packages (a few minutes)", pip + ["certifi", "numpy", "pillow", "faster-whisper", "playwright", "yt-dlp"])
    if not a.no_torch: sh("people finder, keeps everyone in frame (large)", pip + ["torch", "torchvision"] + ([] if sys.platform == "darwin" else ["--index-url", "https://download.pytorch.org/whl/cpu"]))
    print("- fonts and sounds", flush=True)
    ca = subprocess.run([str(py), "-m", "certifi"], capture_output=True, text=True).stdout.strip()
    ctx = ssl.create_default_context(cafile=ca if ca and pathlib.Path(ca).exists() else None)
    blob = lambda b: hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()
    for rel, url, sha1 in want["files"]:
        f = SKILL / rel
        if f.exists() and blob(f.read_bytes()) == sha1: keep(f); continue
        for attempt in (1, 2, 3):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "video-editor-setup"}), timeout=60, context=ctx) as r: b = r.read()
                if blob(b) != sha1: raise ValueError("not the expected file, so it was not saved")
                f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(b); keep(f); break
            except Exception as e:
                if attempt == 3: problem(f"{rel}: {e}")
    npm, node = shutil.which("npm"), shutil.which("node")
    if npm and node:
        if not (home / "package.json").exists(): (home / "package.json").write_text('{"name": "video-studio", "private": true}\n')
        sh("HyperFrames, for animated graphics", [npm, "install", "--no-audit", "--no-fund", "hyperframes@" + want["hyperframes"]], cwd=home)
        cli = home / "node_modules/hyperframes/bin/hyperframes.mjs"
        if cli.exists(): sh("browser for graphics", [node, cli, "browser", "ensure"], cwd=home)
    else: problem("Node.js 22 or newer is missing: " + ("winget install OpenJS.NodeJS.LTS" if WIN else "brew install node" if sys.platform == "darwin" else "get it from https://nodejs.org"))
    sh("browser for stills", [py, "-m", "playwright", "install", "chromium"])
    hf = home / "tools/hyperframes"
    if shutil.which("git") and not hf.exists() and sh("HyperFrames looks and guides", ["git", "clone", "-q", "--filter=blob:none", "--no-checkout", "https://github.com/heygen-com/hyperframes.git", hf]) is not None:
        sh("  choose the guides", ["git", "-C", hf, "sparse-checkout", "set", "skills"]); sh("  fetch the guides", ["git", "-C", hf, "checkout", "-q", want["hyperframes_commit"]])
    how = "winget install Gyan.FFmpeg" if WIN else "brew install ffmpeg-full" if sys.platform == "darwin" else "sudo apt install ffmpeg"
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")): problem(f"FFmpeg is missing: {how} , then open a new terminal")
    else:
        have = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
        miss = [x for x in ("zscale", "tonemap", "ass", "loudnorm") if not re.search(rf"^\s*\S+\s+{x}\s", have, re.M)]
        if miss: problem(f"this FFmpeg lacks {', '.join(miss)} (captions and iPhone colour need them): {how}")
    out = sh("final check", [py, SKILL / "scripts/ve.py", "doctor"])
    if out: print(out)
    if problems: print("NOT FINISHED. Fix these, then run setup again:"); [print("  *", x) for x in problems]; return 1
    print(f"READY. Tools and new projects: {home}"); return 0
