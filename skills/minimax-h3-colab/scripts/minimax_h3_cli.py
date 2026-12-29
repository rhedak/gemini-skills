#!/usr/bin/env python3
"""CLI client for MiniMax H3 on ComfyUI REST API (t2v, i2v, fl2v, r2v)."""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid


def make_url(base_url, path):
    return f"{base_url.rstrip('/')}{path}"


def api_get(base_url, path, timeout=60):
    req = urllib.request.Request(make_url(base_url, path))
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def api_post_json(base_url, path, payload, timeout=60):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        make_url(base_url, path),
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        print(f"HTTP {e.code} on POST {path}:\n{body}", file=sys.stderr)
        raise


def upload_image(base_url, filepath):
    filename = os.path.basename(filepath)
    with open(filepath, "rb") as f:
        file_bytes = f.read()
    ext = os.path.splitext(filename)[1].lower()
    ctype = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
    }.get(ext, "application/octet-stream")
    boundary = f"----ComfyBoundary{uuid.uuid4().hex}"
    body = b""
    body += f"--{boundary}\r\n".encode()
    body += f'Content-Disposition: form-data; name="image"; filename="{filename}"\r\n'.encode()
    body += f"Content-Type: {ctype}\r\n\r\n".encode()
    body += file_bytes + b"\r\n"
    body += f"--{boundary}\r\n".encode()
    body += b'Content-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n'
    body += f"--{boundary}--\r\n".encode()
    req = urllib.request.Request(
        make_url(base_url, "/api/upload/image"),
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        result = json.loads(resp.read().decode("utf-8"))
    print(f"Uploaded {filename} -> {result}")
    return result["name"]


def base_graph():
    return {
        "1": {
            "class_type": "UNETLoader",
            "inputs": {
                "unet_name": "minimax_h3_fl2va_pruned_int8_convrot.safetensors",
                "weight_dtype": "default",
            },
        },
        "2": {
            "class_type": "MiniMaxLowVRAMAttention",
            "inputs": {"model": ["1", 0], "head_chunks": 4},
        },
        "3": {
            "class_type": "MiniMaxChunkFeedForward",
            "inputs": {"model": ["2", 0], "chunks": 4, "seq_threshold": 2048},
        },
        "4": {
            "class_type": "MiniMaxH3SigmaShift",
            "inputs": {"model": ["3", 0], "shift_video": 12.0, "shift_audio": 3.0},
        },
        "5": {
            "class_type": "CLIPLoader",
            "inputs": {
                "clip_name": "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors",
                "type": "minimax",
            },
        },
        "6": {
            "class_type": "VAELoader",
            "inputs": {"vae_name": "minimax_h3_video_vae_fp16.safetensors"},
        },
        "7": {
            "class_type": "VAELoader",
            "inputs": {"vae_name": "minimax_h3_audio_vae_fp32.safetensors"},
        },
        "9": {
            "class_type": "CLIPTextEncode",
            "inputs": {"text": "", "clip": ["5", 0]},
        },
    }


def append_sample_and_save(wf, pos_ref, latent_ref, steps, cfg, seed, prefix):
    wf["10"] = {
        "class_type": "KSampler",
        "inputs": {
            "model": ["4", 0],
            "seed": seed,
            "steps": steps,
            "cfg": cfg,
            "sampler_name": "euler",
            "scheduler": "simple",
            "positive": pos_ref,
            "negative": ["9", 0],
            "latent_image": latent_ref,
            "denoise": 1.0,
        },
    }
    wf["11"] = {"class_type": "VAEDecode", "inputs": {"samples": ["10", 0], "vae": ["6", 0]}}
    wf["12"] = {"class_type": "VAEDecodeAudio", "inputs": {"samples": ["10", 0], "vae": ["7", 0]}}
    wf["13"] = {"class_type": "CreateVideo", "inputs": {"images": ["11", 0], "audio": ["12", 0], "fps": 24.0}}
    wf["14"] = {"class_type": "SaveVideo", "inputs": {"video": ["13", 0], "filename_prefix": prefix, "format": "auto"}}
    return wf


def build_workflow(
    mode,
    prompt,
    width,
    height,
    length,
    steps,
    cfg,
    seed,
    prefix,
    first_name=None,
    last_name=None,
    ref_name=None,
    ref_size="match",
):
    wf = base_graph()
    if mode in ("t2v", "i2v", "fl2v"):
        inputs = {
            "clip": ["5", 0],
            "vae": ["6", 0],
            "prompt": prompt,
            "width": width,
            "height": height,
            "length": length,
        }
        if first_name:
            wf["20"] = {"class_type": "LoadImage", "inputs": {"image": first_name}}
            inputs["first_frame"] = ["20", 0]
        if last_name:
            wf["21"] = {"class_type": "LoadImage", "inputs": {"image": last_name}}
            inputs["last_frame"] = ["21", 0]
        wf["8"] = {"class_type": "MiniMaxH3ImageToVideo", "inputs": inputs}
    elif mode == "r2v":
        inputs = {
            "clip": ["5", 0],
            "vae": ["6", 0],
            "audio_vae": ["7", 0],
            "prompt": prompt,
            "width": width,
            "height": height,
            "length": length,
            "ref_image_size": ref_size,
        }
        if ref_name:
            wf["20"] = {"class_type": "LoadImage", "inputs": {"image": ref_name}}
            inputs["ref_images.ref_image_0"] = ["20", 0]
        wf["8"] = {"class_type": "MiniMaxH3ReferenceToVideo", "inputs": inputs}
    else:
        raise ValueError(f"Unknown mode: {mode}")
    return append_sample_and_save(wf, ["8", 0], ["8", 1], steps, cfg, seed, prefix)


def download_output(base_url, file_info, out_dir):
    params = urllib.parse.urlencode(
        {
            "filename": file_info["filename"],
            "subfolder": file_info.get("subfolder", ""),
            "type": file_info.get("type", "output"),
        }
    )
    url = make_url(base_url, f"/api/view?{params}")
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, file_info["filename"])
    urllib.request.urlretrieve(url, dest)
    return dest


