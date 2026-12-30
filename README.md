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
- **[`qwen-cloud`](./skills/qwen-cloud/SKILL.md)** — Edit or translate a picture with Qwen Cloud (`qwen-cloud-edit.py`) and cut out a flat magenta background locally (`cutout.py`). Bundles its helper scripts in `skills/qwen-cloud/scripts/`.
- **[`happy-wan`](./skills/happy-wan/SKILL.md)** — Generate one HappyWan video clip from a picture on Qwen Cloud's Token Plan (`qwen-cloud-video.py`). Interactive use only, one clip per request; requires `qwen-cloud` installed.
- **[`colab-credits`](./skills/colab-credits/SKILL.md)** — Check remaining Google Colab compute units, live burn rate (`CU/hr`), active sessions, and (optionally) the monthly renewal date for Google AI Pro / Ultra or standalone Colab subscriptions.
- **[`safe-cleanup`](./skills/safe-cleanup/SKILL.md)** — Delete temp and scratch files via Python `shutil`/`pathlib` instead of `rm -rf`, avoiding destructive shell globs and delete-command confirmation prompts, with built-in safety guardrails.
- **[`orchestrator`](./skills/orchestrator/SKILL.md)** — Run long multi-step investigations or fix campaigns with Antigravity subagents: pick the cheapest capable `TypeName`/`Model`, delegate diagnosis while keeping judgment in the main session, and measure against written predictions.
- **[`auto-thesaurus`](./skills/auto-thesaurus/SKILL.md)** — Find repeated or overused words in a draft, get offline synonym suggestions, and run seeded entropy passes using the local `auto-thesaurus` tool.
- **[`omnivoice`](./skills/omnivoice/SKILL.md)** — Speech with the local OmniVoice model: design a voice from attributes, lock it, speak single lines or batches, and check takes by transcription. Apple Silicon; needs `audiobook_tts`.
- **[`create-audiobook`](./skills/create-audiobook/SKILL.md)** — Turn a story folder into MP3 chapters end to end: asks each decision via `ask_question`, runs `audiobook-build`, and checks the result. Requires `audiobook_tts`.
- **[`audiobook-speakers`](./skills/audiobook-speakers/SKILL.md)** — Tag a story's dialogue with `[[Speaker]]` tags for a multi-voice audiobook: agree the voice set, lock clone prompts, and verify for missed narration. Requires `audiobook_tts`.

### Sample Outputs (`minimax-h3-colab`)

Watch the sample videos (`512×288`, `22` frames / `0.92s` @ `24 fps`, `h264` + `32 kHz` stereo `aac`, generated on an NVIDIA L4) in the [shared Google Drive folder](https://drive.google.com/drive/folders/1w4gqlj3TG5SuRCt2BGkXU5e7Vw0xXTUv?usp=drive_link):

| Mode | File | Time (L4) | Description |
| :--- | :--- | ---: | :--- |
| Text-to-Video (`t2v`) | `h3_t2v_test_00001_.mp4` | ~10 min *(cold)* | Red paper boat on sunlit ripples + water audio |
| Image-to-Video (`i2v`) | `h3_i2v_test_00001_.mp4` | ~37s *(warm)* | Continuation from the last frame with lapping water |
| First+Last Frame (`fl2v`) | `h3_fl2v_test_00001_.mp4` | ~15s *(warm)* | Smooth transition to a horizontally flipped target frame |
| Reference-to-Video (`r2v`) | `h3_r2v_test_00001_.mp4` | ~15s *(warm)* | Same paper boat placed on a moonlit pond with fireflies |

For the Claude Code versions of these skills, see **[rhedak/claude-skills](https://github.com/rhedak/claude-skills)** ([site](https://rhedak.github.io/claude-skills/)).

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

### Additional setup for specific skills

- **`auto-thesaurus`**: install [uv](https://docs.astral.sh/uv/), clone [rhedak/auto-thesaurus](https://github.com/rhedak/auto-thesaurus), and export `AUTO_THESAURUS_DIR=/path/to/auto-thesaurus`.
- **`qwen-cloud` & `happy-wan`**: set `QWEN_CLOUD_FREE_KEY` (`sk-ws-`, for `qwen-cloud-edit.py`) and/or `QWEN_CLOUD_PLAN_KEY` (`sk-sp-`, for `qwen-cloud-video.py`), or store them in macOS Keychain (`qwen-cloud-free-key`, `qwen-cloud-plan-key`). Install `numpy` and `pillow` for `cutout.py`. Install `qwen-cloud` before `happy-wan`, since both share its `scripts/` folder.
- **`omnivoice`**: clone [rhedak/audiobook_tts](https://github.com/rhedak/audiobook_tts) into `~/git` and run `uv sync --extra omnivoice` in its root.
- **`create-audiobook` & `audiobook-speakers`**: clone [rhedak/audiobook_tts](https://github.com/rhedak/audiobook_tts) and run `uv sync --extra omnivoice --extra heteronyms` in its root.

## License

MIT — see [LICENSE](./LICENSE). Note that third-party model weights (such as MiniMax H3) are governed by their own respective licenses.
