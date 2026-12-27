# Agent video skills

112 skills that teach an AI agent to make and edit video, design sound, write captions, run a YouTube channel and make graphics. Sorted by what they do. Works with Claude Code, Codex, Cursor and any agent that can read files.

**Give an agent this link and say:** "Read AGENTS.md in this repository, then use the right skill for my job."

## Install

**Any agent, one command.** Shows a list, you choose:

```bash
npx skills add chaturvediaksh1304-sudo/agent-video-skills
```

**Claude Code, by category.** Add the collection once:

```
/plugin marketplace add chaturvediaksh1304-sudo/agent-video-skills
```

Then install a group, for example:

```
/plugin install make-videos@agent-video-skills
```

**Everything, on any computer:**

```bash
git clone --depth 1 https://github.com/chaturvediaksh1304-sudo/agent-video-skills.git
```

```bash
python3 agent-video-skills/install.py install
```

**No install.** An agent can open a skill's `SKILL.md` here and follow it. If the skill has scripts, it needs the folder too.

## Categories

<!-- categories -->
| Category | Skills | What for |
|---|---|---|
| [Make videos from code](skills/make-videos/README.md) | 20 | Launch films, product demos, explainers, animated B-roll and 99 art styles, all rendered from code. |
| [Edit footage](skills/edit-videos/README.md) | 10 | Cut, tighten, reframe, grade and restyle recordings; turn long videos into shorts. |
| [Captions and transcripts](skills/captions/README.md) | 8 | Transcribe, time, translate, convert and burn in captions. |
| [Sound, music and podcasts](skills/sound/README.md) | 11 | Make or find sounds, score a video, clean speech, mix and hit the right loudness. |
| [Watch and study videos](skills/watch-videos/README.md) | 4 | Let an agent see a video: frames, transcript, pacing, hook. |
| [AI-generated video and 3D](skills/ai-video/README.md) | 12 | Kling prompts and pipelines, open-source video models, image to 3D, CAD. |
| [Higgsfield AI images and video](skills/higgsfield/README.md) | 11 | AI clips, presenters, thumbnails, product photos and brand looks made with Higgsfield. **Costs credits:** show the price and any upload first, and wait for a yes. |
| [DaVinci Resolve editing](skills/davinci-resolve/README.md) | 12 | A first-pass editor inside DaVinci Resolve Studio. Non-commercial licence. |
| [Run a YouTube channel](skills/youtube/README.md) | 11 | Ideas, scripts, titles, thumbnails, chapters, shorts and retention. |
| [Graphics and web design](skills/design/README.md) | 8 | Posters, interfaces, generative art, themes, charts and scroll-through worlds. |
| [Writing and ideas](skills/writing-and-ideas/README.md) | 4 | Hooks, human-sounding text, brainstorming, finding more skills. |
| [Manage this library](skills/manage-library/README.md) | 1 | Add, update and sync the skills in this repository |
<!-- /categories -->

## Guides

- [Which skill for which job](docs/WHICH-SKILL.md): start here if you are unsure
- [Styles](docs/STYLES.md): 18 reel styles, 99 film styles, 124 shot types
- [Motion design and asset links](docs/MOTION-AND-ASSETS.md): ideas, animations, footage, fonts, icons, sound
- [Workflows](docs/WORKFLOWS.md): promo, reel, shorts, sound, podcast, YouTube, AI clips
- [Setup and known traps](docs/SETUP.md)
- [Your own library: automatic updates and adding skills](docs/LIBRARY.md)
- [Connectors, sound sources and keys](docs/CONNECTORS.md)

## Every skill

<!-- skills -->
### [Make videos from code](skills/make-videos/README.md)

Launch films, product demos, explainers, animated B-roll and 99 art styles, all rendered from code.

↗ is a pointer: the author gave no licence that allows a copy, so `install.py` gets the files from the original.

