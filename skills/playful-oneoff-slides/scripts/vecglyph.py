"""Multi-typeface FontTools glyph outline extractor for PowerPoint custGeom vector typography.

Converts display headlines and expressive multi-font typography into crisp native
PowerPoint vector paths so designs never break due to missing fonts on viewers' devices.

Supports Windows built-in Japanese/studio fonts out of the box, plus custom TTF/OTF/TTC
registration via `register_font(key, path, index=None)`.
"""
import os
from fontTools.pens.basePen import decomposeQuadraticSegment
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTCollection, TTFont

_WIN_FONTS = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")

DEFAULT_FONT_SPECS = {
    "gothic_b": (os.path.join(_WIN_FONTS, "BIZ-UDGothicB.ttc"), 1),     # BIZ UDPGothic Bold
    "gothic_r": (os.path.join(_WIN_FONTS, "BIZ-UDGothicR.ttc"), 1),     # BIZ UDPGothic Regular
    "mono_b":   (os.path.join(_WIN_FONTS, "consolab.ttf"), None),       # Consolas Bold
    "mono_r":   (os.path.join(_WIN_FONTS, "consola.ttf"), None),        # Consolas Regular
    "mincho_b": (os.path.join(_WIN_FONTS, "yumindb.ttf"), None),        # Yu Mincho Demibold
    "mincho_l": (os.path.join(_WIN_FONTS, "yuminl.ttf"), None),         # Yu Mincho Light
    "pop_b":    (os.path.join(_WIN_FONTS, "meiryob.ttc"), 0),           # Meiryo Bold
    "kyoka_r":  (os.path.join(_WIN_FONTS, "UDDigiKyokashoN-R.ttc"), 0), # UD Digi Kyokasho N-R
}

FONT_SPECS = dict(DEFAULT_FONT_SPECS)
_CACHE = {}

_LEFT_SQUEEZE = set("「『（")
_RIGHT_SQUEEZE = set("、。」』）")


def register_font(key, path, index=None):
    """Register a custom TTF/OTF/TTC font file under `key`."""
    FONT_SPECS[key] = (path, index)
    _CACHE.pop(key, None)


def extract_ttc_for_matplotlib(ttc_path, face_index, out_ttf_path):
    """Extract a single face from a .ttc font collection into a standalone .ttf
    so matplotlib's font_manager.addfont() can load proportional/bold Japanese faces cleanly."""
    os.makedirs(os.path.dirname(os.path.abspath(out_ttf_path)), exist_ok=True)
    TTCollection(ttc_path).fonts[face_index].save(out_ttf_path)
    return out_ttf_path


def load_font(key):
    if key not in _CACHE:
        if key not in FONT_SPECS:
            raise KeyError(f"Unknown font key {key!r}. Available: {sorted(FONT_SPECS)}")
        path, idx = FONT_SPECS[key]
        if not os.path.exists(path):
            raise FileNotFoundError(
                f"Font file not found for key {key!r}: {path}. "
                "Register a local font path via vecglyph.register_font()."
            )
        tt = TTCollection(path).fonts[idx] if idx is not None else TTFont(path)
        _CACHE[key] = (tt, tt.getBestCmap(), tt["hmtx"].metrics, tt["head"].unitsPerEm)
    return _CACHE[key]


def _append_glyph_ops(tt, gname, ops, dx, dy):
    gs = tt.getGlyphSet()
    rec = DecomposingRecordingPen(gs)
    gs[gname].draw(rec)
    mid = lambda u, v: ((u[0] + v[0]) / 2.0, (u[1] + v[1]) / 2.0)
    put = lambda op, pts: ops.append((op, [(x + dx, y + dy) for x, y in pts]))

    for op, args in rec.value:
        if op == "moveTo":
            put("M", args[:1])
        elif op == "lineTo":
            put("L", args[:1])
        elif op == "qCurveTo":
            if args[-1] is None:
                pts = args[:-1]
                put("M", [mid(pts[-1], pts[0])])
                for j, ctrl in enumerate(pts):
                    put("Q", [ctrl, mid(ctrl, pts[(j + 1) % len(pts)])])
            else:
                for ctrl, end in decomposeQuadraticSegment(args):
                    put("Q", [ctrl, end])
        elif op == "curveTo":
            put("C", args)
        elif op in ("closePath", "endPath"):
            ops.append(("Z", []))


def run(text, key="gothic_b", track=-0.02, squeeze_punct=True):
    """Return (outline_ops, total_advance_in_em). Origin is top-left, y points downward."""
    tt, cmap, hmtx, upm = load_font(key)
    ops = []
    x = 0.0
    n = len(text)

    for idx, ch in enumerate(text):
        code = ord(ch)
        if code not in cmap:
            raise ValueError(f"Character {ch!r} is missing from font {key!r}")
        gname = cmap[code]
        adv = hmtx[gname][0]

        if squeeze_punct and ch in _LEFT_SQUEEZE and idx > 0:
            x -= 0.30 * upm
        if squeeze_punct and idx > 0 and text[idx - 1:idx + 1] in ("。」", "、」", "。』", "、』"):
            x -= 0.42 * upm

        _append_glyph_ops(tt, gname, ops, x, 0.0)

        step = adv
        if squeeze_punct and ch in _RIGHT_SQUEEZE:
            step = min(step, 0.62 * upm)
        elif squeeze_punct and ch in _LEFT_SQUEEZE:
            step = min(step, 0.90 * upm)

        x += step + (track * upm if idx < n - 1 else 0.0)

    scaled = [
        (cmd, [(px / upm, 0.88 - py / upm) for px, py in pts])
        for cmd, pts in ops
    ]
    return scaled, x / upm


def measure(text, key="gothic_b", track=-0.02, squeeze_punct=True):
    """Measure horizontal advance in em units."""
    _, adv = run(text, key=key, track=track, squeeze_punct=squeeze_punct)
    return adv


def char_advance(ch, key="gothic_r"):
    """Single-character width in em units."""
    _, cmap, hmtx, upm = load_font(key)
    gname = cmap.get(ord(ch))
    return hmtx[gname][0] / upm if gname else 1.0
