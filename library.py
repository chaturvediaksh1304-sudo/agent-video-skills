#!/usr/bin/env python3
"""Add skills to this repository, and keep its lists correct. For the owner of the repository.

  python3 library.py add SOURCE --category sound --what "One line on what it is for"
  python3 library.py remove NAME
  python3 library.py build        rewrite the lists from catalog.json
  python3 library.py check        find mistakes before a push

SOURCE is a folder on this computer, owner/repo, owner/repo@skill-name, or a GitHub link to a folder.
Options for add:
  --needs "..."      accounts or programs it needs
  --licence "..."    only when you have read it yourself, for example in the README
  --mine             you wrote it, so it is published under this repository's MIT licence
  --as NAME          use another name, when the name is taken
  --update           replace a skill that is already here
  --new-category "Title: what it is for"     with a new --category

It writes files here and nothing else. It never runs a skill's code, and it never commits or pushes.
A skill with no licence that allows copying is added as a pointer: the files stay with their author.
"""
import argparse, json, os, re, shutil, stat, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CATALOG = ROOT / "catalog.json"
MAX_FILE, MAX_SKILL = 25_000_000, 80_000_000
SECRET = re.compile(r"sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{30,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{35}|xox[abp]-[0-9A-Za-z-]{10,}|hf_[A-Za-z0-9]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY")
# Enough of each text to recognise it. The order matters: the stricter Creative Commons ones first.
LICENCES = [("CC BY-NC-ND", r"NonCommercial-NoDerivatives", False), ("CC BY-ND", r"Attribution-NoDerivatives", False),
            ("CC BY-NC-SA 4.0 (non-commercial)", r"NonCommercial-ShareAlike 4", True), ("CC BY-NC 4.0 (non-commercial)", r"Attribution-NonCommercial 4", True),
            ("CC BY-SA 4.0", r"Attribution-ShareAlike 4", True), ("CC BY 4.0", r"Attribution 4\.0 International", True), ("CC0-1.0", r"CC0 1\.0 Universal", True),
            ("Apache-2.0", r"Apache License\s+Version 2\.0", True), ("MPL-2.0", r"Mozilla Public License,? [Vv]ersion 2\.0", True),
            ("AGPL-3.0", r"GNU AFFERO GENERAL PUBLIC LICENSE\s+Version 3", True), ("LGPL-3.0", r"GNU LESSER GENERAL PUBLIC LICENSE\s+Version 3", True),
            ("GPL-3.0", r"GNU GENERAL PUBLIC LICENSE\s+Version 3", True), ("GPL-2.0", r"GNU GENERAL PUBLIC LICENSE\s+Version 2", True),
            ("MIT", r"Permission is hereby granted, free of charge, to any person obtaining a copy", True),
            ("ISC", r"Permission to use, copy, modify, and/or distribute this software for any", True),
            ("BSD", r"Redistribution and use in source and binary forms", True), ("Unlicense", r"This is free and unencumbered software", True)]


