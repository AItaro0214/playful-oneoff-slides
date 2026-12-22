"""Pure-Code Poster Typography & Geometry Engine for Playful One-Off Slides.

Provides true vector glyph rendering (via FontTools -> Matplotlib PathPatch) for:
  1. Curved text along any parametric 2D path (cycloid, circle, arc, spiral, Bezier)
     with exact arc-length parameterization and per-glyph tangent rotation.
  2. Crisp diagonal / angled typography locked to structural lines.
  3. Interlocked text-object color inversion (clip-mask dual rendering) where text
     seamlessly flips color wherever it crosses a geometric ribbon, arc, or diagonal bar.

Zero external raster dependencies or image generation needed — 100% mathematical precision.
"""
import math
import numpy as np
from fontTools.pens.basePen import decomposeQuadraticSegment
from fontTools.pens.recordingPen import DecomposingRecordingPen
from matplotlib.patches import PathPatch
from matplotlib.path import Path as MplPath
from matplotlib.transforms import Affine2D

import vecglyph

_PUNC_LEFT = set("「『（")
_PUNC_RIGHT = set("、。」』）")


def _glyph_mpl_path(tt, gname, scale_x=1.0, scale_y=1.0, dx=0.0, dy=0.0):
    """Extract a single glyph as a Matplotlib Path in em coordinates (y pointing DOWN)."""
    gs = tt.getGlyphSet()
    upm = float(tt["head"].unitsPerEm)
    rec = DecomposingRecordingPen(gs)
    gs[gname].draw(rec)

    verts = []
    codes = []
    mid = lambda u, v: ((u[0] + v[0]) * 0.5, (u[1] + v[1]) * 0.5)

    def tx(pt):
        # Convert font y-up to slide y-down (baseline at y = 0.0, cap top near y = -0.82)
        return (pt[0] / upm * scale_x + dx, -pt[1] / upm * scale_y + dy)

    for op, args in rec.value:
        if op == "moveTo":
            verts.append(tx(args[0]))
            codes.append(MplPath.MOVETO)
        elif op == "lineTo":
            verts.append(tx(args[0]))
            codes.append(MplPath.LINETO)
        elif op == "qCurveTo":
            if args[-1] is None:
                pts = args[:-1]
                verts.append(tx(mid(pts[-1], pts[0])))
                codes.append(MplPath.MOVETO)
                for j, ctrl in enumerate(pts):
                    end = mid(ctrl, pts[(j + 1) % len(pts)])
                    verts.extend([tx(ctrl), tx(end)])
                    codes.extend([MplPath.CURVE3, MplPath.CURVE3])
            else:
                for ctrl, end in decomposeQuadraticSegment(args):
                    verts.extend([tx(ctrl), tx(end)])
                    codes.extend([MplPath.CURVE3, MplPath.CURVE3])
        elif op == "curveTo":
            verts.extend([tx(args[0]), tx(args[1]), tx(args[2])])
            codes.extend([MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4])
        elif op in ("closePath", "endPath"):
            if verts:
                verts.append((0.0, 0.0))
                codes.append(MplPath.CLOSEPOLY)

    if not verts:
        return None
    return MplPath(np.asarray(verts, dtype=np.float64), codes)


def string_mpl_path(text, font_key="gothic_b", size_in=1.0, track=-0.02, squeeze_punct=True):
    """Build a single combined Matplotlib Path for `text` at `size_in` inches height.
    Origin is (0, 0) at left baseline; y points downward (matching top-left slide axes).
    Returns (MplPath, total_width_in).
    """
    tt, cmap, hmtx, upm = vecglyph.load_font(font_key)
    all_verts = []
    all_codes = []
    x = 0.0
    n = len(text)

    for idx, ch in enumerate(text):
        code = ord(ch)
        if code not in cmap:
            raise ValueError(f"Character {ch!r} missing from font {font_key!r}")
        gname = cmap[code]
        adv = hmtx[gname][0] / float(upm)

        if squeeze_punct and ch in _PUNC_LEFT and idx > 0:
            x -= 0.30 * size_in
        if squeeze_punct and idx > 0 and text[idx - 1:idx + 1] in ("。」", "、」", "。』", "、』"):
            x -= 0.42 * size_in

        gp = _glyph_mpl_path(tt, gname, scale_x=size_in, scale_y=size_in, dx=x, dy=0.0)
        if gp is not None:
            all_verts.append(gp.vertices)
            all_codes.extend(gp.codes)

        step = adv
        if squeeze_punct and ch in _PUNC_RIGHT:
            step = min(step, 0.62)
        elif squeeze_punct and ch in _PUNC_LEFT:
            step = min(step, 0.90)

        x += (step + (track if idx < n - 1 else 0.0)) * size_in

    if not all_verts:
        return None, 0.0
    return MplPath(np.vstack(all_verts), all_codes), x


def draw_angled_text(ax, text, x, y, angle_deg, font_key="gothic_b", size_in=0.5,
                     color="#111111", track=-0.02, align="left", baseline_offset_in=0.0,
                     zorder=10, clip_patch=None):
    """Draw razor-sharp vectorized Japanese/Latin text rotated at `angle_deg` (clockwise in y-down coords)."""
    mp, total_w = string_mpl_path(text, font_key=font_key, size_in=size_in, track=track)
    if mp is None:
        return None
    shift_x = -total_w * 0.5 if align == "center" else (-total_w if align == "right" else 0.0)
    tr = Affine2D().translate(shift_x, baseline_offset_in).rotate_deg(angle_deg).translate(x, y)
    mp_t = tr.transform_path(mp)
    patch = PathPatch(mp_t, fc=color, ec="none", zorder=zorder)
    ax.add_patch(patch)
    if clip_patch is not None:
        patch.set_clip_path(clip_patch)
    return patch


