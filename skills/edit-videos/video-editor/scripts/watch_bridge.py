"""Study a video with the claude-video skill, locally; transcribe with our faster-whisper when it has no captions."""
import pathlib, tempfile
from common import *


def main(args):
    if not args: raise VEError("Give a link or a file.")
    near = [SKILL.parent, SKILL.parent.parent / "watch-videos", pathlib.Path.home() / ".claude/skills", pathlib.Path.home() / ".agents/skills"]
    w = next((d / "claude-video/scripts/watch.py" for d in near if (d / "claude-video/scripts/watch.py").exists()), near[0] / "claude-video/scripts/watch.py")
    if not w.exists(): raise VEError("The claude-video skill is not installed.")
    env = {**os.environ, "PATH": str(pathlib.Path(sys.executable).parent) + os.pathsep + os.environ["PATH"], "PYTHONUTF8": "1"}
    base = pathlib.Path(tempfile.gettempdir()) / "claude-video"; base.mkdir(exist_ok=True)
    extra = [] if "--engine" in args else ["--engine", "local"]
    if not any(a.startswith("--whisper") for a in args): extra.append("--no-whisper")
    if "--out-dir" not in args: extra += ["--out-dir", str(base)]
    t0 = time.time()
    p = subprocess.run([sys.executable, str(w), *args, *extra], env=env, stdout=subprocess.PIPE, stdin=subprocess.DEVNULL, creationflags=NOWIN)
    rep = p.stdout.decode("utf-8", "replace"); print(rep)
    if p.returncode: return p.returncode
    if "--whisper" not in " ".join(args) and not re.search(r"^\s*\[\d+:\d\d", rep, re.M):
        src = pathlib.Path(args[0]) if pathlib.Path(args[0]).is_file() else next((f for f in sorted(base.rglob("*"), key=lambda f: -f.stat().st_mtime) if f.suffix.lower() in VIDEO_EXT and f.stat().st_mtime > t0 - 5), None)
        if src:
            import roughcut
            words, dev = roughcut.transcribe(src, "small.en")
            print(f"\n## Transcript (faster-whisper on this computer, {dev})\n"); line = []
            for x in words:
                line.append(x)
                if x["w"][-1:] in ".?!" or len(line) > 22: print(f"[{int(line[0]['s'] // 60)}:{line[0]['s'] % 60:04.1f}] " + " ".join(y["w"] for y in line)); line = []
            if line: print(f"[{int(line[0]['s'] // 60)}:{line[0]['s'] % 60:04.1f}] " + " ".join(y["w"] for y in line))
    return 0
