#!/usr/bin/env python3
"""Edit or translate one photo on Qwen Cloud (Singapore), one image per run.

The photo is uploaded to Qwen Cloud. Keep "Free quota only" enabled on the
console's Benefits page, so calls stop instead of billing when the quota is gone.

Key: environment variable QWEN_CLOUD_FREE_KEY, or on macOS the Keychain item "qwen-cloud-free-key" (pay-as-you-go, sk-ws-...).

    python3 scripts/qwen-cloud-edit.py photo.jpg "Change the hair colour to auburn."
    python3 scripts/qwen-cloud-edit.py sign.jpg --model qwen-mt-image-2.0 --to en
"""

import argparse
import base64
import getpass
import io
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ENDPOINT = (
    "https://ap-southeast-1.maas.qwencloudapi.com"
    "/api/v1/services/aigc/multimodal-generation/generation"
)
# Translating the text in a picture is a different service with its own body.
TRANSLATE_ENDPOINT = (
    "https://ap-southeast-1.maas.qwencloudapi.com"
    "/api/v1/services/aigc/image2image/image-synthesis"
)
KEYCHAIN_SERVICE = "qwen-cloud-free-key"
# Only models that showed a free image quota in the console (25 Dec 2026).
QWEN_MODELS = ("qwen-image-3.0-pro", "qwen-image-3.0",
               "qwen-image-2.1-pro", "qwen-image-2.1-turbo")
WAN_MODELS = ("wan2.7-image-pro", "wan2.7-image")
TRANSLATE_MODEL = "qwen-mt-image-2.0"
MODELS = QWEN_MODELS + WAN_MODELS + (TRANSLATE_MODEL,)
MIME = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".bmp": "image/bmp",
}
MAX_BYTES = 10 * 1024 * 1024
# Relative to where the command is run, so other repos keep their own results.
OUT_DIR = Path("outputs") / "cloud"


def on_magenta(data: bytes, mime: str) -> tuple[bytes, str]:
    """Put a see-through picture on flat magenta, the key cutout.py looks for."""
    try:
        from PIL import Image
    except ImportError:
        sys.exit("Pillow is missing. Install it with: pip install pillow")
    with Image.open(io.BytesIO(data)) as picture:
        if not picture.has_transparency_data:
            return data, mime
        rgba = picture.convert("RGBA")
    if rgba.getchannel("A").getextrema()[0] == 255:
        return data, mime
    flat = Image.alpha_composite(Image.new("RGBA", rgba.size, (255, 0, 255, 255)), rgba)
    out = io.BytesIO()
    flat.convert("RGB").save(out, "PNG")
    print("Transparent areas filled with magenta.")
    return out.getvalue(), "image/png"


def without_alpha(data: bytes, mime: str) -> tuple[bytes, str]:
    """Wan refuses a PNG with an alpha channel, even a fully opaque one."""
    if mime != "image/png":
        return data, mime
    from PIL import Image

    with Image.open(io.BytesIO(data)) as picture:
        if not picture.has_transparency_data:
            return data, mime
        out = io.BytesIO()
        picture.convert("RGB").save(out, "PNG")
    return out.getvalue(), mime


def build_request(args: argparse.Namespace, data: bytes, mime: str) -> tuple[str, dict]:
    encoded = base64.b64encode(data).decode()
    if args.model == TRANSLATE_MODEL:
        return TRANSLATE_ENDPOINT, {
            "model": args.model,
            "input": {"image_type": "base64", "image_base64": encoded,
                      "source_lang": args.source_lang, "target_lang": args.target_lang},
        }
    parameters = {"n": 1, "watermark": False}
    if args.model in QWEN_MODELS:
        parameters["prompt_extend"] = False  # Wan has no such setting.
    return ENDPOINT, {
        "model": args.model,
        "input": {"messages": [{"role": "user", "content": [
            {"image": f"data:{mime};base64,{encoded}"},
            {"text": args.prompt},
        ]}]},
        "parameters": parameters,
    }


