#!/usr/bin/env python3
"""Two Pure-Code Poster-Grade Slide Demos built with poster_geo.py (ZERO image generation!).

  Poster 1: '遠回りするほど、先に着くことがある。'
            — True mathematical Brachistochrone (Cycloid) curve vs straight diagonal rail,
              curved tangent-following text, angled diagonal text, exact 71.2% vs 100% physics,
              and clip-masked color-inverted colossal kanji '速'.
  Poster 2: '終わらない溝から、自分で針を上げる。'
            — True Archimedes spiral typography shrinking inward toward a closed 33⅓ RPM (1.8s)
              locked groove circle, intersected by a 34° diagonal tonearm slicing through
              giant clip-inverted display typography '針を上げる。'.
"""
import math
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(HERE)
SCRIPTS_DIR = os.path.join(SKILL_DIR, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(SKILL_DIR)), "out_posters")
os.makedirs(OUT_DIR, exist_ok=True)
os.environ["MPLCONFIGDIR"] = os.path.join(OUT_DIR, ".mplconfig")
os.makedirs(os.environ["MPLCONFIGDIR"], exist_ok=True)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, Rectangle
from matplotlib import font_manager

import vecglyph
import poster_geo as pg
import deck_kit as dk

# Extract BIZ UDPGothic TTFs for clean matplotlib body annotations
FONTS_TMP = os.path.join(OUT_DIR, ".fonts")
os.makedirs(FONTS_TMP, exist_ok=True)
_WIN_F = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
biz_r_ttf = vecglyph.extract_ttc_for_matplotlib(os.path.join(_WIN_F, "BIZ-UDGothicR.ttc"), 1, os.path.join(FONTS_TMP, "BIZ-R.ttf"))
biz_b_ttf = vecglyph.extract_ttc_for_matplotlib(os.path.join(_WIN_F, "BIZ-UDGothicB.ttc"), 1, os.path.join(FONTS_TMP, "BIZ-B.ttf"))
for fp in (biz_r_ttf, biz_b_ttf, os.path.join(_WIN_F, "consola.ttf"), os.path.join(_WIN_F, "consolab.ttf")):
    if os.path.exists(fp):
        font_manager.fontManager.addfont(fp)
plt.rcParams["font.family"] = ["BIZ UDPGothic", "Consolas"]

W, H = 13.333, 7.5
DPI = 216  # 2880 x 1620


def _solve_cycloid(dx, dy):
    """Solve (theta - sin(theta)) / (1 - cos(theta)) = dx / dy for exact brachistochrone arch."""
    target = dx / dy
    lo, hi = 0.2, 2.0 * math.pi - 0.15
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        val = (mid - math.sin(mid)) / (1.0 - math.cos(mid))
        if val < target:
            lo = mid
        else:
            hi = mid
    th_b = 0.5 * (lo + hi)
    R = dy / (1.0 - math.cos(th_b))
    return R, th_b


