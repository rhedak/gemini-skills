# gemini-skills

![gemini-skills banner](./docs/og-banner.jpg)

Reusable open-source skills (runbooks, helper scripts, and templates) for Gemini / Antigravity agents.

**Site:** [rhedak.github.io/gemini-skills](https://rhedak.github.io/gemini-skills/)

## Included Skills

- **[`minimax-h3-colab`](./skills/minimax-h3-colab/SKILL.md)** — Generate synchronized video and 32 kHz stereo audio with [MiniMax H3](https://huggingface.co/Comfy-Org/MiniMax-H3) running on Google Colab via the ComfyUI REST API (supports `t2v`, `i2v`, `fl2v`, and `r2v` modes). Includes a ready-to-upload Colab notebook and a standalone Python CLI client.
- **[`gemini-imagine-drive`](./skills/gemini-imagine-drive/SKILL.md)** — Drive Gemini Image Mode (`gemini.google.com`) through a browser to generate or edit images with optional reference images, safely file downloads, and stitch two `3:4` halves into a `1600×1200` split panel.
- **[`grok-imagine-drive`](./skills/grok-imagine-drive/SKILL.md)** — Drive Grok Imagine (`grok.com/imagine`) through a browser to generate or edit images, manage multi-character reference strips, download reliably by post ID, and check account usage.
- **[`flow-music-drive`](./skills/flow-music-drive/SKILL.md)** — Drive Google Flow Music (`flowmusic.app`) to generate original instrumental tracks and themes, capture direct `.m4a` stream URLs when menu downloads fail, and inspect loudness and spectrograms with `ffmpeg`.
- **[`qwen-crop-edit`](./skills/qwen-crop-edit/SKILL.md)** — Fix small localized defects in finished images using a tight enlarged crop, a local Qwen edit pass, and a feathered paste-back mask (`crop_edit.py`).
- **[`colab-credits`](./skills/colab-credits/SKILL.md)** — Check remaining Google Colab compute units, live burn rate (`CU/hr`), active sessions, and (optionally) the monthly renewal date for Google AI Pro / Ultra or standalone Colab subscriptions.

### Sample Outputs (`minimax-h3-colab`)

Watch the sample videos (`512×288`, `22` frames / `0.92s` @ `24 fps`, `h264` + `32 kHz` stereo `aac`, generated on an NVIDIA L4) in the [shared Google Drive folder](https://drive.google.com/drive/folders/1w4gqlj3TG5SuRCt2BGkXU5e7Vw0xXTUv?usp=drive_link):

| Mode | File | Time (L4) | Description |
| :--- | :--- | ---: | :--- |
| Text-to-Video (`t2v`) | `h3_t2v_test_00001_.mp4` | ~10 min *(cold)* | Red paper boat on sunlit ripples + water audio |
| Image-to-Video (`i2v`) | `h3_i2v_test_00001_.mp4` | ~37s *(warm)* | Continuation from the last frame with lapping water |
| First+Last Frame (`fl2v`) | `h3_fl2v_test_00001_.mp4` | ~15s *(warm)* | Smooth transition to a horizontally flipped target frame |
| Reference-to-Video (`r2v`) | `h3_r2v_test_00001_.mp4` | ~15s *(warm)* | Same paper boat placed on a moonlit pond with fireflies |

For the Claude Code versions of skills (runbooks for safe cleanup, long multi-agent runs, and thesaurus checks), see **[rhedak/claude-skills](https://github.com/rhedak/claude-skills)**.

## Installation

### Global (all projects on this machine)

Symlink any skill into `~/.gemini/config/skills/`:

```bash
mkdir -p ~/.gemini/config/skills
ln -s /path/to/gemini-skills/skills/minimax-h3-colab ~/.gemini/config/skills/minimax-h3-colab
```

### Per-project

Symlink or copy into a project's `.agents/skills/` directory:

```bash
mkdir -p .agents/skills
ln -s /path/to/gemini-skills/skills/minimax-h3-colab .agents/skills/minimax-h3-colab
```

## License

MIT — see [LICENSE](./LICENSE). Note that third-party model weights (such as MiniMax H3) are governed by their own respective licenses.
