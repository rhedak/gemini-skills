#!/usr/bin/env python3
"""Stitch two Gemini 3:4 halves into one 1600x1200 split panel (792x1200 each + 16 px white gutter).

Usage:
  python3 ./scripts/stitch_split.py LEFT RIGHT OUT.png [--left-x X] [--right-x X]
"""
import argparse
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("left")
ap.add_argument("right")
ap.add_argument("out")
ap.add_argument("--left-x", type=int)
ap.add_argument("--right-x", type=int)
a = ap.parse_args()


def half(path, x0):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    cw = round(h * 2 / 3)
    if x0 is None:
        x0 = (w - cw) // 2
    x0 = max(0, min(x0, w - cw))
    print(f"{path}: {w}x{h}, crop x {x0}..{x0 + cw}")
    return im.crop((x0, 0, x0 + cw, h)).resize((792, 1200), Image.LANCZOS)


o = Image.new("RGB", (1600, 1200), "white")
o.paste(half(a.left, a.left_x), (0, 0))
o.paste(half(a.right, a.right_x), (808, 0))
o.save(a.out)
print(f"wrote {a.out} {o.size}")