# ==============================================================================
# POSTER 1: BRACHISTOCHRONE CYCLOID vs STRAIGHT RAIL
# Palette: Drafting Cream #F4EFE2 × Deep Plum #2B101A × Peacock Teal #0A7B75
# ==============================================================================
def render_poster_1(out_png):
    CREAM = "#F4EFE2"
    PLUM = "#2B101A"
    TEAL = "#0A7B75"
    PLUM_MUTE = "#6B4E58"
    HAIR = "#D6CEBF"

    fig = plt.figure(figsize=(W, H), dpi=DPI, facecolor=CREAM)
    ax = fig.add_axes([0, 0, 1, 1], facecolor=CREAM)
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")

    # Subtle drafting coordinate grid ticks along margins
    for x in np.arange(0.5, W, 0.5):
        ax.plot([x, x], [0.0, 0.14], color=HAIR, lw=0.6)
        ax.plot([x, x], [H - 0.14, H], color=HAIR, lw=0.6)
    for y in np.arange(0.5, H, 0.5):
        ax.plot([0.0, 0.14], [y, y], color=HAIR, lw=0.6)
        ax.plot([W - 0.14, W], [y, y], color=HAIR, lw=0.6)

    # Exact Start A and Finish B
    xA, yA = 1.15, 1.18
    xB, yB = 11.95, 4.92
    dx, dy = xB - xA, yB - yA
    R, th_b = _solve_cycloid(dx, dy)

    # Exact physics: time along cycloid vs straight line (t_cyc = th_b * sqrt(R/g))
    L_line = math.hypot(dx, dy)
    t_cyc_norm = th_b * math.sqrt(R)
    t_line_norm = math.sqrt(2.0 * (L_line ** 2) / dy)
    # Distance fraction traveled by straight-line ball when cycloid ball hits Finish B!
    line_frac_at_finish = (t_cyc_norm / t_line_norm) ** 2

    # Generate true cycloid coordinates
    thetas = np.linspace(0.0, th_b, 420)
    cx = xA + R * (thetas - np.sin(thetas))
    cy = yA + R * (1.0 - np.cos(thetas))

    # Build thick solid Peacock Teal cycloid ribbon (0.98 in total band width!)
    rib_pts = pg.ribbon_polygon(cx, cy, half_width=0.47)
    rib_patch = Polygon(rib_pts, closed=True, fc=TEAL, ec="none", zorder=5)
    ax.add_patch(rib_patch)

    # Fine inner drafting centerline on the cycloid
    ax.plot(cx, cy, color="#2D9690", lw=0.7, ls=(0, (4, 4)), zorder=6)

    # INTERLOCKED COLOSSAL KANJI '速' crossing the rising right-side of the Teal Cycloid Ribbon!
    # Outside ribbon: warm muted stone/plum; INSIDE Teal ribbon: mathematically flips to pure CREAM!
    pg.draw_interlocked_text(
        ax, "速", x=8.65, y=6.45, font_key="mincho_b", size_in=4.35,
        base_color="#E2D9C7", invert_color="#1D928B", clip_patch=rib_patch,
        angle_deg=-6.0, zorder_base=2, zorder_invert=6,
    )

    # STRAIGHT DIAGONAL RAIL (A -> B) in crisp Deep Plum
    line_ang_deg = math.degrees(math.atan2(dy, dx))
    ax.plot([xA, xB], [yA, yB], color=PLUM, lw=2.2, zorder=7)
    # Dashed vertical drop reference from A and finish plumb line at B
    ax.plot([xA, xA], [yA, 6.72], color=HAIR, lw=0.8, ls=(0, (3, 3)), zorder=3)
    ax.plot([xB, xB], [0.55, 6.72], color=HAIR, lw=0.8, ls=(0, (3, 3)), zorder=3)

    # DIAGONAL TYPOGRAPHY LOCKED TO THE STRAIGHT LINE (exact angle ~19.1 deg!)
    mx_l = xA + dx * 0.085
    my_l = yA + dy * 0.085
    pg.draw_angled_text(
        ax, "最短距離を、まっすぐ急ぐ。", mx_l, my_l, angle_deg=line_ang_deg,
        font_key="gothic_b", size_in=0.33, color=PLUM, track=0.01,
        baseline_offset_in=-0.24, zorder=10,
    )

    # CURVED TANGENT-FOLLOWING TYPOGRAPHY FLOWING RIGHT INSIDE THE TEAL CYCLOID RIBBON!
    # Compute total arc length so we center the phrase cleanly along the plunge and trough!
    arc_len = float(np.sum(np.hypot(np.diff(cx), np.diff(cy))))
    pg.draw_text_on_path(
        ax, "いったん深く潜るほうが、先に着く。", cx, cy,
        font_key="gothic_b", size_in=0.52, color=CREAM,
        start_s=arc_len * 0.125, track=0.045, normal_offset_in=0.02, zorder=11,
    )

    # EXACT PHYSICS BALLS AT t = T_cycloid (simultaneous release from A!):
    # 1. Straight-line ball — STILL LAGGING at exact calculated fraction (~70%)!
    x_lag = xA + dx * line_frac_at_finish
    y_lag = yA + dy * line_frac_at_finish
    ax.add_patch(Circle((x_lag, y_lag), 0.22, fc=PLUM, ec=CREAM, lw=2.0, zorder=12))
    # Trail ghost dots showing slow linear acceleration along the straight line
    for f_tr in (0.12, 0.26, 0.42, 0.56):
        ax.add_patch(Circle((xA + dx * f_tr, yA + dy * f_tr), 0.045, fc=PLUM_MUTE, ec="none", alpha=0.55, zorder=8))
    pg.draw_angled_text(
        ax, f"まだ {line_frac_at_finish * 100:.1f}%", x_lag + 0.05, y_lag + 0.46,
        angle_deg=line_ang_deg, font_key="gothic_b", size_in=0.22, color=PLUM, align="center", zorder=12,
    )

    # 2. Cycloid ball — ALREADY AT FINISH B (100%)!
    ax.add_patch(Circle((xB, yB), 0.27, fc=TEAL, ec=PLUM, lw=2.2, zorder=14))
    ax.add_patch(Circle((xB, yB), 0.11, fc=CREAM, ec="none", zorder=15))
    ax.text(xB + 0.34, yB - 0.04, "先着\n100%", color=TEAL, fontsize=10.5, weight="bold", va="center", ha="left", zorder=15)

    # Start point A marker
    ax.add_patch(Circle((xA, yA), 0.13, fc=CREAM, ec=PLUM, lw=2.0, zorder=13))
    ax.text(xA - 0.18, yA - 0.26, "A  同時スタート", color=PLUM, fontsize=9.5, weight="bold", va="bottom", ha="left")
    ax.text(xB, 6.84, "B  ゴール", color=TEAL, fontsize=9.5, weight="bold", va="top", ha="center")

    # TOP-RIGHT EDITORIAL POSTER TITLE (nested cleanly in the negative space carved by the plunging curve!)
    pg.draw_angled_text(ax, "遠回りするほど、", 7.35, 1.24, 0.0, font_key="mincho_b", size_in=0.60, color=PLUM, track=-0.02, zorder=12)
    pg.draw_angled_text(ax, "先に着くことがある。", 7.35, 2.02, 0.0, font_key="mincho_b", size_in=0.60, color=TEAL, track=-0.02, zorder=12)
    ax.plot([7.35, 11.70], [2.30, 2.30], color=HAIR, lw=0.9)
    ax.text(
        7.35, 2.46,
        "1696年・最速降下曲線（サイクロイド）。\n同じ高さから同時に転がすと、距離の短い直線より\n最初に深く潜る曲線の球が先着する。",
        color=PLUM_MUTE, fontsize=9.6, linespacing=1.60, va="top", ha="left",
    )

    # BOTTOM-LEFT PUNCHY TAKEAWAY (nested cleanly under the steep plunge!)
    ax.text(1.42, 6.46, "最初の急降下で初速を稼ぐ。基礎を飛ばす近道より、最初に深く潜る。",
            color=PLUM, fontsize=10.5, weight="bold", va="top", ha="left")
    ax.text(1.42, 6.84, "BRACHISTOCHRONE  x(θ)=R(θ−sinθ), y(θ)=R(1−cosθ)   |   T_cyc / T_line = {:.3f}".format(t_cyc_norm / t_line_norm),
            color=PLUM_MUTE, fontsize=7.6, family="Consolas", va="top", ha="left")

    fig.savefig(out_png, dpi=DPI, facecolor=CREAM)
    plt.close(fig)
    print(f"Rendered Poster 1: {out_png} (straight-line progress at finish: {line_frac_at_finish*100:.1f}%)")


