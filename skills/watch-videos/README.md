# Watch and study videos

Let an agent see a video: frames, transcript, pacing, hook.

| Skill | Use it for | Needs |
|---|---|---|
| [watch](watch/SKILL.md) | Watch a link or file as an editor: hook, cuts per minute, transcript, report | Groq or OpenAI key only if the video has no captions |
| [claude-video](claude-video/SKILL.md) | Ask questions about any link or file. Frames plus transcript, all on the computer | video-editor for videos without captions |
| [watch-video](watch-video/SKILL.md) | Notes from a video, only when `/watch-video` is typed | Groq or OpenAI key only if the video has no captions |
| [video-perception](video-perception/SKILL.md) | Deeper analysis through its own server: scenes, motion, silence | Its own server, see docs/SETUP.md |

Install this group with the script: `python3 install.py install watch-videos`

Or in Claude Code:

```
/plugin install watch-videos --marketplace chaturvediaksh1304-sudo/agent-video-skills
```

[All categories](../../README.md)