def check_server(base_url):
    stats = api_get(base_url, "/api/system_stats")
    sys_info = stats.get("system", {})
    dev = (stats.get("devices") or [{}])[0]
    print(f"ComfyUI {sys_info.get('comfyui_version')} on {dev.get('name')}")
    print(
        f"RAM free: {sys_info.get('ram_free', 0) / 1e9:.1f} / {sys_info.get('ram_total', 0) / 1e9:.1f} GB"
    )
    print(
        f"VRAM free: {dev.get('vram_free', 0) / 1e9:.1f} / {dev.get('vram_total', 0) / 1e9:.1f} GB"
    )
    q = api_get(base_url, "/api/queue")
    print(
        f"Queue: running={len(q.get('queue_running', []))} pending={len(q.get('queue_pending', []))}"
    )


def main():
    parser = argparse.ArgumentParser(description="Run MiniMax H3 via ComfyUI REST API")
    parser.add_argument(
        "--url",
        default=os.environ.get("COMFY_URL", ""),
        help="ComfyUI base URL (or set COMFY_URL env var)",
    )
    parser.add_argument("--check", action="store_true", help="Check server stats and queue, then exit")
    parser.add_argument("--mode", choices=["t2v", "i2v", "fl2v", "r2v"], default="t2v")
    parser.add_argument("--prompt", default="")
    parser.add_argument("--first-frame", help="Local image path for i2v / fl2v")
    parser.add_argument("--last-frame", help="Local image path for fl2v")
    parser.add_argument("--ref-image", help="Local reference image path for r2v")
    parser.add_argument("--ref-size", choices=["match", "max"], default="match")
    parser.add_argument("--width", type=int, default=512)
    parser.add_argument("--height", type=int, default=288)
    parser.add_argument("--length", type=int, default=22, help="Frames at 24 fps (17k+5 grid: 22, 39, 56, 73, 124...)")
    parser.add_argument("--steps", type=int, default=8)
    parser.add_argument("--cfg", type=float, default=1.0)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--prefix", default=None)
    parser.add_argument("--out-dir", default="./outputs")
    parser.add_argument("--timeout", type=int, default=900)
    args = parser.parse_args()

    if not args.url:
        parser.error("Provide --url https://<tunnel>.trycloudflare.com or set COMFY_URL")

    if args.check:
        check_server(args.url)
        return

    if not args.prompt:
        parser.error("--prompt is required unless --check is used")
    if args.mode in ("i2v", "fl2v") and not args.first_frame:
        parser.error(f"--first-frame is required for mode={args.mode}")
    if args.mode == "fl2v" and not args.last_frame:
        parser.error("--last-frame is required for mode=fl2v")
    if args.mode == "r2v" and not args.ref_image:
        parser.error("--ref-image is required for mode=r2v")

    first_name = upload_image(args.url, args.first_frame) if args.first_frame else None
    last_name = upload_image(args.url, args.last_frame) if args.last_frame else None
    ref_name = upload_image(args.url, args.ref_image) if args.ref_image else None
    prefix = args.prefix or f"video/h3_{args.mode}"

    wf = build_workflow(
        mode=args.mode,
        prompt=args.prompt,
        width=args.width,
        height=args.height,
        length=args.length,
        steps=args.steps,
        cfg=args.cfg,
        seed=args.seed,
        prefix=prefix,
        first_name=first_name,
        last_name=last_name,
        ref_name=ref_name,
        ref_size=args.ref_size,
    )

    print(f"Submitting {args.mode.upper()} to {args.url}/api/prompt ...")
    res = api_post_json(args.url, "/api/prompt", {"prompt": wf})
    prompt_id = res["prompt_id"]
    print(f"Queued! prompt_id = {prompt_id}")

    t0 = time.time()
    while time.time() - t0 < args.timeout:
        time.sleep(5)
        elapsed = int(time.time() - t0)
        hist = api_get(args.url, f"/api/history/{prompt_id}")
        if prompt_id in hist:
            entry = hist[prompt_id]
            status = entry.get("status", {})
            print(f"[{elapsed}s] status={status.get('status_str')} completed={status.get('completed')}")
            if status.get("status_str") == "error":
                print(json.dumps(status, indent=2), file=sys.stderr)
                sys.exit(1)
            saved = []
            for _, node_out in entry.get("outputs", {}).items():
                for key in ("images", "videos", "gifs", "audio"):
                    for item in node_out.get(key, []):
                        if isinstance(item, dict) and "filename" in item:
                            dest = download_output(args.url, item, args.out_dir)
                            saved.append(dest)
                            print(f"Downloaded: {dest}")
            if not saved:
                print("Raw outputs:", json.dumps(entry.get("outputs", {}), indent=2))
            return
        if elapsed % 30 < 5:
            q = api_get(args.url, "/api/queue")
            print(f"[{elapsed}s] running={len(q.get('queue_running', []))} pending={len(q.get('queue_pending', []))}")

    print(f"Timed out after {args.timeout}s", file=sys.stderr)
    sys.exit(2)


if __name__ == "__main__":
    main()
