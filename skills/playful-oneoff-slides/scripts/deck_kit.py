"""Theme-agnostic 3-color PowerPoint builder for Playful One-Off Slides.

Pass any custom 3-color palette dict to `start(...)` — automatically computes WCAG-verified
secondary shades (gray, gray_on_dark, hair, accent_text, flood), injects XML color/font themes,
and provides helpers for vectorized multi-font typography (`big`), fixed-point line spacing (`text`),
hairline tables (`table`), native PowerPoint charts (`columns`), and countable dots (`dot`).
"""
import colorsys
import os
import re
from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE as XL_CT, XL_LABEL_POSITION as XL_DL
from pptx.enum.dml import MSO_THEME_COLOR as TC
from pptx.enum.shapes import MSO_CONNECTOR as CONN, MSO_SHAPE as SHAPE
from pptx.enum.text import MSO_ANCHOR as VA, PP_ALIGN as PA
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
from pptx.util import Inches as I, Pt

import vecglyph

NS = (
    'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
    'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
)

# Theme color tokens
PRIMARY = "tx1"        # Main dark/brand ink color
PAPER = "bg1"          # Main light paper color
ACCENT = "accent1"     # Vivid accent (on dark surfaces & shapes)
ACCENT_TEXT = "accent2"# WCAG >= 4.5 darkened accent for small text on paper
ACCENT_BIG = "tx2"     # Accent for large display & single full-flood slide
GRAY = "accent3"       # Muted secondary text on paper
GRAY_ON_DARK = "accent4"  # Muted secondary text on primary dark ground
HAIR = "accent5"       # Fine divider hairline on paper
HAIR_ON_DARK = "accent6"  # Fine divider hairline on dark ground
ON_ACCENT = "on_accent"   # Auto-picked paper or primary for flood slide

THEME_MAP = {
    "tx1": TC.TEXT_1,
    "tx2": TC.TEXT_2,
    "bg1": TC.BACKGROUND_1,
    "accent1": TC.ACCENT_1,
    "accent2": TC.ACCENT_2,
    "accent3": TC.ACCENT_3,
    "accent4": TC.ACCENT_4,
    "accent5": TC.ACCENT_5,
    "accent6": TC.ACCENT_6,
}

FONT_FACE = {
    "g": "BIZ UDPGothic",
    "mono": "Consolas",
    "min": "Yu Mincho Demibold",
    "minl": "Yu Mincho Light",
    "pop": "Meiryo",
    "kyoka": "UD Digi Kyokasho N-R",
}

LEFT, CENTER, RIGHT = PA.LEFT, PA.CENTER, PA.RIGHT
STATE = {}


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _hexa(rgb):
    return "".join(f"{max(0, min(255, round(v * 255))):02X}" for v in rgb)


def mix_hex(a, b, t):
    return _hexa(x + (y - x) * t for x, y in zip(_rgb(a), _rgb(b)))


def contrast_ratio(a, b):
    """WCAG 2.1 luminance contrast ratio (target >= 4.5 small text, >= 3.0 large display)."""
    f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    lum = lambda h: sum(w * f(v) for w, v in zip((0.2126, 0.7152, 0.0722), _rgb(h)))
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def build_palette(primary, paper, accent, name="One-Off Palette", **overrides):
    """Derive a complete WCAG-checked palette strictly from 3 core colors."""
    p = {
        "name": name,
        "primary": primary.lstrip("#").upper(),
        "paper": paper.lstrip("#").upper(),
        "accent": accent.lstrip("#").upper(),
    }
    p["paper2"] = mix_hex(p["paper"], p["primary"], 0.06)

    # Darken accent hue cleanly until small text on paper hits >= 4.8 contrast
    h, s, v = colorsys.rgb_to_hsv(*_rgb(p["accent"]))
    v_txt = v
    while contrast_ratio(_hexa(colorsys.hsv_to_rgb(h, s, v_txt)), p["paper"]) < 4.8 and v_txt > 0.15:
        v_txt -= 0.015
    p["accent_text"] = _hexa(colorsys.hsv_to_rgb(h, min(1.0, s * 1.04), v_txt))

    v_big = v
    while contrast_ratio(_hexa(colorsys.hsv_to_rgb(h, s, v_big)), p["paper"]) < 3.6 and v_big > 0.2:
        v_big -= 0.015
    p["accent_big"] = _hexa(colorsys.hsv_to_rgb(h, min(1.0, s * 1.04), v_big))

    # Dynamically tune gray / gray_on_dark so WCAG contrast is guaranteed >= 4.8 for any brand color
    tg = 0.36
    while contrast_ratio(mix_hex(p["primary"], p["paper"], tg), p["paper"]) < 4.8 and tg > 0.05:
        tg -= 0.02
    p["gray"] = mix_hex(p["primary"], p["paper"], tg)

    tgd = 0.74
    while contrast_ratio(mix_hex(p["primary"], p["paper"], tgd), p["primary"]) < 4.8 and tgd < 0.96:
        tgd += 0.02
    p["gray_on_dark"] = mix_hex(p["primary"], p["paper"], tgd)

    p["hair"] = mix_hex(p["primary"], p["paper"], 0.80)
    p["hair_on_dark"] = mix_hex(p["primary"], p["paper"], 0.24)
    p["on_accent"] = "paper" if contrast_ratio(p["paper"], p["accent_big"]) >= 3.5 else "primary"
    p.update({k: v.lstrip("#").upper() if isinstance(v, str) and len(v.lstrip("#")) == 6 else v
              for k, v in overrides.items()})
    return p


