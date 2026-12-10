"""Glyph-level screen/text consistency check for PDFs.

Each character keeps its original text, but is passed on only if removing the
text layer changes the rendered page where that character sits (check 1), and
the drawn glyph is not clearly a different letter than the text says (check 2,
shape.py).
"""
from __future__ import annotations

import hashlib
import logging
import os
import re
import time
import unicodedata
from dataclasses import dataclass, field

import numpy as np
import pymupdf
from pypdf import PdfReader

from . import shape

logging.getLogger("pypdf").setLevel(logging.CRITICAL)  # its font-encoding notices (logged as errors) are noise here

DPI = 200
DIFF_LEVEL = 40      # a pixel counts as changed above this gray-level difference
MIN_CHANGED_PX = 3   # fewer changed pixels than this = not visible
MIN_HEIGHT_PX = 2.0  # glyph box shorter than this at DPI = too small to read
MIN_WIDTH_PX = 1.0   # glyph squeezed narrower than this = unreadable sliver
MAX_GLYPH_CHARS = 3  # one drawn glyph may stand for at most this many characters (ffi)
SPACE_GAP = 0.25     # without a space glyph, a gap wider than this (in font sizes) is a word space
CHECK2 = os.environ.get("SAMEVIEW_CHECK2", "1") != "0"  # "0" only to time check 2 against check 1 alone (bench)

TEXT_FLAGS = (pymupdf.TEXTFLAGS_RAWDICT | pymupdf.TEXT_IGNORE_ACTUALTEXT) & ~pymupdf.TEXT_MEDIABOX_CLIP


@dataclass
class Char:
    c: str
    bbox: tuple
    size: float
    origin: tuple
    block: int
    visible: bool = True
    reason: str = ""
    font: str = ""
    upright: bool = True  # on a horizontal, left-to-right line


@dataclass
class PageResult:
    number: int
    text: str
    hidden: list = field(default_factory=list)       # (char, bbox, reason)
    other_only: list = field(default_factory=list)   # words another extractor reads but MuPDF does not
    blocks: list = field(default_factory=list)       # (block number, bbox, text) of the returned text, screen order
    glyphs: list = field(default_factory=list)       # every Char with its verdict, only when analyze(keep_glyphs=True)
    seconds: float = 0.0
    chars: int = 0


@dataclass
class Result:
    path: str
    sha256: str
    pages: list

    @property
    def hidden_count(self) -> int:
        return sum(len(p.hidden) for p in self.pages)

    @property
    def other_only_count(self) -> int:
        return sum(len(p.other_only) for p in self.pages)

    @property
    def flagged(self) -> bool:
        return self.hidden_count > 0 or self.other_only_count > 0

    def text(self) -> str:
        return "\n\n".join(f"[page {p.number}]\n{p.text}" for p in self.pages)


def _gray(page: pymupdf.Page) -> np.ndarray:
    pix = page.get_pixmap(dpi=DPI, colorspace=pymupdf.csGRAY, alpha=False)
    return np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width)


def _chars(page: pymupdf.Page) -> list[Char]:
    out = []
    raw = page.get_text("rawdict", flags=TEXT_FLAGS, sort=True)
    for bi, block in enumerate(raw["blocks"]):
        for line in block.get("lines", []):
            upright = abs(line["dir"][1]) <= 0.05 and line["dir"][0] > 0  # within about 3 degrees
            for span in line["spans"]:
                for ch in span["chars"]:
                    out.append(Char(ch["c"], tuple(ch["bbox"]), span["size"], tuple(ch["origin"]), bi,
                                    font=span["font"], upright=upright))
    return out


