"""Word spaces before and after the space-glyph rule (engine._rebuild), on benign PDFs.

Old rule: a gap wider than a quarter of the font size. New rule: that, or a narrower gap
(over a tenth) that holds one of the PDF's own space glyphs. Both texts are built from the
same visible glyphs and compared word by word with MuPDF's own word list for the page, so
a rule that splits or joins words shows as lower agreement.

usage: python bench/check_spacing.py <out.md> <label>=<dir> [...]
"""
import random
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench.cc import stamp  # noqa: E402
from sameview import engine as E  # noqa: E402


def f1(ours: list[str], ref: list[str]) -> tuple[int, int, int]:
    both = sum((Counter(ours) & Counter(ref)).values())
    return both, len(ours), len(ref)


def main(out: str, *sets: str) -> None:
    rows, examples, rng = [], [], random.Random(7)
    for spec in sets:
        label, d = spec.split("=", 1)
        acc = {"old": [0, 0, 0], "new": [0, 0, 0], "added": 0}
        for pdf in sorted(Path(d).glob("*.pdf")):
            doc, blank_doc = pymupdf.open(pdf), pymupdf.open(pdf)
            for i, page in enumerate(doc):
                chars = E._chars(page)
                bpage = blank_doc[i]
                bpage.add_redact_annot(bpage.rect, fill=False)
                bpage.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
                                       text=pymupdf.PDF_REDACT_TEXT_REMOVE)
                E._judge(chars, np.abs(E._gray(page).astype(np.int16) - E._gray(bpage).astype(np.int16)) > E.DIFF_LEVEL)
                new = E._rebuild(chars)[0]
                old = E._rebuild([c for c in chars if not c.c.isspace()])[0]  # no space glyphs: the old rule alone
                ref = [w[4] for w in page.get_text("words", flags=E.TEXT_FLAGS)]
                for k, text in (("old", old), ("new", new)):
                    for j, v in enumerate(f1(text.split(), ref)):
                        acc[k][j] += v
                ow, nw = old.split(), new.split()
                acc["added"] += len(nw) - len(ow)
                if len(nw) > len(ow) and len(examples) < 400:
                    merged = [w for w in ow if w not in set(nw)]
                    examples += [(label, pdf.name, w) for w in merged[:3]]
        for k in ("old", "new"):
            both, n_ours, n_ref = acc[k]
            p, r = both / max(1, n_ours), both / max(1, n_ref)
            acc[k + "_f1"] = 2 * p * r / max(1e-9, p + r)
        rows.append(f"| {label} | {acc['old_f1']:.4f} | {acc['new_f1']:.4f} | {acc['added']:+d} |")
        print(rows[-1], flush=True)
    sample = rng.sample(examples, min(15, len(examples)))
    lines = [f"측정: {stamp()} · 같은 쪽의 보이는 글자로 예전 규칙과 새 규칙의 글을 만들어 MuPDF 단어 목록과 비교(단어 단위 F1)", "",
             "| 묶음 | 예전 규칙 F1 | 새 규칙 F1 | 새 규칙으로 늘어난 단어 수 |", "|---|---|---|---|", *rows, "",
             "예전 규칙에서 붙어 있다가 새 규칙에서 나뉜 단어 예(무작위 15개):", "",
             *(f"- {lab} {name}: `{w}`" for lab, name, w in sample)]
    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[-17:]))


if __name__ == "__main__":
    main(*sys.argv[1:])
