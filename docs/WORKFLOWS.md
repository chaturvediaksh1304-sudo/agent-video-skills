# Workflows

Each one ends the same way: look at frames, measure the sound, say what you did not check.

### A. Launch or promo film from scratch (HyperFrames)

1. **Find the truth.** Read the product's code, site and brand files. Collect real screens, real sample data, the exact logo colours.
2. **Pitch three stories** that are different films, in words only. The user picks, unless they asked for the file straight away.
3. **Write `SPEC.md`:** goal, length, story, look in numbers, objects, motion, shots with times, and a BANNED list (dark void, glow, gradients, rows of cards, invented screens, invented numbers).
4. **Set the clock.** With a voiceover, the voice is the clock. Without one, the music is: find its tempo and land the payoff on a strong beat (`npx hyperframes beats`).
5. **Build** one scene per file in `compositions/`, mounted by `index.html`.
6. **Loop** until clean:

```bash
npx hyperframes check --json
```

```bash
npx hyperframes snapshot --review
```

7. **Look at the frames yourself.** Fix empty moments, covered text, things that appear late.
8. **Render:**

```bash
npx hyperframes render
```

9. **Sound pass** (workflow E), then measure:

```bash
earshot critique renders/film.mp4
```

10. **Write `REVIEW.md`:** what was checked, what was fixed, what was left on purpose, and the source and licence of every sound and picture.

**The HyperFrames rules that break videos most often:** each scene registers one *paused* timeline in `window.__timelines["<id>"]`; every timed element has `class="clip"`, `data-start` and `data-duration`; no random numbers, clocks or network requests; never animate `display` or `visibility` on a clip; scene files live inside `<template>`; every `<audio>` has an `id`; the root carries `data-width`, `data-height` and `data-duration`.

### B. Your own footage to a reel (video-studio)

1. `python studio.py words clip.mov`, then fix misheard words, names first.
2. `python studio.py plan clip.mov --style clean-fullscreen`
3. Read what was said. Remove repeats, put back silences that mean something, choose the strongest opening.
4. **Show the cut as a list and wait for a yes.**
5. `render --draft`, look at the frame sheet, fix, then `render`.

With **video-editor** instead: `ve.py new`, `roughcut`, `serve` for the user to review the cut, `storyboard`, a second approval, `render --draft`, then `render`.

### C. Long video to shorts

1. Transcribe. `yt-shorts` or `shorts` picks moments that stand alone.
2. The user chooses. Do not cut all of them.
3. Cut on pauses, never mid-word. Reframe to 9:16 with the face kept in frame.
4. Captions last, two or three words at a time, clear of the bottom 20% where apps put buttons.

### D. Talking head with graphics

1. Tighten first (`cut-video` or `video-studio`). Graphics on an uncut video get thrown away.
2. `motion-broll`: transcript, plan, **approval before any code**, then clips.
3. Medium density is 4 to 7 graphics a minute. Never cover the face during the key line.

### E. Sound design

1. List every visible action with its time: clicks, typing, wipes, landings, the logo.
2. Get each sound, in this order: your own library, earshot, openverse-audio.
3. Make a few and choose:

```bash
earshot make "a soft ballpoint pen click" --n 4 -o click.wav
```

4. **Vary repeats.** Six identical key presses sound fake. Use different takes and levels.
5. **Line up the loud part of the sound with the picture,** not the start of the file. Many recordings have a slow lead-in.
6. Mix: music under everything, lower under speech. Effects should be felt before they are noticed.
7. Levels: web video commonly sits near -14 LUFS with peaks under -1 dB. Podcasts -16. European broadcast -23. YouTube publishes no official figure.

### F. Podcast

Sync tracks → clean each speaker on their own → level them to each other → edit → music → loudness **last** → encode, tags, chapters. (`interview-multitrack`, `podcast-cleanup`, `loudness-delivery`, `podcast-publishing`)

### G. YouTube video, start to finish

`yt-viral` for ideas → `yt-package` for title and thumbnail **before** the script → `yt-script` → the user films → `cut-video` → `motion-broll` → workflow E → `yt-seo` and `yt-chapters` → **the user** uploads → a week later, `yt-retention` on the exported chart. Shorts come from workflow C.

A new channel has no data, so skip retention, audit and comments until there are videos.

### H. AI-generated clips

1. Check the balance (free). Too low: stop and say so.
2. Write the prompt: subject, action, place, light, camera, 9:16 or 16:9.
3. Get the price. Show price, balance and uploads. Wait for a yes, which covers one job.
4. Generate once. If it looks stuck, check the job. Starting again pays twice.
5. Check hands, faces and any text. Put titles and captions on afterwards, in code.
6. For several shots with one character, make reference pictures first.

### I. HyperFrames to After Effects

Finish and approve the film in HyperFrames, then run `hyperframes-to-after-effects` on a computer with After Effects 2023 or newer. Text stays editable. Compare the result with the render frame by frame.

### Worked example: a 34-second product promo

A promo for a skill-exchange app, made with workflow A. 1920x1080, 30 fps.

- **Story:** she wants guitar lessons and knows Python. She teaches Python, earns credits, spends them on guitar. Money never appears.
- **Look:** the two logo colours are the plot. Orange means teach and earn, teal means learn and spend.
- **Truth:** screens rebuilt from the real front-end code; people and balances from the project's sample data.
- **Clock:** 123 beats a minute; the music opens when the product first appears.
- **Shots:** want 0.0 s → "I'll pay in Python" 3.9 → teach 7.8 → learn 17.6 → swap 23.4 → logo and call to action 27.3
- **Result:** -14.4 LUFS, -1.1 dB peak, 23 of 23 sound measures inside the range of professional launch films.
- **Fixed in review:** guitar strings invisible at the start; a "+3" covering text; an empty shape before a wipe; 0.9 s of blank white before the logo; identical key presses; a click that was too sharp at 0:21.
