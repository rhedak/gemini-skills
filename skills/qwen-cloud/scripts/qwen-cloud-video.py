#!/usr/bin/env python3
"""Make one HappyWan clip on the Qwen Cloud Token Plan.

INTERACTIVE USE ONLY: the Token Plan terms forbid automation scripts and batch
calls. Run it for one clip you asked for (see the happy-wan skill);
never call it from a loop, a schedule or another script.

Pictures and audio are uploaded to Qwen Cloud. Each clip uses plan credits.
Key: environment variable QWEN_CLOUD_PLAN_KEY, or on macOS the Keychain item "qwen-cloud-plan-key" (Token Plan, sk-sp-...).

    python3 scripts/qwen-cloud-video.py picture.png "She waves and smiles." --dry-run
    python3 scripts/qwen-cloud-video.py a.png "She turns around." --last-frame b.png
    python3 scripts/qwen-cloud-video.py "@Image1 wears the outfit from @Image2." --ref a.png --ref b.png
    python3 scripts/qwen-cloud-video.py --resume TASK_ID

Either fixed frames (picture, --last-frame) or references (--ref), never both.
"""

from __future__ import annotations

import argparse
import base64
import getpass
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HOST = "https://token-plan.maas.qwencloudapi.com/api/v1"
KEYCHAIN_SERVICE = "qwen-cloud-plan-key"
MAX_IMAGE_BYTES = 30 * 1024 * 1024
MAX_AUDIO_BYTES = 15 * 1024 * 1024
AUDIO_MIME = {".wav": "audio/wav", ".mp3": "audio/mpeg"}
VIDEO_TYPES = (".mp4", ".mov")
REF_LIMITS = {"reference_image": 50, "reference_video": 10, "reference_audio": 10}
HERE = Path(__file__).resolve().parent
OUT_DIR = Path("outputs") / "cloud"  # relative to where the command is run


