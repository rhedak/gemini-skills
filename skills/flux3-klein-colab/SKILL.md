---
name: flux3-klein-colab
description: >-
  Generate and edit images with FLUX.3 Image Klein running on Google Colab
  (ComfyUI REST API via Cloudflare Tunnel). Supports Text-to-Image (t2i),
  multi-reference generation (up to 10 reference images via ReferenceMultiLatent),
  and bounding-box layout control (CreateBoundingBoxes + Flux3LayoutPrompt).
  Use when the user asks to generate consistent multi-ref character/background
  panels or frames with FLUX.3 Image Klein on Colab, or run ComfyUI FLUX.3
  workflows over the REST API.
---

# FLUX.3 Image Klein on Google Colab (CLI / REST API)

Run **FLUX.3 Image Klein** (`black-forest-labs/flux-3-image-klein-comfy`, 5.6B
open-weight model) on Google Colab via ComfyUI's REST API, bypassing the heavy
browser UI over free Cloudflare quick tunnels.

## Setup

- **Colab Notebook:** Upload [flux3_image_klein_colab.ipynb](./resources/flux3_image_klein_colab.ipynb) to [Google Colab](https://colab.research.google.com).
- **Recommended Runtime:** `L4 GPU · High-RAM` (24 GB VRAM) or `A100 GPU · High-RAM` (40/80 GB VRAM). *(Avoid T4 15 GB / 12 GB RAM.)*
- **Hugging Face Gate:** Accept the license at `https://huggingface.co/black-forest-labs/flux-3-image-klein-comfy` and add a read token as Colab Secret `HF_TOKEN` (with **Notebook access** toggled ON).
- **Ephemeral Disk Only:** Downloads ~11 GB total directly to `/content/ComfyUI/models` in ~35s (no Google Drive caching needed).
- **CLI Helper Script:** [flux3_klein_cli.py](./scripts/flux3_klein_cli.py)

### Required Model Files (`black-forest-labs/flux-3-image-klein-comfy`)

| Folder | Filename (`int8-convrot`) | Size |
| :--- | :--- | ---: |
| `diffusion_models/` | `flux3-image-klein-int8-convrot.safetensors` | ~5.83 GB |
| `text_encoders/` | `qwen3vl_4b_int8_convrot.safetensors` | ~4.86 GB |
| `vae/` | `flux2-vae.safetensors` | ~336 MB |

*(Optional: `bf16` checkpoints or `qwen3.5_9b_flux3_prompt_upsampler_w4a8.safetensors` can be toggled in Cell 4.)*

## Usage

```bash
# Text-to-Image (16:9 frame)
python3 ./scripts/flux3_klein_cli.py \
  --url https://<current-tunnel>.trycloudflare.com \
  --width 1280 --height 720 --steps 8 --cfg 1.0 --seed 42 \
  --prompt "2D manga cel-shaded anime illustration..." \
  --out ./out.png

# Multi-reference (up to 10 refs: characters + background master + props)
python3 ./scripts/flux3_klein_cli.py \
  --url https://<current-tunnel>.trycloudflare.com \
  --width 1280 --height 720 --steps 8 --cfg 1.0 --seed 202 \
  --ref ./char_a.png --ref ./char_b.png --ref ./bg_master.png --ref ./prop.png \
  --prompt "... girl from <ref_image_0> ... boy from <ref_image_1> ... inside <ref_image_2> holding <ref_image_3> ..." \
  --negative "Do not copy the sheet layout or plain white background from <ref_image_0>, <ref_image_1>, or <ref_image_3>. Do not alter <ref_image_2>." \
  --out ./out_4ref.png

# Multi-reference + bounding-box layout control (locks placement & scale)
python3 ./scripts/flux3_klein_cli.py \
  --url https://<current-tunnel>.trycloudflare.com \
  --width 1280 --height 720 --steps 8 --cfg 1.0 --seed 303 \
  --ref ./char_a.png --ref ./char_b.png --ref ./bg_master.png --ref ./prop.png \
  --bboxes '[{"x":140,"y":110,"width":320,"height":610,"type":"object","description":"... <ref_image_0> ..."},{"x":810,"y":110,"width":320,"height":610,"type":"object","description":"... <ref_image_1> ..."}]' \
  --prompt "... On the left, <obj_1> ... On the right, <obj_2> ..." \
  --negative "Do not copy the sheet layout from <ref_image_0> or <ref_image_1>." \
  --out ./out_bbox.png
```

You can also export `COMFY_URL=https://<current-tunnel>.trycloudflare.com` instead of passing `--url`.

## Observed Timings (NVIDIA A100-SXM4-80GB, `int8-convrot`, `1280×720`, 8 steps)

| Mode | Refs | Time |
| :--- | :---: | ---: |
| Text-to-Image (`t2i`) | 0 | ~30.5s *(cold load)* |
| Multi-ref (`ReferenceMultiLatent`) | 2 | ~19.6s *(warm)* |
| Multi-ref (`ReferenceMultiLatent`) | 4 | ~24.0s *(warm)* |
| Multi-ref + Bounding Boxes | 4 | ~24.9s *(warm)* |

## Verified ComfyUI `0.50.0` REST API Gotchas

- **`CLIPLoader`** must use `type: "flux3"`.
- **`ReferenceMultiLatent`** uses ComfyUI V3 flat autogrow/dynamiccombo keys:
  - `images.image0`, `images.image1`, ... (not `image0`!)
  - `resolution: "resize"`, `resolution.megapixels: 1.0` (not a nested dict!)
- **Always cite active `<ref_image_N>` tags in BOTH positive and negative prompts** to prevent sheet-layout/background leakage and keep identity locked.
- **`CreateBoundingBoxes`** `editor_state` must be passed as a JSON **string** (`json.dumps(bboxes)`) via the REST API — otherwise ComfyUI interprets a JSON list as a `[node_id, slot_index]` link and returns HTTP 400.
- **Pose tip with bounding boxes:** Describe dynamic poses and lighting integration explicitly inside each box's `description` field; otherwise the model leans toward the front-facing standing pose of the reference sheet.
- **Distilled defaults:** `steps=8`, `cfg=1.0`, `sampler_name="euler"`, `scheduler="simple"`.

## Cleanup Reminder

Always run **Runtime → Disconnect and delete runtime** in Colab when finished so idle sessions stop consuming Compute Units.
