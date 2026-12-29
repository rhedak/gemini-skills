#!/usr/bin/env python3
"""Crop a region for a local Qwen edit, and paste the edited crop back with a feathered mask.

Usage:
  python3 ./scripts/crop_edit.py cut BASE.png X0 Y0 X1 Y1 OUT_PATCH.png --scale 6
  python3 ./scripts/crop_edit.py paste BASE.png EDITED_PATCH.png X0 Y0 X1 Y1 OUT.png [--inner L T R B] [--feather 4] [--shift DX DY]

Coordinates are pixels of BASE. `paste` resizes the edited patch to the box and blends it
in through a mask: `--inner` is a rectangle inside the box (box-relative, in BASE pixels)
that gets the edit at full strength; the feather runs outwards so the outer rim stays intact.
"""
import argparse
from PIL import Image, ImageDraw, ImageFilter


def cut(a):
    im = Image.open(a.base).convert("RGB")
    c = im.crop((a.x0, a.y0, a.x1, a.y1))
    c = c.resize((c.width * a.scale, c.height * a.scale), Image.LANCZOS)
    c.save(a.out)
    print(f"patch {c.size} from box {(a.x0, a.y0, a.x1, a.y1)} at x{a.scale}")


def paste(a):
    base = Image.open(a.base).convert("RGB")
    w, h = a.x1 - a.x0, a.y1 - a.y0
    ed = Image.open(a.edited).convert("RGB").resize((w, h), Image.LANCZOS)
    if a.shift:
        moved = Image.new("RGB", (w, h))
        moved.paste(base.crop((a.x0, a.y0, a.x1, a.y1)), (0, 0))
        moved.paste(ed, (a.shift[0], a.shift[1]))
        ed = moved
    l, t, r, b = a.inner if a.inner else (a.feather, a.feather, w - a.feather, h - a.feather)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rectangle((l, t, r, b), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(a.feather))
    orig = base.crop((a.x0, a.y0, a.x1, a.y1))
    base.paste(Image.composite(ed, orig, mask), (a.x0, a.y0))
    base.save(a.out)
    print("saved", a.out)


p = argparse.ArgumentParser()
s = p.add_subparsers(dest="cmd", required=True)
c = s.add_parser("cut")
c.add_argument("base")
c.add_argument("x0", type=int)
c.add_argument("y0", type=int)
c.add_argument("x1", type=int)
c.add_argument("y1", type=int)
c.add_argument("out")
c.add_argument("--scale", type=int, default=6)
q = s.add_parser("paste")
q.add_argument("base")
q.add_argument("edited")
q.add_argument("x0", type=int)
q.add_argument("y0", type=int)
q.add_argument("x1", type=int)
q.add_argument("y1", type=int)
q.add_argument("out")
q.add_argument("--inner", type=int, nargs=4)
q.add_argument("--feather", type=int, default=4)
q.add_argument("--shift", type=int, nargs=2)
a = p.parse_args()
cut(a) if a.cmd == "cut" else paste(a)