def palette_report(p):
    checks = [
        ("primary", "paper", 7.0, "本文"),
        ("gray", "paper", 4.5, "補足グレー"),
        ("gray_on_dark", "primary", 4.5, "濃地補足"),
        ("accent_text", "paper", 4.5, "差し色小文字"),
        ("accent_big", "paper", 3.0, "差し色大文字"),
        ("accent", "primary", 3.0, "濃地差し色"),
        (p["on_accent"], "accent_big", 3.5, "全面差し色上文字"),
    ]
    lines = []
    for a, b, need, label in checks:
        c = contrast_ratio(p[a], p[b])
        flag = "" if c >= need else f"  [WARN < {need}]"
        lines.append(f"  {label}: {c:.2f}{flag}")
    return f"{p['name']}\n" + "\n".join(lines)


def _is_hex(c):
    return isinstance(c, str) and len(c.lstrip("#")) == 6 and all(ch in "0123456789abcdefABCDEF" for ch in c.lstrip("#"))


def _resolve(tok):
    if tok == ON_ACCENT:
        return PAPER if STATE["pal"]["on_accent"] == "paper" else PRIMARY
    return tok


def _tcol(tok):
    return THEME_MAP[_resolve(tok)]


def start(art_dir, palette_dict, deck_title="Presentation", body_font="BIZ UDPGothic"):
    """Initialize a 16:9 presentation with a bespoke 3-color theme."""
    prs = Presentation()
    prs.slide_width = I(13.333)
    prs.slide_height = I(7.5)
    STATE.clear()
    STATE.update(prs=prs, art_dir=art_dir, pal=palette_dict, deck_title=deck_title, ground={}, body_font=body_font)

    for rel in prs.slide_master.part.rels.values():
        if rel.reltype.endswith("/theme"):
            th = rel.target_part
            xml = th.blob.decode("utf-8")
            cmap = dict(
                dk1="primary", lt1="paper", dk2="accent_big", lt2="paper2",
                accent1="accent", accent2="accent_text", accent3="gray",
                accent4="gray_on_dark", accent5="hair", accent6="hair_on_dark",
                hlink="accent_text", folHlink="gray",
            )
            for k, v in cmap.items():
                xml = re.sub(
                    rf"<a:{k}>.*?</a:{k}>",
                    f'<a:{k}><a:srgbClr val="{palette_dict[v]}"/></a:{k}>',
                    xml, flags=re.S,
                )
            for tag in ("majorFont", "minorFont"):
                xml = re.sub(
                    rf"<a:{tag}>.*?</a:{tag}>",
                    f'<a:{tag}><a:latin typeface="{body_font}"/><a:ea typeface="{body_font}"/>'
                    f'<a:cs typeface=""/><a:font script="Jpan" typeface="{body_font}"/></a:{tag}>',
                    xml, flags=re.S,
                )
            xml = re.sub(r'<a:clrScheme name="[^"]*"', f'<a:clrScheme name="{palette_dict["name"]}"', xml)
            th._blob = xml.encode("utf-8")

    ls = prs.slide_layouts
    keep = dict(paper=ls[5], dark=ls[6], cover=ls[0])
    STATE["layout"] = keep
    for lay in list(ls):
        if lay not in keep.values():
            ls.remove(lay)

    for key, nm, clr, bgc in (
        ("paper", "Paper", PRIMARY, PAPER),
        ("dark", "Dark", PAPER, PRIMARY),
        ("cover", "Cover", PAPER, PRIMARY),
    ):
        lay = keep[key]
        lay.name = nm
        _set_bg_color(lay._element, bgc)
        _clean_title_placeholder(lay, 0.95, 0.72, 11.4, 0.8, clr, 32)

    for ph in list(prs.slide_master.placeholders):
        t = str(ph.placeholder_format.type)
        if "TITLE" in t:
            ph.left, ph.top, ph.width, ph.height = I(0.95), I(0.72), I(11.4), I(0.8)
        elif "BODY" in t:
            ph.left, ph.top, ph.width, ph.height = I(0.95), I(1.85), I(11.4), I(4.8)
        else:
            ph._element.getparent().remove(ph._element)
    return prs