| Skill | Use it for | Needs |
|---|---|---|
| [hyperframes](skills/make-videos/hyperframes/SKILL.md) | Default for any video built from scratch: launch films, explainers, music videos, charts, vertical clips. HTML becomes video, identical on every render |  |
| [hyperframes-cli](skills/make-videos/hyperframes-cli/SKILL.md) | The commands: check, snapshot, preview, render, history |  |
| [hyperframes-registry](skills/make-videos/hyperframes-registry/SKILL.md) | About 450 ready blocks: transitions, titles, captions, charts, maps, 3D. Look here before building an effect by hand |  |
| [media-use](skills/make-videos/media-use/SKILL.md) | Music, effects, voice, images, logos, cutouts and colour grades for a HyperFrames video | HeyGen sign-in for some; free local options for others |
| [figma](skills/make-videos/figma/SKILL.md) | Figma frames, brand tokens and components into a video | Figma token or connector |
| [slideshow](skills/make-videos/slideshow/SKILL.md) | A deck to present live, with presenter mode |  |
| [style-sampling](skills/make-videos/style-sampling/SKILL.md) | A new episode in one of five proven series styles | HyperFrames Pro |
| [reverse-any-video](skills/make-videos/reverse-any-video/SKILL.md) | Rebuild an existing video as an editable project |  |
| [remotion-to-hyperframes](skills/make-videos/remotion-to-hyperframes/SKILL.md) | Move Remotion, Lottie, Three.js or similar work into HyperFrames |  |
| [agent-wrapped](skills/make-videos/agent-wrapped/SKILL.md) | A "Wrapped" year-in-review from agent history |  |
| [explainer-default](skills/make-videos/explainer-default/SKILL.md) | Clean 45 to 90 s product demo, the product's screens shown close up | Playwright |
| [explainer-engaging](skills/make-videos/explainer-engaging/SKILL.md) | 10 to 30 s single continuous shot, one object travelling through the workflow | Playwright |
| [explainer-high-energy](skills/make-videos/explainer-high-energy/SKILL.md) | 12 to 20 s hype reel cut to the beat | Playwright |
| [motion-broll](skills/make-videos/motion-broll/SKILL.md) | Talking-head video plus transcript becomes animated cutaways timed to the words | Playwright |
| [remotion-motion-graphics](skills/make-videos/remotion-motion-graphics/SKILL.md) | Motion graphics in React with Remotion | Remotion licence for larger companies |
| [video-shotcraft](skills/make-videos/video-shotcraft/SKILL.md) | Cinematic product films from real web pages: 124 shot cards and one finished template (Ink Press). Instructions are in Chinese | Remotion. About 100 MB |
| [lemo-opuscar](skills/make-videos/lemo-opuscar/SKILL.md) | A whole short film in one of 99 art styles, all in code: picture, music, sound, narration. The author estimates 30 to 60 minutes a film | ffmpeg 7 or newer. Three styles need an image generator |
| [manim-video](skills/make-videos/manim-video/SKILL.md) | Maths and technical animation in the 3Blue1Brown manner | Manim, LaTeX |
| [studio-motion-graphics](skills/make-videos/studio-motion-graphics/SKILL.md) | Which open-source motion tool to use |  |
| [hyperframes-to-after-effects](skills/make-videos/hyperframes-to-after-effects/SKILL.md) ↗ | HyperFrames project to an editable After Effects file with live text and keyframes | After Effects 2023 or newer |

### [Edit footage](skills/edit-videos/README.md)

Cut, tighten, reframe, grade and restyle recordings; turn long videos into shorts.

