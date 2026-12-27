---
name: style-menu
description: Show the user every video style, motion graphic, HyperFrames look and editing skill they have as a visual page with moving previews and a line to copy for each. Use when they ask what styles or looks there are, want to pick or compare a style before editing, say "style menu", "show me the options" or "what can you make", or after a new template is saved.
---

# style-menu

Needs the `video-editor` skill in the folder next to this one, already set up.

Opens a page where every look plays, so the user picks with their eyes before their video is touched.

```bash
python "${CLAUDE_SKILL_DIR}/../video-editor/scripts/ve.py" menu
```

It renders a preview for anything new or changed, rebuilds `menu/index.html` in this folder and opens it. With nothing new it takes a few seconds; `--no-render` skips previews, `--no-open` only builds.

On the page: styles (the user's approved ones first, then new ones, then saved templates), motion graphics, HyperFrames looks, prompt-motion.com ideas and the installed video skills. They can filter, search, heart favourites and copy the line under any of them.

Then:

1. Tell them it is open and ask which one they want, or suggest two that fit their footage and why.
2. When they paste a line or name a style, carry on with the video-editor skill using that style id.
3. "Something like X but ..." : copy the closest `video-editor/styles/<id>.json` to a new id with `"group": "New styles"`, change it, and run the menu again so they see it.

The previews use short clips of the user's own footage, set in `video-editor/config.json` under `samples`. They stay on this computer: do not publish the page.
