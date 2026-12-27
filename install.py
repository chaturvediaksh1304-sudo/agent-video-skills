#!/usr/bin/env python3
"""Install the skills in this repository into an AI agent's skills folder.

  python3 install.py list                       every skill, by category
  python3 install.py install                    install all of them
  python3 install.py install captions sound     whole categories
  python3 install.py install earshot shorts     single skills
  python3 install.py tools                      yt-dlp, Whisper and Earshot, in a private folder
  python3 install.py check                      what is installed, what is missing

Options: --target DIR   skills folder (default ~/.claude/skills)
         --force        replace a skill that is already there (the old one is kept as a backup)
         --full         tools: also OpenAI Whisper and Earshot's listening side (several GB)

Needs Python 3.9 or newer, on macOS, Windows or Linux. It copies files and runs nothing from them.
"""
import argparse, json, os, shutil, stat, subprocess, sys, tempfile, time, urllib.parse, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = Path.home() / ".agent-video"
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
    target = Path(a.target).expanduser(); new, kept, failed = [], [], []
    for name in pick(a.names):
        s, dest = SKILLS[name], target / name
        pointer_only = dest.is_dir() and "This folder is a pointer" in (dest / "SKILL.md").read_text(encoding="utf-8", errors="replace") if (dest / "SKILL.md").is_file() else False
        if dest.exists() and not a.force and not pointer_only: kept.append(name); continue
        tmp = Path(tempfile.mkdtemp(prefix="agent-video-"))
        try:
            src = fetch(s, tmp / "repo") if s["pointer"] else HERE / s["path"]
            if not (src / "SKILL.md").is_file(): raise RuntimeError("SKILL.md is missing")
            if dest.exists():
                backup = DATA / "backups" / f"{name}-{time.strftime('%Y%m%d-%H%M%S')}"
                backup.parent.mkdir(parents=True, exist_ok=True); shutil.move(str(dest), str(backup))
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(src, dest, ignore=shutil.ignore_patterns(".git", ".github", "__pycache__"))
            note = sounds(dest); new.append(name)
            print(f"  installed  {name}" + (f"   ({note})" if note else ""), flush=True)
        except (RuntimeError, OSError) as e: failed.append(name); print(f"  FAILED     {name}: {e}")
        finally: shutil.rmtree(tmp, onerror=unlock)
    print(f"\n{len(new)} installed, {len(kept)} already there, {len(failed)} failed\nFolder: {target}")
    if new: print("Restart your agent so it sees them.")
    if failed: sys.exit("Run the same command again to retry only: " + ", ".join(failed))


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
    p.add_argument("command", choices=["list", "install", "tools", "check"]); p.add_argument("names", nargs="*")
    p.add_argument("--target", default=str(Path.home() / ".claude" / "skills"))
    p.add_argument("--force", action="store_true"); p.add_argument("--full", action="store_true")
    a = p.parse_args()
    try: {"list": show, "install": install, "tools": tools, "check": check}[a.command](a)
    except BrokenPipeError: os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