def git(*cmd, cwd=None):
    p = subprocess.run(["git", *map(str, cmd)], cwd=cwd, env=dict(os.environ, GIT_TERMINAL_PROMPT="0"), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode: sys.exit(f"git {cmd[0]} failed: {(p.stderr or p.stdout).strip()[-300:]}")
    return p.stdout.strip()


def unlock(func, path, _): os.chmod(path, stat.S_IWRITE); func(path)
def load(): return json.loads(CATALOG.read_text(encoding="utf-8"))
def write(path, text): path.parent.mkdir(parents=True, exist_ok=True); path.write_text(text.rstrip() + "\n", encoding="utf-8", newline="\n")


def front(md):
    """name and description from the top of a SKILL.md, including folded descriptions."""
    m = re.match(r"\ufeff?---\r?\n(.*?)\r?\n---", md.read_text(encoding="utf-8", errors="replace"), re.S); out = {}
    for key in ("name", "description") if m else ():
        k = re.search(rf"^{key}:[ \t]*(.*(?:\r?\n[ \t]+.*)*)", m[1], re.M)
        if k: out[key] = re.sub(r"\s+", " ", re.sub(r"^[>|][+-]?\s", "", k[1].strip() + " ")).strip().strip("\"'")
    return out


def licence_of(*folders):
    for d in folders:
        for f in sorted(d.glob("[Ll][Ii][Cc][Ee][Nn][CcSs][Ee]*")) + sorted(d.glob("COPYING*")):
            if f.is_file():
                text = f.read_text(encoding="utf-8", errors="replace")
                for name, pattern, ok in LICENCES:
                    if re.search(pattern, text): return name, ok, f
                return "unknown", False, f
    return "none given", False, None


def locate(source, tmp):
    """Returns the skill's folder, the repository's root, its address, commit and the path inside it."""
    if Path(source).expanduser().is_dir(): d = Path(source).expanduser().resolve(); return d, d, None, None, None
    m = re.fullmatch(r"(?:https://github\.com/)?([\w.-]+/[\w.-]+?)(?:\.git)?(?:@([\w.-]+)|/(?:tree|blob)/([^/]+)/(.+?))?/?", source)
    if not m: sys.exit("SOURCE must be a folder, owner/repo, owner/repo@skill, or a GitHub link")
    repo, skill, ref, sub = m.groups(); url = f"https://github.com/{repo}"
    git("clone", "-q", "--depth", "1", *(["--branch", ref] if ref else []), url, tmp / "repo") ; root = tmp / "repo"
    if sub: d = root / re.sub(r"/?SKILL\.md$", "", sub)
    else:
        all_ = sorted(p.parent for p in root.rglob("SKILL.md"))
        hits = [p for p in all_ if skill in (p.name, front(p / "SKILL.md").get("name"))] if skill else all_
        if len(hits) != 1: sys.exit(("No skill found" if not hits else "More than one. Add @NAME for the one you want") + ":\n  " + "\n  ".join(front(p / "SKILL.md").get("name", p.name) for p in all_))
        d = hits[0]
    if root.resolve() not in [d.resolve(), *d.resolve().parents]: sys.exit("that path leaves the repository")
    return d, root, url, git("rev-parse", "HEAD", cwd=root), d.relative_to(root).as_posix()


def problems(folder):
    out, total = [], 0
    for f in folder.rglob("*"):
        rel = f.relative_to(folder).as_posix()
        if {".git", "__pycache__", "node_modules"} & set(f.relative_to(folder).parts): continue
        if f.is_symlink(): out.append(f"{rel} is a link to another file"); continue
        if not f.is_file(): continue
        size = f.stat().st_size; total += size
        if size > MAX_FILE: out.append(f"{rel} is {size // 1_000_000} MB, too big")
        if f.name == ".env" or f.suffix in (".pem", ".p12", ".key"): out.append(f"{rel} looks like a private file")
        elif size < 5_000_000 and SECRET.search(f.read_bytes().decode("utf-8", "ignore")): out.append(f"{rel} contains something that looks like a key")
    if total > MAX_SKILL: out.append(f"the folder is {total // 1_000_000} MB, too big")
    return out


def add(a):
    book = load(); cats = {c["id"]: c for c in book["categories"]}; tmp = Path(tempfile.mkdtemp(prefix="library-"))
    try:
        src, root, url, commit, sub = locate(a.source, tmp)
        if not (src / "SKILL.md").is_file(): sys.exit("there is no SKILL.md in that folder")
        info = front(src / "SKILL.md"); name = a.as_ or info.get("name") or src.name
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,63}", name): sys.exit(f"'{name}' is not a usable name. Use --as")
        if not info.get("description"): sys.exit("SKILL.md has no description, so an agent would never find it")
        old = next((s for s in book["skills"] if s["name"] == name), None)
        if old and not a.update: sys.exit(f"'{name}' is already here ({old['path']}). Use --update to replace it, or --as for another name")
        cat = a.category or (old or {}).get("category")
        if cat not in cats:
            if not (cat and a.new_category and re.fullmatch(r"[a-z0-9-]+", cat)): sys.exit("choose --category from: " + ", ".join(cats))
            title, _, about = a.new_category.partition(":"); book["categories"].append(dict(id=cat, title=title.strip(), about=about.strip() or title.strip()))
        what = a.what or (old or {}).get("what")
        if not what: sys.exit("add --what \"One short line on what it is for\"")
        if a.mine: licence, copy, lfile = "MIT (this repository)", True, None
        elif a.licence: licence, copy, lfile = a.licence, True, licence_of(src, root)[2]
        else: licence, copy, lfile = licence_of(src, root)
        if not copy and not url: sys.exit(f"Licence: {licence}. A folder with no known author or licence cannot be published. Give its GitHub address, or --mine if the owner wrote it")
        bad = problems(src) if copy else []
        if bad: sys.exit("Stopped, nothing was added:\n  " + "\n  ".join(bad))
        dest = ROOT / "skills" / cat / name
        if old: shutil.rmtree(ROOT / old["path"], onerror=unlock)
        elif dest.exists(): sys.exit(f"{dest} exists but is not in catalog.json. Look at it first")
        changes = []
        if copy:
            shutil.copytree(src, dest, ignore=shutil.ignore_patterns(".git", ".github", "node_modules", "__pycache__", ".source.txt", "SOURCE.md"))
            if lfile and not any(dest.glob("LICEN*")): shutil.copy(lfile, dest / "LICENSE")
            if name != info.get("name"):
                md = dest / "SKILL.md"; t = md.read_text(encoding="utf-8"); changes.append(f"renamed from {info.get('name')}")
                write(md, re.sub(r"^name:.*$", f"name: {name}", t, count=1, flags=re.M) if info.get("name") else t.replace("---\n", f"---\nname: {name}\n", 1))
        else:
            write(dest / "SKILL.md", f"---\nname: {name}\ndescription: {json.dumps(info['description'][:300], ensure_ascii=False)}\n---\n\n# {name}: get the real files first\n\nThis folder is a pointer. The author's licence does not clearly allow a copy here ({licence}).\nFetch it from the original, which replaces this folder with the full skill:\n\n```bash\npython3 install.py install {name}\n```\n\nRun that from a clone of this repository. Then open the new `SKILL.md` and follow it.\n\nOriginal: {url}/tree/{commit}/{'' if sub == '.' else sub}")
            changes.append("pointer only, no files copied")
        if url: write(dest / "SOURCE.md", f"# Source\n\n- Original: {url}/tree/{commit}/{'' if sub == '.' else sub}\n- Licence: {licence}\n- Changes here: {'; '.join(changes) or 'none'}")
        entry = dict(name=name, category=cat, path=f"skills/{cat}/{name}", what=what.rstrip("."), needs=a.needs if a.needs is not None else (old or {}).get("needs", ""), source=url, commit=commit, source_path=sub, licence=licence, pointer=not copy)
        if old: book["skills"][book["skills"].index(old)] = entry
        else: book["skills"].append(entry)
        write(CATALOG, json.dumps(book, indent=1, ensure_ascii=False)); build(a)
        print(f"{'Updated' if old else 'Added'} {name} in {cat}. Licence: {licence}" + ("" if copy else " -> added as a pointer, files not copied"))
        run_ = sorted(f.relative_to(dest).as_posix() for f in dest.rglob("*") if f.suffix in (".py", ".sh", ".js", ".mjs", ".ts", ".rb", ".ps1", ".bat"))
        media = sorted(f.relative_to(dest).as_posix() for f in dest.rglob("*") if f.suffix.lower() in (".mp3", ".wav", ".ogg", ".m4a", ".mp4", ".mov", ".ttf", ".otf"))
        if run_: print("Read these before pushing, they can run on a computer:\n  " + "\n  ".join(run_[:25]) + (f"\n  and {len(run_) - 25} more" if len(run_) > 25 else ""))
        if media: print(f"Has {len(media)} sound, video or font files. Check that their own licence allows hosting them: {', '.join(media[:5])}")
    finally: shutil.rmtree(tmp, onerror=unlock)