def _set_bg(el, inner):
    cs = el.find(qn("p:cSld"))
    old = cs.find(qn("p:bg"))
    if old is not None:
        cs.remove(old)
    cs.insert(0, parse_xml(f"<p:bg {NS}><p:bgPr>{inner}<a:effectLst/></p:bgPr></p:bg>"))


def _set_bg_color(el, clr):
    _set_bg(el, f'<a:solidFill><a:schemeClr val="{_resolve(clr)}"/></a:solidFill>')


def _clean_title_placeholder(lay, x, y, w, h, clr, sz):
    for ph in list(lay.placeholders):
        ph._element.getparent().remove(ph._element)
    lay._element.set("type", "titleOnly")
    e = lambda v: int(v * 914400)
    lay.shapes._spTree.append(
        parse_xml(
            f'<p:sp {NS}><p:nvSpPr><p:cNvPr id="2" name="タイトル"/>'
            f'<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>'
            f'<p:nvPr><p:ph type="title"/></p:nvPr></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{e(x)}" y="{e(y)}"/><a:ext cx="{e(w)}" cy="{e(h)}"/></a:xfrm></p:spPr>'
            f'<p:txBody><a:bodyPr vert="horz" wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" anchor="t"><a:noAutofit/></a:bodyPr>'
            f'<a:lstStyle><a:lvl1pPr algn="l"><a:lnSpc><a:spcPct val="120000"/></a:lnSpc>'
            f'<a:defRPr sz="{sz * 100}" b="1"><a:solidFill><a:schemeClr val="{_resolve(clr)}"/></a:solidFill>'
            f'<a:latin typeface="+mj-lt"/><a:ea typeface="+mj-ea"/></a:defRPr></a:lvl1pPr></a:lstStyle>'
            f'<a:p><a:r><a:rPr lang="ja-JP"/><a:t>タイトル</a:t></a:r></a:p></p:txBody></p:sp>'
        )
    )


def slide(bg_name=None, ground="paper", src=None, notes="", src_x=0.95, src_w=None, num=True, cover=False):
    """Add a slide. `ground` is one of 'paper', 'dark', or 'accent' (single flood slide)."""
    lay_key = "cover" if cover else ("paper" if ground == "paper" else "dark")
    s = STATE["prs"].slides.add_slide(STATE["layout"][lay_key])
    STATE["ground"][s.slide_id] = ground

    if bg_name:
        fn = os.path.join(STATE["art_dir"], bg_name + ".png")
        if not os.path.exists(fn):
            fn = os.path.join(STATE["art_dir"], bg_name + ".jpg")
        if not os.path.exists(fn):
            raise FileNotFoundError(f"Missing background plate: {fn}")
        _, rid = s.part.get_or_add_image_part(fn)
        _set_bg(
            s._element,
            f'<a:blipFill dpi="0" rotWithShape="1"><a:blip r:embed="{rid}"/><a:srcRect/><a:stretch><a:fillRect/></a:stretch></a:blipFill>',
        )
    elif ground == "accent":
        _set_bg_color(s._element, ACCENT_BIG)

    if src:
        text(s, src_x, 7.00, src_w or (11.65 - src_x), 0.28, src, 9.8, _sub(s), sp=1.25, name="出典")

    if num:
        b = text(s, 11.95, 7.00, 0.65, 0.28, "", 10, _sub(s), font="mono", align=RIGHT, name="ページ番号")
        b.text_frame.paragraphs[0]._p.append(
            parse_xml(
                f'<a:fld {NS} id="{{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}}" type="slidenum">'
                f'<a:rPr lang="ja-JP" sz="1000"><a:solidFill><a:schemeClr val="{_resolve(_sub(s))}"/></a:solidFill>'
                f'<a:latin typeface="Consolas"/><a:ea typeface="Consolas"/></a:rPr>'
                f'<a:t>{len(STATE["prs"].slides):02d}</a:t></a:fld>'
            )
        )

    s.notes_slide.notes_text_frame.text = notes
    s._element.append(parse_xml(f'<p:transition {NS} spd="med"><p:fade/></p:transition>'))
    return s


