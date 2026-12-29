"""
Background removal for a picture drawn on a flat magenta background (numpy and Pillow only).

How it works: every pixel whose hue is magenta (and everything enclosed by it, such as gaps
between hair strands) is background. A few pixels around that region are a blend of figure and
background; for each of those, the best-fitting figure colour nearby gives the alpha value.

Usage:
  python3 cutout.py in.png [out.png] [--key magenta] [--band 4] [--floor 0.3]
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

KEYS: dict[str, tuple[int, int, int]] = {
    "magenta": (255, 0, 255),
    "green": (0, 255, 0),
    "cyan": (0, 255, 255),
}


# --------------------------------------------------------------------------- #
# Masks (raster.ts): 4-neighbour dilation, square erosion/dilation, opening
# --------------------------------------------------------------------------- #

def dilate_cross(mask: np.ndarray, iterations: int = 1) -> np.ndarray:
    """Grow by `iterations` pixels to the four neighbours."""
    cur = mask.copy()
    for _ in range(iterations):
        p = np.pad(cur, 1)
        cur = cur | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return cur


def _square(mask: np.ndarray, r: int, keep_max: bool) -> np.ndarray:
    """Square structuring element of radius r. Outside the picture counts as empty."""
    h, w = mask.shape
    p = np.pad(mask, r)
    out = None
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            sl = p[r + dy: r + dy + h, r + dx: r + dx + w]
            if out is None:
                out = sl.copy()
            elif keep_max:
                out |= sl
            else:
                out &= sl
    return out


def dilate_square(mask: np.ndarray, r: int) -> np.ndarray:
    return _square(mask, r, keep_max=True)


def erode_square(mask: np.ndarray, r: int) -> np.ndarray:
    return _square(mask, r, keep_max=False)


def open_square(mask: np.ndarray, r: int) -> np.ndarray:
    """Removes anything thinner than 2r+1 pixels, then grows the rest back."""
    return dilate_square(erode_square(mask, r), r)


# --------------------------------------------------------------------------- #
# The cut-out (cutout.ts)
# --------------------------------------------------------------------------- #

def is_key_like(key: str, rgb: np.ndarray) -> np.ndarray:
    """Is each pixel the key colour or a shaded version of it? Tested by hue, not distance."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    if key == "magenta":
        hi, lo = np.maximum(r, b), np.minimum(r, b)
        return (lo >= 70) & (hi - lo <= 0.22 * hi) & (g <= 0.4 * lo)
    if key == "green":
        hi, lo = np.maximum(r, b), np.minimum(r, b)
        return (g >= 70) & (hi <= 0.4 * g) & (hi - lo <= 0.3 * g)
    hi, lo = np.maximum(g, b), np.minimum(g, b)
    return (lo >= 70) & (hi - lo <= 0.22 * hi) & (r <= 0.4 * lo)


