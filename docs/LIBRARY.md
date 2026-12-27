# Your own library: automatic updates and adding skills

This repository is the master copy. Every new cloud session installs from it, so adding a skill here adds it everywhere.

```
you ask to add a skill  ->  this repository  ->  every new session, and any agent with the link
```

## Turn on automatic updates

Put this in the setup script of a Claude Code cloud environment, or run it once on your own computer:

```bash
L=~/.agent-video/library; [ -d $L/.git ] || git clone -q --depth 1 https://github.com/chaturvediaksh1304-sudo/agent-video-skills.git $L
```

```bash
python3 ~/.agent-video/library/install.py sync && python3 ~/.agent-video/library/install.py autoupdate
```

`sync` installs everything. `autoupdate` adds one start-up step to `~/.claude/settings.json`, which runs `sync` each time Claude Code starts. It is needed because a cloud environment is saved and reused for about two days, so the setup script alone would miss new skills.

## What sync does

- Adds new skills, updates changed ones, removes ones deleted from the library.
- Leaves alone any skill it did not install.
- Moves the old copy to `~/.agent-video/backups` before replacing anything.
- Says nothing when nothing changed. With no internet it uses the saved copy.
- Puts back files that went missing from a skill it installed. Files you edited stay as they are. For the three skills that are only links to their author's repository, it notices only a missing `SKILL.md`.

To turn it off, delete the `install.py sync` entry in `~/.claude/settings.json`.

**What could go wrong:** whatever is pushed here runs as instructions in every new session. Read a skill before adding it, and be careful who can push.

## Add a skill

Tell Claude: "Add this skill to my library", with a link or a folder. It reads the skill, checks the licence, adds it, tests it and pushes.

By hand, from a clone:

```bash
python3 library.py add OWNER/REPO@SKILL --category sound --what "One short line on what it is for"
```

```bash
python3 library.py check
```

Then commit and push. `python3 library.py --help` has the other options.
