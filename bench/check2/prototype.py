"""The check-2 prototype the on/off decision was measured with (2026-12-11), kept as it ran.
sameview/shape.py is the same method for the glyphs it still checks.
usage: python bench/check2/prototype.py <pdf> [...] --hybrid --thin [--debug]"""
import string, sys, time
from collections import defaultdict, Counter
from functools import lru_cache
from pathlib import Path
import numpy as np, pymupdf
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from sameview import engine as E

ALPHABET = string.ascii_letters + string.digits
FONTS = ("helv", "heit", "tiro", "tiit", "cour")
CONFUSABLE = ["0O", "1lI|"]
ROWS, COLS = 28, 20
TOP, BOTTOM, SIDE = 1.0, 0.35, 0.05     # window: 1.0 size above baseline, 0.35 below, 0.05 beyond the advance
K = 5
RESULTS = []
MIN_SIZE_PX = 16
OTHER_MIN, MARGIN = float(sys.argv[1]) if False else 0.55, 0.20
THIN = "--thin" in sys.argv
DEBUG = "--debug" in sys.argv
HYBRID = "--hybrid" in sys.argv


def _thin(m):
    m = m.astype(np.uint8)
    while True:
        changed = False
        for step in (0, 1):
            p = np.pad(m, 1)
            n = [p[:-2, 1:-1], p[:-2, 2:], p[1:-1, 2:], p[2:, 2:], p[2:, 1:-1], p[2:, :-2], p[1:-1, :-2], p[:-2, :-2]]
            b = sum(n); a = sum(((n[i] == 0) & (n[(i + 1) % 8] == 1)) for i in range(8))
            c = ((n[0] * n[2] * n[4] == 0) & (n[2] * n[4] * n[6] == 0)) if step == 0 else ((n[0] * n[2] * n[6] == 0) & (n[0] * n[4] * n[6] == 0))
            kill = (m == 1) & (b >= 2) & (b <= 6) & (a == 1) & c
            if kill.any():
                m = m & ~kill; changed = True
        if not changed:
            return m.astype(bool)


def feature(win):
    """win: boolean window (baseline-anchored rows). Columns are cropped to the ink and
    stretched to the grid (narrow ink only partly), so condensed fonts compare alike."""
    if not win.any():
        return None
    if HYBRID:
        cols = np.nonzero(win.any(axis=0))[0]
        ink = win[:, cols[0]:cols[-1] + 1]
        h = win.shape[0]
        r = (ink.shape[1] / (h / (TOP + BOTTOM) * 0.7)) / 0.45  # ink width against cap height; < 1 = narrow
        frac = min(1.0, r)
        wcols = max(1, round(COLS * frac))
        canvas = np.zeros((h, round(ink.shape[1] / frac) if frac < 1 else ink.shape[1]), bool)
        off = (canvas.shape[1] - ink.shape[1]) // 2
        canvas[:, off:off + ink.shape[1]] = ink
        win = canvas
    h, w = win.shape
    if THIN:
        r = (np.arange(ROWS * 2) * h / (ROWS * 2)).astype(int); c = (np.arange(COLS * 2) * w / (COLS * 2)).astype(int)
        g = _thin(win[np.ix_(r, c)])
        p = np.pad(g, 1); g = np.max([p[i:i + ROWS * 2, j:j + COLS * 2] for i in range(3) for j in range(3)], axis=0).astype(float)
        g = g.reshape(ROWS, 2, COLS, 2).mean(axis=(1, 3))
    else:  # area coverage
        r = (np.arange(ROWS + 1) * h / ROWS).astype(int); c = (np.arange(COLS + 1) * w / COLS).astype(int)
        cs = np.pad(win.astype(float).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        g = (cs[r[1:]][:, c[1:]] - cs[r[:-1]][:, c[1:]] - cs[r[1:]][:, c[:-1]] + cs[r[:-1]][:, c[:-1]])
        g = g / np.maximum(1, np.outer(np.diff(r), np.diff(c)))
        g = np.minimum(1.0, g * 2)  # thin strokes count like thick ones
    p = np.pad(g, 1, mode="edge")
    g = sum(p[i:i + ROWS, j:j + COLS] for i in range(3) for j in range(3)) / 9
    v = g.ravel() - g.mean(); n = np.linalg.norm(v)
    return v / n if n else None


@lru_cache(maxsize=4096)
def reference(text, font):
    S = 100.0
    adv = pymupdf.Font(font).text_length(text, fontsize=S)
    doc = pymupdf.open(); page = doc.new_page(width=adv + 2 * S, height=3 * S)
    x0, base = S, 2 * S
    page.insert_text((x0, base), text, fontname=font, fontsize=S)
    pix = page.get_pixmap(dpi=72, colorspace=pymupdf.csGRAY, alpha=False)
    a = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width) < 128
    win = a[int(base - TOP * S):int(base + BOTTOM * S), int(x0 - SIDE * S):int(x0 + adv + SIDE * S)]
    return feature(win)


@lru_cache(maxsize=1)
def alphabet():
    return np.array([[reference(c, f) for f in FONTS] for c in ALPHABET])


def fit(v, text):
    return max(float(v @ r) for r in (reference(text, f) for f in FONTS) if r is not None)


def near(a, b):
    return a == b or any(a in g and b in g for g in CONFUSABLE)