def measure_key(rgb: np.ndarray, background: np.ndarray, fallback: tuple[int, int, int]) -> np.ndarray:
    """The colour the background really has here: the median of every 7th background pixel."""
    h, w = background.shape
    flat_idx = np.arange(0, h * w, 7)
    sel = flat_idx[background.reshape(-1)[flat_idx]]
    if sel.size < 50:
        return np.array(fallback, dtype=np.float64)
    px = rgb.reshape(-1, 3)[sel]
    return np.sort(px, axis=0)[px.shape[0] // 2].astype(np.float64)


def _explain(
    y: int, x: int, radius: int, usable: np.ndarray,
    rgb: np.ndarray, key_rgb: np.ndarray, colour: np.ndarray,
) -> tuple[float, np.ndarray] | None:
    """The figure colour near (y, x) that best explains the pixel as a*F + (1-a)*K.

    Returns (alpha, F) or None when no usable colour is within the radius.
    """
    h, w = usable.shape
    y0, y1 = max(0, y - radius), min(h - 1, y + radius)
    x0, x1 = max(0, x - radius), min(w - 1, x + radius)
    win_ok = usable[y0:y1 + 1, x0:x1 + 1]
    F = rgb[y0:y1 + 1, x0:x1 + 1]
    dr = F - key_rgb
    dd = np.sum(dr * dr, axis=-1)
    valid = win_ok & (dd >= 900)  # a colour that is the key's own cannot tell how much key is in a pixel
    if not valid.any():
        return None
    safe_dd = np.where(valid, dd, 1.0)
    a = np.clip(np.sum((colour - key_rgb) * dr, axis=-1) / safe_dd, 0.0, 1.0)
    e = colour - (a[..., None] * F + (1.0 - a[..., None]) * key_rgb)
    yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
    # A small pull toward the nearer sample, so two equally good colours do not pick one across a gap.
    err = np.sum(e * e, axis=-1) + 2.0 * ((xx - x) ** 2 + (yy - y) ** 2)
    err = np.where(valid, err, np.inf)
    k = int(np.argmin(err))  # first minimum in row-major order, as the reference's strict < loop
    ky, kx = np.unravel_index(k, err.shape)
    return float(a[ky, kx]), F[ky, kx].copy()


def cutout_arrays(
    rgba: np.ndarray, key: str = "magenta", band: int = 4, floor: float = 0.3,
    *, background: np.ndarray | None = None, key_rgb: tuple[float, float, float] | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """RGBA uint8 in, (alpha 0..1, figure colour RGB float) out.

    `background` (a mask) and `key_rgb` replace the magenta test; used by the detected-colour fallback.
    """
    h, w = rgba.shape[:2]
    rgb = rgba[..., :3].astype(np.float64)
    if background is None:
        if key not in KEYS:
            raise ValueError(f"unknown key {key!r}; use one of {', '.join(KEYS)}")
        background = is_key_like(key, rgb)
        key_rgb = measure_key(rgb, background, KEYS[key])
    else:
        key_rgb = measure_key(rgb, background, key_rgb)
    grown = dilate_cross(background, band)

    solid = ~background & ~grown
    alpha = np.where(solid, 1.0, 0.0)
    fg = rgb.copy()
    unknown = np.argwhere(~background & grown)  # row-major, in the reference loop
    radius = band + 2
    pure = ~background & (np.linalg.norm(rgb - key_rgb, axis=-1) >= 200)

    for y, x in unknown:
        colour = rgb[y, x]
        found = _explain(y, x, radius, solid, rgb, key_rgb, colour)
        if found is None:
            # A flyaway strand hangs in the air: look further for a pure figure colour.
            found = _explain(y, x, 24, pure, rgb, key_rgb, colour)
        if found is None:
            away = float(np.linalg.norm(colour - key_rgb))
            a, f = (1.0 if away > 120 else 0.0), colour
        else:
            a, f = found
        alpha[y, x] = a
        fg[y, x] = f

    if floor:
        alpha = apply_floor(alpha, floor)
    return alpha, fg


def apply_floor(alpha: np.ndarray, floor: float) -> np.ndarray:
    """Clears faint ghost strands away from the solid body; the body keeps its soft edge."""
    half = alpha > 0.5
    body = open_square(half, 3)
    near_body = dilate_square(body, 2)
    a = np.clip((alpha - floor * 0.8) / (1 - floor * 0.8), 0.0, 1.0)
    a[a < 0.12] = 0.0
    return np.where(near_body, alpha, a)


def cutout_rgba(
    rgba: np.ndarray, key: str = "magenta", band: int = 4, floor: float = 0.3,
    *, background: np.ndarray | None = None, key_rgb: tuple[float, float, float] | None = None,
) -> np.ndarray:
    """RGBA uint8 in, RGBA uint8 out: the figure with the background taken out."""
    alpha, fg = cutout_arrays(rgba, key=key, band=band, floor=floor, background=background, key_rgb=key_rgb)
    out = np.empty(rgba.shape[:2] + (4,), dtype=np.uint8)
    out[..., :3] = np.clip(np.rint(fg), 0, 255).astype(np.uint8)
    out[..., 3] = np.clip(np.rint(alpha * 255), 0, 255).astype(np.uint8)
    return out


# --- fallback: the background colour is measured from the picture's border ---

FALLBACK_BELOW = 0.02  # the key test removed less than this share of the picture: try the detected colour
BORDER_PX = 40         # how far in from each edge the background is sampled
DETECT_TOL = 50.0      # colour distance that counts as "the background colour"
BORDER_UNIFORM = 0.8   # share of border pixels that must match the detected colour (else no fallback)


def detect_background(rgb: np.ndarray) -> tuple[np.ndarray, float]:
    """The most typical border colour (median of the outer strip) and how uniform the border is.

    Uniformity is the share of border pixels within DETECT_TOL of that colour. A figure that touches
    an edge lowers it, and then nothing is detected.
    """
    b = BORDER_PX
    border = np.concatenate([
        rgb[:b].reshape(-1, 3), rgb[-b:].reshape(-1, 3),
        rgb[:, :b].reshape(-1, 3), rgb[:, -b:].reshape(-1, 3),
    ])
    colour = np.median(border, axis=0)
    share = float((np.linalg.norm(border - colour, axis=-1) <= DETECT_TOL).mean())
    return colour, share


def _clear_share(out: np.ndarray) -> float:
    return float((out[..., 3] == 0).mean())


def background_residue(out: np.ndarray) -> int:
    """Opaque pixels that still look like the magenta background (violet, not skin or hair)."""
    r, g, b = out[..., 0].astype(float), out[..., 1].astype(float), out[..., 2].astype(float)
    opaque = out[..., 3] > 127
    return int((opaque & (b > 150) & (r > 120) & (g < 0.45 * np.minimum(r, b))).sum())


MIN_SPECK_PX = 200  # opaque pieces smaller than this, and not joined to the main figure, are background specks


def drop_specks(out: np.ndarray, min_px: int = MIN_SPECK_PX) -> np.ndarray:
    """Clears small opaque pieces that are not connected to the main figure (stray background after a drifted key)."""
    opaque = out[..., 3] > 127
    h, w = opaque.shape
    lab = np.zeros((h, w), dtype=np.int32)
    sizes = [0]
    cur = 0
    for y, x in zip(*np.nonzero(opaque)):
        if lab[y, x]:
            continue
        cur += 1
        lab[y, x] = cur
        stack = [(y, x)]
        n = 0
        while stack:
            cy, cx = stack.pop()
            n += 1
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < h and 0 <= nx < w and opaque[ny, nx] and not lab[ny, nx]:
                    lab[ny, nx] = cur
                    stack.append((ny, nx))
        sizes.append(n)
    if cur == 0:
        return out
    sizes = np.array(sizes)
    main = int(np.argmax(sizes))
    specks = [i for i in range(1, len(sizes)) if i != main and sizes[i] < min_px]
    if not specks:
        return out
    out = out.copy()
    out[np.isin(lab, specks), 3] = 0
    return out


def cut_best(rgba: np.ndarray, key: str = "magenta", band: int = 4, floor: float = 0.3,
             fallback: bool = True) -> tuple[np.ndarray, dict]:
    """The key test first; when it removes almost nothing, the detected border colour.

    The key result is kept whenever it leaves no more background than the detected pass, so pure magenta pictures are cut as in the reference method (apart from stray specks, which are dropped).
    """
    rgb = rgba[..., :3].astype(np.float64)
    out = cutout_rgba(rgba, key=key, band=band, floor=floor)
    info: dict = {"method": "key", "clear_key": _clear_share(out), "detected": None, "border": None}
    # The key is right when it covers the picture's border (the background). A key that covers only part of the border
    # (a drifted colour, with stray pink patches elsewhere) is not trusted, however much it happens to remove.
    background = is_key_like(key, rgb)
    edge = np.concatenate([background[0], background[-1], background[:, 0], background[:, -1]])
    info["key_border"] = round(float(edge.mean()), 3)
    if not fallback or info["key_border"] >= BORDER_UNIFORM:
        info["clear"] = info["clear_key"]
        return drop_specks(out), info

    colour, share = detect_background(rgb)
    info["detected"] = "#" + "".join(f"{int(round(v)):02x}" for v in colour)
    info["border"] = round(share, 3)
    if share < BORDER_UNIFORM:
        info["method"] = "none (border not uniform: a figure may touch the edge)"
        info["clear"] = info["clear_key"]
        return drop_specks(out), info

    mask = np.linalg.norm(rgb - colour, axis=-1) <= DETECT_TOL
    out2 = cutout_rgba(rgba, band=band, floor=floor, background=mask, key_rgb=tuple(colour))
    # Pick the pass that leaves less background behind (a drifted key can clear plenty and still leave violet fringe).
    # Ties keep the key result, so pure magenta pictures are cut exactly as in the reference method.
    res_key, res_det = background_residue(out), background_residue(out2)
    info["residue"] = {"key": res_key, "detected": res_det}
    if res_det < res_key:
        info["method"] = "detected"
        info["clear"] = _clear_share(out2)
        return drop_specks(out2), info
    info["clear"] = info["clear_key"]
    return drop_specks(out), info


def remove_background(src: Path, dst: Path, key: str = "magenta", band: int = 4, floor: float = 0.3,
                      fallback: bool = True) -> dict:
    """Reads a picture, cuts the background out and writes a PNG with alpha. Returns numbers for the log."""
    with Image.open(src) as im:
        rgba = np.asarray(im.convert("RGBA"))
    out, info = cut_best(rgba, key=key, band=band, floor=floor, fallback=fallback)
    dst.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out, "RGBA").save(dst, format="PNG")
    alpha = out[..., 3]
    return {
        "size": f"{out.shape[1]}×{out.shape[0]}",
        "opaque": round(float((alpha == 255).mean()), 3),
        "clear": round(float((alpha == 0).mean()), 3),
        **info,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Cut a flat-colour background out of a picture .")
    ap.add_argument("src", type=Path)
    ap.add_argument("dst", type=Path, nargs="?")
    ap.add_argument("--key", default="magenta", choices=list(KEYS))
    ap.add_argument("--band", type=int, default=4, help="unknown band around the background, in pixels")
    ap.add_argument("--floor", type=float, default=0.3, help="ghost-strand floor (0 turns it off)")
    ap.add_argument("--no-fallback", action="store_true", help="never use the detected border colour")
    args = ap.parse_args(argv)
    dst = args.dst or args.src.with_name(f"{args.src.stem}-cut.png")
    info = remove_background(args.src, dst, key=args.key, band=args.band, floor=args.floor,
                             fallback=not args.no_fallback)
    print(f"wrote {dst}  ({info['size']}, opaque {info['opaque']:.1%}, clear {info['clear']:.1%}, "
          f"method {info['method']}{'' if info['detected'] is None else ', detected ' + info['detected']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
