---
name: video-editor
description: Edit a recording into a finished video on this computer - rough cut, storyboard, motion graphics, captions, music, export. Use whenever the user wants a clip, reel, short, interview or talking-head video edited, trimmed, cut down, captioned, or given graphics, or asks to remove dead air, bad takes or filler words, reopen or change a video made here, make another version, or save a look as a template.
argument-hint: "<recording or folder> [what the video should be]"
---

# video-editor

Turns raw footage into a finished video with three points where the user decides: the cut, the storyboard, the final. Everything runs locally and free. The original files are only ever read.

Every command (`${CLAUDE_SKILL_DIR}` is this skill's own folder; use `python3` on Mac and Linux):

```bash
python "${CLAUDE_SKILL_DIR}/scripts/ve.py" <command>
```

Read `references/taste.md` before the first edit of a session: it holds the starting rules. Then read `~/video-studio/taste.md` if it exists: it holds what this user has approved and rejected, and it wins.

## 1. Set up

- **First time on a computer:** if `doctor` says the tools are missing, tell the user that setup makes `~/video-studio` and downloads about 5 GB (Python packages, HyperFrames, browsers, fonts, sounds), and get a yes. Then run `setup`; it takes several minutes, and can be run again to continue. `--no-torch` skips the largest part, the people finder.
- `doctor` once per session, `doctor --clip <file>` if anything seems off.
- `new "<name>"` makes the project folder with `raw/ references/ B-roll/ work/ exports/`. If the footage already has a folder, use that folder as the project instead. Never move, rename or edit footage; put copies in `raw/` only if asked.
- Work out from the request: which recordings, in what order, for where (size), about how long, what style. Ask only what you cannot infer. No style named? Suggest two from `styles` and offer the style menu (`/style-menu`).
- A reference video or link: study it with `watch "<link>"` (the claude-video skill) and note its pacing, layout, caption style and hook. Take the approach, never its footage, characters or artwork.

## 2. Rough cut

`roughcut "<project>" <recordings in order> --style <id> [--hook "words of the take to keep"]`

It transcribes, removes dead air, false starts, repeated takes and clean filler words, keeps reactions and answers without words, and checks every join. Then do the part a script cannot:

- Read the whole transcript. Fix misheard words and names in `words.json`. Look for a better take it kept twice, countdowns, off-camera talk, and lines that do not serve the video. Edit `clips` in `cutlist.json` (order in the list is the order in the video), and look at frames when you are unsure.
- `serve "<project>"` in the background, and give the user the address. They can drag clip edges, split, undo, and put words back. Say in one or two lines what you cut and what you want them to check.

**Do not wait idle: start the storyboard while they review.**

## 3. Storyboard

`storyboard "<project>"` splits the cut into beats. Now plan each one in `storyboard.json` (format: `references/storyboard.md`):

- Give a beat a graphic only when it makes the line clearer: a name, a number, a list, steps, a comparison, a place. Leave the others as speaker only. Most talking-head videos want a graphic on a third to a half of their beats.
- Time items to the words with `on`. Write `moves` in plain words. Put what is not there in `missing`.
- For ideas: `motion search <words>` finds prompt-motion.com examples, `motion show <link>` reads one prompt. Use it as inspiration and build your own; do not copy a creator's design or store their prompt.
- Need something the built-in graphics cannot do? Build it as a HyperFrames composition (its guides are in `~/video-studio/tools/hyperframes/skills`), render it, and use the file as `broll`.

`stills "<project>"` redraws the pictures; look at them yourself and fix covered faces, crowding and wrong words before pointing the user to the Storyboard tab. After they trim, run `show` and repair any beat whose words changed.

**Wait for both approvals.** `render` refuses without them. The user approves with the button, or by telling you (then run `approve`). Use `--force` only if they said to skip reviews.

## 4. Edit

- `render "<project>" --draft` makes the preview in the Editor tab. Every beat is its own cached clip: only changed beats render again.
- Watch it before they do: pull frames from the start, every graphic, every join and the end. Fix what is wrong first.
- Their notes are in `notes.json` with a time and a beat; `show` lists the open ones. Change those beats only, render again, mark each note `"done": true`, and say what you changed.
- Music: use a file they supply. If they have none, suggest a royalty-free track they can use, or finish without music.
- `render "<project>"` without `--draft` exports to `exports/<name>-v1.mp4`, then v2 and so on. It reports frame count, sound position at every beat and loudness. If it says SYNC PROBLEM, fix it before delivering.

## 5. Finish

- Give them the file, its length and size, and anything they should know (soft source footage, a name to confirm).
- Ask once: **"Want to keep this look as a template?"** If yes: `template "<project>" <id> "<Name>"`, then `menu`. It saves fonts, colours, motion and captions, never footage or notes.
- If they corrected your taste, add it to `~/video-studio/taste.md`, which updates of this skill never touch.

## Around it

| Want | Use |
|---|---|
| See every look, moving | `/style-menu` |
| Study or answer questions about a video | `/claude-video` |
| An AI presenter, or a Higgsfield viral preset | `/short-studio` |
| AI-made b-roll, pictures or sound effects (paid, asks first) | `/higgsfield`, saved into the project's `B-roll/` |