| Skill | Use it for | Needs |
|---|---|---|
| [video-studio](skills/edit-videos/video-studio/SKILL.md) | Reels, shorts and interviews in 18 ready styles, captions, music, HDR phone footage, Higgsfield clips. First choice for your own recordings | faster-whisper for captions |
| [video-editor](skills/edit-videos/video-editor/SKILL.md) | The full editor for your own recordings: rough cut, storyboard, 26 animated graphics, 18 styles, captions, music, and a review page where you approve each step | `ve.py setup`, about 5 GB, on a computer |
| [style-menu](skills/edit-videos/style-menu/SKILL.md) | A page that shows every video-editor style and graphic, moving, so you can pick | video-editor |
| [video-use](skills/edit-videos/video-use/SKILL.md) | Edit any footage by conversation: cut, grade, overlay, subtitle | ElevenLabs key for transcription |
| [cut-video](skills/edit-videos/cut-video/SKILL.md) | Tighten a long recording hard: silences, fillers, repeats | Best on a Mac. Its precise word aligner needs conda; without it, timing is rougher |
| [clipify](skills/edit-videos/clipify/SKILL.md) | Pull the best moments out of a video, 16:9 to 9:16, word-by-word captions | Whisper |
| [shorts](skills/edit-videos/shorts/SKILL.md) | Long video to several vertical shorts, scored, you pick | faster-whisper; a GPU helps |
| [color-grade](skills/edit-videos/color-grade/SKILL.md) | Build a colour LUT by measurement, match one shot to another |  |
| [object-separation](skills/edit-videos/object-separation/SKILL.md) | Cut a person or product out of a video, on the computer | PyTorch, 8 GB RAM. About 5 s per frame without a GPU |
| [studio-editing-and-export](skills/edit-videos/studio-editing-and-export/SKILL.md) | ffmpeg cutting and mastering guide |  |

### [Captions and transcripts](skills/captions/README.md)

Transcribe, time, translate, convert and burn in captions.

↗ is a pointer: the author gave no licence that allows a copy, so `install.py` gets the files from the original.

| Skill | Use it for | Needs |
|---|---|---|
| [transcripts-captions](skills/captions/transcripts-captions/SKILL.md) | Free local transcription and captions | whisper.cpp or faster-whisper |
| [omnicaptions-transcribe](skills/captions/omnicaptions-transcribe/SKILL.md) | Speech to text with speakers and chapters | Gemini key |
| [omnicaptions-LaiCut](skills/captions/omnicaptions-LaiCut/SKILL.md) | Precise caption timing | LattifAI key |
| [omnicaptions-convert](skills/captions/omnicaptions-convert/SKILL.md) | Convert between 30 or more caption formats |  |
| [omnicaptions-translate](skills/captions/omnicaptions-translate/SKILL.md) | Translate captions, one or two languages on screen |  |
| [omnicaptions-download](skills/captions/omnicaptions-download/SKILL.md) | Get a video's existing captions | yt-dlp |
| [caption-clip](skills/captions/caption-clip/SKILL.md) ↗ | Download and caption a YouTube clip | Deepgram key |
| [studio-captions-and-subtitles](skills/captions/studio-captions-and-subtitles/SKILL.md) | Captions with whisper.cpp |  |

### [Sound, music and podcasts](skills/sound/README.md)

Make or find sounds, score a video, clean speech, mix and hit the right loudness.

↗ is a pointer: the author gave no licence that allows a copy, so `install.py` gets the files from the original.

| Skill | Use it for | Needs |
|---|---|---|
| [earshot](skills/sound/earshot/SKILL.md) | Make any sound from words (clicks, whooshes, footsteps, chimes) and measure a finished soundtrack. Free, on the computer | `python3 install.py tools` |
| [real-sound](skills/sound/real-sound/SKILL.md) | A full soundtrack for a coded video from licensed recordings, mixed and mastered | Node |
| [real-sfx](skills/sound/real-sfx/SKILL.md) ↗ | Place real sounds from your own library on the exact frame | A folder of sounds, or its 78 free UI sounds |
| [sound-effects](skills/sound/sound-effects/SKILL.md) | A measured sound pass from a small CC0 library | librosa |
| [openverse-audio](skills/sound/openverse-audio/SKILL.md) | Finding real, openly licensed sounds and music online, with the licence saved | Internet. About 10 searches a day |
| [podcast-cleanup](skills/sound/podcast-cleanup/SKILL.md) | Remove noise, rumble and harsh S sounds; shorten pauses |  |
| [podcast-publishing](skills/sound/podcast-publishing/SKILL.md) | Encoding, tags, cover art, chapters |  |
| [interview-multitrack](skills/sound/interview-multitrack/SKILL.md) | Sync and mix several speakers' recordings |  |
| [loudness-delivery](skills/sound/loudness-delivery/SKILL.md) | Correct loudness for each platform |  |
| [audiobook-acx](skills/sound/audiobook-acx/SKILL.md) | Meet Audible's technical limits |  |
| [studio-voice-and-audio](skills/sound/studio-voice-and-audio/SKILL.md) | Voice, synth music and stem splitting guide |  |

