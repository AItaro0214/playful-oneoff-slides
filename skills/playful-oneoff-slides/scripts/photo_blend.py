"""Seamless 16:9 studio photo cropper and text-zone feather blender.

Prepares generated hero images (3-5 per deck) for full-bleed 2880x1620 PowerPoint plates:
  1. Center-crops to exact 16:9 widescreen and scales with Lanczos resampling.
  2. Smoothly feathers the reserved typography side (left or right) into either an exact
     target palette hex color or the sampled median color of the image's own studio backdrop,
     ensuring zero visual noise behind text and invisible lighting transitions.
"""
import argparse
import numpy as np
from PIL import Image


def fit_16_9(path, target_w=2880, target_h=1620):
    """Center-crop and resize image to exact 16:9 widescreen dimensions."""
    im = Image.open(path).convert("RGB")
    sw, sh = im.size
    tr = target_w / target_h
    sr = sw / sh
    if sr > tr:
        nw = int(sh * tr)
        x0 = (sw - nw) // 2
        im = im.crop((x0, 0, x0 + nw, sh))
    else:
        nh = int(sw / tr)
        y0 = (sh - nh) // 2
        im = im.crop((0, y0, sw, y0 + nh))
    return im.resize((target_w, target_h), Image.LANCZOS)


def sample_zone_hex(im, side="left", frac=0.45):
    """Sample median RGB color of the reserved negative-space zone."""
    arr = np.asarray(im)
    w = arr.shape[1]
    sl = arr[:, :int(w * frac)] if side == "left" else arr[:, int(w * (1.0 - frac)):]
    med = np.median(sl.reshape(-1, 3), axis=0)
    return "#{:02X}{:02X}{:02X}".format(int(med[0]), int(med[1]), int(med[2]))


def flatten_text_zone(im, side="left", frac=0.52, target_hex=None, feather_px=220):
    """Smoothly blend the text-zone side into `target_hex` (or sampled median if None).

    Returns (blended_PIL_Image, hex_color_used).
    """
    hex_used = target_hex or sample_zone_hex(im, side=side, frac=max(0.25, frac - 0.08))
    h_clean = hex_used.lstrip("#")
    trgb = np.array([int(h_clean[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float32)

    arr = np.asarray(im, dtype=np.float32)
    _, w, _ = arr.shape
    xs = np.arange(w, dtype=np.float32)
    if side == "left":
        edge = int(w * frac)
        alpha = np.clip((edge - xs) / float(feather_px), 0.0, 1.0)
    else:
        edge = int(w * (1.0 - frac))
        alpha = np.clip((xs - edge) / float(feather_px), 0.0, 1.0)

    alpha = alpha[None, :, None]
    out = arr * (1.0 - alpha) + trgb[None, None, :] * alpha
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), "#" + h_clean.upper()


def main():
    ap = argparse.ArgumentParser(description="Prepare 2880x1620 full-bleed slide plate from a generated photo.")
    ap.add_argument("src", help="Input image path")
    ap.add_argument("dst", help="Output PNG/JPG path")
    ap.add_argument("--side", choices=("left", "right"), default="left", help="Which side holds typography")
    ap.add_argument("--frac", type=float, default=0.52, help="Width fraction of the text zone (0.0-1.0)")
    ap.add_argument("--hex", default=None, help="Target hex color (omit to auto-sample backdrop median)")
    ap.add_argument("--feather", type=int, default=220, help="Feather blend width in pixels")
    args = ap.parse_args()

    im = fit_16_9(args.src)
    out, used = flatten_text_zone(im, side=args.side, frac=args.frac, target_hex=args.hex, feather_px=args.feather)
    out.save(args.dst)
    print(f"Saved {args.dst} (2880x1620, {args.side} {args.frac:.0%} blended to {used})")


if __name__ == "__main__":
    main()