def remove(a):
    book = load(); s = next((s for s in book["skills"] if s["name"] == a.source), None)
    if not s: sys.exit(f"'{a.source}' is not in the library")
    if (ROOT / s["path"]).is_dir(): shutil.rmtree(ROOT / s["path"], onerror=unlock)
    book["skills"].remove(s); write(CATALOG, json.dumps(book, indent=1, ensure_ascii=False)); build(a); print("Removed", a.source, "(git still has it)")


def between(path, tag, text):
    f = ROOT / path; t = f.read_text(encoding="utf-8"); a, b = f"<!-- {tag} -->", f"<!-- /{tag} -->"
    if t.count(a) != 1 or t.count(b) != 1: sys.exit(f"{path} has lost its {a} markers")
    write(f, t[:t.index(a) + len(a)] + "\n" + text + "\n" + t[t.index(b):])


def build(a):
    book = load(); skills = book["skills"]; n = len(skills); cats = [c for c in book["categories"] if any(s["category"] == c["id"] for s in skills)]
    owner = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8")); repo = book["repository"]
    def table(ss, key): return "| Skill | Use it for | Needs |\n|---|---|---|\n" + "\n".join(f"| [{s['name']}]({s[key]}/SKILL.md){' ↗' if s['pointer'] else ''} | {s['what']} | {s['needs']} |" for s in ss)
    parts = []
    for c in cats:
        ss = [s for s in skills if s["category"] == c["id"]]; note = ""
        nc = [s["name"] for s in ss if "non-commercial" in s["licence"].lower()]
        if nc: note += "\n\n**Non-commercial licence:** " + ("all of them" if len(nc) == len(ss) else ", ".join(nc)) + ". Not for paid client work."
        if any(s["pointer"] for s in ss): note += "\n\n↗ is a pointer: the author gave no licence that allows a copy, so `install.py` gets the files from the original."
        write(ROOT / "skills" / c["id"] / "README.md", f"# {c['title']}\n\n{c['about']}{note}\n\n{table(ss, 'name')}\n\nInstall this group with the script: `python3 install.py install {c['id']}`\n\nOr in Claude Code:\n\n```\n/plugin install {c['id']} --marketplace {repo}\n```\n\n[All categories](../../README.md)")
        parts.append(f"### [{c['title']}](skills/{c['id']}/README.md)\n\n{c['about']}{note}\n\n{table(ss, 'path')}")
    between("README.md", "categories", "| Category | Skills | What for |\n|---|---|---|\n" + "\n".join(f"| [{c['title']}](skills/{c['id']}/README.md) | {sum(s['category'] == c['id'] for s in skills)} | {c['about']} |" for c in cats))
    between("README.md", "skills", "\n\n".join(parts))
    for f in ("README.md", "AGENTS.md"): p = ROOT / f; write(p, re.sub(r"\b\d+ skills(?= that teach|\. A skill is)", f"{n} skills", p.read_text(encoding="utf-8")))
    seen = {}
    for s in skills:
        if s["source"]: seen.setdefault((s["source"], s["commit"], s["licence"]), []).append(s["name"])
    between("LICENSES.md", "sources", "| Original repository | Licence | Skills |\n|---|---|---|\n" + "\n".join(f"| [{u[19:]}]({u}/tree/{c}) | {l} | {', '.join(v)} |" for (u, c, l), v in seen.items()))
    owner["metadata"]["description"] = f"{n} skills for video, sound, captions, YouTube and design"
    owner["plugins"] = [dict(name=c["id"], description=c["about"], source=f"./skills/{c['id']}", strict=False, skills=[f"./{s['name']}" for s in skills if s["category"] == c["id"]]) for c in cats]
    write(ROOT / ".claude-plugin/marketplace.json", json.dumps(owner, indent=2, ensure_ascii=False))