def result_url(model: str, result: dict) -> str:
    try:
        if model == TRANSLATE_MODEL:
            url = result["output"]["image_url"]
        else:
            url = next(item["image"] for item in
                       result["output"]["choices"][0]["message"]["content"]
                       if "image" in item)
    except (KeyError, IndexError, StopIteration):
        sys.exit(f"No image in the response: {json.dumps(result)[:1000]}")
    if url.startswith("http://"):
        # Translation answers with a plain http link; fetch it encrypted instead.
        url = "https://" + url.removeprefix("http://")
    if not url.startswith("https://"):
        sys.exit(f"No usable image link in the response: {json.dumps(result)[:1000]}")
    return url


def read_key() -> str:
    """Return the key from the QWEN_CLOUD_FREE_KEY environment variable, else from the macOS Keychain."""
    key = os.environ.get("QWEN_CLOUD_FREE_KEY", "").strip()
    if not key:
        if shutil.which("security") is None:
            sys.exit("Set QWEN_CLOUD_FREE_KEY (no macOS Keychain here).")
        found = subprocess.run(
            ["security", "find-generic-password", "-a", getpass.getuser(),
             "-s", KEYCHAIN_SERVICE, "-w"],
            capture_output=True,
            text=True,
        )
        if found.returncode != 0:
            sys.exit(f"No Keychain item named {KEYCHAIN_SERVICE!r}, and QWEN_CLOUD_FREE_KEY is not set.")
        key = found.stdout.strip()
    if not key.startswith("sk-ws-"):
        # Token Plan keys (sk-sp-) may not be used from scripts.
        sys.exit("The saved key is not a pay-as-you-go key (sk-ws-...). Not sending.")
    return key


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("photo", type=Path)
    parser.add_argument("prompt", nargs="?",
                        help=f"the edit to make (not used by {TRANSLATE_MODEL})")
    parser.add_argument("--model", choices=MODELS, default=MODELS[0])
    parser.add_argument("--to", dest="target_lang", metavar="LANG",
                        help=f"{TRANSLATE_MODEL}: language to translate into, e.g. en")
    parser.add_argument("--from", dest="source_lang", metavar="LANG", default="auto",
                        help=f"{TRANSLATE_MODEL}: language in the picture (default auto)")
    parser.add_argument("--out", type=Path, default=OUT_DIR,
                        help="folder for the result (default outputs/cloud)")
    parser.add_argument("--dry-run", action="store_true",
                        help="check the photo and key, send nothing")
    args = parser.parse_args()

    if args.model == TRANSLATE_MODEL:
        if args.prompt:
            parser.error(f"{TRANSLATE_MODEL} takes no prompt, only --to (and --from).")
        if not args.target_lang:
            parser.error(f"{TRANSLATE_MODEL} needs --to, e.g. --to en.")
    else:
        if not args.prompt:
            parser.error("a prompt is required.")
        if args.target_lang or args.source_lang != "auto":
            parser.error(f"--to and --from only work with {TRANSLATE_MODEL}.")

    mime = MIME.get(args.photo.suffix.lower())
    if mime is None:
        sys.exit(f"Unsupported file type: {args.photo.suffix or '(none)'}")
    if not args.photo.is_file():
        sys.exit(f"No such file: {args.photo}")
    data, mime = on_magenta(args.photo.read_bytes(), mime)
    if args.model in WAN_MODELS:
        data, mime = without_alpha(data, mime)
    if len(data) > MAX_BYTES:
        sys.exit("Photo is larger than 10 MB (after any magenta fill).")

    key = read_key()
    endpoint, body = build_request(args, data, mime)

    if args.dry_run:
        print(f"Dry run: would send {args.photo} ({len(data)} bytes) to {args.model}.")
        print("Key found with the expected prefix. Nothing was sent.")
        return

    request = urllib.request.Request(
        endpoint,
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=600) as response:
            result = json.load(response)
    except urllib.error.HTTPError as error:
        sys.exit(f"HTTP {error.code}: {error.read().decode(errors='replace')}")

    url = result_url(args.model, result)

    args.out.mkdir(parents=True, exist_ok=True)
    suffix = ".jpg" if args.model == TRANSLATE_MODEL else ".png"  # translation returns JPEG
    target = args.out.resolve() / f"{args.photo.stem}-{time.strftime('%Y%m%d-%H%M%S')}{suffix}"
    # The link expires after 24 hours, so download right away.
    with urllib.request.urlopen(url, timeout=120) as response:
        target.write_bytes(response.read())
    print(f"Saved {target}")


if __name__ == "__main__":
    main()
