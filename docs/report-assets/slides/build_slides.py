#!/usr/bin/env python3
"""Build deck.pptx from slides.md (the single source of content and design rules).

Usage: build_slides.py  (run through build.sh, which sets up the venv)
Design constants below are copied from slides.md section A.
"""
import re
import sys
from functools import lru_cache
from math import ceil
from pathlib import Path

import cairosvg
from PIL import Image, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SRC = HERE / "slides.md"
OUT = HERE / "deck.pptx"
SCRIPT = HERE / "kich-ban.md"
GEN = ROOT / "tmp" / "slides-build"  # generated PNGs (svg conversions)

# ---- Theme (slides.md section A) -------------------------------------------
W, H = 13.333, 7.5
MARGIN = 0.6
BODY_X, BODY_W = MARGIN, W - 2 * MARGIN          # 12.133 in
BODY_Y, BODY_B = 1.65, 6.66                        # body area top / bottom
GRID_GAP = 0.25
COL = (BODY_W - 11 * GRID_GAP) / 12               # one grid column

WHITE, PANEL = "FFFFFF", "F4F6F9"
INK, MUTED, NAVY = "0F1B2D", "475569", "0B1F3A"
ACCENT, PASS, RISK, BORDER = "1A5FD6", "12703A", "A82020", "C9D3E0"
SPEAKERS = {"Sơn": "1A5FD6", "Minh": "12703A", "Nhàn": "7A4B00", "Quyền": "14407A"}
TC_NAMES = {"TC1": "Hợp đồng thông minh", "TC2": "DApp", "TC3": "IPFS và phân quyền",
            "TC4": "Token và DeFi", "TC5": "Báo cáo"}

FONT, FONT_SEMI, MONO = "Inter", "Inter SemiBold", "JetBrains Mono"
PT_COVER, PT_TITLE, PT_KPI, PT_BODY, PT_TABLE, PT_MIN = 48, 34, 60, 24, 22, 20
LINE = 1.25  # line height / font size, matches Inter in LibreOffice closely

# Slide ranges of the 6 agenda blocks (section B of slides.md).
AGENDA_RANGES = [(1, 6), (7, 9), (10, 13), (14, 16), (17, 19), (20, 27)]

CUR = ["-"]  # current slide label, for warnings
CAPTION = re.compile(r"^(Hình|Bảng) \d+\.")


# ---- Text measuring (exact Inter metrics, used to pick sizes and heights) --
_fonts = {}
FONT_FILES = {"r": "/usr/share/fonts/opentype/inter/Inter-Regular.otf",
              "b": "/usr/share/fonts/opentype/inter/Inter-Bold.otf",
              "m": "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf"}


def _font(kind):
    if kind not in _fonts:
        _fonts[kind] = ImageFont.truetype(FONT_FILES[kind], 400)
    return _fonts[kind]


def runs(text):
    """Split inline markup into (text, style) with style in '', 'b', 'i', 'm'."""
    out = []
    for part in re.split(r"(\*\*.+?\*\*|`.+?`|\*[^*\s][^*]*?\*)", text):
        if not part:
            continue
        if part.startswith("**"):
            out.append((part[2:-2], "b"))
        elif part.startswith("`"):
            out.append((part[1:-1], "m"))
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            out.append((part[1:-1], "i"))
        else:
            out.append((part, ""))
    return out


def plain(text):
    return "".join(t for t, _ in runs(text))


def words(text, bold=False):
    """Words as lists of (segment, font kind); a word may span several runs."""
    out, cur = [], []
    for seg, style in runs(text):
        kind = "m" if style == "m" else ("b" if bold or style == "b" else "r")
        for i, piece in enumerate(seg.split(" ")):
            if i > 0:
                out.append(cur)
                cur = []
            if piece:
                cur.append((piece, kind))
    out.append(cur)
    return [w for w in out if w]


def word_w(word, pt):
    """Width in inches of one word at pt."""
    return sum(_font(k).getlength(t) for t, k in word) * pt / 400 / 72 * 1.02  # small safety margin


@lru_cache(maxsize=None)
def n_lines(text, pt, width_in, bold=False):
    """Greedy word wrap with real glyph widths (JetBrains Mono for code runs)."""
    space = _font("r").getlength(" ") * pt / 400 / 72
    lines, cur = 1, 0.0
    for w in words(text, bold):
        ww = word_w(w, pt)
        if cur == 0:
            cur = ww
        elif cur + space + ww <= width_in:
            cur += space + ww
        else:
            lines, cur = lines + 1, ww
    return lines


def text_h(paras, pt, width_in, bold=False, gap=6, indent=0.0):
    """Estimated height in inches of a list of paragraph strings."""
    total = 0.0
    for p in paras:
        total += n_lines(p, pt, width_in - indent, bold) * pt * LINE / 72 + gap / 72
    return total


# ---- Parsing slides.md ------------------------------------------------------
class Slide:
    pass


