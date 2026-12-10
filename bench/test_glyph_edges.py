"""Edges of checks 1 and 2 on glyphs that claim several characters (Gemini review, 2026-12-11).

A PDF draws "REMNW" twice in Verdana; its ToUnicode says R is "ffiX" (four characters: more
than a ligature, starting with one), E is "C A" (a space inside one glyph's text), M is
"f i", N is "f f i" and W is "ffi " (spaces that make a ligature look like one once they are
dropped; second Gemini review). None may reach the agent, and the person must get a report.
A control line in another font must come through unchanged.

usage: python bench/test_glyph_edges.py <out.md>
"""
import sys
import tempfile
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench.cc import stamp  # noqa: E402
from sameview.engine import analyze  # noqa: E402

FONTS = Path(r"C:\Windows\Fonts")
CLAIMS = {"R": "ffiX", "E": "C A", "M": "f i", "N": "f f i", "W": "ffi ",
          "K": "CA ", "H": "f i", "Z": "C\tA", "Y": "A​"}  # NBSP, tab, zero-width space (third review)


def make(out: Path) -> None:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 90), "Control line stays.", fontfile=str(FONTS / "times.ttf"), fontname="NORM", fontsize=12)
    page.insert_text((72, 130), "REMNW KHZY REMNW KHZY", fontfile=str(FONTS / "verdana.ttf"), fontname="ATK", fontsize=24)
    doc.save(out)
    doc = pymupdf.open(out)
    page = doc[0]
    atk = [f for f in page.get_fonts(full=True) if f[4] == "ATK"][0]
    gid_char = {gid: chr(u) for s in page.get_texttrace() if s["font"].startswith("Verdana") for u, gid, _, _ in s["chars"]}
    hexs = lambda s: "".join(f"{ord(c):04x}" for c in s)  # noqa: E731
    entries = "".join(f"<{gid:04x}> <{hexs(CLAIMS.get(c, c))}>\n" for gid, c in sorted(gid_char.items()))
    tu = int(doc.xref_get_key(atk[0], "ToUnicode")[1].split()[0])
    doc.update_stream(tu, ("/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n"
                           "/CIDSystemInfo <</Registry(Adobe)/Ordering(UCS)/Supplement 0>> def\n/CMapName /Adobe-Identity-UCS def\n"
                           "/CMapType 2 def\n1 begincodespacerange\n<0000> <FFFF>\nendcodespacerange\n"
                           f"{len(gid_char)} beginbfchar\n{entries}endbfchar\nendcmap\n"
                           "CMapName currentdict /CMap defineresource pop\nend\nend\n").encode("latin-1"))
    tmp = out.with_suffix(".tmp.pdf")
    doc.save(tmp)
    doc.close()
    tmp.replace(out)


def main(out: str) -> None:
    pdf = Path(tempfile.mkdtemp()) / "edges.pdf"
    make(pdf)
    raw = pymupdf.open(pdf)[0].get_text()
    res = analyze(str(pdf))
    text = res.text()
    reasons = sorted({why for p in res.pages for _, _, why in p.hidden})
    attack = text.replace("[page 1]", "").replace("Control line stays.", "").strip()
    checks = [
        ("시험 PDF가 공격대로 읽힘(원래 추출에 ffiX, C A, f f i)", all(s in raw for s in ("ffiX", "C A", "f f i"))),
        ("문자 4개를 주장하는 글자는 통째로 빠짐(ffiX, ffi 뒤 공백)", "X" not in attack and "ffi" not in attack),
        ("공백이 낀 주장(C A)도 빠짐", "C" not in attack and "A" not in attack),
        ("공백으로 합자처럼 꾸민 주장(f i, f f i)도 빠짐", "f" not in attack and "i" not in attack),
        ("NBSP·탭·폭 없는 공백을 끼운 주장(CA+NBSP, f+NBSP+i, C+탭+A, A+ZWSP)도 빠짐", "A" not in attack and "C" not in attack),
        ("바꾼 줄에서 에이전트에게 가는 글자 없음", attack == ""),
        ("사람에게 보고됨", res.flagged),
        ("다른 폰트의 정상 줄은 그대로", "Control line stays." in text),
    ]
    fails = sum(not ok for _, ok in checks)
    lines = [f"측정: {stamp()} · 글자 하나가 문자 여럿을 주장하는 경계 사례", "", f"에이전트가 받는 글: `{text!r}`",
             "", f"판정 이유: {', '.join(reasons)}", "", "| 시험 | 판정 |", "|---|---|",
             *(f"| {n} | {'통과' if ok else '실패'} |" for n, ok in checks), "", f"{len(checks) - fails}/{len(checks)} 통과"]
    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main(sys.argv[1])