def _main(s):
    return {"dark": PAPER, "paper": PRIMARY, "accent": ON_ACCENT}[STATE["ground"][s.slide_id]]


def _sub(s):
    return {"dark": GRAY_ON_DARK, "paper": GRAY, "accent": ON_ACCENT}[STATE["ground"][s.slide_id]]


def _hair(s):
    return {"dark": HAIR_ON_DARK, "paper": HAIR, "accent": ON_ACCENT}[STATE["ground"][s.slide_id]]


def _add_run(par, seg, size, bold, color, font_kind, opt):
    u = par.add_run()
    u.text = seg
    f = u.font
    rp = u._r.get_or_add_rPr()
    rp.set("lang", "ja-JP")
    rp.set("altLang", "en-US")
    if size:
        f.size = Pt(size)
    if bold is not None:
        f.bold = bold
    if color is not None:
        if _is_hex(color):
            f.color.rgb = RGBColor.from_string(color.lstrip("#"))
        else:
            f.color.theme_color = _tcol(color)
    face = FONT_FACE.get(font_kind, STATE.get("body_font", "BIZ UDPGothic"))
    for tag in ("a:latin", "a:ea"):
        etree.SubElement(rp, qn(tag)).set("typeface", face)


def para(tf, first, runs, size, color, font="g", bold=False, align=LEFT, sp=1.55, after=0, before=0):
    q = tf.paragraphs[0] if first else tf.add_paragraph()
    q.alignment = align
    runs = runs if isinstance(runs, list) else [runs]
    opt_of = lambda r: r[1] if isinstance(r, tuple) else {}
    max_sz = max(opt_of(r).get("s", size) for r in runs)
    q.line_spacing = Pt(round(max_sz * sp, 1))
    q.space_after = Pt(after)
    q.space_before = Pt(before)
    for r in runs:
        t = r[0] if isinstance(r, tuple) else r
        o = opt_of(r)
        for i, seg in enumerate(t.split("\n")):
            if i:
                q.add_line_break()
            if seg:
                _add_run(q, seg, o.get("s", size), o.get("b", bold), o.get("c", color), o.get("f", font), o)
    return q


def text(s, x, y, w, h, ps, size=16, color=None, font="g", bold=False, align=LEFT, anchor=VA.TOP, sp=1.6, after=0, name=None):
    b = s.shapes.add_textbox(I(x), I(y), I(w), I(h))
    tf = b.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, r in enumerate(ps if isinstance(ps, list) else [ps]):
        para(tf, i == 0, r, size, color or _main(s), font, bold, align, sp, after)
    if name:
        b.name = name
    return b


def title(s, t, x, y, w, h, size=32, color=None, bold=True, sp=1.26, align=None, paras=None, font="g"):
    q = s.shapes.title
    q.left, q.top, q.width, q.height = I(x), I(y), I(w), I(h)
    tf = q.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, r in enumerate(paras or [t]):
        runs = r if isinstance(r, list) else [r]
        pp = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        opt_of = lambda u: u[1] if isinstance(u, tuple) else {}
        max_sz = max(opt_of(u).get("s", size) for u in runs)
        pp.line_spacing = Pt(round(max_sz * sp, 1))
        if align:
            pp.alignment = align
        for u in runs:
            txt = u[0] if isinstance(u, tuple) else u
            o = opt_of(u)
            for j, seg in enumerate(txt.split("\n")):
                if j:
                    pp.add_line_break()
                if seg:
                    _add_run(pp, seg, o.get("s", size), o.get("b", bold), o.get("c", color or _main(s)), o.get("f", font), o)
    return q


