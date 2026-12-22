#!/usr/bin/env python3
"""Automated QA & Anti-AI Prose Auditor for Playful One-Off Slides.

Usage:
    python check_deck.py presentation.pptx

Checks:
  - Exactly 1 non-empty title placeholder per slide
  - Speaker notes present on every slide
  - Out-of-bounds shapes (except shapes tagged 'BLEED' for intentional full-bleed typography)
  - Background clutter under text / tables (< 3% pixel variance)
  - WCAG luminance contrast ratio (>= 4.5 small text, >= 3.0 large text)
  - Shape overlaps and table row overflow / unexpected wrapping
  - Hidden AI prose patterns ('〜ではない。', '〜ではなく、', preachy lifehack phrasing, buzzwords)
  - Missing citations on numerical claims
  - Explicit East-Asian font bindings in embedded PowerPoint charts
"""
import io
import os
import re
import sys
import zipfile
from collections import Counter
import numpy as np
from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.oxml.ns import qn

import vecglyph

E = 914400


def _rgb(h):
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def contrast(a, b):
    f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    lum = lambda h: sum(w * f(v) for w, v in zip((0.2126, 0.7152, 0.0722), _rgb(h)))
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def _advance(ch, key):
    try:
        return vecglyph.char_advance(ch, key)
    except Exception:
        return 0.55 if ord(ch) < 0x250 else 1.0


def lines_of(tf, bw, dflt):
    y = 0.0
    out = []
    for p in tf.paragraphs:
        cur, w, sz = "", 0.0, 0.0
        h = p.line_spacing.pt / 72.0 if hasattr(p.line_spacing, "pt") else None
        clr = None
        row = []

        def flush(wrapped):
            nonlocal cur, w, sz
            row.append([w, cur, wrapped or (2 if bw and w > bw * 0.97 else 0), clr, sz])
            cur, w, sz = "", 0.0, 0.0

        for e in p._p:
            if e.tag == qn("a:br"):
                flush(0)
                continue
            if e.tag != qn("a:r"):
                continue
            rp = e.find(qn("a:rPr"))
            s = int(rp.get("sz", dflt * 100)) / 100.0
            la = rp.find(qn("a:latin"))
            is_mono = la is not None and la.get("typeface") == "Consolas"
            key = ("mono_b" if rp.get("b") == "1" else "mono_r") if is_mono else ("gothic_b" if rp.get("b") == "1" else "gothic_r")
            c = rp.find(".//" + qn("a:schemeClr"))
            if c is not None and rp.get("strike") is None:
                clr = c.get("val")
            for ch in (e.find(qn("a:t")).text or ""):
                a = _advance(ch, key) * s / 72.0
                if cur and (ord(ch) < 0x250) != (ord(cur[-1]) < 0x250) and " " not in (ch, cur[-1]):
                    a += 0.14 * s / 72.0
                if bw and w + a > bw + 0.02 and ch not in "、。」』）！？":
                    flush(1)
                cur += ch
                w += a
                sz = max(sz, s)
        flush(0)
        h = h or max([r[4] for r in row] + [dflt]) * 1.25 / 72.0
        for r in row:
            out.append((y, h, *r))
            y += h
        y += (p.space_after.pt if p.space_after is not None else 0.0) / 72.0
    return out


def boxes(sl):
    r = []
    for s in sl.shapes:
        x, y, w, h = s.left / E, s.top / E, s.width / E, s.height / E
        if s.has_text_frame and s.text_frame.text.strip():
            ttl = s.is_placeholder
            al = str(s.text_frame.paragraphs[0].alignment)
            for (t, lh, lw, tx, wrapped, clr, sz) in lines_of(s.text_frame, w, 32 if ttl else 16):
                if tx.strip():
                    x0 = x + (w - lw if "RIGHT" in al else (w - lw) / 2.0 if "CENTER" in al else 0.0)
                    r.append(["文字", s.name, x0, y + t + lh * 0.12, x0 + lw, y + t + lh * 0.90, clr, sz, tx, wrapped, id(s)])
        elif getattr(s, "has_table", False) and s.has_table:
            yy = y
            for row in s.table.rows:
                xx = x
                need = 0.0
                for c, col in zip(row.cells, s.table.columns):
                    cw = col.width / E
                    ls = lines_of(c.text_frame, cw - (c.margin_left + c.margin_right) / E, 16)
                    th = sum(l[1] for l in ls)
                    need = max(need, th + 0.04)
                    top = yy + (row.height / E - th) / 2.0
                    for (t, lh, lw, tx, wrapped, clr, sz) in ls:
                        if tx.strip():
                            r.append(["表", s.name, xx + c.margin_left / E, top + t + lh * 0.12,
                                      xx + c.margin_left / E + lw, top + t + lh * 0.90, clr, sz, tx, wrapped, id(s)])
                    xx += cw
                if need > row.height / E + 0.02:
                    r.append(["行の高さ", s.name, 0, 0, 0, 0, None, 0, row.cells[0].text_frame.text[:12], False, 0])
                yy += row.height / E
        elif s._element.find(".//" + qn("a:custGeom")) is not None:
            c = s._element.find(".//" + qn("a:schemeClr"))
            r.append(["大きな文字", s.name, x, y, x + w, y + h, c.get("val") if c is not None else None, h * 72,
                      s._element.nvSpPr.cNvPr.get("descr", ""), False, id(s)])
        elif s.shape_type is not None and s.shape_type in (6, 3):
            r.append(["図", s.name, x, y, x + w, y + h, None, 0, "", False, id(s)])
    return r