# ==============================================================================
# POSTER 2: LOCKED GROOVE — ARCHIMEDES SPIRAL × DIAGONAL TONEARM CLIP INVERSION
# Palette: Sleeve Ivory #F7F2E7 × Deep Indigo #14254C × Electric Coral #E84D37
# ==============================================================================
def render_poster_2(out_png):
    IVORY = "#F7F2E7"
    INDIGO = "#14254C"
    CORAL = "#E84D37"
    CORAL_DARK = "#BF321E"
    INDIGO_MUTE = "#5A6785"
    GROOVE_LIGHT = "#DED7C7"

    fig = plt.figure(figsize=(W, H), dpi=DPI, facecolor=IVORY)
    ax = fig.add_axes([0, 0, 1, 1], facecolor=IVORY)
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")

    # Center of vinyl record shifted right so outer grooves bleed off right while spiral text stays legible!
    cx, cy = 8.78, 3.76

    # 1. Fine background Archimedes spiral grooves (outer radius 5.4 -> inner locked groove 1.62)
    th_bg = np.linspace(0.0, 14.0 * math.pi, 1800)
    r_bg = 5.40 - (5.40 - 1.62) * (th_bg / th_bg[-1])
    ax.plot(cx + r_bg * np.cos(th_bg), cy + r_bg * np.sin(th_bg), color=GROOVE_LIGHT, lw=0.75, zorder=1)

    # 2. HERO TEXT SPIRAL: Shrinking Archimedes spiral typography fully visible inside 16:9 frame!
    # Starts at upper-left of disc (angle ~ -128 deg, r = 3.38) and spirals inward clockwise 2.15 turns to r = 1.98!
    th_txt = np.linspace(-0.72 * math.pi, 3.45 * math.pi, 1600)
    r_txt = 3.40 - (3.40 - 1.98) * ((th_txt - th_txt[0]) / (th_txt[-1] - th_txt[0]))
    sx = cx + r_txt * np.cos(th_txt)
    sy = cy + r_txt * np.sin(th_txt)

    spiral_phrase = (
        "あと1本だけ。　もう1本だけ。　オチだけ見よ。　倍速でも長い。　"
        "コメント欄ひらく。　これさっきも見た。　次。　次。　次。　次。　次。　次。　次。　次。　"
    )

    def _lerp_hex(h1, h2, t):
        c1 = [int(h1[i:i + 2], 16) for i in (1, 3, 5)]
        c2 = [int(h2[i:i + 2], 16) for i in (1, 3, 5)]
        return "#{:02X}{:02X}{:02X}".format(*(int(a + (b - a) * t) for a, b in zip(c1, c2)))

    pg.draw_text_on_path(
        ax, spiral_phrase, sx, sy,
        font_key="gothic_b",
        size_in=0.34,
        size_fn=lambda f: 0.35 * (1.0 - 0.38 * f),
        color_fn=lambda f: _lerp_hex(INDIGO_MUTE, CORAL, min(1.0, max(0.0, (f - 0.12) / 0.72))),
        start_s=0.10, track=0.055, zorder=4,
    )

    # 3. CENTER LOCKED GROOVE — Closed Vivid Coral Ring (1 revolution = 1.8 seconds at 33⅓ RPM!)
    r_lock = 1.46
    ax.add_patch(Circle((cx, cy), r_lock, fill=False, ec=CORAL, lw=24.0, zorder=6))
    ax.add_patch(Circle((cx, cy), r_lock - 0.44, fc=INDIGO, ec="none", zorder=6))
    ax.add_patch(Circle((cx, cy), 0.16, fc=IVORY, ec="none", zorder=7))

    # Circular typography curving cleanly INSIDE the Coral Locked Groove ring (leaving clean space for stylus tip!)
    th_circ = np.linspace(-0.78 * math.pi, 0.72 * math.pi, 600)
    cx_c = cx + r_lock * np.cos(th_circ)
    cy_c = cy + r_lock * np.sin(th_circ)
    pg.draw_text_on_path(
        ax, "33⅓ RPM ・ 1周 1.8秒 ・ 針を上げるまで永遠に終わらない",
        cx_c, cy_c, font_key="gothic_b", size_in=0.20, color=IVORY,
        start_s=0.12, track=0.06, zorder=8,
    )

    # Inside center Indigo label: crisp '1.8s' numeral
    pg.draw_angled_text(ax, "1.8s", cx, cy - 0.36, 0.0, font_key="mono_b", size_in=0.36, color=IVORY, align="center", zorder=8)
    ax.text(cx, cy + 0.56, "LOCKED GROOVE", color="#A8B5D4", fontsize=7.2, family="Consolas", ha="center", va="center", zorder=8)

    # 4. DIAGONAL TONEARM BEAM cutting dramatically across giant '針を上げる。' into the Coral locked groove!
    arm_p0 = np.array([0.55, 7.65])
    arm_p1 = np.array([cx - r_lock * 0.74, cy + r_lock * 0.67])
    arm_vec = arm_p1 - arm_p0
    arm_ang_deg = math.degrees(math.atan2(arm_vec[1], arm_vec[0]))
    arm_pts = pg.ribbon_polygon([arm_p0[0], arm_p1[0]], [arm_p0[1], arm_p1[1]], half_width=0.46)
    arm_patch = Polygon(arm_pts, closed=True, fc=INDIGO, ec="none", zorder=9)
    ax.add_patch(arm_patch)

    # Coral stylus cartridge tip resting squarely on the Coral locked groove!
    ax.add_patch(Circle((arm_p1[0], arm_p1[1]), 0.16, fc=CORAL, ec=IVORY, lw=2.2, zorder=14))

    pg.draw_angled_text(
        ax, "TONEARM LIFT  |  BREAK THE LOOP",
        arm_p0[0] + arm_vec[0] * 0.24, arm_p0[1] + arm_vec[1] * 0.24,
        angle_deg=arm_ang_deg, font_key="mono_b", size_in=0.135, color="#95A5CC",
        baseline_offset_in=0.28, zorder=11,
    )

    # 5. INTERLOCKED GIANT DISPLAY TYPOGRAPHY '針を上げる。' SLICED RIGHT THROUGH BY THE DIAGONAL TONEARM!
    # Slices cleanly through '上 げ る 。' — flipping every pixel inside the diagonal Indigo beam to crisp IVORY!
    pg.draw_interlocked_text(
        ax, "針を上げる。", x=0.68, y=5.72, font_key="mincho_b", size_in=1.28,
        base_color=INDIGO, invert_color=IVORY, clip_patch=arm_patch,
        angle_deg=0.0, track=-0.03, zorder_base=8, zorder_invert=13,
    )

    # 6. TOP-LEFT EDITORIAL POSTER HEADLINE & REAL VINYL FACT (clean breathing room on sleeve left!)
    pg.draw_angled_text(ax, "針を上げないと、", 0.72, 1.30, 0.0, font_key="gothic_b", size_in=0.44, color=INDIGO, track=-0.02, zorder=12)
    pg.draw_angled_text(ax, "同じ1.8秒を回る。", 0.72, 1.92, 0.0, font_key="gothic_b", size_in=0.44, color=CORAL_DARK, track=-0.02, zorder=12)
    ax.plot([0.72, 4.95], [2.22, 2.22], color=GROOVE_LIGHT, lw=1.0)
    ax.text(
        0.72, 2.40,
        "アナログレコードの最内周は、閉じた円溝\n（ロックド・グルーヴ）になっている。\n曲が終わっても、誰かが針を持ち上げるまで\n同じ1.8秒を永遠に回り続ける。\n\nショート動画の画面も同じだ。\n終わりは自動では来ない。",
        color=INDIGO_MUTE, fontsize=9.8, linespacing=1.62, va="top", ha="left",
    )

    fig.savefig(out_png, dpi=DPI, facecolor=IVORY)
    plt.close(fig)
    print(f"Rendered Poster 2: {out_png}")


