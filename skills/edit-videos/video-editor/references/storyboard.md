# storyboard.json

`work/edit/storyboard.json` holds `{"beats": [...]}`. Edit it directly; the player reloads by itself. Run `components` for every graphic with its props.

```json
{"beats": [
  {"id": "open", "type": "card", "duration": 2.4, "visual": {"component": "title-card", "props": {"tag": "...", "line1": "...", "line2": "..."}}, "moves": "Lines rise in turn"},
  {"id": "b01", "anchor": {"word": 0, "text": "So who's more likely"}, "visual": {"component": "none"}, "moves": "", "missing": ""},
  {"id": "b02", "anchor": {"word": 14, "text": "First, the four"}, "visual": {"component": "checklist", "props": {"title": "Four tools", "items": [{"text": "HyperFrames", "on": "hyperframes"}, {"text": "FFmpeg", "at": 2.1}]}}}
]}
```

- `id` never changes once made: it is how notes and cached clips stay attached. New beats get new ids.
- `anchor.word` is a word `id` from `words.json`. A beat runs from its anchor to the next anchor, so trims carry over. If all its words are trimmed it shows as trimmed out, and comes back when they do.
- `type: "card"` is a screen of its own with no speech. It travels with the beat after it. Give it `duration`.
- Timing inside a graphic: `on` is a word or phrase said **in that beat**, `at` is seconds. `show` warns when the word is not said there.
- Graphics with their own rules: `callout` points at `x`,`y` in percent of the picture, so check the still and move it if the camera moves; `timeline` items are written `date: event`; `trend` and `bars` items are `{"label", "value"}`; `countdown` and `ticker` last the whole beat; numbers in `stat`, `ring`, `poll`, `trend` must be real, never invented.
- Other fields: `broll: {"src", "start", "fit": "cover|contain"}` shows other footage while the speaker keeps talking; `zoom` (1 to 1.3, a still punch-in); `focus` and `focus_y` (0 to 1, where to crop); `fit: "contain"`; `captions: false`; `mute: true`; `fade_in` / `fade_out` seconds; `sfx: [{"name": "whoosh-short", "at": 0.1, "gain_db": -12}]` (names: `sfx` command); `missing: "what we need"`.
- Files are looked up in the project, then `B-roll/`, then `references/`.
- Whole-video settings go in `project.json` under `settings`: `music: {"file": "...", "gain_db": -9, "duck": true}`.

Words the captions get wrong: fix them in the player (select, Fix spelling) or edit `w` in `words.json`. `"hidden": true` leaves a word out of the captions while it is still heard.
