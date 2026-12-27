#!/usr/bin/env python3
"""Install the skills in this repository into an AI agent's skills folder.

  python3 install.py list                       every skill, by category
  python3 install.py install                    install all of them
  python3 install.py install captions sound     whole categories
  python3 install.py install earshot shorts     single skills
  python3 install.py tools                      yt-dlp, Whisper and Earshot, in a private folder
  python3 install.py check                      what is installed, what is missing
  python3 install.py sync                       match this repository: add new, update changed, put back missing files, drop removed
  python3 install.py autoupdate                 run sync every time Claude Code starts (see docs/LIBRARY.md)

Options: --target DIR   skills folder (default ~/.claude/skills)
         --force        replace a skill that is already there (the old one is kept as a backup)
         --full         tools: also OpenAI Whisper and Earshot's listening side (several GB)

Needs Python 3.9 or newer, on macOS, Windows or Linux. It copies files and runs nothing from them.
"""
import argparse, hashlib, json, os, shutil, stat, subprocess, sys, tempfile, time, urllib.parse, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = Path.home() / ".agent-video"
LIBRARY = DATA / "library"          # the managed clone that sync keeps up to date
STATE = DATA / "installed.json"     # what this script installed, and which version
BOOK = json.loads((HERE / "catalog.json").read_text(encoding="utf-8"))
SKILLS = {s["name"]: s for s in BOOK["skills"]}
CATEGORIES = {c["id"]: c["title"] for c in BOOK["categories"]}
EARSHOT = SKILLS["earshot"]["commit"]


