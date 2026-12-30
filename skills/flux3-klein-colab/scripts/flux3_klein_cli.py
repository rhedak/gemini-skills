#!/usr/bin/env python3
"""Minimal ComfyUI REST API client for FLUX.3 Image Klein (T2I and multi-ref)."""
import argparse
import json
import os
import random
import time
import urllib.parse
import urllib.request
from pathlib import Path


def _request(url: str, data: bytes | None = None, headers: dict | None = None) -> bytes:
    req = urllib.request.Request(url, data=data, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")
        raise SystemExit(f"HTTP {e.code} on {url}:\n{detail}") from None


def upload_image(base_url: str, path: Path) -> str:
    boundary = "----Flux3KleinBoundary7MA4YWxkTrZu0gW"
    content = path.read_bytes()
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="image"; filename="{path.name}"\r\n'
        f"Content-Type: image/png\r\n\r\n"
    ).encode("utf-8") + content + f"\r\n--{boundary}--\r\n".encode("utf-8")
    raw = _request(
        f"{base_url}/upload/image",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    info = json.loads(raw)
    return info["name"]


def build_workflow(
    prompt: str,
    negative: str,
    width: int,
    height: int,
    steps: int,
    cfg: float,
    seed: int,
    ref_names: list[str],
    unet_name: str,
    clip_name: str,
    vae_name: str,
    filename_prefix: str,
    ref_megapixels: float = 1.0,
    bboxes: list[dict] | None = None,
    sampler_name: str = "euler",
    scheduler: str = "simple",
) -> dict:
    wf = {
        "1": {
            "class_type": "UNETLoader",
            "inputs": {"unet_name": unet_name, "weight_dtype": "default"},
        },
        "2": {
            "class_type": "CLIPLoader",
            "inputs": {"clip_name": clip_name, "type": "flux3", "device": "default"},
        },
        "3": {
            "class_type": "VAELoader",
            "inputs": {"vae_name": vae_name},
        },
        "4": {
            "class_type": "CLIPTextEncode",
            "inputs": {"text": prompt, "clip": ["2", 0]},
        },
        "5": {
            "class_type": "CLIPTextEncode",
            "inputs": {"text": negative, "clip": ["2", 0]},
        },
        "6": {
            "class_type": "EmptyFlux2LatentImage",
            "inputs": {"width": width, "height": height, "batch_size": 1},
        },
    }

    if bboxes:
        wf["12"] = {
            "class_type": "CreateBoundingBoxes",
            "inputs": {
                "width": width,
                "height": height,
                "editor_state": json.dumps(bboxes),
            },
        }
        wf["13"] = {
            "class_type": "Flux3LayoutPrompt",
            "inputs": {
                "prompt": prompt,
                "element": ["12", 2],
            },
        }
        wf["4"]["inputs"]["text"] = ["13", 0]

    pos_out = ["4", 0]
    neg_out = ["5", 0]

    if ref_names:
        images_inputs = {}
        for idx, name in enumerate(ref_names):
            node_id = str(20 + idx)
            wf[node_id] = {"class_type": "LoadImage", "inputs": {"image": name}}
            images_inputs[f"images.image{idx}"] = [node_id, 0]
        wf["8"] = {
            "class_type": "ReferenceMultiLatent",
            "inputs": {
                "positive": pos_out,
                "negative": neg_out,
                "vae": ["3", 0],
                "resolution": "resize",
                "resolution.megapixels": ref_megapixels,
                **images_inputs,
            },
        }
        pos_out = ["8", 0]
        neg_out = ["8", 1]

    wf["9"] = {
        "class_type": "KSampler",
        "inputs": {
            "model": ["1", 0],
            "seed": seed,
            "steps": steps,
            "cfg": cfg,
            "sampler_name": sampler_name,
            "scheduler": scheduler,
            "positive": pos_out,
            "negative": neg_out,
            "latent_image": ["6", 0],
            "denoise": 1.0,
        },
    }
    wf["10"] = {
        "class_type": "VAEDecode",
        "inputs": {"samples": ["9", 0], "vae": ["3", 0]},
    }
    wf["11"] = {
        "class_type": "SaveImage",
        "inputs": {"images": ["10", 0], "filename_prefix": filename_prefix},
    }
    return wf


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--url", default=os.environ.get("COMFY_URL", ""))
    p.add_argument("--prompt", required=True)
    p.add_argument("--negative", default="")
    p.add_argument("--ref", action="append", default=[])
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--height", type=int, default=720)
    p.add_argument("--steps", type=int, default=8)
    p.add_argument("--cfg", type=float, default=1.0)
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--sampler", default="euler")
    p.add_argument("--scheduler", default="simple")
    p.add_argument("--ref-megapixels", type=float, default=1.0)
    p.add_argument("--unet", default="flux3-image-klein-int8-convrot.safetensors")
    p.add_argument("--clip", default="qwen3vl_4b_int8_convrot.safetensors")
    p.add_argument("--vae", default="flux2-vae.safetensors")
    p.add_argument("--prefix", default="flux3_klein")
    p.add_argument("--bboxes", default=None, help="JSON string or path to JSON file of bounding boxes")
    p.add_argument("--out", required=True)
    p.add_argument("--timeout", type=int, default=600)
    args = p.parse_args()

    base_url = args.url.rstrip("/")
    if not base_url:
        raise SystemExit("Pass --url or set COMFY_URL")

    bboxes = None
    if args.bboxes:
        bp = Path(args.bboxes)
        bboxes = json.loads(bp.read_text() if bp.exists() else args.bboxes)

    seed = args.seed if args.seed is not None else random.randint(0, 2**32 - 1)
    ref_names = [upload_image(base_url, Path(r)) for r in args.ref]

    wf = build_workflow(
        prompt=args.prompt,
        negative=args.negative,
        width=args.width,
        height=args.height,
        steps=args.steps,
        cfg=args.cfg,
        seed=seed,
        ref_names=ref_names,
        unet_name=args.unet,
        clip_name=args.clip,
        vae_name=args.vae,
        filename_prefix=args.prefix,
        ref_megapixels=args.ref_megapixels,
        bboxes=bboxes,
        sampler_name=args.sampler,
        scheduler=args.scheduler,
    )

    payload = json.dumps({"prompt": wf}).encode("utf-8")
    t0 = time.time()
    resp = json.loads(
        _request(f"{base_url}/prompt", data=payload, headers={"Content-Type": "application/json"})
    )
    prompt_id = resp["prompt_id"]
    print(f"Queued prompt_id={prompt_id} seed={seed} refs={len(ref_names)}")

    deadline = t0 + args.timeout
    while time.time() < deadline:
        time.sleep(2.0)
        hist = json.loads(_request(f"{base_url}/history/{prompt_id}"))
        if prompt_id in hist:
            entry = hist[prompt_id]
            status = entry.get("status", {})
            if status.get("status_str") == "error":
                raise SystemExit(f"ComfyUI error: {json.dumps(status, indent=2)}")
            outputs = entry.get("outputs", {})
            for node_out in outputs.values():
                for img in node_out.get("images", []):
                    params = urllib.parse.urlencode(
                        {
                            "filename": img["filename"],
                            "subfolder": img.get("subfolder", ""),
                            "type": img.get("type", "output"),
                        }
                    )
                    data = _request(f"{base_url}/view?{params}")
                    out_path = Path(args.out)
                    out_path.parent.mkdir(parents=True, exist_ok=True)
                    out_path.write_bytes(data)
                    print(f"Saved {out_path} ({len(data)} bytes) in {time.time() - t0:.1f}s")
                    return
    raise SystemExit("Timed out waiting for generation")


if __name__ == "__main__":
    main()
