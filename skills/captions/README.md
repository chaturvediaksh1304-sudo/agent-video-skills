# Captions and transcripts

Transcribe, time, translate, convert and burn in captions.

↗ is a pointer: the author gave no licence that allows a copy, so `install.py` gets the files from the original.

| Skill | Use it for | Needs |
|---|---|---|
| [transcripts-captions](transcripts-captions/SKILL.md) | Free local transcription and captions | whisper.cpp or faster-whisper |
| [omnicaptions-transcribe](omnicaptions-transcribe/SKILL.md) | Speech to text with speakers and chapters | Gemini key |
| [omnicaptions-LaiCut](omnicaptions-LaiCut/SKILL.md) | Precise caption timing | LattifAI key |
| [omnicaptions-convert](omnicaptions-convert/SKILL.md) | Convert between 30 or more caption formats |  |
| [omnicaptions-translate](omnicaptions-translate/SKILL.md) | Translate captions, one or two languages on screen |  |
| [omnicaptions-download](omnicaptions-download/SKILL.md) | Get a video's existing captions | yt-dlp |
| [caption-clip](caption-clip/SKILL.md) ↗ | Download and caption a YouTube clip | Deepgram key |
| [studio-captions-and-subtitles](studio-captions-and-subtitles/SKILL.md) | Captions with whisper.cpp |  |

Install this group with the script: `python3 install.py install captions`

Or in Claude Code:

```
/plugin install captions --marketplace chaturvediaksh1304-sudo/agent-video-skills
```

[All categories](../../README.md)