### [Watch and study videos](skills/watch-videos/README.md)

Let an agent see a video: frames, transcript, pacing, hook.

| Skill | Use it for | Needs |
|---|---|---|
| [watch](skills/watch-videos/watch/SKILL.md) | Watch a link or file as an editor: hook, cuts per minute, transcript, report | Groq or OpenAI key only if the video has no captions |
| [claude-video](skills/watch-videos/claude-video/SKILL.md) | Ask questions about any link or file. Frames plus transcript, all on the computer | video-editor for videos without captions |
| [watch-video](skills/watch-videos/watch-video/SKILL.md) | Notes from a video, only when `/watch-video` is typed | Groq or OpenAI key only if the video has no captions |
| [video-perception](skills/watch-videos/video-perception/SKILL.md) | Deeper analysis through its own server: scenes, motion, silence | Its own server, see docs/SETUP.md |

### [AI-generated video and 3D](skills/ai-video/README.md)

Kling prompts and pipelines, open-source video models, image to 3D, CAD.

| Skill | Use it for | Needs |
|---|---|---|
| [kling-prompt-quality-gate](skills/ai-video/kling-prompt-quality-gate/SKILL.md) | Check a prompt before paying | Kling account |
| [kling-prompt-post-enhance](skills/ai-video/kling-prompt-post-enhance/SKILL.md) | Improve a prompt safely | Kling account |
| [kling-cross-shot-consistency-prompt](skills/ai-video/kling-cross-shot-consistency-prompt/SKILL.md) | Stop faces and places drifting between shots | Kling account |
| [kling-character-image-pipeline](skills/ai-video/kling-character-image-pipeline/SKILL.md) | Character reference pictures, full pipeline | Kling account |
| [kling-character-image-workflow](skills/ai-video/kling-character-image-workflow/SKILL.md) | Character reference pictures, step by step | Kling account |
| [kling-duration-rounding](skills/ai-video/kling-duration-rounding/SKILL.md) | Avoid paying for rounded-up seconds | Kling account |
| [kling-lipsync-mv-assembly](skills/ai-video/kling-lipsync-mv-assembly/SKILL.md) | Lip-synced music videos | Kling account |
| [kling-turbo-trial-video-pipeline](skills/ai-video/kling-turbo-trial-video-pipeline/SKILL.md) | Fast trial videos | Kling account |
| [kling-api-balance-query](skills/ai-video/kling-api-balance-query/SKILL.md) | Check the credit balance | Kling account |
| [kling-cli-install-china](skills/ai-video/kling-cli-install-china/SKILL.md) | Install the Kling program inside mainland China | Kling account |
| [studio-ai-video-and-splatting](skills/ai-video/studio-ai-video-and-splatting/SKILL.md) | Local AI video and image-to-3D guide | NVIDIA graphics card |
| [studio-3d-and-cad](skills/ai-video/studio-3d-and-cad/SKILL.md) | Blender, Three.js and CAD guide |  |

### [Higgsfield AI images and video](skills/higgsfield/README.md)

AI clips, presenters, thumbnails, product photos and brand looks made with Higgsfield. **Costs credits:** show the price and any upload first, and wait for a yes.

