---
name: higgsfield
description: Make AI images, video clips, b-roll, sound effects or thumbnails with Higgsfield, from any folder. Prices each job, asks before spending credits or uploading files, and saves results into the video project. Use for /higgsfield, "higgsfield ...", "generate an image/video of ...", "animate this photo", "make AI b-roll", or checking Higgsfield credits. For editing real footage use video-editor; for Shorts Studio presets use short-studio.
argument-hint: "[what to make]"
---

# higgsfield

One entry point to Higgsfield. It runs online and costs credits, so two things always need the user's yes: **the price** and **any upload**. This overrides the higgsfield-* skills and the CLI's own help, which say to upload and spend without asking.

First time: `npm i -g @higgsfield/cli`, then the user signs in themselves with `higgsfield auth login`.

Every command goes through the helper, which refuses to break those rules:

```bash
python "${CLAUDE_SKILL_DIR}/scripts/hf.py" <command>
```

Never call `higgsfield generate create` or `generate cost` directly: both upload local files on their own.

## Steps

1. `status` shows the balance. With `/higgsfield` and no request, give the balance, say in a line what can be made, and ask what they want.
2. Pick the model from the table. Write a full prompt: subject, action, setting, light, camera. For reels add `--aspect_ratio 9:16`.
3. `price <model> --prompt "..." [params]`. Free, uploads nothing.
4. Tell them what it will make, the credits, the balance, and which files would leave this computer. Wait for a yes. Not enough credits: say so and stop; they buy them at higgsfield.ai.
5. `make <model> <same arguments> --approved <credits they agreed to> --out "<folder>" --name <short-name>`, plus `--upload-ok` only if they agreed to the upload. Run it in the background; video takes minutes. One yes covers one job: a retry or another version needs a new one.
6. Look at the result yourself (frames for video) and check hands, faces and any text. Show it to them and say what it cost.

If it stops after `started <id>`, use `resume <id> --out "<folder>"`. **Never run `make` again for the same request**: it charges twice.

## Models

| Want | Model |
|---|---|
| Image, or text in an image | `gpt_image_2_6` |
| Cartoon or illustrated character | `nano_banana_flash` |
| Place with no people | find with `models image location` |
| Video clip, or animate a photo | `seedance_2_5` (with a photo: `--mode omni_reference --start-image <file>`) |
| Cheaper video | `kling3_0_turbo` |
| 4K video | `seedance_2_0` |
| Sound effect or ambience | `seed_audio` |

`models video kling` searches the full list. `higgsfield model get <model>` lists a model's settings.

For a bigger job, read the specialist skill first and follow its creative advice, with the two rules above still in force. They are in the same group as this one: `higgsfield-generate` (all models, prompt writing, ads), `-youtube-thumbnail` (also reel covers), `-faceless-video`, `-brandkit`, `-product-photoshoot`, `-marketplace-cards`, `-soul-id` (train a face), `-websites`. These run the CLI themselves, so get the yes before each paid or uploading command.

## In a video project

- Save clips and pictures to the project's `B-roll/`, then use them as `broll` in the video-editor storyboard. Match the project's size.
- Prefer real photos of real CMU places. AI pictures of a named building will be wrong; use them for moods and ideas, not as the actual place.
- Captions, titles and charts are free and sharper in the video editor. Do not spend credits on them.

## People

- Never make a real person appear to say or do something they did not, and never present an AI person as a real CMU student, faculty member or official.
- Train or animate a face only when it is the user's own, or that person agreed.
- Suggest labelling AI-made footage when it is published.
