---
name: studio-captions-and-subtitles
description: Generate accurate local word-level transcripts and burn clean studio subtitles into videos using whisper.cpp and FFmpeg.
---

# Captions & Subtitles Skill

## Tool Selection
- **whisper.cpp** (MIT): Fast, local C/C++ speech-to-text with SRT/VTT/JSON timestamps (CPU, Apple Silicon Metal, or CUDA).
- **FFmpeg**: Burn styled ASS/SRT subtitles directly into the mastered MP4.

## Workflow
```bash
# Requires whisper-cli (from whisper.cpp) and a ggml model (e.g. ggml-base.en.bin)
WHISPER_BIN=whisper-cli WHISPER_MODEL=models/ggml-base.en.bin \
  ./pipelines/auto-captions.sh renders/input.mp4 renders/captioned.mp4
```

## Caption Style Guidelines
- Keep lines short (3–5 words per beat for vertical video; <= 42 chars per line for 16:9).
- Use high-contrast white text with a clean dark outline/shadow positioned above platform UI bars (~12–15% from bottom).

## Paths
The `templates/`, `pipelines/`, `setup/`, `mcp/` and `docs/` paths above belong to https://github.com/gmidave/ai-motion-studio. Clone it when you need them:
`git clone https://github.com/gmidave/ai-motion-studio ~/.agent-video/ai-motion-studio`
Copy a template into the project before editing it. In `templates/hyperframes/index.html`, add `data-width="1920" data-height="1080"` to the stage element, or landscape video is cropped.