def image_helpers():
    """Reuse the file types and magenta fill of the photo edit script."""
    spec = importlib.util.spec_from_file_location("cloud_edit", HERE / "qwen-cloud-edit.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def media_item(kind: str, source: str, edit) -> dict:
    """One input.media entry from a local file or an http(s) link."""
    if source.startswith(("https://", "http://")):
        return {"type": kind, "url": source}
    path = Path(source)
    if not path.is_file():
        sys.exit(f"No such file: {path}")
    suffix = path.suffix.lower()
    if kind == "reference_video":
        sys.exit(f"A video reference must be an http(s) link, not a local file: {path}")
    if kind == "reference_audio":
        data, mime, limit = path.read_bytes(), AUDIO_MIME[suffix], MAX_AUDIO_BYTES
    else:
        mime = edit.MIME.get(suffix)
        if mime is None:
            sys.exit(f"Unsupported file type: {path.name}")
        data, mime = edit.on_magenta(path.read_bytes(), mime)
        limit = MAX_IMAGE_BYTES
    if len(data) > limit:
        sys.exit(f"{path.name} is larger than {limit // (1024 * 1024)} MB.")
    return {"type": kind, "url": f"data:{mime};base64,{base64.b64encode(data).decode()}"}


def ref_kind(source: str) -> str:
    suffix = Path(source.split("?")[0]).suffix.lower()
    if suffix in AUDIO_MIME:
        return "reference_audio"
    if suffix in VIDEO_TYPES:
        return "reference_video"
    return "reference_image"


def build_media(args, edit) -> list[dict]:
    if args.ref:
        if args.picture or args.last_frame:
            sys.exit("Use fixed frames or --ref, not both.")
        kinds = [ref_kind(source) for source in args.ref]
        for kind, limit in REF_LIMITS.items():
            if kinds.count(kind) > limit:
                sys.exit(f"At most {limit} {kind} items.")
        return [media_item(kind, source, edit) for kind, source in zip(kinds, args.ref)]
    frames = [("first_frame", args.picture), ("last_frame", args.last_frame)]
    return [media_item(kind, source, edit) for kind, source in frames if source]


def read_key() -> str:
    """Return the key from the QWEN_CLOUD_PLAN_KEY environment variable, else from the macOS Keychain."""
    key = os.environ.get("QWEN_CLOUD_PLAN_KEY", "").strip()
    if not key:
        if shutil.which("security") is None:
            sys.exit("Set QWEN_CLOUD_PLAN_KEY (no macOS Keychain here).")
        found = subprocess.run(
            ["security", "find-generic-password", "-a", getpass.getuser(),
             "-s", KEYCHAIN_SERVICE, "-w"],
            capture_output=True,
            text=True,
        )
        if found.returncode != 0:
            sys.exit(f"No Keychain item named {KEYCHAIN_SERVICE!r}, and QWEN_CLOUD_PLAN_KEY is not set.")
        key = found.stdout.strip()
    if not key.startswith("sk-sp-"):
        sys.exit("The saved key is not a Token Plan key (sk-sp-...). Not sending.")
    return key


def call(url: str, key: str, body: dict | None = None) -> dict:
    headers = {"Authorization": f"Bearer {key}"}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        headers["X-DashScope-Async"] = "enable"
        data = json.dumps(body).encode()
    request = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        sys.exit(f"HTTP {error.code}: {error.read().decode(errors='replace')}")


def wait_and_download(task_id: str, key: str, out_dir: Path) -> None:
    while True:
        result = call(f"{HOST}/tasks/{task_id}", key)
        output = result.get("output", {})
        status = output.get("task_status")
        if status == "SUCCEEDED":
            break
        if status not in ("PENDING", "RUNNING"):
            sys.exit(f"Task ended without a video: {json.dumps(output)[:1000]}")
        time.sleep(10)

    url = output.get("video_url", "")
    if not url.startswith("https://"):
        sys.exit("The response did not contain an https video link.")
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir.resolve() / f"happywan-{time.strftime('%Y%m%d-%H%M%S')}.mp4"
    with urllib.request.urlopen(url, timeout=600) as response:
        target.write_bytes(response.read())
    print(f"Saved {target}")
    print(f"Usage: {json.dumps(result.get('usage', {}))}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("picture", nargs="?", help="first frame")
    parser.add_argument("prompt", nargs="?")
    parser.add_argument("--last-frame", metavar="PICTURE")
    parser.add_argument("--ref", action="append", default=[], metavar="FILE_OR_URL",
                        help="reference picture, audio or video link; repeatable")
    parser.add_argument("--resolution", choices=("480P", "720P", "1080P"), default="480P")
    parser.add_argument("--duration", type=int, choices=range(2, 46), default=5,
                        metavar="2-45", help="seconds (default 5)")
    parser.add_argument("--no-audio", action="store_true")
    parser.add_argument("--resume", metavar="TASK_ID",
                        help="fetch an earlier task; starts nothing new")
    parser.add_argument("--out", type=Path, default=OUT_DIR,
                        help="folder for the clip (default outputs/cloud)")
    parser.add_argument("--dry-run", action="store_true",
                        help="check the picture and key, send nothing")
    args = parser.parse_args()

    if args.resume:
        if not args.resume.replace("-", "").isalnum():
            sys.exit("That does not look like a task id.")
        wait_and_download(args.resume, read_key(), args.out)
        return

    # A lone positional is the prompt when the pictures come from options.
    only_prompt = args.ref or (args.last_frame and args.picture
                               and Path(args.picture).suffix.lower() not in image_helpers().MIME)
    if args.prompt is None and only_prompt:
        args.picture, args.prompt = None, args.picture
    if args.prompt is None or not (args.picture or args.last_frame or args.ref):
        parser.error("give a prompt with a picture, --last-frame or --ref (or --resume TASK_ID)")
    media = build_media(args, image_helpers())

    key = read_key()
    settings = f"{args.duration} s at {args.resolution}, audio {'off' if args.no_audio else 'on'}"
    if args.dry_run:
        kinds = ", ".join(item["type"] for item in media)
        print(f"Dry run: would send {kinds} to happywan: {settings}.")
        print("Key found with the expected prefix. Nothing was sent.")
        return

    body = {
        "model": "happywan",
        "input": {
            "prompt": args.prompt,
            "media": media,
        },
        "parameters": {
            "reference_task_type": "reference" if args.ref else "auto",
            "resolution": args.resolution,
            "ratio": "adaptive",
            # Always explicit: the service default lets the model pick the length.
            "duration": args.duration,
            "audio": not args.no_audio,
            "watermark": False,
        },
    }
    created = call(f"{HOST}/services/aigc/video-generation/video-synthesis", key, body)
    task_id = created.get("output", {}).get("task_id")
    if not task_id:
        sys.exit(f"No task was created: {json.dumps(created)[:1000]}")
    print(f"Task {task_id} started ({settings}). If this stops, use --resume {task_id}.",
          flush=True)
    wait_and_download(task_id, key, args.out)


if __name__ == "__main__":
    main()