WORDS = [
    (r"(?:単なる|ただの)?[^、。\n]{1,14}ではなく、", "AI構文「〜ではなく、〜」を言い切りへ変える"),
    (r"[^。\n]{1,16}(?:ではない|ではありません|だけではない)。", "隠れAI構文「Aではない。Bだ。」の疑い。言い切りへ変える"),
    (r"重要なのは|大切なのは|ポイントは|鍵となる|鍵を握る|カギ", "AI前置きを削り、中身から始める"),
    (r"と言え(?:る|ます)|言っても過言|に他ならな|まさに|真に?の|本質的", "中身の増えない強調語を削る"),
    (r"革命的|圧倒的|飛躍的|劇的|画期的|最先端|次世代", "大げさな形容を数字か場面に置き換える"),
    (r"加速(?:させ|する)|最大化|最適化|シームレス|包括的|多角的|戦略的|イノベーション|ソリューション|エコシステム|ポテンシャル",
     "抽象バズワードを具体的な動作に変える"),
    (r"解き放|紐解|深掘り|寄り添|羅針盤|切り拓|一歩を?踏み出|伴走|旅路|再定義", "使い古されたAI比喩を具体表現に変える"),
    (r"において|における|に関して|することが(?:でき|可能)|を実現(?:し|する)|を行(?:う|い|っ)", "硬い翻訳調を自然な日本語に戻す"),
    (r"いかがでし(?:た|ょうか。?$)|ぜひ(?:ご|お)|まとめると|つまり、|しましょう|してみましょう|を意識し", "優等生・説教口調を削る"),
    (r"昨今|近年|急速に|目まぐるし", "曖昧な時代前置きを年・数字に変える"),
    (r"——|―|—", "ダッシュ禁止。読点か文分割にする"),
    (r"[！!]|[\U0001F300-\U0001FAFF✨✅🚀]", "感嘆符・絵文字禁止"),
]
TOPIC = re.compile(r"(?:について|の重要性|のポイント|の概要|の背景|の課題|の現状|とは|まとめ|はじめに|目次)$")