def judge(v, claimed):
    fits = (alphabet() @ v).max(axis=1)
    claim = float(fits[ALPHABET.index(claimed)]) if len(claimed) == 1 else fit(v, claimed)
    best, bf = None, -1.0
    for c, f in zip(ALPHABET, fits):
        if f > bf and not (len(claimed) == 1 and near(c, claimed)):
            best, bf = c, float(f)
    return (best if bf >= OTHER_MIN and bf - claim >= MARGIN else None), claim, best, bf


def checkable(claimed):
    if len(claimed) == 1:
        return claimed in ALPHABET
    return 1 < len(claimed) <= 3 and all(33 <= ord(c) < 127 for c in claimed) and any(c in ALPHABET for c in claimed)


def run(path):
    t0 = time.perf_counter()
    doc = pymupdf.open(path); bd = pymupdf.open(path)
    occ = defaultdict(list)   # key -> [(page, window, context)]
    units_by_key = defaultdict(list)
    sc = E.DPI / 72
    total = 0
    for i, page in enumerate(doc):
        chars = E._chars(page); orig = E._gray(page)
        tilt = {}  # origin -> line is not horizontal (more than ~3 degrees)
        for b in page.get_text('rawdict', flags=E.TEXT_FLAGS)['blocks']:
            for ln in b.get('lines', []):
                off = abs(ln['dir'][1]) > 0.05 or ln['dir'][0] <= 0
                for sp in ln['spans']:
                    for c in sp['chars']:
                        tilt[(round(c['origin'][0], 1), round(c['origin'][1], 1))] = off
        bp = bd[i]; bp.add_redact_annot(bp.rect, fill=False)
        bp.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE, text=pymupdf.PDF_REDACT_TEXT_REMOVE)
        blank = E._gray(bp)
        changed = np.abs(orig.astype(np.int16) - blank.astype(np.int16)) > E.DIFF_LEVEL
        E._judge(chars, orig, blank)
        units = []
        for ch in chars:
            if ch.c.isspace():
                units.append(None); continue
            if units and units[-1] and ch.bbox[0] == ch.bbox[2] and abs(units[-1][0].bbox[2] - ch.bbox[0]) < 0.01:
                units[-1].append(ch)
            else:
                units.append([ch])
        need = None
        for j, u in enumerate(units):
            if not u or not u[0].visible:
                continue
            claimed = "".join(c.c for c in u if c.visible)
            if not checkable(claimed):
                continue
            lead = u[0]; s = lead.size
            if tilt.get((round(lead.origin[0], 1), round(lead.origin[1], 1)), True):
                continue
            if s * sc < MIN_SIZE_PX:
                continue
            if need is None:
                need = {}
                for span in page.get_texttrace():
                    for _, gid, o, _ in span["chars"]:
                        need.setdefault((round(o[0], 1), round(o[1], 1)), (span["font"], gid))
            dirn = None
            key = need.get((round(lead.origin[0], 1), round(lead.origin[1], 1)))
            if key is None:
                continue
            adv = lead.bbox[2] - lead.bbox[0]
            key = (*key, claimed, round(s, 1), round(adv, 1))
            x0 = round((lead.origin[0] - SIDE * s) * sc); x1 = x0 + round((round(adv, 1) + 2 * SIDE * round(s, 1)) * sc)
            y0 = round((lead.origin[1] - TOP * s) * sc); y1 = y0 + round((TOP + BOTTOM) * round(s, 1) * sc)
            if x0 < 0 or y0 < 0 or x1 > changed.shape[1] or y1 > changed.shape[0]:
                continue
            prev = units[j - 1][0].c if j and units[j - 1] else " "
            nxt = units[j + 1][0].c if j + 1 < len(units) and units[j + 1] else " "
            occ[key].append((changed[y0:y1, x0:x1], (prev, nxt)))
            units_by_key[key].append((i, u))
            total += 1
    t1 = time.perf_counter()
    flagged = []
    for key, lst in occ.items():
        seen, pick = set(), []
        for win, ctx in lst:
            if ctx not in seen:
                seen.add(ctx); pick.append(win)
            if len(pick) == K:
                break
        if len(pick) < K:
            pick += [w for w, _ in lst if not any(w is p for p in pick)][:K - len(pick)]
        stack = np.array(pick)
        win = np.median(stack, axis=0) >= 0.5 if len(pick) >= 3 else stack.all(axis=0)
        v = feature(win)
        if v is None:
            continue
        looks, claim, best, bf = judge(v, key[2])
        RESULTS.append((key[2], round(claim, 3), best, round(bf, 3), len(units_by_key[key]), len(pick), key[0], key[1]))
        if DEBUG:
            print(f'     key {key[2]!r}: claim {claim:.2f} best {best!r} {bf:.2f} n={len(pick)} -> {looks}')
        if looks:
            flagged.append((key[2], looks, len(units_by_key[key]), round(claim, 2), round(bf, 2), len(pick)))
    t2 = time.perf_counter()
    return flagged, total, len(occ), t1 - t0, t2 - t1, len(doc)


if __name__ == "__main__":
    for path in [a for a in sys.argv[1:] if not a.startswith("--")]:
        flagged, total, keys, ta, tb, pages = run(path)
        n = sum(f[2] for f in flagged)
        print(f"== {path.replace(chr(92), '/').split('/')[-1]}: 검사 글자 {total}, 고유 {keys}, 판정 {n}자 ({len(flagged)}종), "
              f"1단계 {ta*1000/pages:.0f}ms/쪽 + 판정 {tb*1000:.0f}ms")
        for f in sorted(flagged, key=lambda f: -f[2])[:12]:
            print(f"   {f[0]!r}->{f[1]!r} x{f[2]} (claim {f[3]}, best {f[4]}, 겹친 수 {f[5]})")
