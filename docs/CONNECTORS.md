# Connectors and links

None are required. Each one needs its own account and sign-in, and the paid ones charge credits. **An agent must show the price and get a yes before spending any.**

| Connector | Good for | Cost |
|---|---|---|
| Higgsfield | AI images, clips, presenters, sound | Credits |
| ElevenLabs | Voices, speech, music, effects, transcription | Credits |
| HeyGen | Avatars, translation, lip sync | Credits |
| Melius, `https://mcp.melius.com/mcp` | A canvas that chains image, video and voice steps | Credits |
| Adobe for creativity | Photo edits, Express designs, stock, quick cuts | Adobe account |
| Figma | Designs, brand tokens, motion | Figma account |
| Mobbin | Real app screens for reference | Mobbin account |
| Firecrawl | Reading web pages and brand assets | Credits |

In Claude: [claude.ai/customize/connectors](https://claude.ai/customize/connectors). In Claude Code: `claude mcp add --transport http NAME ADDRESS`, then `/mcp` to sign in.

**Sources of sound and pictures**

| Place | Licence to watch |
|---|---|
| [Openverse](https://openverse.org) | Per file. Check the source page |
| [Freesound](https://freesound.org) | Filter for CC0. Originals need a free account |
| [Mixkit](https://mixkit.co) | Free to use in videos. Do not share the files themselves |
| [Wikimedia Commons](https://commons.wikimedia.org) | Per file |

More places, for motion design, footage, fonts and icons: [Motion design and asset links](MOTION-AND-ASSETS.md)

**Official pages:** [HyperFrames](https://github.com/heygen-com/hyperframes) · [Remotion](https://www.remotion.dev) · [Manim](https://www.manim.community) · [ffmpeg](https://ffmpeg.org) · [yt-dlp](https://github.com/yt-dlp/yt-dlp) · [Skills directory](https://skills.sh) · [Claude Code skills](https://code.claude.com/docs/en/skills)

**Keys some skills ask for.** Set them as environment variables, never in a file you share: `ELEVENLABS_API_KEY`, `GEMINI_API_KEY`, `DEEPGRAM_API_KEY`, `GROQ_API_KEY`, `KLING_ACCESS_KEY`, `KLING_SECRET_KEY`, `FAL_KEY`, `FIGMA_TOKEN`. Nothing in the core set needs one, except video-use.