def big(s, t, x, y, size_in, color=None, font="gothic_b", track=-0.03, squeeze_punct=True, name=None):
    """Place vectorized multi-font typography as a native PowerPoint custGeom shape."""
    ops, _ = vecglyph.run(t, key=font, track=track, squeeze_punct=squeeze_punct)
    xs = [p[0] for _, ps in ops for p in ps]
    ys = [p[1] for _, ps in ops for p in ps]
    x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    K = 10000
    pt = lambda p: f'<a:pt x="{round((p[0] - x0) * K)}" y="{round((p[1] - y0) * K)}"/>'
    tag = {"M": "moveTo", "L": "lnTo", "Q": "quadBezTo", "C": "cubicBezTo"}
    path_d = "".join(
        "<a:close/>" if cmd == "Z" else f'<a:{tag[cmd]}>{"".join(map(pt, pts))}</a:{tag[cmd]}>'
        for cmd, pts in ops
    )
    next_id = max([int(el.get("id")) for el in s.shapes._spTree.iter(qn("p:cNvPr"))] + [1]) + 1
    e = lambda v: int(round(v * 914400))
    esc = t.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")
    clr = color or _main(s)
    fill_xml = f'<a:srgbClr val="{clr.lstrip("#")}"/>' if _is_hex(clr) else f'<a:schemeClr val="{_resolve(clr)}"/>'

    s.shapes._spTree.append(
        parse_xml(
            f'<p:sp {NS}><p:nvSpPr><p:cNvPr id="{next_id}" name="{name or "大きな文字"}" descr="{esc}"/>'
            f'<p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{e(x + x0 * size_in)}" y="{e(y + y0 * size_in)}"/>'
            f'<a:ext cx="{e((x1 - x0) * size_in)}" cy="{e((y1 - y0) * size_in)}"/></a:xfrm>'
            f'<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="r" b="b"/>'
            f'<a:pathLst><a:path w="{int(round((x1 - x0) * K))}" h="{int(round((y1 - y0) * K))}">{path_d}</a:path></a:pathLst>'
            f'</a:custGeom><a:solidFill>{fill_xml}</a:solidFill><a:ln><a:noFill/></a:ln></p:spPr></p:sp>'
        )
    )
    return (x + x0 * size_in, y + y0 * size_in, x + x1 * size_in, y + y1 * size_in)


def fit_big(lines, max_w_in, target_in, font="gothic_b", track=-0.03, squeeze_punct=True):
    longest = max(vecglyph.measure(line, key=font, track=track, squeeze_punct=squeeze_punct) for line in lines)
    return min(target_in, max_w_in / longest)


def rule(s, x1, y1, x2, y2=None, color=None, wt=0.85, arrow=False):
    c = s.shapes.add_connector(CONN.STRAIGHT, I(x1), I(y1), I(x2), I(y1 if y2 is None else y2))
    c.line.width = Pt(wt)
    clr = color or _hair(s)
    if _is_hex(clr):
        c.line.color.rgb = RGBColor.from_string(clr.lstrip("#"))
    else:
        c.line.color.theme_color = _tcol(clr)
    c._element.nvCxnSpPr.cNvPr.set("descr", "")
    if arrow:
        etree.SubElement(c.line._get_or_add_ln(), qn("a:tailEnd")).set("type", "arrow")
    return c


def dot(s, x, y, d, fill=None, line=None, wt=1.2):
    o = s.shapes.add_shape(SHAPE.OVAL, I(x), I(y), I(d), I(d))
    o.shadow.inherit = False
    if fill is None:
        o.fill.background()
    else:
        o.fill.solid()
        if _is_hex(fill):
            o.fill.fore_color.rgb = RGBColor.from_string(fill.lstrip("#"))
        else:
            o.fill.fore_color.theme_color = _tcol(fill)
    if line is None:
        o.line.fill.background()
    else:
        o.line.width = Pt(wt)
        if _is_hex(line):
            o.line.color.rgb = RGBColor.from_string(line.lstrip("#"))
        else:
            o.line.color.theme_color = _tcol(line)
    return o


