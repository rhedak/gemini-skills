---
name: minimax-h3-colab
description: >-
  Generate synchronized video and stereo audio using MiniMax H3 running on
  Google Colab (ComfyUI REST API via Cloudflare Tunnel). Supports Text-to-Video
  (t2v), Image-to-Video (i2v), First+Last Frame (fl2v), and Reference-to-Video
  (r2v). Use when the user asks to generate videos with MiniMax H3, check or
  reconnect the MiniMax H3 Colab runtime, or run ComfyUI video workflows over
  the API.
---

# MiniMax H3 on Google Colab (CLI / REST API)

Run **MiniMax H3** (`Comfy-Org/MiniMax-H3`, open-weights video + 32 kHz stereo
audio) on Google Colab via ComfyUI's REST API, completely bypassing the heavy
browser UI.

## Setup

- **Colab Notebook:** Upload [minimax_h3_colab.ipynb](./resources/minimax_h3_colab.ipynb) to [Google Colab](https://colab.research.google.com).
- **Recommended Runtime:** `L4 GPU · High-RAM` (~1.7 CU/hr, 24 GB VRAM, 52 GB RAM) or `A100 / G4 GPU · High-RAM`.
- **Optional Google Drive Cache:** Enable `CACHE_MODELS_IN_DRIVE` in Cell 2 to store the ~42.5 GB weights in `/content/drive/MyDrive/minimax_h3_models` so subsequent sessions symlink them in seconds instead of re-downloading.
- **CLI Helper Script:** [minimax_h3_cli.py](./scripts/minimax_h3_cli.py)

### Required Model Files (`Comfy-Org/MiniMax-H3`)

| Folder | Filename | Size |
| :--- | :--- | ---: |
| `diffusion_models/` | `minimax_h3_fl2va_pruned_int8_convrot.safetensors` | ~21 GB |
| `text_encoders/` | `qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors` | ~15.7 GB |
| `vae/` | `minimax_h3_video_vae_fp16.safetensors` | ~5.2 GB |
| `vae/` | `minimax_h3_audio_vae_fp32.safetensors` | ~0.6 GB |

## Important Gotcha: Use the REST API, Not the Web UI over Quick Tunnel

Over free `trycloudflare.com` quick tunnels, ComfyUI's Vite frontend fires 240+
parallel module requests with `Cache-Control: no-store`, triggering Cloudflare
rate-limiting (`HTTP 429` / `cf-int-tunnel-request-limit-hit: tunnel`) and
leaving the UI stuck on `"Loading ComfyUI"`.

Always drive ComfyUI via its **`/api/...` REST endpoints** (using
[minimax_h3_cli.py](./scripts/minimax_h3_cli.py)), which only sends a few small
JSON requests and works reliably.

## Workflow

### 1. Check if the Tunnel is Alive

Quick-check the active `trycloudflare.com` URL printed by Cell 5 in Colab
(every restart generates a new URL):

```bash
python3 ./scripts/minimax_h3_cli.py \
  --url https://<current-tunnel>.trycloudflare.com \
  --check
```

- **Error 1033 / unreachable:** The Colab runtime disconnected or Cell 5
  stopped. Reconnect the notebook on **L4 · High-RAM** and run Cells 1 → 5.
  (With `CACHE_MODELS_IN_DRIVE = True`, Cell 2 requires one-time Google Drive
  OAuth approval in the browser pane, and Cell 4 finishes in seconds by
  symlinking the cached weights.)

### 2. Generate Video + Audio

```bash
# Text-to-Video (t2v)
python3 ./scripts/minimax_h3_cli.py \
  --url https://<current-tunnel>.trycloudflare.com \
  --mode t2v \
  --prompt "A red paper boat gently floating down a calm sunlit stream with soft rippling water sounds." \
  --width 512 --height 288 --length 22 --steps 8 \
  --out-dir ./outputs

# Image-to-Video (i2v)
python3 ./scripts/minimax_h3_cli.py \
  --url https://<current-tunnel>.trycloudflare.com \
  --mode i2v \
  --first-frame ./start.png \
  --prompt "The camera slowly pushes in as ripples shimmer and soft water splashes." \
  --out-dir ./outputs

# First + Last Frame interpolation (fl2v)
python3 ./scripts/minimax_h3_cli.py \
  --url https://<current-tunnel>.trycloudflare.com \
  --mode fl2v \
  --first-frame ./start.png \
  --last-frame ./end.png \
  --prompt "Smooth cinematic transition between start and end frames." \
  --out-dir ./outputs

# Reference-to-Video (r2v) — keeps subject/object identity in a new scene
python3 ./scripts/minimax_h3_cli.py \
  --url https://<current-tunnel>.trycloudflare.com \
  --mode r2v \
  --ref-image ./subject.png \
  --prompt "The same red paper boat floating on a moonlit pond with glowing fireflies and crickets." \
  --out-dir ./outputs
```

You can also export `COMFY_URL=https://<current-tunnel>.trycloudflare.com`
instead of passing `--url` each time.

### 3. Validate the Output

Verify the downloaded `.mp4` has both video and audio streams:

```bash
ffprobe -v error -show_entries format=duration,size \
  -show_entries stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels \
  -of default=noprint_wrappers=1 ./outputs/<file>.mp4
```

Expected output format: `h264` video (`24 fps`) + `aac` stereo audio (`32000 Hz`, 2 channels).

## Key Parameters & Performance Notes

- **Dimensions (`width`, `height`):** Multiples of `32` (e.g., `512×288` for fast tests, `768×448` or `1344×768` for higher quality).
- **Frame count (`length`):** At `24 fps`, snaps to the `17k + 5` grid (`22` = 0.92s test, `39` = 1.6s, `56` = 2.3s, `73` = 3.0s, `124` = 5.2s; trained range is ~124–362).
- **Sampler defaults:** `cfg=1.0`, `steps=8`, `sampler_name="euler"`, `scheduler="simple"`, `MiniMaxH3SigmaShift(shift_video=12.0, shift_audio=3.0)`.
- **Low-VRAM patches (included automatically):** `MiniMaxLowVRAMAttention(head_chunks=4)` and `MiniMaxChunkFeedForward(chunks=4, seq_threshold=2048)` keep peak VRAM comfortable on a 24 GB L4.
- **Observed timings on NVIDIA L4 (`512×288`, `22` frames, `8` steps):**
  - Cold first run (loading weights from Google Drive): ~10 min
  - Warm subsequent runs: **~15–37 seconds per clip**
- **Reference image sizing (`--ref-size`):** Use `match` (default) on L4; `max` uses 2048px short edge and is much slower.

## Verified ComfyUI `0.50.0` Graph Notes

- `CLIPLoader` must use `type: "minimax"`.
- `MiniMaxH3ImageToVideo` outputs `['CONDITIONING', 'LATENT']` and handles `t2v` (no images), `i2v` (`first_frame`), and `fl2v` (`first_frame` + `last_frame`).
- `MiniMaxH3ReferenceToVideo` accepts `ref_images.ref_image_0` (plus `vae` and `audio_vae`).
- `VAEDecode` (video VAE) and `VAEDecodeAudio` (audio VAE) both accept the joint AV latent directly from `KSampler`.
- Combine with `CreateVideo(fps=24.0)` and save with `SaveVideo(format="auto")`.

## Cleanup Reminder

When the user finishes generating videos, remind them to run
**Runtime → Disconnect and delete runtime** in Colab so idle sessions stop
consuming Compute Units.

## License Reminder

The MiniMax H3 Community License lists excluded territories (US, EU, UK, South
Korea) and commercial revenue thresholds. Remind users to verify compliance for
their location and deployment region when relevant.