def draw_interlocked_text(ax, text, x, y, font_key="gothic_b", size_in=2.0,
                          base_color="#111111", invert_color="#FFFFFF", clip_patch=None,
                          angle_deg=0.0, track=-0.03, align="left", zorder_base=4, zorder_invert=12):
    """Draw giant typography that physically interlocks with `clip_patch`:
    renders `base_color` everywhere, then cleanly flips to `invert_color` inside `clip_patch`.
    """
    p_base = draw_angled_text(
        ax, text, x, y, angle_deg=angle_deg, font_key=font_key, size_in=size_in,
        color=base_color, track=track, align=align, zorder=zorder_base,
    )
    p_inv = None
    if clip_patch is not None:
        p_inv = draw_angled_text(
            ax, text, x, y, angle_deg=angle_deg, font_key=font_key, size_in=size_in,
            color=invert_color, track=track, align=align, zorder=zorder_invert,
            clip_patch=clip_patch,
        )
    return p_base, p_inv


def draw_text_on_path(ax, text, xs, ys, font_key="gothic_b", size_in=0.45, color="#111111",
                      start_s=0.0, track=0.02, normal_offset_in=0.0, size_fn=None, color_fn=None,
                      squeeze_punct=True, flip_normal=False, zorder=10, clip_patch=None):
    """Place true vector glyphs along ANY 2D curve `(xs, ys)` in top-left slide inches.

    - Exact arc-length parameterization prevents stretching or bunching on steep curves.
    - Each glyph rotates to the exact local tangent angle atan2(dy, dx).
    - Optional `size_fn(frac)` smoothly shrinks/grows text along spirals or accelerating paths!
    - Optional `color_fn(frac)` smoothly shifts or highlights specific glyphs along the path!
    """
    xs = np.asarray(xs, dtype=np.float64)
    ys = np.asarray(ys, dtype=np.float64)
    diffs = np.hypot(np.diff(xs), np.diff(ys))
    cum_s = np.concatenate([[0.0], np.cumsum(diffs)])
    total_len = float(cum_s[-1])

    tt, cmap, hmtx, upm = vecglyph.load_font(font_key)
    s_cur = float(start_s)
    patches = []
    n = len(text)

    for idx, ch in enumerate(text):
        frac = idx / max(1, n - 1)
        sz = float(size_fn(frac)) if size_fn else float(size_in)
        col = color_fn(frac) if color_fn else color

        code = ord(ch)
        if code not in cmap:
            raise ValueError(f"Character {ch!r} missing from font {font_key!r}")
        gname = cmap[code]
        adv = hmtx[gname][0] / float(upm)
        step = adv
        if squeeze_punct and ch in _PUNC_RIGHT:
            step = min(step, 0.65)
        elif squeeze_punct and ch in _PUNC_LEFT:
            step = min(step, 0.88)

        glyph_w = step * sz
        s_mid = s_cur + glyph_w * 0.5
        if s_mid > total_len:
            break

        # Interpolate position & local tangent vector at s_mid
        eps = min(0.02, total_len * 0.002)
        s_lo = max(0.0, s_mid - eps)
        s_hi = min(total_len, s_mid + eps)
        px = float(np.interp(s_mid, cum_s, xs))
        py = float(np.interp(s_mid, cum_s, ys))
        tx = float(np.interp(s_hi, cum_s, xs) - np.interp(s_lo, cum_s, xs))
        ty = float(np.interp(s_hi, cum_s, ys) - np.interp(s_lo, cum_s, ys))
        ang_rad = math.atan2(ty, tx)
        ang_deg = math.degrees(ang_rad)

        # Unit normal pointing "above" the curve in y-down screen space: (sin(theta), -cos(theta))
        nx, ny = math.sin(ang_rad), -math.cos(ang_rad)
        if flip_normal:
            nx, ny = -nx, -ny
        ox = px + nx * normal_offset_in
        oy = py + ny * normal_offset_in

        gp = _glyph_mpl_path(tt, gname, scale_x=sz, scale_y=sz, dx=-adv * sz * 0.5, dy=0.34 * sz)
        if gp is not None:
            tr = Affine2D().rotate_deg(ang_deg).translate(ox, oy)
            patch = PathPatch(tr.transform_path(gp), fc=col, ec="none", zorder=zorder)
            ax.add_patch(patch)
            if clip_patch is not None:
                patch.set_clip_path(clip_patch)
            patches.append(patch)

        s_cur += (step + track) * sz

    return patches


def ribbon_polygon(xs, ys, half_width):
    """Build a closed 2D polygon ribbon of constant perpendicular width around curve `(xs, ys)`."""
    xs = np.asarray(xs, dtype=np.float64)
    ys = np.asarray(ys, dtype=np.float64)
    dx = np.gradient(xs)
    dy = np.gradient(ys)
    norm = np.hypot(dx, dy) + 1e-12
    nx = dy / norm
    ny = -dx / norm
    upper = np.column_stack([xs + nx * half_width, ys + ny * half_width])
    lower = np.column_stack([xs - nx * half_width, ys - ny * half_width])[::-1]
    return np.vstack([upper, lower])