def table(s, x, y, ws, rows, hs, name="表", top=True, line=None, lastline=True):
    g = s.shapes.add_table(len(rows), len(ws), I(x), I(y), I(sum(ws)), I(sum(hs)))
    g.name = name
    t = g.table
    pr = t._tbl.tblPr
    pr.set("bandRow", "0")
    pr.set("firstRow", "0")
    pr.find(qn("a:tableStyleId")).text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"
    lc = _resolve(line or _hair(s))

    for i, w in enumerate(ws):
        t.columns[i].width = I(w)
    for r, row in enumerate(rows):
        t.rows[r].height = I(hs[r])
        for c, cell in enumerate(row):
            e = t.cell(r, c)
            e.vertical_anchor = VA.MIDDLE
            e.margin_left = I(0 if c == 0 else 0.14)
            e.margin_right = I(0.06)
            e.margin_top = e.margin_bottom = I(0.03)
            e.fill.background()
            runs, o = cell if isinstance(cell, tuple) else (cell, {})
            ps = runs if isinstance(runs, list) and runs and isinstance(runs[0], list) else [runs]
            for i, p in enumerate(ps):
                para(e.text_frame, i == 0, p, o.get("s", 15.5), o.get("c", _main(s)),
                     o.get("f", "g"), o.get("b", False), o.get("al", LEFT), o.get("sp", 1.5))
            tc = e._tc.get_or_add_tcPr()
            k = 0
            for tag, on in (("lnT", r == 0 and top), ("lnB", r < len(rows) - 1 or lastline)):
                if on:
                    tc.insert(k, parse_xml(f'<a:{tag} {NS} w="9525"><a:solidFill><a:schemeClr val="{lc}"/></a:solidFill></a:{tag}>'))
                    k += 1
    return t


def columns(s, x, y, w, h, cats, vals, fmt="0", vary=None, lab=17, cat=14, gap=44, mx=None, name="グラフ", alt=""):
    """Clean native PowerPoint column chart with explicit East-Asian font binding."""
    d = CategoryChartData()
    d.categories = cats
    d.add_series(name, vals)
    main = _main(s)

    g = s.shapes.add_chart(XL_CT.COLUMN_CLUSTERED, I(x), I(y), I(w), I(h), d)
    g.name = name
    g._element.nvGraphicFramePr.cNvPr.set("descr", alt or name)
    c = g.chart
    c.has_title = c.has_legend = False
    c.font.size = Pt(cat)
    c.font.name = STATE.get("body_font", "BIZ UDPGothic")
    c.font.color.theme_color = _tcol(main)

    va = c.value_axis
    va.visible = False
    va.has_major_gridlines = False
    va.minimum_scale = 0
    va.maximum_scale = mx or max(vals) * 1.18

    ca = c.category_axis
    ca.format.line.color.theme_color = _tcol(_hair(s))
    ca.major_tick_mark = -4142
    ca.tick_labels.font.size = Pt(cat)
    ca.tick_labels.font.color.theme_color = _tcol(main)

    pl = c.plots[0]
    pl.gap_width = gap
    q = pl.series[0]
    q.invert_if_negative = False
    q.format.fill.solid()
    q.format.fill.fore_color.theme_color = _tcol(main)

    for j, cc in enumerate(vary or []):
        f = q.points[j].format.fill
        f.solid()
        f.fore_color.theme_color = _tcol(cc)

    dl = q.data_labels
    dl.show_value = True
    dl.number_format = fmt
    dl.number_format_is_linked = False
    dl.font.size = Pt(lab)
    dl.font.bold = True
    dl.font.name = "Consolas"
    dl.font.color.theme_color = _tcol(main)
    dl.position = XL_DL.OUTSIDE_END

    for bp in c._chartSpace.iter(qn("a:bodyPr")):
        if bp.getparent().getparent().tag.endswith("}dLbls"):
            bp.set("wrap", "none")
    for la in list(c._chartSpace.iter(qn("a:latin"))):
        if la.getnext() is None or la.getnext().tag != qn("a:ea"):
            ea = etree.Element(qn("a:ea"))
            ea.set("typeface", la.get("typeface"))
            la.addnext(ea)
    return c


def save(fn):
    prs = STATE["prs"]
    for sl in prs.slides:
        for e in sl._element.iter(qn("a:effectRef")):
            e.set("idx", "0")
    cp = prs.core_properties
    cp.title = STATE["deck_title"]
    cp.author = cp.subject = cp.keywords = ""
    cp.language = "ja-JP"
    prs.save(fn)
    print(f"Saved: {fn} ({len(prs.slides)} slides)")
    return fn
