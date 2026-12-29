#!/usr/bin/env python3
"""File a Grok Imagine download by its post id (never "the newest file").

Usage:
  python3 ./scripts/file_result.py POST_ID OUT_DIR NAME [--log LOGFILE]

Moves ~/Downloads/grok-image-POST_ID.jpg to OUT_DIR/NAME_POSTID8.jpg, writes a
PNG copy, prints the image size, and optionally appends to a log file.
"""
import argparse
import shutil
import sys
from pathlib import Path
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("post_id")
ap.add_argument("out_dir")
ap.add_argument("name")
ap.add_argument("--log")
a = ap.parse_args()

src = Path.home() / "Downloads" / f"grok-image-{a.post_id}.jpg"
if not src.exists():
    sys.exit(
        f"NOT FOUND: {src}. Click the download icon in Grok Imagine, wait 3 s, and retry."
    )
out = Path(a.out_dir)
out.mkdir(parents=True, exist_ok=True)
dst = out / f"{a.name}_{a.post_id[:8]}.jpg"
shutil.move(str(src), dst)
im = Image.open(dst).convert("RGB")
im.save(dst.with_suffix(".png"))
print(f"filed {dst} and {dst.with_suffix('.png')} size={im.size}")
if a.log:
    with open(a.log, "a") as f:
        f.write(f"- filed download for post {a.post_id} -> {dst} {im.size}\n")