def check_words(i, t, where, out):
    for pat, why in WORDS:
        for m in re.finditer(pat, t):
            out.append((i, where, m.group(0).strip(), why))
    end = [m for m in re.findall(r"(ます|です|ました|でした|ません)。", t)]
    n = 1
    for a, b in zip(end, end[1:]):
        n = n + 1 if a == b else 1
        if n == 4:
            out.append((i, where, f"「{a}。」が4回続く", "文末をばらす"))


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    fn = sys.argv[1]
    prs = Presentation(fn)
    W, H = prs.slide_width / E, prs.slide_height / E
    bad, soft = [], []

    th = next(r.target_part for r in prs.slide_master.part.rels.values() if r.reltype.endswith("/theme")).blob.decode("utf-8")
    pal = {
        k: re.search(rf'<a:{t}><a:srgbClr val="(\w+)"', th).group(1)
        for k, t in (("tx1", "dk1"), ("bg1", "lt1"), ("tx2", "dk2"), *((f"accent{n}",) * 2 for n in range(1, 7)))
    }

    for i, sl in enumerate(prs.slides, 1):
        add = lambda m: bad.append((i, m))
        phs = list(sl.placeholders)
        if len(phs) != 1:
            add(f"タイトル枠が{len(phs)}個ある（1個にする）")
        elif not phs[0].text_frame.text.strip():
            add("タイトル枠が空")
        if not sl.notes_slide.notes_text_frame.text.strip():
            add("スピーカーノートがない")
        ids = [e.get("id") for e in sl._element.iter(qn("p:cNvPr"))]
        if any(v > 1 for v in Counter(ids).values()):
            add("図形IDが重複している")
        for s in sl.shapes:
            if s.left < -9 or s.top < -9 or s.left + s.width > prs.slide_width + 9 or s.top + s.height > prs.slide_height + 9:
                if "BLEED" not in s.name:
                    add(f"「{s.name}」がスライド外に出ている")

        b = boxes(sl)
        bg = None
        e = sl._element.find(".//" + qn("p:bg") + "//" + qn("a:blip"))
        if e is not None:
            bg = np.asarray(
                Image.open(io.BytesIO(sl.part.related_part(e.get(qn("r:embed"))).blob))
                .convert("RGB")
                .resize((1440, 810), Image.LANCZOS)
            ).astype(float) / 255.0

        for k, n, x0, y0, x1, y1, clr, sz, tx, wrapped, sid in b:
            t = tx.strip()[:16]
            if k == "行の高さ":
                add(f"表「{n}」の行「{t}」が入りきらない")
                continue
            if wrapped == 1 and k == "文字":
                soft.append((i, "", t + "…", "枠右端で自動折り返しになっている"))
            if wrapped == 1 and k == "表":
                add(f"表「{n}」の「{t}…」が列内で折り返している")
            if bg is not None and x1 > x0 and "BLEED" not in n:
                a = bg[max(0, int(y0 / H * 810)):int(y1 / H * 810) + 1, max(0, int(x0 / W * 1440)):int(x1 / W * 1440) + 1]
                if a.size:
                    med = np.median(a.reshape(-1, 3), axis=0)
                    r = float((np.abs(a - med).max(axis=2) > 0.14).mean())
                    if r > 0.03:
                        add(f"「{t}」（{k}）に背景がかかっている（{r * 100:.0f}%）")
                    if clr in pal and k != "図":
                        c = contrast(pal[clr], "".join(f"{int(v * 255):02X}" for v in med))
                        need = 3.0 if sz >= 18 else 4.5
                        if c < need:
                            add(f"「{t}」のコントラスト不足（{c:.1f} < {need}）")

        for p_idx in range(len(b)):
            for q_idx in range(p_idx + 1, len(b)):
                A, B = b[p_idx], b[q_idx]
                if A[10] == B[10] or "行の高さ" in (A[0], B[0]) or "BLEED" in A[1] or "BLEED" in B[1]:
                    continue
                ox = min(A[4], B[4]) - max(A[2], B[2])
                oy = min(A[5], B[5]) - max(A[3], B[3])
                if ox > 0.06 and oy > 0.06:
                    add(f"「{(A[8] or A[1])[:12]}」と「{(B[8] or B[1])[:12]}」が重なっている")

        ttl = (phs[0].text_frame.text if phs else "").replace("\x0b", "").replace("\n", "")
        full = "\n".join([x[8] for x in b])
        if TOPIC.search(ttl):
            soft.append((i, "タイトル", ttl, "話題名になっている。一文で言い切る"))
        if re.search(r"[：:]", ttl):
            soft.append((i, "タイトル", ttl, "コロンで二段にしない"))
        if re.search(r"\d[\d,.]*\s*(?:%|％|倍|人|件|社|円|ドル|億|万)", full) and not re.search(r"出典|※", full):
            soft.append((i, "数字", re.search(r"\d[\d,.]*\s*(?:%|％|倍|人|件|社|円|ドル|億|万)", full).group(0),
                         "数字があるのに出典か注記がない"))

        seen = "\n".join(
            t for t in (
                [s.text_frame.text for s in sl.shapes if s.has_text_frame and s.name != "出典"]
                + [c.text_frame.text for s in sl.shapes if getattr(s, "has_table", False) and s.has_table
                   for r in s.table.rows for c in r.cells]
            )
        ).replace("\x0b", "")
        check_words(i, seen, "画面", soft)
        check_words(i, sl.notes_slide.notes_text_frame.text, "ノート", soft)

    with zipfile.ZipFile(fn) as z:
        for n in z.namelist():
            if re.match(r"ppt/charts/chart\d+\.xml", n):
                if any(l.getnext() is None or l.getnext().tag != qn("a:ea")
                       for l in etree.fromstring(z.read(n)).iter(qn("a:latin"))):
                    bad.append((0, f"{n}: 和文の書体指定なし"))

    p = lambda i: f"{i}ページ" if i else "全体"
    print(f"{fn}  {len(prs.slides)}枚  {os.path.getsize(fn) / 1e6:.2f}MB")
    print("\n直すところ" if bad else "\n直すところ: なし")
    for i, m in bad:
        print(f"  {p(i)}: {m}")
    print("\n見直したいところ" if soft else "\n見直したいところ: なし")
    for i, w, t, why in soft:
        print(f"  {p(i)} {w}「{t}」 {why}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
