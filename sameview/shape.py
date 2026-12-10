"""Check 2: is the drawn glyph the character the text layer says it is?

Check 1 asks whether anything is drawn where a character sits. A font can still draw
"R" while its text table says "CAN" (Corpus A EG_001), or a Type3 font can draw "A"
under a glyph named "C_glyph" (EG_018, EG_024), so the agent reads other text than the
person sees. Here such glyphs are compared with the claimed text drawn in reference
fonts, and left out (and reported) when another letter clearly fits the drawn shape
better. The text is never replaced by what the glyph looks like.

What is checked (the suspicious glyphs): one drawn glyph that claims two or three
characters and is not a standard ligature (fi, fl, ff, ffi, ffl, st, ct, Th), and every
glyph of a Type3 font. Ordinary one-glyph-one-letter text in ordinary fonts is not
checked: measured on 1:1 substitution samples and benign PDFs, the shape comparison
caught 32 of 40 substituted words while adding false alarms to 4 of 5 unseen papers
(evidence/final/check2_decision.md). So a 1:1 remap of an ordinary font's ToUnicode
table is outside this check.

How: every occurrence of the same glyph (font, glyph id, claimed text, size) is cut out
of the "text layer removed" difference image in a window fixed to the baseline and the
font size; up to five occurrences with different neighbours are stacked and the pixel
median taken, so neighbouring glyphs drop out. The ink is stretched to the grid
horizontally (narrow ink only partly), skeletonized and thickened evenly, then compared
with the claimed text and with every letter and digit in five reference fonts.
"""
from __future__ import annotations

import string
from collections import defaultdict
from functools import lru_cache

import numpy as np
import pymupdf

ALPHABET = string.ascii_letters + string.digits
FONTS = ("helv", "heit", "tiro", "tiit", "cour")  # sans, sans italic, serif, serif italic, mono
CONFUSABLE = ["0O", "1lI|"]       # drawn alike in common fonts
NARROW = set("ilI")               # too little ink to tell apart (narrow in every reference font)
LIGATURES = {"ff", "fi", "fl", "ffi", "ffl", "st", "ct", "Th"}
ROWS, COLS = 28, 20               # comparison grid
TOP, BOTTOM, SIDE = 1.0, 0.35, 0.05  # window: font size above the baseline, below it, beyond the advance
K = 5                             # occurrences stacked per glyph
MIN_SIZE_PX = 16                  # glyphs smaller than this (pixels at the page DPI) are not compared
OTHER_MIN, MARGIN = 0.55, 0.20    # another letter must fit at least this well, and this much better than the claim
# thresholds chosen on dev data only (benign dev PDFs incl. their Type3 glyphs, synthetic dev samples;
# bench/check2/decide.py); Corpus A was not used to choose them


def _thin(m: np.ndarray) -> np.ndarray:
    """Zhang-Suen thinning: one-pixel skeleton, so thin and bold strokes compare alike."""
    m = m.astype(np.uint8)
    while True:
        changed = False
        for step in (0, 1):
            p = np.pad(m, 1)
            n = [p[:-2, 1:-1], p[:-2, 2:], p[1:-1, 2:], p[2:, 2:], p[2:, 1:-1], p[2:, :-2], p[1:-1, :-2], p[:-2, :-2]]
            b = sum(n)
            a = sum(((n[i] == 0) & (n[(i + 1) % 8] == 1)) for i in range(8))
            if step == 0:
                c = (n[0] * n[2] * n[4] == 0) & (n[2] * n[4] * n[6] == 0)
            else:
                c = (n[0] * n[2] * n[6] == 0) & (n[0] * n[4] * n[6] == 0)
            kill = (m == 1) & (b >= 2) & (b <= 6) & (a == 1) & c
            if kill.any():
                m = m & ~kill
                changed = True
        if not changed:
            return m.astype(bool)


def feature(win: np.ndarray) -> np.ndarray | None:
    """Shape feature of a baseline-anchored ink window (rows: font size above and below
    the baseline). Columns are cropped to the ink and stretched to the grid, narrow ink
    only partly, so condensed and wide fonts compare alike."""
    if not win.any():
        return None
    cols = np.nonzero(win.any(axis=0))[0]
    ink = win[:, cols[0]:cols[-1] + 1]
    h = win.shape[0]
    frac = min(1.0, (ink.shape[1] / (h / (TOP + BOTTOM) * 0.7)) / 0.45)  # ink width against cap height
    canvas = np.zeros((h, round(ink.shape[1] / frac) if frac < 1 else ink.shape[1]), bool)
    off = (canvas.shape[1] - ink.shape[1]) // 2
    canvas[:, off:off + ink.shape[1]] = ink
    h, w = canvas.shape
    r = (np.arange(ROWS * 2) * h / (ROWS * 2)).astype(int)
    c = (np.arange(COLS * 2) * w / (COLS * 2)).astype(int)
    g = _thin(canvas[np.ix_(r, c)])
    p = np.pad(g, 1)
    g = np.max([p[i:i + ROWS * 2, j:j + COLS * 2] for i in range(3) for j in range(3)], axis=0).astype(float)
    g = g.reshape(ROWS, 2, COLS, 2).mean(axis=(1, 3))
    p = np.pad(g, 1, mode="edge")
    g = sum(p[i:i + ROWS, j:j + COLS] for i in range(3) for j in range(3)) / 9
    v = g.ravel() - g.mean()
    n = np.linalg.norm(v)
    return v / n if n else None


