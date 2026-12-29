#!/usr/bin/env python3
"""File the Gemini Image Mode download that was just made.

Usage:
  python3 ./scripts/file_result.py OUT_DIR NAME [--within SECONDS] [--log LOGFILE]

Gemini names downloads ~/Downloads/Gemini_Generated_Image_<random>.jpeg, so there
is no id to look up. This moves the newest matching file completed in the last
--within seconds (default 120) to OUT_DIR/NAME.jpeg and writes OUT_DIR/NAME.png.
"""
import argparse
import shutil
import sys
import time
from pathlib import Path
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("out_dir")
ap.add_argument("name")
ap.add_argument("--within", type=float, default=120)
ap.add_argument("--log")
a = ap.parse_args()

dl = Path.home() / "Downloads"
now = time.time()
cands = [
    p
    for p in dl.glob("Gemini_Generated_Image_*")
    if p.suffix != ".crdownload" and now - p.stat().st_mtime <= a.within
]
if not cands:
    sys.exit(
        f"NOT FOUND: no Gemini_Generated_Image_* in {dl} from the last {a.within:.0f} s. "
        "Reload the chat URL, click Download, wait 5 s, and retry."
    )
src = max(cands, key=lambda p: p.stat().st_mtime)
if len(cands) > 1:
    print(f"note: {len(cands)} recent downloads, taking newest ({src.name}); others remain in {dl}")
out = Path(a.out_dir)
out.mkdir(parents=True, exist_ok=True)
dst = out / f"{a.name}{src.suffix.lower()}"
shutil.move(str(src), dst)
im = Image.open(dst).convert("RGB")
im.save(dst.with_suffix(".png"))
print(f"filed {dst} and {dst.with_suffix('.png')} size={im.size}")
if a.log:
    with open(a.log, "a") as f:
        f.write(f"- filed Gemini download {src.name} -> {dst} {im.size}\n")