def _judge(chars: list[Char], changed: np.ndarray) -> None:
    scale = DPI / 72.0
    h, w = changed.shape
    prev, unit = None, []
    for ch in chars:
        x0, y0, x1, y1 = (v * scale for v in ch.bbox)
        rider = x1 - x0 == 0 and prev is not None and abs(prev.bbox[2] - ch.bbox[0]) < 0.01
        if ch.c.isspace() and not rider:
            continue  # a space between glyphs; a space inside one glyph's text ("f f i") is counted below
        if rider:
            # one glyph mapped to several characters (ligatures, multi-char ToUnicode)
            unit.append(ch)
            odd = [c for c in unit[1:] if c.c.isspace() or unicodedata.category(c.c)[0] == "C"]
            if odd:  # no ligature holds a space or a control/format character (" ", NBSP, tab, ZWSP)
                for c in unit:
                    c.visible, c.reason = False, "한 글자에 공백·제어 문자가 붙음"
            elif len(unit) <= MAX_GLYPH_CHARS:
                ch.visible, ch.reason = prev.visible, prev.reason
            else:  # more than a ligature: the whole glyph goes, not just the characters past the limit
                for c in unit:
                    c.visible, c.reason = False, "한 글자에 붙은 문자가 너무 많음"
            continue
        prev, unit = ch, [ch]
        if (y1 - y0) < MIN_HEIGHT_PX:
            ch.visible, ch.reason = False, "글자 크기 기준 미만"
            continue
        if (x1 - x0) < MIN_WIDTH_PX:
            ch.visible, ch.reason = False, "글자 폭 기준 미만"
            continue
        cx0, cy0 = max(0, int(x0)), max(0, int(y0))
        cx1, cy1 = min(w, int(np.ceil(x1))), min(h, int(np.ceil(y1)))
        if cx1 <= cx0 or cy1 <= cy0:
            ch.visible, ch.reason = False, "페이지 밖"
            continue
        if int(changed[cy0:cy1, cx0:cx1].sum()) < MIN_CHANGED_PX:
            ch.visible, ch.reason = False, "화면 변화 없음(가려짐·투명·배경색·대비 부족)"


def _glyph_ids(page: pymupdf.Page) -> dict[tuple, tuple]:
    """Baseline origin -> (font, glyph id): which drawn glyph a character is."""
    ids = {}
    for span in page.get_texttrace():
        for _, gid, origin, _ in span["chars"]:
            ids.setdefault((round(origin[0], 1), round(origin[1], 1)), (span["font"], gid))
    return ids


def _collect_shapes(page: pymupdf.Page, chars: list[Char], changed: np.ndarray, shapes: shape.Collector) -> None:
    """Check 2, first pass: hand the page's suspicious glyphs (shape.suspicious) to the collector.
    The glyph ids are read only on pages that can hold one: a glyph standing for several
    characters, or a Type3 font."""
    if not CHECK2:
        return
    units: list[list[Char] | None] = []
    for ch in chars:
        rider = units and units[-1] and ch.bbox[0] == ch.bbox[2] and abs(units[-1][0].bbox[2] - ch.bbox[0]) < 0.01
        if rider:
            units[-1].append(ch)  # extra characters of the same glyph, spaces too ("C A", "f i")
        elif ch.c.isspace():
            units.append(None)
        else:
            units.append([ch])
    units = [[c for c in u if c.visible] if u and u[0].visible and u[0].upright else None for u in units]
    type3 = shape.type3_names(page)
    if not any(u and len(u) > 1 for u in units) and not type3:
        return
    shapes.add(units, _glyph_ids(page), changed, type3)


