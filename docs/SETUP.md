# Setup

## The four programs

Most video skills need git, Python 3.9 or newer, Node.js 22 or newer, and ffmpeg. An agent should ask before installing them.

macOS, with [Homebrew](https://brew.sh):

```bash
brew install git python node ffmpeg
```

Windows, in PowerShell:

```powershell
winget install Git.Git Python.Python.3.12 OpenJS.NodeJS.LTS Gyan.FFmpeg
```

Ubuntu or Debian:

```bash
sudo apt-get update && sudo apt-get install -y git python3 python3-venv ffmpeg
```

On Ubuntu get Node from [nodejs.org](https://nodejs.org), because the packaged version is often too old. Lemo-Opuscar needs ffmpeg 7 or newer, which is also newer than many Ubuntu releases ship.


Then, for yt-dlp, Whisper and Earshot in a private folder:

```bash
python3 install.py tools
```

## Extras, only when a skill needs them

| Skill | Extra step |
|---|---|
| hyperframes | None. The first command downloads the program from npm. `npx hyperframes doctor` checks the computer. Turn off usage data with `npx hyperframes telemetry disable`, or set `DO_NOT_TRACK=1` |
| video-editor | `python <skill folder>/scripts/ve.py setup`. About 5 GB in `~/video-studio`. style-menu, and claude-video for videos without captions, use the same setup |
| higgsfield | `npm i -g @higgsfield/cli`, then the user signs in with `higgsfield auth login` |
| lemo-opuscar | `sh <skill folder>/scripts/setup.sh`, then the same with `deps`; later `deps voice` or `deps music`. Downloads the style library to `~/lemo-opuscar` |
| shorts | `npm install` inside `shorts/remotion` |
| video-use | `uv sync` or `pip install -e .` inside the skill folder, plus an ElevenLabs key |
| video-perception | Needs its own server. In Claude Code: `/plugin marketplace add https://github.com/jordanrendric/claude-video-vision`, then `/plugin install claude-video-vision` |
| omnicaptions-* | `pip install omni-captions-skills "lattifai-captions==0.1.6" --extra-index-url https://lattifai.github.io/pypi/simple/` (the pin matters, see the traps in SETUP.md) |
| manim-video | `pip install manim`, plus LaTeX for equations |
| real-sfx | `python scripts/setup.py init --library main="FOLDER OF SOUNDS" --uisfx --index` in the skill folder |
| motion-broll | `bash scripts/setup.sh ./motion` |
| explainer-* | `npm i playwright`, then `npx playwright install chromium` |


## Cloud sessions

Cloud containers are wiped after each session. [LIBRARY.md](LIBRARY.md) has the lines that give every new session all the skills and keep them current.

Sites the network settings must allow, beyond GitHub, npm and PyPI:

| Site | For |
|---|---|
| `huggingface.co`, `cas-server.xethub.hf.co`, `us.aws.cdn.hf.co` | Speech and listening models |
| `openaipublic.azureedge.net` | OpenAI Whisper models |
| `download.pytorch.org`, `download-r2.pytorch.org` | PyTorch |
| `api.openverse.org`, `cdn.freesound.org`, `upload.wikimedia.org`, `assets.mixkit.co` | Sounds |
| `speech.platform.bing.com` | Free text-to-speech |


## Known traps

| Trap | What to do |
|---|---|
| Landscape HyperFrames video comes out cropped to portrait | The root needs `data-width="1920" data-height="1080"`. The AI Motion Studio template lacks them |
| Omni Captions crashes on start | A newer dependency broke it. Pin `lattifai-captions==0.1.6` |
| `pip install earshot` installs the wrong thing | Another project owns that name. Install from GitHub, as `install.py tools` does |
| `earshot make -n 4` fails | The option is `--n 4` |
| Openverse answers 429 | Daily limit, shared by everyone on that address. Stop, use earshot. Do not loop |
| Something is missing at the start of a scene | It is animating in from invisible. Snapshot the first frames of every scene |
| Blank frames before a logo | The previous scene ended early. Overlap them |
| A sound feels late | The recording has a lead-in. Align its loudest point, not its first sample |
| A click sounds like two | A pen or mouse click has a press and a release. Lower the release, or trim it |
| Music "rejected" for a commercial video | Check the licence page of the track, not the search result |
| Lemo-Opuscar refuses to run | ffmpeg is older than 7 |
| macOS ffmpeg lacks `drawtext` | `brew install ffmpeg-full`, and put it first in PATH |
| Phone footage looks washed out | It is HDR. video-studio converts it when ffmpeg has `zscale` |
| YouTube or Instagram download is blocked | Common from cloud computers. Ask the user for the file. Never ask for cookies or passwords, and do not work around a block |
| New skills do not appear | Restart the agent |
| Two skills fire at once | Name the one you want |
