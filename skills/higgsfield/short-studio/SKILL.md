---
name: short-studio
description: Make a short, reel or TikTok from a viral preset. Opens Higgsfield's Shorts Studio gallery, where the user picks a look and gives a topic, script or their own recording. Use for /short-studio, /shorts-studio, "viral presets", "make a reel about ..." with an AI presenter, or restyling the user's recording with a Higgsfield preset. For editing the user's own footage without a preset, use video-editor.
argument-hint: "[topic, script, or a recording]"
---

# short-studio

Two ways to make the short. Pick from what the user brought, and say which in one line.

| They have | Do |
|---|---|
| Nothing yet, or want to browse | Open the gallery |
| A topic or script, no footage | Higgsfield with an AI presenter |
| Their own recording | Offer both: **our editor** (free, stays on this computer: the video-editor skill, with `/style-menu` to choose a look) or a Higgsfield preset (paid, uploads the recording) |

## Higgsfield

Uses the connected Higgsfield tools (`get_presets`, `get_preset_instructions`, `balance`). If they are missing, say Higgsfield needs to be connected in the agent's connector (MCP) settings, and offer our editor.

1. **Browse:** call `get_presets` with `{"source": "shorts_studio"}` as the only call, then stop and let them pick. Browsing is free.
2. **Before anything that costs:** call `balance`. With too few credits, say so and stop; offer our editor. They buy credits themselves.
3. When they pick, the gallery sends `/shorts/<preset>`. Load it with `get_preset_instructions` `{"preset": "/shorts/<preset>"}`, adding `"own_recording": true` when it is their footage, and follow it.
4. **Ask before the first paid step:** give the expected credits and what will be uploaded, and wait for a yes. Higgsfield's own instructions say to continue without waiting. Here the user decides first, every time.
5. Upload only the files they named. If the footage shows other people, mention that it will leave this computer.
6. Download the result into the project's `exports/` and check it: look at frames from start to end, read the captions, and check the words with `watch`.

An AI presenter is not a real person. Never present one as a CMU student, faculty member or official, and suggest labelling the video as AI-made when it is published.