| Skill | Use it for | Needs |
|---|---|---|
| [higgsfield](skills/higgsfield/higgsfield/SKILL.md) | Start here: AI images, clips and sound, with the price and any upload approved first | Higgsfield account and credits |
| [short-studio](skills/higgsfield/short-studio/SKILL.md) | A short from a topic or script, with an AI presenter or a viral preset | Higgsfield connector and credits |
| [higgsfield-generate](skills/higgsfield/higgsfield-generate/SKILL.md) | Images, video, 3D and sound with any Higgsfield model, and how to prompt them | Higgsfield account and credits |
| [higgsfield-faceless-video](skills/higgsfield/higgsfield-faceless-video/SKILL.md) | A finished narrated video with no presenter | Higgsfield account and credits |
| [higgsfield-video-explainer](skills/higgsfield/higgsfield-video-explainer/SKILL.md) | Old name that leads to higgsfield-faceless-video | Higgsfield account and credits |
| [higgsfield-youtube-thumbnail](skills/higgsfield/higgsfield-youtube-thumbnail/SKILL.md) | YouTube thumbnails and reel covers | Higgsfield account and credits |
| [higgsfield-soul-id](skills/higgsfield/higgsfield-soul-id/SKILL.md) | Train a face so a character stays the same. Only your own, or with that person's permission | Higgsfield account and credits |
| [higgsfield-brandkit](skills/higgsfield/higgsfield-brandkit/SKILL.md) | A visual identity: logo, colours, type, mockups | Higgsfield account and credits |
| [higgsfield-product-photoshoot](skills/higgsfield/higgsfield-product-photoshoot/SKILL.md) | Product photos for shops and adverts | Higgsfield account and credits |
| [higgsfield-marketplace-cards](skills/higgsfield/higgsfield-marketplace-cards/SKILL.md) | Product cards for marketplaces | Higgsfield account and credits |
| [higgsfield-websites](skills/higgsfield/higgsfield-websites/SKILL.md) | Build and publish websites and browser games | Higgsfield account and credits |

### [DaVinci Resolve editing](skills/davinci-resolve/README.md)

A first-pass editor inside DaVinci Resolve Studio. Non-commercial licence.

**Non-commercial licence:** all of them. Not for paid client work.

| Skill | Use it for | Needs |
|---|---|---|
| [video-editor-setup](skills/davinci-resolve/video-editor-setup/SKILL.md) | Run once: folders, tools, template | Resolve Studio |
| [edit-video](skills/davinci-resolve/edit-video/SKILL.md) | The whole first pass from raw footage to a timeline | Resolve Studio |
| [rough-cut](skills/davinci-resolve/rough-cut/SKILL.md) | What to keep and what to drop | Resolve Studio |
| [vlog-pacing](skills/davinci-resolve/vlog-pacing/SKILL.md) | How much air to leave between words | Resolve Studio |
| [broll](skills/davinci-resolve/broll/SKILL.md) | Finding and placing B-roll | Resolve Studio |
| [captions](skills/davinci-resolve/captions/SKILL.md) | Clean subtitles in Resolve, every line read | Resolve Studio |
| [motion-overlays](skills/davinci-resolve/motion-overlays/SKILL.md) | Brand graphics timed to speech | Resolve Studio |
| [figma-roundtrip](skills/davinci-resolve/figma-roundtrip/SKILL.md) | Keep those graphics in step with Figma | Resolve Studio, Figma |
| [music-and-sound](skills/davinci-resolve/music-and-sound/SKILL.md) | Scoring with Epidemic Sound (subscription) | Resolve Studio |
| [voice-and-audio](skills/davinci-resolve/voice-and-audio/SKILL.md) | Fixing a muffled or thin voice | Resolve Studio |
| [youtube-export](skills/davinci-resolve/youtube-export/SKILL.md) | Export settings for YouTube | Resolve Studio |
| [resolve-scripting](skills/davinci-resolve/resolve-scripting/SKILL.md) | Script Resolve without the known traps | Resolve Studio |