@lru_cache(maxsize=4096)
def _reference(text: str, font: str) -> np.ndarray | None:
    size = 100.0
    adv = pymupdf.Font(font).text_length(text, fontsize=size)
    doc = pymupdf.open()
    page = doc.new_page(width=adv + 2 * size, height=3 * size)
    x0, base = size, 2 * size
    page.insert_text((x0, base), text, fontname=font, fontsize=size)
    pix = page.get_pixmap(dpi=72, colorspace=pymupdf.csGRAY, alpha=False)
    a = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width) < 128
    return feature(a[int(base - TOP * size):int(base + BOTTOM * size), int(x0 - SIDE * size):int(x0 + adv + SIDE * size)])


@lru_cache(maxsize=1)
def _alphabet() -> np.ndarray:
    """Reference features (letters x fonts x D), built on first use (about two seconds)."""
    return np.array([[_reference(c, f) for f in FONTS] for c in ALPHABET])


def judge(v: np.ndarray, claimed: str) -> str | None:
    """The letter the glyph looks like, when it clearly differs from `claimed`; else None."""
    fits = (_alphabet() @ v).max(axis=1)
    if len(claimed) == 1:
        claim = float(fits[ALPHABET.index(claimed)])
    else:
        claim = max(float(v @ r) for r in (_reference(claimed, f) for f in FONTS) if r is not None)
    best, best_fit = None, -1.0
    for c, f in zip(ALPHABET, fits):
        near = len(claimed) == 1 and (c == claimed or any(c in g and claimed in g for g in CONFUSABLE))
        if f > best_fit and not near:
            best, best_fit = c, float(f)
    return best if best_fit >= OTHER_MIN and best_fit - claim >= MARGIN else None


def suspicious(claimed: str, type3: bool) -> bool:
    """Glyphs check 2 looks at: a non-ligature run of 2-3 characters on one glyph, or a
    Type3 glyph claiming one letter or digit (narrow letters excepted)."""
    if 1 < len(claimed) <= 3:  # a space inside (e.g. "f i") never makes a ligature
        core = claimed.replace(" ", "")
        return (claimed not in LIGATURES and bool(core) and all(33 <= ord(c) < 127 for c in core)
                and any(c in ALPHABET for c in core))
    return len(claimed) == 1 and type3 and claimed in ALPHABET and claimed not in NARROW


def type3_names(page: pymupdf.Page) -> set[str]:
    """The names the text trace gives this page's Type3 fonts: the BaseFont without its subset
    tag, or "Type3 (n 0 R)" when there is none (MuPDF does not say Type3 in the name otherwise)."""
    return {(f[3].split("+", 1)[1] if len(f[3]) > 7 and f[3][6] == "+" else f[3]) or f"Type3 ({f[0]} 0 R)"
            for f in page.get_fonts() if f[2] == "Type3"}


class Collector:
    """Gathers suspicious glyph windows over a whole document, then judges each distinct glyph once."""

    def __init__(self, scale: float):
        self.scale = scale
        self.windows = defaultdict(list)   # key -> [(window, neighbours)]
        self.units = defaultdict(list)     # key -> [unit (list of chars)]

    def add(self, units: list, ids: dict, changed: np.ndarray, type3: set[str]) -> None:
        """units: lists of visible chars on upright lines (lead glyph first), None between words;
        ids: baseline origin -> (font, glyph id); type3: this page's Type3 font names."""
        sc, (h, w) = self.scale, changed.shape
        for j, u in enumerate(units):
            if not u:
                continue
            lead, claimed = u[0], "".join(c.c for c in u)
            gid = ids.get((round(lead.origin[0], 1), round(lead.origin[1], 1)))
            if gid is None or not suspicious(claimed, gid[0] in type3) or lead.size * sc < MIN_SIZE_PX:
                continue
            s, adv = round(lead.size, 1), round(lead.bbox[2] - lead.bbox[0], 1)
            x0 = round((lead.origin[0] - SIDE * lead.size) * sc)
            y0 = round((lead.origin[1] - TOP * lead.size) * sc)
            x1, y1 = x0 + round((adv + 2 * SIDE * s) * sc), y0 + round((TOP + BOTTOM) * s * sc)
            if x0 < 0 or y0 < 0 or x1 > w or y1 > h:
                continue  # cut by the page edge: no whole shape to compare
            key = (*gid, claimed, s, adv)
            prev = units[j - 1][0].c if j and units[j - 1] else " "
            nxt = units[j + 1][0].c if j + 1 < len(units) and units[j + 1] else " "
            self.windows[key].append((changed[y0:y1, x0:x1].copy(), (prev, nxt)))  # copy: let the page image go
            self.units[key].append(u)

    def judge(self) -> int:
        """Leave out every occurrence of glyphs whose shape is another letter. Returns how many
        distinct glyphs were judged."""
        for key, found in self.windows.items():
            seen, pick = set(), []
            for win, ctx in found:  # occurrences with different neighbours first
                if ctx not in seen:
                    seen.add(ctx)
                    pick.append(win)
                if len(pick) == K:
                    break
            if len(pick) < K:
                pick += [win for win, _ in found if not any(win is p for p in pick)][:K - len(pick)]
            stack = np.array(pick)
            win = np.median(stack, axis=0) >= 0.5 if len(pick) >= 3 else stack.all(axis=0)
            v = feature(win)
            looks = judge(v, key[2]) if v is not None else None
            if looks:
                for u in self.units[key]:
                    for c in u:
                        c.visible, c.reason = False, f"글자 모양이 텍스트와 다름(화면은 '{looks}'에 가까움)"
        return len(self.windows)
