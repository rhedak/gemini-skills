---
name: happy-wan
description: >-
  Use when the user asks for a HappyWan video clip, or to animate a picture
  with Qwen Cloud, from any folder. Makes ONE clip per request and spends Token
  Plan credits, so only use it when the user asks for a clip.
---

# HappyWan: one clip per request

The Token Plan allows interactive use only. Breaking this can get the key banned.

- One clip per user request. No loops, batches, schedules, background agents,
  workflows, or automatic retries. Do not call the script from other code.
- Defaults: 5 seconds, 480P. Longer or sharper only if the user says so.
- If the picture or the movement is missing, ask; do not invent one.
- The picture is uploaded to Qwen Cloud.
- Install the `qwen-cloud` skill too: the script lives in its `scripts/` folder.

Key: environment variable `QWEN_CLOUD_PLAN_KEY`, or on macOS the Keychain item
`qwen-cloud-plan-key` (`sk-sp-`). Never print it.

Run from the folder you are working in (outbound HTTPS to
`token-plan.maas.qwencloudapi.com` is required; allow up to 10 minutes — set
`NotificationTimeoutSeconds: 600` on `run_command` and wait for completion
instead of polling):

```bash
python3 ~/.gemini/config/skills/qwen-cloud/scripts/qwen-cloud-video.py \
  "<picture>" "<movement>" --duration 5 --resolution 480P
```

(If installed per-project, substitute `.agents/skills/qwen-cloud/scripts/qwen-cloud-video.py`.)

The clip goes to `./outputs/cloud/` (or `--out <dir>`). Options: `--no-audio`,
`--dry-run` (checks the key and sends nothing). If it is interrupted after
printing a task id, run the script with `--resume <task id>` instead of
starting a new clip.

## Frames or references (never both in one clip)

- First and/or last frame: `"<first>" "<movement>" --last-frame "<last>"`. The
  same picture for both should suit a loop.
- References: `"<prompt>" --ref a.png --ref b.png --ref voice.mp3`. Up to 50
  pictures (30 MB each), 10 audio files (wav/mp3, 15 MB, 45 s in total) and 10
  videos (http(s) links only, 45 s in total). Name them in the prompt by type
  and order: `@Image1`, `@Image2`, `@Audio1`, `@Video1`.
- There are no middle frames; timing in the prompt is only guidance.
- A video reference is also billed for its own seconds: say so before sending.

Text-to-video, video editing and extension are not supported by the script. The
limits above come from the API reference at the time of writing; check the
provider's docs if they have changed.

## Cost

Estimates assume credits follow the list price: 5 s at 480P is roughly 1,000
credits, 5 s at 720P about 1,900, and 5 s at 1080P about 3,850. Tell the user the
expected cost before anything longer or sharper than the default, and afterwards
point them to the provider's usage page for the real figure.
