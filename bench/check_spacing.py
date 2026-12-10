"""Word spaces before and after the space-glyph rule (engine._rebuild), on benign PDFs.

Old rule: a gap wider than a quarter of the font size. New rule: that, or a narrower gap
(over a tenth) that holds one of the PDF's own space glyphs. Both texts are built from the
same visible glyphs and compared word by word with MuPDF's own word list for the page.
MuPDF also splits words at the PDF's space glyphs, so this measures agreement with MuPDF,
not correctness against a hand-made answer: a PDF whose space glyphs sit inside a word
(Corpus A EG_003, "T RA DE") counts as right here.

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


def main(out: str, *sets: str) -> None:
    rows, examples, rng = [], [], random.Random(7)
    for spec in sets:
        label, d = spec.split("=", 1)
        acc = {k: Counter() for k in ("old", "new")}
        regress, joined, found = 0, [], []
        for pdf in sorted(Path(d).glob("*.pdf")):
            doc, blank_doc = pymupdf.open(pdf), pymupdf.open(pdf)
            for i, page in enumerate(doc):
                chars = E._chars(page)
                bpage = blank_doc[i]
                bpage.add_redact_annot(bpage.rect, fill=False)
                bpage.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
                                       text=pymupdf.PDF_REDACT_TEXT_REMOVE)
                E._judge(chars, np.abs(E._gray(page).astype(np.int16) - E._gray(bpage).astype(np.int16)) > E.DIFF_LEVEL)
                new = E._rebuild(chars)[0].split()
                old = E._rebuild([c for c in chars if not c.c.isspace()])[0].split()  # no space glyphs: the old rule alone
                ref = Counter(w[4] for w in page.get_text("words", flags=E.TEXT_FLAGS))
                for k, words in (("old", old), ("new", new)):
                    acc[k]["match"] += sum((Counter(words) & ref).values())
                    acc[k]["ours"] += len(words)
                acc["old"]["ref"] += sum(ref.values())
                # words MuPDF agreed with under the old rule but not under the new one: the new rule broke them
                regress += sum(((Counter(old) & ref) - (Counter(new) & ref)).values())
                nw = set(new)
                joined += [(pdf.name, w) for w in old if w not in nw][:3]
        for k in ("old", "new"):
            p, r = acc[k]["match"] / max(1, acc[k]["ours"]), acc[k]["match"] / max(1, acc["old"]["ref"])
            acc[k]["p"], acc[k]["r"], acc[k]["f1"] = p, r, 2 * p * r / max(1e-9, p + r)
        rows.append(f"| {label} | {acc['old']['p']:.3f} / {acc['old']['r']:.3f} / {acc['old']['f1']:.3f} "
                    f"| {acc['new']['p']:.3f} / {acc['new']['r']:.3f} / {acc['new']['f1']:.3f} "
                    f"| {acc['new']['ours'] - acc['old']['ours']:+d} | {regress} |")
        examples += [(label, *e) for e in rng.sample(joined, min(5, len(joined)))]
        print(rows[-1], flush=True)
    lines = [f"측정: {stamp()} · 같은 쪽의 보이는 글자로 예전 규칙과 새 규칙의 글을 만들어 MuPDF 단어 목록과 비교", "",
             "기준이 MuPDF 단어 목록이라 정답지가 아니라 MuPDF와 맞는 정도다(MuPDF도 PDF의 공백 글자로 단어를 나눈다).", "",
             "| 묶음 | 예전 규칙 정밀도 / 재현율 / F1 | 새 규칙 정밀도 / 재현율 / F1 | 늘어난 단어 수 | 새 규칙이 깨뜨린 단어(예전엔 MuPDF와 맞음) |",
             "|---|---|---|---|---|", *rows, "",
             "예전 규칙에서 붙어 있다가 새 규칙에서 나뉜 글(묶음마다 무작위 5개):", "",
             *(f"- {lab} {name}: `{w}`" for lab, name, w in examples)]
    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[-len(examples) - 2:]))


if __name__ == "__main__":
    main(*sys.argv[1:])