def run(*cmd, cwd=None):
    p = subprocess.run([str(c) for c in cmd], cwd=cwd, env=dict(os.environ, GIT_TERMINAL_PROMPT="0"),
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode: raise RuntimeError((p.stderr or p.stdout).strip()[-400:] or f"{cmd[0]} failed")
    return p.stdout.strip()


def unlock(func, path, _):
    os.chmod(path, stat.S_IWRITE)   # git marks files read-only on Windows
    func(path)


def fetch(skill, into):
    """Get a skill that is only a pointer here from its author's repository, at the listed commit."""
    sub = skill["source_path"]; into.mkdir(parents=True)
    run("git", "init", "-q", ".", cwd=into)
    run("git", "config", "core.longpaths", "true", cwd=into)
    run("git", "config", "core.autocrlf", "false", cwd=into)
    run("git", "remote", "add", "origin", skill["source"] + ".git", cwd=into)
    if sub != ".": run("git", "sparse-checkout", "set", "--no-cone", f"/{sub}/", cwd=into)
    for attempt in range(3):
        try:
            run("git", "fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", skill["commit"], cwd=into)
            run("git", "checkout", "-q", "FETCH_HEAD", cwd=into); break
        except RuntimeError:
            if attempt == 2: raise
            time.sleep(2 ** (attempt + 1))
    return into if sub == "." else into / sub


def sounds(folder):
    """Fetch the few sound files whose licence does not allow a copy here."""
    script = folder / "get_sounds.py"
    if script.is_file():
        try: return "sounds: " + run(sys.executable, "-I", script).split(":", 1)[-1].strip()
        except RuntimeError as e: return f"sounds NOT fetched, run {script} later ({str(e)[-120:]})"


def version(folder):
    """A fingerprint of a skill's files, to notice changes."""
    h = hashlib.sha256()
    for f in sorted(p for p in folder.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
        h.update(f.relative_to(folder).as_posix().encode() + b"\0" + f.read_bytes() + b"\0")
    return h.hexdigest()


def read_state():
    try: return json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError): return {}


def write_state(state):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp"); tmp.write_text(json.dumps(state, indent=1, sort_keys=True), encoding="utf-8"); os.replace(tmp, STATE)


def set_aside(dest):
    backup = DATA / "backups" / f"{dest.name}-{time.strftime('%Y%m%d-%H%M%S')}"
    backup.parent.mkdir(parents=True, exist_ok=True); shutil.move(str(dest), str(backup))


def place(name, dest):
    """Put one skill in place. An older copy is moved to the backups folder first."""
    s, tmp = SKILLS[name], Path(tempfile.mkdtemp(prefix="agent-video-"))
    try:
        src = fetch(s, tmp / "repo") if s["pointer"] else HERE / s["path"]
        if not (src / "SKILL.md").is_file(): raise RuntimeError("SKILL.md is missing")
        if dest.exists(): set_aside(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src, dest, ignore=shutil.ignore_patterns(".git", ".github", "__pycache__"))
        return sounds(dest)
    finally: shutil.rmtree(tmp, onerror=unlock)


def repair(name, dest):
    """Put back files that went missing from an installed skill. Files that are still there are left as they are."""
    s, src = SKILLS[name], HERE / SKILLS[name]["path"]
    if s["pointer"]:   # its files are not in this repository, so only a lost SKILL.md can be noticed
        if (dest / "SKILL.md").is_file(): return False
        place(name, dest); return True
    lost = [f for f in src.rglob("*") if f.is_file() and not {".git", ".github", "__pycache__"} & set(f.relative_to(src).parts)
            and not os.path.lexists(dest / f.relative_to(src))]
    for f in lost:
        to = dest / f.relative_to(src); to.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(f, to)
    return bool(lost)


def pick(names):
    if not names or "all" in names: return list(SKILLS)
    out = []
    for n in names:
        # a category wins over a skill of the same name: "captions" is both
        if n in CATEGORIES: out += [s for s in SKILLS if SKILLS[s]["category"] == n]
        elif n in SKILLS: out.append(n)
        else: sys.exit(f"'{n}' is not a skill or a category. Run: python3 install.py list")
    return list(dict.fromkeys(out))


def install(a):
    target = Path(a.target).expanduser(); state = read_state(); new, kept, failed = [], [], []
    for name in pick(a.names):
        dest = target / name; md = dest / "SKILL.md"
        pointer_only = md.is_file() and "This folder is a pointer" in md.read_text(encoding="utf-8", errors="replace")
        if dest.exists() and not a.force and not pointer_only: kept.append(name); continue
        try:
            note = place(name, dest); new.append(name); state[str(dest)] = version(HERE / SKILLS[name]["path"])
            print(f"  installed  {name}" + (f"   ({note})" if note else ""), flush=True)
        except (RuntimeError, OSError) as e: failed.append(name); print(f"  FAILED     {name}: {e}")
    write_state(state)
    print(f"\n{len(new)} installed, {len(kept)} already there, {len(failed)} failed\nFolder: {target}")
    if new: print("Restart your agent so it sees them.")
    if failed: sys.exit("Run the same command again to retry only: " + ", ".join(failed))


def sync(a):
    """Quiet when nothing changed. Never touches a skill that this script did not install."""
    if HERE == LIBRARY.resolve() and not a.no_pull:
        try:
            before = run("git", "rev-parse", "HEAD", cwd=HERE)
            run("git", "-c", "http.lowSpeedLimit=1000", "-c", "http.lowSpeedTime=15", "fetch", "-q", "--depth", "1", "origin", "HEAD", cwd=HERE)
            run("git", "reset", "-q", "--hard", "FETCH_HEAD", cwd=HERE)
            if run("git", "rev-parse", "HEAD", cwd=HERE) != before:   # this script may be newer too
                sys.exit(subprocess.call([sys.executable, str(HERE / "install.py"), "sync", "--no-pull", "--target", a.target]))
        except RuntimeError as e: print(f"Skill library: could not check GitHub, using the saved copy ({str(e).strip().splitlines()[0][-120:]})")
    target = Path(a.target).expanduser(); state = read_state(); added, updated, repaired, removed, failed = [], [], [], [], []
    for name, s in SKILLS.items():
        dest = target / name; key = str(dest); want = version(HERE / s["path"])
        if dest.exists() and state.get(key, want) == want:
            try:
                if key in state and repair(name, dest): repaired.append(name)
            except (RuntimeError, OSError) as e: failed.append(f"{name} ({str(e)[-80:]})")
            continue
        try: (updated if dest.exists() else added).append(name); place(name, dest); state[key] = want
        except (RuntimeError, OSError) as e:
            (updated if name in updated else added).remove(name); failed.append(f"{name} ({str(e)[-80:]})")
    for key in [k for k in state if Path(k).parent == target and Path(k).name not in SKILLS]:
        if Path(key).exists(): set_aside(Path(key)); removed.append(Path(key).name)
        del state[key]
    write_state(state)
    for word, names in (("added", added), ("updated", updated), ("repaired", repaired), ("removed", removed), ("failed", failed)):
        if names: print(f"Skill library: {word} {len(names)}: {', '.join(names)}")


def autoupdate(a):
    """Add one SessionStart hook to the user's Claude Code settings. Everything else in the file stays."""
    if HERE != LIBRARY.resolve(): sys.exit(f"Clone this repository to {LIBRARY} first, then run it from there. See docs/LIBRARY.md")
    f = Path.home() / ".claude" / "settings.json"; f.parent.mkdir(parents=True, exist_ok=True)
    try: data = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    except ValueError: sys.exit(f"{f} is not valid JSON. Fix it first; nothing was changed.")
    starts = data.setdefault("hooks", {}).setdefault("SessionStart", [])
    if any(str(HERE / "install.py") in h.get("command", "") for g in starts for h in g.get("hooks", [])): print("Already on."); return
    starts.append({"matcher": "startup|resume", "hooks": [{"type": "command", "command": f'"{sys.executable}" "{HERE / "install.py"}" sync', "timeout": 120}]})
    f.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8"); print(f"On. Added to {f}")


def tools(a):
    venv = DATA / "venv"; folder = venv / ("Scripts" if os.name == "nt" else "bin")
    py = folder / ("python.exe" if os.name == "nt" else "python"); failed = []
    if not py.exists(): run(sys.executable, "-m", "venv", venv)
    extra = "[listen,measure,images,mcp]" if a.full else ""
    wanted = ["yt-dlp", "faster-whisper", "pillow", "imageio-ffmpeg", f"earshot{extra} @ git+https://github.com/Leonxlnx/earshot@{EARSHOT}"]
    for w in wanted + (["openai-whisper"] if a.full else []):
        print("> pip install", w.split(" @")[0], flush=True)
        try: run(py, "-m", "pip", "install", "-q", w)
        except RuntimeError as e: failed.append(w.split(" @")[0]); print("    FAILED:", e)
    print(f"\nPrograms are in: {folder}\nAdd that folder to PATH, or call them by full path.")
    if failed: sys.exit("Not installed: " + ", ".join(failed))


def check(a):
    print("Programs")
    for p, why in (("git", "downloads"), ("node", "HyperFrames and Remotion, 22 or newer"), ("ffmpeg", "every video skill, 7 or newer for lemo-opuscar"), ("ffprobe", "comes with ffmpeg")):
        found, v = shutil.which(p), why
        if found:
            try: v = run(found, "-version" if p.startswith("ff") else "--version").splitlines()[0][:60]
            except (RuntimeError, OSError): v = "found, but it does not run"
        print(f"  {'ok' if found else 'NO'}  {p:8} {v}")
    print("\nSkills"); target = Path(a.target).expanduser()
    for c in CATEGORIES:
        names = pick([c]); missing = [n for n in names if not (target / n / "SKILL.md").is_file()]
        print(f"  {c:18} {len(names) - len(missing)}/{len(names)}" + (f"   missing: {', '.join(missing)}" if missing else ""))


def show(a):
    for c, title in CATEGORIES.items():
        print(f"\n{title}  [{c}]")
        for n in pick([c]): print(f"  {n:38} {SKILLS[n]['what']}")


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["list", "install", "tools", "check", "sync", "autoupdate"]); p.add_argument("names", nargs="*")
    p.add_argument("--target", default=str(Path.home() / ".claude" / "skills"))
    p.add_argument("--force", action="store_true"); p.add_argument("--full", action="store_true")
    p.add_argument("--no-pull", action="store_true", help=argparse.SUPPRESS)
    a = p.parse_args()
    try: {"list": show, "install": install, "tools": tools, "check": check, "sync": sync, "autoupdate": autoupdate}[a.command](a)
    except BrokenPipeError: os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
