# Edit footage

Cut, tighten, reframe, grade and restyle recordings; turn long videos into shorts.

| Skill | Use it for | Needs |
|---|---|---|
| [video-studio](video-studio/SKILL.md) | Reels, shorts and interviews in 18 ready styles, captions, music, HDR phone footage, Higgsfield clips. First choice for your own recordings | faster-whisper for captions |
| [video-editor](video-editor/SKILL.md) | The full editor for your own recordings: rough cut, storyboard, 26 animated graphics, 18 styles, captions, music, and a review page where you approve each step | `ve.py setup`, about 5 GB, on a computer |
| [style-menu](style-menu/SKILL.md) | A page that shows every video-editor style and graphic, moving, so you can pick | video-editor |
| [video-use](video-use/SKILL.md) | Edit any footage by conversation: cut, grade, overlay, subtitle | ElevenLabs key for transcription |
| [cut-video](cut-video/SKILL.md) | Tighten a long recording hard: silences, fillers, repeats | Best on a Mac. Its precise word aligner needs conda; without it, timing is rougher |
| [clipify](clipify/SKILL.md) | Pull the best moments out of a video, 16:9 to 9:16, word-by-word captions | Whisper |
| [shorts](shorts/SKILL.md) | Long video to several vertical shorts, scored, you pick | faster-whisper; a GPU helps |
| [color-grade](color-grade/SKILL.md) | Build a colour LUT by measurement, match one shot to another |  |
| [object-separation](object-separation/SKILL.md) | Cut a person or product out of a video, on the computer | PyTorch, 8 GB RAM. About 5 s per frame without a GPU |
| [studio-editing-and-export](studio-editing-and-export/SKILL.md) | ffmpeg cutting and mastering guide |  |

Install this group with the script: `python3 install.py install edit-videos`

Or in Claude Code:

```
/plugin install edit-videos --marketplace chaturvediaksh1304-sudo/agent-video-skills
```

[All categories](../../README.md)