def build_2slide_pptx(p1_png, p2_png, out_pptx):
    """Wrap both pure-code posters into a clean 16:9 PowerPoint deck with speaker notes."""
    pal = dk.build_palette("#2B101A", "#F4EFE2", "#0A7B75", name="Poster Demos")
    dk.start(OUT_DIR, pal, deck_title="ポスター的独創デザイン 2選")

    # Slide 1
    s1 = dk.slide(os.path.splitext(os.path.basename(p1_png))[0], ground="paper", num=False, cover=True,
                  notes=(
                      "1枚目は、1696年にヨハン・ベルヌーイが提示した最速降下曲線（サイクロイド）をそのままレイアウトにしました。"
                      "同じ高さから同時に球を転がすと、距離の短い斜めの直線より、最初に深く潜るサイクロイド曲線の球が先着します。"
                      "サイクロイドの球がゴールに着いた瞬間、直線の球は物理計算どおりまだ途中の地点にいます。"
                      "文字そのものを真のサイクロイド曲線の接線角に沿って湾曲させ、背景の巨大な「速」と交差する部分だけ色を反転させています。"
                  ))
    # Subtle accessible title frame at very top-left (tiny muted caption so poster stays pure)
    dk.title(s1, "遠回りするほど、先に着くことがある。", 0.45, 0.22, 5.2, 0.3, size=10, color=dk.GRAY, bold=False)

    # Slide 2
    s2 = dk.slide(os.path.splitext(os.path.basename(p2_png))[0], ground="paper", num=False, cover=True,
                  notes=(
                      "2枚目は、アナログレコードの最内周にある閉じた円溝「ロックド・グルーヴ」を使ったドパガキのポスターです。"
                      "アルキメデス螺旋に沿って「あと1本だけ」「次。次。次。」が小さくなりながら中心の1.8秒の無限ループへ吸い込まれていきます。"
                      "そこへ斜め32度で差し込んだトーンアームの帯が、巨大な明朝体「針を上げる。」を斜めに貫き、重なった部分だけ白く反転する構成です。"
                  ))
    dk.title(s2, "終わらない溝から、自分で針を上げる。", 0.72, 0.22, 5.2, 0.3, size=10, color=dk.GRAY, bold=False)

    dk.save(out_pptx)


def main():
    p1 = os.path.join(OUT_DIR, "poster_01_cycloid.png")
    p2 = os.path.join(OUT_DIR, "poster_02_locked_groove.png")
    render_poster_1(p1)
    render_poster_2(p2)
    out_pptx = os.path.join(OUT_DIR, "ポスター的独創デザイン_2選.pptx")
    build_2slide_pptx(p1, p2, out_pptx)


if __name__ == "__main__":
    main()