def parse(path):
    text = path.read_text(encoding="utf-8")
    slides = []
    for block in re.split(r"^## ", text, flags=re.M)[1:]:
        m = re.match(r"S(\d\d) · (.*)", block)
        if not m:
            continue
        s = Slide()
        s.n, s.title = int(m.group(1)), m.group(2).strip()
        meta = re.search(r"<!-- meta: (.*?) -->", block)
        s.meta = dict(kv.strip().split("=", 1) for kv in meta.group(1).split("|"))
        s.bullets, s.numbered, s.paras, s.images, s.notes = [], [], [], [], []
        s.tables, table = [], None
        for line in block.splitlines()[1:]:
            st = line.strip()
            if st.startswith("|"):
                cells = [c.strip() for c in st.strip("|").split("|")]
                if table is None:
                    table = []
                    s.tables.append(table)
                if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                    table.append(cells)
                continue
            table = None
            if not st or st.startswith("<!--") or st == "---":
                continue
            if st.startswith("> Lời nói:"):
                s.notes.append(st[len("> Lời nói:"):].strip())
            elif (im := re.fullmatch(r"!\[(.*?)\]\((.*?)\)", st)):
                s.images.append((im.group(1), im.group(2)))
            elif (b := re.match(r"(\s*)- (.*)", line)):
                s.bullets.append((len(b.group(1)) // 2, re.sub(r"^[①②③]\s*", "", b.group(2))))
            elif re.match(r"\d+\. ", st):
                s.numbered.append(st)
            else:
                s.paras.append(st)
        slides.append(s)
    return slides


def seconds(t):
    t = t.strip()
    if ":" in t:
        m, sec = t.split(":")
        return int(m) * 60 + int(sec)
    return int(t.rstrip("s") or 0)


def mmss(sec):
    return f"{sec // 60}:{sec % 60:02d}"


def caption_of(s):
    """First 'Hình n.' / 'Bảng n.' line outside images (paragraph or bullet)."""
    for t in s.paras + [b for _, b in s.bullets]:
        if CAPTION.match(t):
            return t
    return None


def body_bullets(s):
    return [(lv, t) for lv, t in s.bullets if not CAPTION.match(t)]


# ---- Drawing helpers --------------------------------------------------------
def rgb(h):
    return RGBColor.from_string(h)


def fill_para(para, text, pt, color, bold=False, font=FONT):
    for seg, style in runs(text):
        r = para.add_run()
        r.text = seg
        f = r.font
        f.size = Pt(pt)
        f.color.rgb = rgb(color)
        f.name = MONO if style == "m" else font
        f.bold = bold or style == "b"
        f.italic = style == "i"


def set_bullet(para, level, char="•"):
    pPr = para._p.get_or_add_pPr()
    pPr.set("marL", str(int(Inches(0.32 + 0.35 * level))))
    pPr.set("indent", str(-int(Inches(0.32))))
    pPr.append(pPr.makeelement(qn("a:buChar"), {"char": char}))


def add_text(slide, x, y, w, h, paras, pt=PT_BODY, color=INK, bold=False,
             align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, gap=6, font=FONT, bullet=False):
    """paras: str or dict(t, pt, color, bold, level, bullet). Returns estimated height."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    total = 0.0
    for i, p in enumerate(paras):
        p = {"t": p} if isinstance(p, str) else p
        ppt, pbold = p.get("pt", pt), p.get("bold", bold)
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align
        para.space_after = Pt(p.get("gap", gap))
        fill_para(para, p["t"], ppt, p.get("color", color), pbold, p.get("font", font))
        ind = 0.0
        if p.get("bullet", bullet) and not re.match(r"[①②③]", p["t"]):
            set_bullet(para, p.get("level", 0))
            ind = 0.32 + 0.35 * p.get("level", 0)
        total += n_lines(p["t"], ppt, w - ind, pbold) * ppt * LINE / 72 + p.get("gap", gap) / 72
    return total


def no_shadow(shape):
    # drop the theme style reference (it carries a shadow in LibreOffice)
    st = shape._element.find(qn("p:style"))
    if st is not None:
        shape._element.remove(st)


def box(slide, x, y, w, h, fill=None, line=None, lw=1.0, shape=MSO_SHAPE.RECTANGLE):
    sp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    no_shadow(sp)
    if fill:
        sp.fill.solid()
        sp.fill.fore_color.rgb = rgb(fill)
    else:
        sp.fill.background()
    if line:
        sp.line.color.rgb = rgb(line)
        sp.line.width = Pt(lw)
    else:
        sp.line.fill.background()
    return sp


def box_text(sp, paras, pt, color, bold=False, align=PP_ALIGN.CENTER, gap=2, margin=0.1):
    tf = sp.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(margin)
    tf.margin_top = tf.margin_bottom = Inches(0.05 if margin else 0)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, p in enumerate(paras):
        p = {"t": p} if isinstance(p, str) else p
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align
        para.space_after = Pt(gap)
        fill_para(para, p["t"], p.get("pt", pt), p.get("color", color), p.get("bold", bold))


def arrow(slide, x1, y1, x2, y2, color=ACCENT, w=2.25, head=True):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb(color)
    c.line.width = Pt(w)
    if head:
        ln = c.line._get_or_add_ln()
        ln.append(ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"}))
    return c


def picture(slide, path, x, y, w, h, valign="top"):
    """Place image inside (x,y,w,h) keeping aspect ratio, with a 1 pt border."""
    iw, ih = Image.open(path).size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    px = x + (w - pw) / 2
    py = y + (h - ph) / 2 if valign == "middle" else y
    pic = slide.shapes.add_picture(str(path), Inches(px), Inches(py), Inches(pw), Inches(ph))
    pic.line.color.rgb = rgb(BORDER)
    pic.line.width = Pt(1)
    return px, py, pw, ph


# Build-time crops of screenshots: name -> (box left, top, right, bottom, [blank rects]).
# Blank rects are painted with the page background to hide toasts. Originals are never touched.
PAGE_BG = (244, 246, 249)
# name -> (box or list of boxes, blank rects, join mode "h"/"v"). Several boxes are cut out
# separately and joined on a page-colored canvas (used to drop the navy header band).
CROPS = {
    "b2-sandwich-warning.png": ([(96, 160, 769, 872), (789, 160, 1328, 727)], [], "h"),
    "b6-fee-025.png": ([(8, 66, 681, 706), (702, 66, 1240, 501)], [], "h"),
    "b3-remove-liquidity.png": ((110, 147, 784, 800), [], "h"),
    "b3-farm-claim.png": ((17, 24, 1215, 456), [], "h"),
    "b3-pool-dashboard.png": ((115, 145, 1310, 730), [], "h"),
    "b3-price-chart.png": ((115, 218, 1310, 741), [], "h"),
    "b5-auditor-denied.png": ([(136, 186, 1329, 239), (136, 448, 1329, 657)], [], "v"),
    "b5-auditor-granted.png": ((75, 245, 870, 562), [], "h"),
    "s2-router-verified.png": ((0, 0, 1111, 145), [], "h"),
}


def resolve_image(rel):
    p = (SRC.parent / rel).resolve()
    GEN.mkdir(parents=True, exist_ok=True)
    if p.suffix == ".svg":
        out = GEN / (p.stem + ".png")
        cairosvg.svg2png(url=str(p), write_to=str(out), output_width=2400, background_color="white")
        return out
    if p.name not in CROPS:
        return p
    boxes, blanks, mode = CROPS[p.name]
    im = Image.open(p).convert("RGB")
    for r in blanks:
        im.paste(im.getpixel((r[0], r[1] - 5)), r)
    if isinstance(boxes, tuple):
        res = im.crop(boxes)
    else:
        parts = [im.crop(b) for b in boxes]
        for part in parts:  # navy header band showing behind rounded top corners
            for y in range(min(14, part.height)):
                for x in range(part.width):
                    if sum(part.getpixel((x, y))) < 300:
                        part.putpixel((x, y), PAGE_BG)
        gap = 20
        if mode == "h":
            res = Image.new("RGB", (sum(q.width for q in parts) + gap * (len(parts) - 1), max(q.height for q in parts)), PAGE_BG)
            x = 0
            for q in parts:
                res.paste(q, (x, 0))
                x += q.width + gap
        else:
            res = Image.new("RGB", (max(q.width for q in parts), sum(q.height for q in parts) + gap * (len(parts) - 1)), PAGE_BG)
            y = 0
            for q in parts:
                res.paste(q, (0, y))
                y += q.height + gap
    out = GEN / (p.stem + "-crop.png")
    res.save(out)
    return out


def pick_pt(paras, width, hmax, sizes=(PT_BODY, PT_TABLE, PT_MIN), indent=0.0, gap=8):
    for pt in sizes:
        if text_h(paras, pt, width, gap=gap, indent=indent) <= hmax:
            return pt
    print(f"  WARNING: {CUR[0]} text does not fit at {PT_MIN} pt ({text_h(paras, PT_MIN, width, gap=gap, indent=indent):.2f} > {hmax:.2f} in)")
    return PT_MIN


def bullets_block(slide, items, x, y, w, hmax, bullet=True, sizes=(PT_BODY, PT_TABLE, PT_MIN)):
    """Bullets sized to fit hmax. Returns height used."""
    pt = pick_pt([t for _, t in items], w, hmax, sizes=sizes, indent=0.32 if bullet else 0)
    paras = [{"t": t, "level": lv, "bullet": bullet} for lv, t in items]
    return add_text(slide, x, y, w, hmax, paras, pt=pt, gap=8)


def caption(slide, text, x, y, w, align=PP_ALIGN.LEFT):
    return add_text(slide, x, y, w, 0.8, [text], pt=PT_MIN, color=MUTED, align=align, gap=0)


# ---- Tables -----------------------------------------------------------------
def cell_border(cell):
    tcPr = cell._tc.get_or_add_tcPr()
    for tag in ("a:lnL", "a:lnR", "a:lnT"):
        tcPr.insert(0, tcPr.makeelement(qn(tag), {"w": "0"}))
    ln = tcPr.makeelement(qn("a:lnB"), {"w": "9525"})
    sf = ln.makeelement(qn("a:solidFill"), {})
    sf.append(sf.makeelement(qn("a:srgbClr"), {"val": BORDER}))
    ln.append(sf)
    tcPr.insert(3, ln)


def _compositions(total, mins):
    """All integer splits of `total` units over columns, each >= its minimum."""
    if len(mins) == 1:
        if total >= mins[0]:
            yield (total,)
        return
    for first in range(mins[0], total - sum(mins[1:]) + 1):
        for rest in _compositions(total - first, mins[1:]):
            yield (first,) + rest


def table_layout(rows, width, pt):
    """Pick column widths (in) minimising total height; returns widths and row heights."""
    ncol, units = len(rows[0]), 24
    unit = width / units
    mins = []
    for c in range(ncol):
        wd = max(word_w(w, pt) for i, r in enumerate(rows) for w in words(r[c], i == 0))
        mins.append(ceil((wd + 0.22) / unit))
    if sum(mins) > units:
        mins = [1] * ncol

    def heights(cw):
        return [max(n_lines(c, pt, cw[j] - 0.2, i == 0) for j, c in enumerate(r)) * pt * LINE / 72 + 0.08
                for i, r in enumerate(rows)]

    best = min(_compositions(units, mins), key=lambda comp: (round(sum(heights([u * unit for u in comp])), 2), -min(comp)))
    cw = [u * unit for u in best]
    return cw, heights(cw)


def add_table(slide, rows, x, y, w, hmax, sizes=(PT_TABLE, PT_MIN), check_col=None, bold_first=False):
    """Returns table height. Picks the largest size in `sizes` that fits hmax."""
    # the check mark is drawn in front of the text, so measure with it
    measured = [[("✓ " + c if i > 0 and j == check_col else c) for j, c in enumerate(r)] for i, r in enumerate(rows)]
    for pt in sizes:
        cw, hs = table_layout(measured, w, pt)
        if sum(hs) <= hmax:
            break
    else:
        print(f"  WARNING: {CUR[0]} table does not fit at {sizes[-1]} pt ({sum(hs):.2f} > {hmax:.2f} in)")
    gf = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(sum(hs)))
    tbl = gf.table
    tbl.first_row = True
    tbl.horz_banding = False
    for j, wd in enumerate(cw):
        tbl.columns[j].width = Inches(wd)
    for i, r in enumerate(rows):
        tbl.rows[i].height = Inches(hs[i])
        for j, txt in enumerate(r):
            cell = tbl.cell(i, j)
            cell.margin_left = cell.margin_right = Inches(0.1)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(NAVY if i == 0 else (PANEL if i % 2 == 0 else WHITE))
            para = cell.text_frame.paragraphs[0]
            if i > 0 and j == check_col:
                fill_para(para, "✓ ", pt, PASS, bold=True)
            fill_para(para, txt, pt, WHITE if i == 0 else INK, bold=(i == 0 or (bold_first and j == 0)))
            cell_border(cell)
    return sum(hs)


# ---- Chrome: title and footer -----------------------------------------------
def chrome(prs, s, total):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    box(slide, MARGIN, 0.4, 6 / 72, 1.1, fill=ACCENT)  # 6 pt accent bar
    title = re.sub(r"\*\*", "", s.title)
    if n_lines(title, PT_TITLE, BODY_W - 0.3) > 2:
        print(f"  WARNING: S{s.n:02d} title wraps to more than 2 lines")
    add_text(slide, MARGIN + 0.25, 0.4, BODY_W - 0.25, 1.1, [title], pt=PT_TITLE, color=NAVY,
             anchor=MSO_ANCHOR.MIDDLE, font=FONT_SEMI, gap=0)
    # footer: speaker chip | rubric tag | slide number
    ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(MARGIN), Inches(6.74), Inches(W - MARGIN), Inches(6.74))
    ln.line.color.rgb = rgb(BORDER)
    ln.line.width = Pt(1)
    sp = s.meta["speaker"]
    if sp in SPEAKERS:
        chip = box(slide, MARGIN, 6.85, 1.5, 0.46, fill=WHITE, line=SPEAKERS[sp], lw=2.5, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
        box_text(chip, [sp], PT_MIN, INK)
    tc = s.meta["tc"]
    if tc != "-":
        tag = f"{tc} · {TC_NAMES[tc]}" if tc in TC_NAMES else tc
        add_text(slide, 2.4, 6.9, 8.5, 0.4, [tag], pt=PT_MIN, color=MUTED, align=PP_ALIGN.CENTER, gap=0)
    add_text(slide, W - MARGIN - 1.0, 6.9, 1.0, 0.4, [str(s.n)], pt=PT_MIN, color=MUTED, align=PP_ALIGN.RIGHT, gap=0)
    if s.notes:
        slide.notes_slide.notes_text_frame.text = " ".join(s.notes)
    return slide


# ---- Layouts ------------------------------------------------------------------
def cover(prs, s, total):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(NAVY)
    kv = {}
    members = []
    for lv, t in s.bullets:
        if lv == 1:
            members.append([p.strip() for p in t.split(" · ")])
        elif ": " in t:
            k, v = t.split(": ", 1)
            kv[k] = v
    box(slide, 0, 0, W, 1.6, fill=WHITE)
    for i, name in enumerate(("uit.png", "khoa-httt.png")):
        picture_noborder(slide, HERE / "assets" / name, MARGIN + i * 1.5, 0.25, 1.1, 1.1)
    add_text(slide, MARGIN + 3.2, 0.2, W - 2 * MARGIN - 3.2, 1.2, [kv["Dòng trên"]], pt=22, color=NAVY,
             anchor=MSO_ANCHOR.MIDDLE, gap=0)
    lw = 6.5
    y = 2.0
    y += add_text(slide, MARGIN, y, lw, 2.6, [re.sub(r"\*\*", "", kv["Tên đề tài"]).rstrip(".")], pt=PT_COVER, color=WHITE, bold=True, gap=0) + 0.2
    y += add_text(slide, MARGIN, y, lw, 1.4, [kv["Phụ đề"]], pt=PT_BODY, color="DCE4F0", gap=0) + 0.2
    add_text(slide, MARGIN, y, lw, 1.0, [kv["Môn học"]], pt=PT_MIN, color="DCE4F0", gap=0)
    cx = MARGIN + lw + 0.4
    box(slide, cx, 1.95, W - MARGIN - cx, 4.75, fill=PANEL)
    paras = []
    for mssv, name, role in members:
        paras += [{"t": name, "pt": 22, "bold": True, "color": NAVY, "gap": 0},
                  {"t": f"{mssv} · {role}", "pt": PT_MIN, "color": MUTED, "gap": 6}]
    add_text(slide, cx + 0.2, 2.1, W - MARGIN - cx - 0.4, 4.5, paras)
    add_text(slide, MARGIN, 7.0, 8, 0.4, [kv["Góc dưới"]], pt=PT_MIN, color="DCE4F0", gap=0)
    if s.notes:
        slide.notes_slide.notes_text_frame.text = " ".join(s.notes)
    return slide


def picture_noborder(slide, path, x, y, w, h):
    iw, ih = Image.open(path).size
    sc = min(w / iw, h / ih)
    slide.shapes.add_picture(str(path), Inches(x + (w - iw * sc) / 2), Inches(y + (h - ih * sc) / 2),
                             Inches(iw * sc), Inches(ih * sc))


def agenda(prs, s, total, all_slides):
    slide = chrome(prs, s, total)
    items = []
    for t in s.numbered:
        m = re.match(r"\d+\. (.*) \((.*)\)$", t)
        parts = [p.strip() for p in m.group(2).split(",")]
        items.append((m.group(1), parts[0], parts[1] if len(parts) > 1 else None))
    by_n = {x.n: x for x in all_slides}
    n = len(items)
    gap = 0.2
    cw = (BODY_W - (n - 1) * gap) / n
    ln_y = 2.3
    box(slide, BODY_X + cw / 2, ln_y - 0.02, BODY_W - cw, 0.04, fill=BORDER)
    for i, ((name, spk, tc), (a, b)) in enumerate(zip(items, AGENDA_RANGES)):
        x = BODY_X + i * (cw + gap)
        talk = sum(seconds(by_n[k].meta["time"]) for k in range(a, b + 1) if by_n[k].meta["layout"] != "video")
        vid = sum(seconds(by_n[k].meta["time"]) for k in range(a, b + 1) if by_n[k].meta["layout"] == "video")
        dur = mmss(talk) + (f" + {mmss(vid)} video" if vid else "")
        c = box(slide, x + cw / 2 - 0.3, ln_y - 0.3, 0.6, 0.6, fill=NAVY, shape=MSO_SHAPE.OVAL)
        box_text(c, [str(i + 1)], 22, WHITE, bold=True)
        box(slide, x, 2.95, cw, 3.2, fill=PANEL)
        add_text(slide, x + 0.12, 3.1, cw - 0.24, 3.3,
                 [{"t": name, "pt": 22, "bold": True, "color": NAVY, "gap": 12},
                  {"t": spk, "color": INK, "gap": 4},
                  {"t": dur, "color": INK, "gap": 4},
                  {"t": tc or "", "color": MUTED}], pt=PT_MIN)
    return slide


def two_col(prs, s, total):
    slide = chrome(prs, s, total)
    rows = s.tables[0]
    labelled = rows[0][0] == ""  # first column holds row labels shared by both sides
    last = next((re.sub(r"^Dòng cuối[^:]*:\s*", "", p) for p in s.paras if p.startswith("Dòng cuối")), None)
    cap = caption_of(s)
    lab_w = 2.5 if labelled else 0.0
    cw = (BODY_W - lab_w - GRID_GAP * (2 if labelled else 1)) / 2
    x0 = BODY_X + (lab_w + GRID_GAP if labelled else 0)
    xs = (x0, x0 + cw + GRID_GAP)
    hdr = rows[0][1:] if labelled else rows[0]
    for x, t, f in zip(xs, hdr, (MUTED, NAVY) if labelled else (NAVY, MUTED)):
        b = box(slide, x, BODY_Y, cw, 0.55, fill=f)
        box_text(b, [t], PT_TABLE, WHITE, bold=True)
    big = PT_BODY if s.n == 3 else 28
    tail = (n_lines(last, big, BODY_W, True) * big * LINE / 72 + 0.15) if last else 0
    tail += 0.45 if cap else 0
    y0 = BODY_Y + 0.65
    avail = BODY_B - y0 - tail
    body = rows[1:]
    for pt in (PT_TABLE, PT_MIN):
        hs = [max(n_lines(c, pt, cw - 0.3) for c in (r[1:] if labelled else r)) * pt * LINE / 72 + 0.25 for r in body]
        if sum(hs) + 0.1 * (len(hs) - 1) <= avail:
            break
    else:
        print(f"  WARNING: {CUR[0]} columns do not fit at {PT_MIN} pt")
    extra = max(0, (avail - sum(hs) - 0.1 * (len(hs) - 1)) / len(hs))
    y = y0
    for r, h in zip(body, hs):
        h += min(extra, 0.3)
        if labelled:
            add_text(slide, BODY_X, y, lab_w, h, [r[0]], pt=pt, color=NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE, gap=0)
        for x, c in zip(xs, r[1:] if labelled else r):
            box(slide, x, y, cw, h, fill=PANEL)
            add_text(slide, x + 0.15, y + 0.05, cw - 0.3, h - 0.1, [c], pt=pt, anchor=MSO_ANCHOR.MIDDLE, gap=0)
        y += h + 0.1
    if last:
        y += add_text(slide, BODY_X, y + 0.1, BODY_W, 1.0, [last], pt=big, color=ACCENT if s.n == 3 else NAVY,
                      bold=True, gap=0) + 0.2
    if cap:
        caption(slide, cap, BODY_X, y, BODY_W)
    return slide


def kpi(prs, s, total):
    slide = chrome(prs, s, total)
    rows = s.tables[0][1:]
    cols = [3, 3, 3, 2, 2]
    tiles = []
    for r in rows:
        tiles.append((re.sub(r"\*\*", "", r[0]), r[1]))
    top, bottom = tiles[:3], tiles[3:]
    gap = 0.25
    th = (BODY_B - BODY_Y - gap) / 2
    for row_i, row in enumerate((top, bottom)):
        tw = (BODY_W - (len(row) - 1) * gap) / len(row)
        for i, (num, txt) in enumerate(row):
            x, y = BODY_X + i * (tw + gap), BODY_Y + row_i * (th + gap)
            box(slide, x, y, tw, th, fill=PANEL)
            add_text(slide, x + 0.25, y + 0.12, tw - 0.5, 1.1, [num], pt=PT_KPI, color=ACCENT, bold=True, gap=0)
            add_text(slide, x + 0.25, y + 1.2, tw - 0.5, th - 1.25, [txt], pt=PT_TABLE, color=INK, gap=0)
    return slide


def diagram_pool(prs, s, total):
    slide = chrome(prs, s, total)
    sub = {re.sub(r"\*\*", "", t).split(" ")[0]: re.sub(r"\*\*", "", t) for lv, t in s.bullets if lv == 1}
    lp, trader, fee = sub["LP"], sub["Trader"], sub["Phí"]
    left_w = 5.2
    cx = BODY_X + left_w / 2
    bw = 4.6
    b = box(slide, cx - bw / 2, BODY_Y, bw, 1.0, fill=PANEL, line=BORDER)
    box_text(b, [lp], PT_MIN, INK)
    arrow(slide, cx, BODY_Y + 1.0, cx, BODY_Y + 1.5)
    py = BODY_Y + 1.5
    hw = bw / 2
    for i, label in enumerate(("TKA 10.000", "TKB 10.000")):
        c = box(slide, cx - bw / 2 + i * hw, py, hw, 0.9, fill=NAVY, line=WHITE, lw=2)
        box_text(c, [label], PT_BODY, WHITE, bold=True)
    c = box(slide, cx - bw / 2, py + 0.9, bw, 0.6, fill=NAVY, line=WHITE, lw=2)
    box_text(c, [fee], PT_MIN, WHITE)
    arrow(slide, cx, BODY_Y + 3.5, cx, py + 1.5)
    b = box(slide, cx - bw / 2, BODY_Y + 3.5, bw, 1.0, fill=PANEL, line=BORDER)
    box_text(b, [trader], PT_MIN, INK)
    rx = BODY_X + left_w + 0.4
    rw = BODY_X + BODY_W - rx
    th = add_table(slide, s.tables[0], rx, BODY_Y + 0.1, rw, 3.0, sizes=(PT_BODY, PT_TABLE, PT_MIN))
    cap = caption_of(s)
    if cap:
        caption(slide, cap, rx, BODY_Y + 0.1 + th + 0.15, rw)
    return slide


def diagram_arch(prs, s, total):
    slide = chrome(prs, s, total)
    flat = " ".join(t for _, t in s.bullets)
    contracts = re.search(r"\*\*Blockchain\*\*: (\d+ hợp đồng) \((.*?)\)", flat)
    wallet = re.search(r"\*\*Người dùng \+ ví\*\* \((.*?)\)", flat).group(1)
    ws = (2.6, 2.6, 3.7)
    gap = (BODY_W - sum(ws)) / 2
    x = [BODY_X, BODY_X + ws[0] + gap, BODY_X + ws[0] + ws[1] + 2 * gap]
    y1, h1, y2, h2 = BODY_Y - 0.05, 2.25, 4.85, 0.95

    def node(i, y, h, title, lines, dark):
        b = box(slide, x[i], y, ws[i], h, fill=NAVY if dark else PANEL, line=None if dark else BORDER)
        sub = "C5D1E3" if dark else MUTED  # technology lines in the secondary text color
        box_text(b, [{"t": title, "bold": True, "pt": PT_TABLE}] + [{"t": t, "pt": PT_MIN, "color": sub} for t in lines],
                 PT_MIN, WHITE if dark else INK)

    node(0, y1, h1, "Người dùng + ví", [wallet], False)
    node(1, y1, h1, "DApp React", ["React, wagmi"], True)
    node(2, y1, h1, "Blockchain", ["Solidity, OpenZeppelin", f"{contracts.group(1)}: {contracts.group(2)}"], True)
    node(0, y2, h2, "Auditor CLI", ["Python"], False)
    node(1, y2, h2, "IPFS", ["Kubo"], True)
    node(2, y2, h2, "Backend", ["FastAPI, web3.py"], False)

    def hlabel(xa, xb, y, text):
        """Arrow from xa to xb at height y, label above it."""
        arrow(slide, xa, y, xb, y)
        add_text(slide, min(xa, xb) + 0.05, y - 1.2, abs(xb - xa) - 0.1, 1.1, [text], pt=PT_MIN,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.BOTTOM, gap=0)

    ym1, ym2 = y1 + h1 / 2 + 0.3, y2 + h2 / 2
    hlabel(x[0] + ws[0], x[1], ym1, "ký giao dịch")
    hlabel(x[1] + ws[1], x[2], ym1, "đọc giá và gửi giao dịch")
    hlabel(x[2], x[1] + ws[1], ym2, "đẩy biên lai mã hóa")
    hlabel(x[0] + ws[0], x[1], ym2, "tải và giải mã bằng khóa RSA")
    xd, xu = x[2] + 0.6, x[2] + ws[2] - 0.6
    arrow(slide, xd, y1 + h1, xd, y2)
    arrow(slide, xu, y2, xu, y1 + h1)
    gy, gh = y1 + h1, y2 - y1 - h1
    add_text(slide, xd - 2.8, gy, 2.6, gh, ["nghe sự kiện Swap"], pt=PT_MIN, align=PP_ALIGN.RIGHT,
             anchor=MSO_ANCHOR.MIDDLE, gap=0)
    add_text(slide, xd + 0.15, gy, xu - xd - 0.3, gh, ["ghi CID lên chuỗi"], pt=PT_MIN,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, gap=0)
    cap = caption_of(s)
    if cap:
        caption(slide, cap, BODY_X, y2 + h2 + 0.12, BODY_W)
    return slide


def table_slide(prs, s, total):
    slide = chrome(prs, s, total)
    y = BODY_Y
    cap = caption_of(s)
    capn = n_lines(cap, PT_MIN, BODY_W) * PT_MIN * LINE / 72 + 0.1 if cap else 0
    items = body_bullets(s)
    if items:
        y += bullets_block(slide, items, BODY_X, y, BODY_W, 2.4) + 0.1
    appendix = s.meta["layout"] == "appendix"
    hmax = BODY_B - y - capn
    if s.tables:
        rows = s.tables[0]
        check = rows[0].index("Đã làm") if "Đã làm" in rows[0] else None
        if appendix and len(rows) > 8:  # two half tables side by side, split where heights balance
            cw = (BODY_W - GRID_GAP) / 2
            def split_h(k):
                return max(sum(table_layout([rows[0]] + part, cw, PT_MIN)[1]) for part in (rows[1:k], rows[k:]))
            k = min(range(2, len(rows) - 1), key=split_h)
            th = 0
            for i, part in enumerate((rows[1:k], rows[k:])):
                th = max(th, add_table(slide, [rows[0]] + part, BODY_X + i * (cw + GRID_GAP), y, cw, hmax, sizes=(PT_MIN,)))
        else:
            th = add_table(slide, rows, BODY_X, y, BODY_W, hmax, sizes=(PT_TABLE, PT_MIN) if not appendix else (PT_MIN,),
                           check_col=check)
        y += th + 0.12
        if cap:
            caption(slide, cap, BODY_X, y, BODY_W)
    elif s.numbered:  # references list
        paras = [{"t": t, "gap": 6} for t in s.numbered]
        add_text(slide, BODY_X, y, BODY_W, hmax, paras, pt=PT_MIN, color=INK)
    return slide


def shot_right(prs, s, total):
    slide = chrome(prs, s, total)
    alt, rel = s.images[0]
    path = resolve_image(rel)
    iw, ih = Image.open(path).size
    wide = iw / ih > 3  # banner-like image: stack under the text, full width
    if wide:
        tw = BODY_W
        iy = BODY_Y + bullets_block(slide, body_bullets(s), BODY_X, BODY_Y, tw, 2.4) + 0.15
        px, py, pw, ph = picture(slide, path, BODY_X, iy, BODY_W, BODY_B - iy - 0.7)
        caption(slide, alt, BODY_X, py + ph + 0.1, BODY_W)
        return slide
    ncols = 5
    if s.tables:  # widen the text column until table, caption and bullets fit
        for ncols in (5, 6, 7):
            lw = ncols * COL + (ncols - 1) * GRID_GAP
            th = sum(table_layout(s.tables[0], lw, PT_MIN)[1])
            rest = [t for _, t in body_bullets(s)]
            cap0 = caption_of(s)
            need = th + 0.1 + (n_lines(cap0, PT_MIN, lw) * PT_MIN * LINE / 72 + 0.3 if cap0 else 0) \
                + text_h(rest, PT_MIN, lw, gap=8, indent=0.32)
            if need <= BODY_B - BODY_Y:
                break
    lw = ncols * COL + (ncols - 1) * GRID_GAP
    rx = BODY_X + lw + GRID_GAP
    rw = BODY_W - lw - GRID_GAP
    y = BODY_Y
    if s.tables:
        cap = caption_of(s)
        capn = (n_lines(cap, PT_MIN, lw) * PT_MIN * LINE / 72 + 0.15) if cap else 0
        y += add_table(slide, s.tables[0], BODY_X, y, lw, 3.2, sizes=(PT_MIN,)) + 0.1
        if cap:
            y += add_text(slide, BODY_X, y, lw, capn, [cap], pt=PT_MIN, color=MUTED, gap=0) + 0.15
    bullets_block(slide, body_bullets(s), BODY_X, y, lw, BODY_B - y)
    capn = n_lines(alt, PT_MIN, rw) * PT_MIN * LINE / 72 + 0.15
    px, py, pw, ph = picture(slide, path, rx, BODY_Y, rw, BODY_B - BODY_Y - capn)
    caption(slide, alt, rx, py + ph + 0.1, rw)
    return slide


def shot_pair(prs, s, total):
    slide = chrome(prs, s, total)
    items = body_bullets(s)
    paths = [resolve_image(rel) for _, rel in s.images]
    sizes = [Image.open(q).size for q in paths]
    alts = [a for a, _ in s.images]
    cw = (BODY_W - GRID_GAP) / 2
    lw = 5 * COL + 4 * GRID_GAP
    rw = 7 * COL + 6 * GRID_GAP
    cap_h = lambda alt, w: n_lines(alt, PT_MIN, w) * PT_MIN * LINE / 72 + 0.15
    # plan A: bullets on top, images side by side. Score = inches per source pixel.
    top_h = (text_h([t for _, t in items], PT_MIN, BODY_W, gap=8, indent=0.32) + 0.1) if items else 0
    hreg = BODY_B - BODY_Y - top_h - max(cap_h(a, cw) for a in alts)
    score_a = min(min(cw / iw, hreg / ih) for iw, ih in sizes)
    # plan B: bullets left, images stacked on the right with one common scale
    score_b = 0
    if items:
        hreg_b = BODY_B - BODY_Y - sum(cap_h(a, rw) + 0.1 for a in alts)
        score_b = min(rw / max(iw for iw, _ in sizes), hreg_b / sum(ih for _, ih in sizes))
    if score_b > score_a:
        bullets_block(slide, items, BODY_X, BODY_Y, lw, BODY_B - BODY_Y)
        y = BODY_Y
        for path, (iw, ih), alt in zip(paths, sizes, alts):
            px, py, pw, ph = picture(slide, path, BODY_X + lw + GRID_GAP, y, iw * score_b, ih * score_b)
            y += ph + caption(slide, alt, BODY_X + lw + GRID_GAP, py + ph + 0.08, rw) + 0.25
        return slide
    y = BODY_Y
    if items:
        y += bullets_block(slide, items, BODY_X, y, BODY_W, 1.7, sizes=(PT_MIN,)) + 0.1
    for i, (path, alt) in enumerate(zip(paths, alts)):
        x = BODY_X + i * (cw + GRID_GAP)
        px, py, pw, ph = picture(slide, path, x, y, cw, hreg)
        caption(slide, alt, x, py + ph + 0.1, cw)
    return slide


def video(prs, s, total):
    slide = chrome(prs, s, total)
    texts = [t for _, t in s.bullets]
    lead = re.search(r'"(.*)"', next(t for t in texts if t.startswith("Câu dẫn"))).group(1)
    sub_src = next(t for t in texts if t.startswith("Dòng phụ nhỏ"))
    sub = (re.search(r"liệt kê (.*)", sub_src) or re.search(r": (.*)", sub_src)).group(1).rstrip(":") + ":"
    add_text(slide, BODY_X, BODY_Y + 0.1, BODY_W, 1.6, [lead], pt=36, color=NAVY, bold=True,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, gap=0)
    add_text(slide, BODY_X, 3.55, BODY_W, 0.4, [sub[0].upper() + sub[1:]], pt=PT_MIN, color=MUTED, gap=0)
    scenes = [re.sub(r"^\d+\. ", "", t) for t in s.numbered]
    cw = (BODY_W - GRID_GAP) / 2
    for i, t in enumerate(scenes):
        x = BODY_X + (i // 3) * (cw + GRID_GAP)
        y = 4.05 + (i % 3) * 0.85
        box(slide, x, y, cw, 0.75, fill=PANEL)
        c = box(slide, x + 0.12, y + 0.1, 0.55, 0.55, fill=NAVY, shape=MSO_SHAPE.OVAL)
        box_text(c, [str(i + 1)], PT_MIN, WHITE, bold=True)
        add_text(slide, x + 0.85, y, cw - 1.0, 0.75, [t], pt=PT_MIN + 2, anchor=MSO_ANCHOR.MIDDLE, gap=0)
    return slide


def steps(prs, s, total):
    """3 to 8 boxes joined by arrows; more than 4 wrap into rows of 4 (left to right)."""
    slide = chrome(prs, s, total)
    items = [re.match(r"\d+\. \*\*(.*?)\*\* \| (.*)", t).groups() for t in s.numbered]
    n = len(items)
    ncols = 3 if n <= 3 else 4
    gap = 1.0 if ncols == 3 else 0.4
    bw = (BODY_W - (ncols - 1) * gap) / ncols
    tpt, ept = (PT_BODY, PT_TABLE) if n <= 4 else (PT_MIN, PT_MIN)
    pad = 0.2 if n <= 4 else 0.1
    badge_d = 0.5 if n <= 4 else 0.45
    inner = bw - (0.4 if n <= 4 else 0.3)
    tw = inner - badge_d - 0.1  # title sits right of the number badge
    rows = [items[i:i + ncols] for i in range(0, n, ncols)]
    title_h = lambda t: max(badge_d, n_lines(t, tpt, tw, True) * tpt * LINE / 72)
    heights = [max(pad + title_h(t) + (0.1 if n <= 4 else 0.05) + n_lines(e, ept, inner) * ept * LINE / 72 + pad for t, e in row) for row in rows]
    cap = caption_of(s)
    capn = (n_lines(cap, PT_MIN, BODY_W) * PT_MIN * LINE / 72 + 0.1) if cap else 0
    row_gap = 0.55 if n <= 4 else 0.4
    need = sum(heights) + row_gap * (len(rows) - 1) + 0.1 + capn
    if need > BODY_B - BODY_Y:
        print(f"  WARNING: {CUR[0]} steps need {need:.2f} in, {BODY_B - BODY_Y:.2f} available")
    y = BODY_Y + 0.1
    boxes = []
    for r, (row, h) in enumerate(zip(rows, heights)):
        for c, (title, expl) in enumerate(row):
            i = r * ncols + c
            inner_x = 0.2 if n <= 4 else 0.15
            x = BODY_X + c * (bw + gap)
            mid = n <= 3 and i == 1  # 3-step slides highlight the middle step
            box(slide, x, y, bw, h, fill=NAVY if mid else PANEL, line=None if mid else BORDER)
            badge = box(slide, x + inner_x, y + pad, badge_d, badge_d, fill=WHITE if mid else NAVY, shape=MSO_SHAPE.OVAL)
            box_text(badge, [str(i + 1)], PT_MIN, NAVY if mid else WHITE, bold=True, margin=0.0)
            th = title_h(title)
            add_text(slide, x + inner_x + badge_d + 0.1, y + pad, tw, th, [title], pt=tpt, bold=True, color=WHITE if mid else NAVY,
                     anchor=MSO_ANCHOR.MIDDLE if th <= 0.6 else MSO_ANCHOR.TOP, gap=0)
            add_text(slide, x + inner_x, y + pad + th + (0.1 if n <= 4 else 0.05), inner, h - th - 2 * pad, [expl], pt=ept,
                     color=WHITE if mid else INK, gap=0)
            if c < len(row) - 1:
                arrow(slide, x + bw + 0.08, y + h / 2, x + bw + gap - 0.08, y + h / 2)
            boxes.append((x, y, h))
        y += h + row_gap
    if n > ncols:  # elbow arrow from the end of row 1 to the start of row 2
        x4, y4, h4 = boxes[ncols - 1]
        x5, y5, _ = boxes[ncols]
        ym = y4 + h4 + row_gap / 2
        arrow(slide, x4 + bw / 2, y4 + h4, x4 + bw / 2, ym, head=False)
        arrow(slide, x4 + bw / 2, ym, x5 + bw / 2, ym, head=False)
        arrow(slide, x5 + bw / 2, ym, x5 + bw / 2, y5)
    y = y - row_gap + 0.3
    items_b = body_bullets(s)
    if items_b:
        y += bullets_block(slide, items_b, BODY_X, y, BODY_W, BODY_B - y - capn) + 0.05
    if cap:
        caption(slide, cap, BODY_X, y if items_b or n <= 4 else y - 0.1, BODY_W)
    return slide


def dispatch(prs, s, total, all_slides):
    lay = s.meta["layout"]
    if lay == "cover":
        return cover(prs, s, total)
    if lay == "agenda":
        return agenda(prs, s, total, all_slides)
    if lay == "two-col":
        return two_col(prs, s, total)
    if lay == "kpi":
        return kpi(prs, s, total)
    if lay == "diagram":
        return diagram_pool(prs, s, total) if s.tables else diagram_arch(prs, s, total)
    if lay in ("table", "appendix"):
        return table_slide(prs, s, total)
    if lay == "shot-right":
        return shot_right(prs, s, total)
    if lay == "shot-pair":
        return shot_pair(prs, s, total)
    if lay == "video":
        return video(prs, s, total)
    if lay == "steps":
        return steps(prs, s, total)
    raise SystemExit(f"unknown layout {lay!r} in S{s.n:02d}")


def write_script(slides):
    """Speaker script from the same notes as the pptx: one section per run of the same speaker."""
    out = ["# Kịch bản thuyết trình", "", "Sinh tự động từ slides.md, đừng sửa tay.", ""]
    talk = [x for x in slides if x.meta["speaker"] != "-"]
    blocks = []
    for x in talk:
        if blocks and blocks[-1][0] == x.meta["speaker"]:
            blocks[-1][1].append(x)
        else:
            blocks.append((x.meta["speaker"], [x]))
    grand = 0
    for spk, group in blocks:
        secs = sum(seconds(x.meta["time"]) for x in group)
        grand += secs
        out += [f"## {spk} (S{group[0].n:02d}–S{group[-1].n:02d}, ~{mmss(secs)})", ""]
        for x in group:
            out += [f"**S{x.n:02d} · {re.sub(r'[*]{2}', '', x.title)}** ({x.meta['time']})", "", " ".join(x.notes), ""]
    out += [f"Tổng thời lượng: {mmss(grand)}", ""]
    SCRIPT.write_text("\n".join(out), encoding="utf-8")
    print(f"wrote {SCRIPT}")


def main():
    slides = parse(SRC)
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(W), Inches(H)
    for s in slides:
        CUR[0] = f"S{s.n:02d}"
        print(f"S{s.n:02d} {s.meta['layout']}")
        dispatch(prs, s, len(slides), slides)
    prs.save(OUT)
    write_script(slides)
    print(f"wrote {OUT} ({len(slides)} slides)")


if __name__ == "__main__":
    sys.exit(main())