### [Run a YouTube channel](skills/youtube/README.md)

Ideas, scripts, titles, thumbnails, chapters, shorts and retention.

| Skill | Use it for | Needs |
|---|---|---|
| [yt-viral](skills/youtube/yt-viral/SKILL.md) | What is working in your niche |  |
| [yt-plan](skills/youtube/yt-plan/SKILL.md) | A week or month of uploads |  |
| [yt-script](skills/youtube/yt-script/SKILL.md) | Hooks and a full script |  |
| [yt-package](skills/youtube/yt-package/SKILL.md) | Title and thumbnail as one unit |  |
| [yt-edit](skills/youtube/yt-edit/SKILL.md) | A list of cuts from a transcript |  |
| [yt-shorts](skills/youtube/yt-shorts/SKILL.md) | Find the shorts hiding in a long video |  |
| [yt-seo](skills/youtube/yt-seo/SKILL.md) | Description, tags and search text |  |
| [yt-chapters](skills/youtube/yt-chapters/SKILL.md) | Chapters that YouTube accepts |  |
| [yt-comment](skills/youtube/yt-comment/SKILL.md) | Draft comment replies in your voice | Published videos |
| [yt-retention](skills/youtube/yt-retention/SKILL.md) | Where viewers leave, and what to change | A retention export |
| [yt-audit](skills/youtube/yt-audit/SKILL.md) | What to fix first on a channel | Published videos |

### [Graphics and web design](skills/design/README.md)

Posters, interfaces, generative art, themes, charts and scroll-through worlds.

| Skill | Use it for | Needs |
|---|---|---|
| [canvas-design](skills/design/canvas-design/SKILL.md) | Posters and still art as PNG or PDF. Good base for thumbnails |  |
| [frontend-design](skills/design/frontend-design/SKILL.md) | Web pages and interfaces that do not look generic |  |
| [apple-design](skills/design/apple-design/SKILL.md) | Apple-style interface motion: springs, gestures, materials |  |
| [algorithmic-art](skills/design/algorithmic-art/SKILL.md) | Generative art in p5.js |  |
| [theme-factory](skills/design/theme-factory/SKILL.md) | Colour and font themes for decks and pages |  |
| [slack-gif-creator](skills/design/slack-gif-creator/SKILL.md) | Small animated GIFs |  |
| [tufte-viz](skills/design/tufte-viz/SKILL.md) | Honest, readable charts |  |
| [scroll-world](skills/design/scroll-world/SKILL.md) | A landing page that flies through a 3D world as you scroll | Higgsfield credits |

### [Writing and ideas](skills/writing-and-ideas/README.md)

Hooks, human-sounding text, brainstorming, finding more skills.

| Skill | Use it for | Needs |
|---|---|---|
| [hook-forge](skills/writing-and-ideas/hook-forge/SKILL.md) | Ten opening lines, each on a different trigger |  |
| [humanizer](skills/writing-and-ideas/humanizer/SKILL.md) | Remove AI habits from writing |  |
| [d-school](skills/writing-and-ideas/d-school/SKILL.md) | Brainstorming and design-thinking sessions |  |
| [find-skills](skills/writing-and-ideas/find-skills/SKILL.md) | Find and vet other skills |  |

### [Manage this library](skills/manage-library/README.md)

Add, update and sync the skills in this repository

| Skill | Use it for | Needs |
|---|---|---|
| [skill-library](skills/manage-library/skill-library/SKILL.md) | Add skills to the library and keep every session in step with it |  |
<!-- /skills -->

## Licences

This is a collection. Most skills were made by other people, and each keeps its own licence. Every folder has a `SOURCE.md` with the author's repository, the exact commit, the licence and any change made here. See [LICENSES.md](LICENSES.md).

Skills can run commands on your computer. Read one before you trust it.
