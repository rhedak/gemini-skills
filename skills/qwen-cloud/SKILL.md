---
name: qwen-cloud
description: >-
  Use when the user wants to edit or translate a picture with Qwen Cloud
  (qwencloud.com) from any folder, such as changing hair colour with Qwen
  Image, or removing a flat magenta background locally. For video clips use
  the happy-wan skill.
---

# Qwen Cloud

Helper scripts live in [scripts/](./scripts/) — typically installed at
`~/.gemini/config/skills/qwen-cloud/scripts/` (or `.agents/skills/qwen-cloud/scripts/`
for per-project installs). Run them from the folder you are working in; results
go to `./outputs/cloud/` there (or `--out <dir>`). In a repo that does not
ignore `outputs/`, say so before committing anything.

- [qwen-cloud-edit.py](./scripts/qwen-cloud-edit.py) — edit or translate one image via Qwen Cloud
- [cutout.py](./scripts/cutout.py) — remove a flat magenta (or green/cyan) background locally
- [qwen-cloud-video.py](./scripts/qwen-cloud-video.py) — HappyWan video clips (used by `happy-wan`)

## Keys

The scripts read a key from an environment variable, or on macOS from the Keychain.
Never print a key or write it to a file.

| Variable (Keychain item) | Prefix | Pays with | Used by |
| --- | --- | --- | --- |
| `QWEN_CLOUD_FREE_KEY` (`qwen-cloud-free-key`) | `sk-ws-` | free quota, else pay-as-you-go | `qwen-cloud-edit.py` |
| `QWEN_CLOUD_PLAN_KEY` (`qwen-cloud-plan-key`) | `sk-sp-` | Token Plan credits | `qwen-cloud-video.py` (`happy-wan`), interactive use only |

The edit script refuses any key that does not start with `sk-ws-`, so a Token
Plan key cannot be used by accident.

## Edit one picture

```bash
python3 ~/.gemini/config/skills/qwen-cloud/scripts/qwen-cloud-edit.py \
  picture.png "Change the hair colour to auburn. Keep everything else the same."
```

- The picture is uploaded to Qwen Cloud (outbound HTTPS to
  `ap-southeast-1.maas.qwencloudapi.com` is required). Only send pictures the
  user asked for.
- `--model` picks the model (default `qwen-image-3.0-pro`). `--dry-run` checks
  the key and file and sends nothing.
- Transparent areas are filled with magenta. Add "keep the flat magenta
  background" to the prompt, then cut it out again (local, free):

  ```bash
  python3 ~/.gemini/config/skills/qwen-cloud/scripts/cutout.py \
    outputs/cloud/result.png result-cutout.png
  ```

  `cutout.py` needs `numpy` and `Pillow`.

## Translate the text in a picture

```bash
python3 ~/.gemini/config/skills/qwen-cloud/scripts/qwen-cloud-edit.py \
  sign.jpg --model qwen-mt-image-2.0 --to en
```

It takes no prompt. `--from` defaults to `auto`. The result is a JPEG.

## Models

| Model | Use |
| --- | --- |
| `qwen-image-3.0-pro` | edit, default |
| `qwen-image-3.0`, `qwen-image-2.1-pro`, `qwen-image-2.1-turbo` | edit |
| `wan2.7-image-pro`, `wan2.7-image` | edit |
| `qwen-mt-image-2.0` | translate text in a picture |

Free quotas differ by model and expire on dates set in the console, so check
there. In one hair colour test on an anime picture, the Wan results had faintly
blotchy skin and a less even magenta background than the Qwen results. All of
them cut out with the magenta key.

## Avoiding charges

- Turn on "free quota only" in the console's benefits settings if you want calls
  to stop, not bill, once the free quota is used up.
- Models without a free quota, and all video models, bill pay-as-you-go. Do not
  call them with the `sk-ws-` key.
- Never change billing, buy, renew or upgrade anything without the user's explicit yes.
- Check the console (usage or analytics page) for real costs and remaining quota.