def check(a):
    book = load(); bad = []; names = [s["name"] for s in book["skills"]]
    bad += [f"{n} is listed twice" for n in sorted({n for n in names if names.count(n) > 1})]
    for s in book["skills"]:
        d = ROOT / s["path"]; md = d / "SKILL.md"
        if not md.is_file(): bad.append(f"{s['name']}: no SKILL.md"); continue
        i = front(md)
        if not i.get("description"): bad.append(f"{s['name']}: no description")
        if i.get("name") != s["name"]: bad.append(f"{s['name']}: SKILL.md says its name is {i.get('name')}")
        if s["source"] and not (d / "SOURCE.md").is_file(): bad.append(f"{s['name']}: no SOURCE.md")
        bad += [f"{s['name']}: {p}" for p in problems(d)]
    listed = {s["path"] for s in book["skills"]}
    bad += [f"{p.parent.relative_to(ROOT).as_posix()} is not in catalog.json" for p in (ROOT / "skills").glob("*/*/SKILL.md") if p.parent.relative_to(ROOT).as_posix() not in listed]
    if (ROOT / ".git").exists():
        lost = git("ls-files", "-o", "-i", "--exclude-standard", "skills", cwd=ROOT).splitlines()
        bad += [f"{f} would be left out by a .gitignore. Use: git add -f" for f in lost if "__pycache__" not in f]
    if bad: sys.exit("\n".join(bad))
    print(f"{len(names)} skills, no problems found")


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["add", "remove", "build", "check"]); p.add_argument("source", nargs="?", default="")
    for o in ("--category", "--what", "--needs", "--licence", "--new-category"): p.add_argument(o)
    p.add_argument("--as", dest="as_"); p.add_argument("--mine", action="store_true"); p.add_argument("--update", action="store_true")
    a = p.parse_args()
    if a.command in ("add", "remove") and not a.source: sys.exit("say which skill")
    {"add": add, "remove": remove, "build": build, "check": check}[a.command](a)