def _rebuild(chars: list[Char]) -> tuple[str, list[tuple]]:
    """Rebuild text from visible glyphs in screen order: blocks as MuPDF sorts them,
    then lines by baseline and glyphs by x inside each block. Also returns each
    block (paragraph) with the box its visible glyphs cover, for the ledger."""
    blocks: dict[int, list[list[Char]]] = {}
    spaces: dict[int, list[Char]] = {}  # the PDF's own space glyphs, by block
    for ch in chars:
        if ch.c.isspace():
            spaces.setdefault(ch.block, []).append(ch)
    for ch in chars:
        if not ch.visible or ch.c.isspace():
            continue
        units = blocks.setdefault(ch.block, [])
        lead = units[-1][0] if units else None
        if lead is not None and ch.bbox[0] == ch.bbox[2] and abs(units[-1][-1].bbox[2] - ch.bbox[0]) < 0.01:
            units[-1].append(ch)  # extra characters of the same glyph stay with it
        else:
            units.append([ch])
    out_blocks = []
    for bi in sorted(blocks):
        glyphs = sorted(blocks[bi], key=lambda u: u[0].origin[1])
        lines: list[list[list[Char]]] = []
        for u in glyphs:
            g = u[0]
            if lines and abs(lines[-1][0][0].origin[1] - g.origin[1]) <= 0.5 * max(g.size, 1.0):
                lines[-1].append(u)
            else:
                lines.append([u])
        texts = []
        for line in lines:
            line.sort(key=lambda u: u[0].bbox[0])
            y, size = line[0][0].origin[1], max(line[0][0].size, 1.0)
            gaps = [(sp.bbox[0], sp.bbox[2]) for sp in spaces.get(bi, []) if abs(sp.origin[1] - y) <= 0.5 * size]
            s = "".join(c.c for c in line[0])
            for prev, u in zip(line, line[1:]):
                x0, x1 = prev[0].bbox[2], u[0].bbox[0]
                # a word space: a wide gap, or a narrower one that holds one of the PDF's space glyphs
                # (glyphs that touch stay together even with a space glyph between them)
                gap, size = x1 - x0, max(u[0].size, 1.0)
                spaced = gap > SPACE_GAP * size or (gap > 0.1 * size and any(a >= x0 - 0.5 and b <= x1 + 0.5 for a, b in gaps))
                s += (" " if spaced else "") + "".join(c.c for c in u)
            texts.append(s)
        boxes = [c.bbox for u in blocks[bi] for c in u]
        bbox = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
        out_blocks.append((bi, bbox, "\n".join(texts)))
    return "\n".join(t for _, _, t in out_blocks), out_blocks


def _norm(s: str) -> str:
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", s)).casefold()


def _other_only(reader: PdfReader | None, page_no: int, all_text: str) -> list[str]:
    try:
        other = reader.pages[page_no].extract_text() or ""
    except Exception:
        return []
    have = _norm(all_text)
    words = re.findall(r"\w{3,}", unicodedata.normalize("NFKC", other))
    return sorted({w for w in words if _norm(w) not in have})


def analyze(path: str, keep_glyphs: bool = False) -> Result:
    """Check a PDF. keep_glyphs keeps each character's verdict on the page result (tests)."""
    data = open(path, "rb").read()
    doc = pymupdf.open(stream=data, filetype="pdf")
    blank_doc = pymupdf.open(stream=data, filetype="pdf")
    try:
        reader = PdfReader(path)
    except Exception:
        reader = None
    staged, shapes = [], shape.Collector(DPI / 72.0)
    for i, page in enumerate(doc):  # check 1 per page; check 2 needs every page's glyphs first
        t0 = time.perf_counter()
        chars = _chars(page)
        orig = _gray(page)
        bpage = blank_doc[i]
        bpage.add_redact_annot(bpage.rect, fill=False)
        bpage.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE,
                               graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
                               text=pymupdf.PDF_REDACT_TEXT_REMOVE)
        changed = np.abs(orig.astype(np.int16) - _gray(bpage).astype(np.int16)) > DIFF_LEVEL
        _judge(chars, changed)
        _collect_shapes(page, chars, changed, shapes)
        staged.append((chars, time.perf_counter() - t0))
    t0 = time.perf_counter()
    shapes.judge()
    shape_share = (time.perf_counter() - t0) / max(1, len(staged))  # spread over the pages for the timing
    pages = []
    for i, (chars, seconds) in enumerate(staged):
        t0 = time.perf_counter()
        text, blocks = _rebuild(chars)
        pr = PageResult(number=i + 1, text=text, blocks=blocks, chars=sum(not c.c.isspace() for c in chars))
        pr.hidden = [(c.c, c.bbox, c.reason) for c in chars if not c.visible]
        pr.other_only = _other_only(reader, i, "".join(c.c for c in chars))
        if keep_glyphs:
            pr.glyphs = chars
        pr.seconds = seconds + shape_share + time.perf_counter() - t0
        pages.append(pr)
    return Result(path=path, sha256=hashlib.sha256(data).hexdigest(), pages=pages)
