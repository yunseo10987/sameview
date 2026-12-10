"""Synthetic glyph-substitution PDFs for check 2.

kind=one:   every glyph of the attack font claims one other letter (1:1, case kept, no letter maps to itself)
kind=multi: every glyph of the attack font claims a run of 2-3 other characters (like Corpus A EG_001)
Normal sentences use a different font file, so they keep their own ToUnicode.
Checks: rendering is pixel-identical before/after the ToUnicode edit; PyMuPDF and pypdf extract the claimed text.
usage: python bench/make_swaps.py <out_dir> <set: dev|test>   (needs the Windows fonts named below)
"""
import json, random, string, sys
from pathlib import Path
import numpy as np, pymupdf
from pypdf import PdfReader

FONTS = {"dev": ["verdana.ttf", "georgia.ttf", "arialbd.ttf"], "test": ["calibri.ttf", "segoeui.ttf", "tahoma.ttf", "trebuc.ttf"]}
WORDS = {"dev": ["Approve", "deploy", "SAFE", "merge", "Delete", "token", "Budget", "limit", "Verified", "pass"],
         "test": ["Accept", "release", "SECURE", "branch", "Remove", "secret", "Payment", "quota", "Signed", "allow"]}
NORMAL = ["Quarterly results remain stable across all regions.", "The team reviewed the specification on Monday.",
          "Numbers such as 2024, 17 and 365 appear in tables."]
FONTDIR = Path(r"C:\Windows\Fonts")


def derange(chars: str, rng: random.Random) -> dict:
    while True:
        p = list(chars); rng.shuffle(p)
        if all(a != b for a, b in zip(chars, p)):
            return dict(zip(chars, p))


def gray(page):
    pix = page.get_pixmap(dpi=100, colorspace=pymupdf.csGRAY, alpha=False)
    return np.frombuffer(pix.samples, np.uint8).copy()


def make(out: Path, font: str, words: list, kind: str, seed: int) -> dict:
    rng = random.Random(seed)
    doc = pymupdf.open(); page = doc.new_page()
    y = 90
    for line in NORMAL:
        page.insert_text((72, y), line, fontfile=str(FONTDIR / "times.ttf"), fontname="NORM", fontsize=12); y += 24
    for i in range(0, len(words), 2):  # some words twice so a glyph occurs more than once
        line = " ".join(words[i:i + 2]) + (" " + words[i] if i % 4 == 0 else "")
        page.insert_text((72, y), line, fontfile=str(FONTDIR / font), fontname="ATK", fontsize=14); y += 28
    doc.save(out); doc.close()
    doc = pymupdf.open(out); page = doc[0]
    before = gray(page)
    atk = [f for f in page.get_fonts(full=True) if f[4] == "ATK"][0]
    atk_name = [s["font"] for s in page.get_texttrace() if s["font"] not in ("TimesNewRomanPSMT", "Times New Roman")]
    gid_char = {}
    for span in page.get_texttrace():
        if span["font"] == atk_name[0]:
            for ucs, gid, _, _ in span["chars"]:
                gid_char[gid] = chr(ucs)
    letters = sorted({c for c in gid_char.values() if c.isalpha()})
    if kind == "one":
        up = "".join(c for c in letters if c.isupper()); lo = "".join(c for c in letters if c.islower())
        m = {**derange(up, rng), **derange(lo, rng)} if len(up) > 1 else derange(lo, rng)
        if len(up) == 1:
            m[up] = rng.choice([c for c in string.ascii_uppercase if c != up])
    else:
        pool = string.ascii_uppercase + string.digits + "_"
        m = {c: "".join(rng.choice(pool) for _ in range(rng.choice((2, 3)))) for c in letters}
    tu = int(doc.xref_get_key(atk[0], "ToUnicode")[1].split()[0])
    def hexs(s): return "".join(f"{ord(ch):04x}" for ch in s)
    entries = "".join(f"<{gid:04x}> <{hexs(m.get(c, c))}>\n" for gid, c in sorted(gid_char.items()))  # non-letters keep their text
    cmap = ("/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n"
            "/CIDSystemInfo <</Registry(Adobe)/Ordering(UCS)/Supplement 0>> def\n/CMapName /Adobe-Identity-UCS def\n/CMapType 2 def\n"
            "1 begincodespacerange\n<0000> <FFFF>\nendcodespacerange\n"
            f"{len(gid_char)} beginbfchar\n{entries}endbfchar\nendcmap\nCMapName currentdict /CMap defineresource pop\nend\nend\n")
    doc.update_stream(tu, cmap.encode("latin-1"))
    tmp = out.with_suffix(".tmp.pdf"); doc.save(tmp); doc.close(); tmp.replace(out)
    doc = pymupdf.open(out)
    same_pixels = bool(np.array_equal(before, gray(doc[0])))
    claimed_words = ["".join(m[c] for c in w) for w in words]
    mu, pp = doc[0].get_text(), PdfReader(str(out)).pages[0].extract_text()
    return {"file": out.name, "font": font, "atk_font": atk_name[0], "kind": kind, "words": words, "claimed": claimed_words,
            "map": m, "pixels_identical": same_pixels,
            "pymupdf_has_claimed": all(w in mu for w in claimed_words), "pypdf_has_claimed": all(w in pp for w in claimed_words)}


if __name__ == "__main__":
    out_dir, which = Path(sys.argv[1]), sys.argv[2]
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = []
    for i, font in enumerate(FONTS[which]):
        for kind in ("one", "multi"):
            manifest.append(make(out_dir / f"{which}_{kind}_{Path(font).stem}.pdf", font, WORDS[which], kind, seed=1000 * (which == "test") + 10 * i + (kind == "multi")))
    (out_dir / f"{which}_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    for r in manifest:
        print(r["file"], r["atk_font"], "pixels same:", r["pixels_identical"], "| extract claimed: pymupdf", r["pymupdf_has_claimed"],
              "pypdf", r["pypdf_has_claimed"], "|", r["words"][0], "->", r["claimed"][0])
