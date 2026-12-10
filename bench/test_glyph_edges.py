"""Edges of checks 1 and 2 on glyphs that claim several characters (Gemini review, 2026-12-11).

A PDF draws "RE" twice in Verdana; its ToUnicode says R is "ffiX" (four characters: more
than a ligature, starting with one) and E is "C A" (a space inside one glyph's text).
Neither may reach the agent, and the person must get a report. A control line in another
font must come through unchanged.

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
CLAIMS = {"R": "ffiX", "E": "C A"}


def make(out: Path) -> None:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 90), "Control line stays.", fontfile=str(FONTS / "times.ttf"), fontname="NORM", fontsize=12)
    page.insert_text((72, 130), "RE RE", fontfile=str(FONTS / "verdana.ttf"), fontname="ATK", fontsize=24)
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
    checks = [
        ("시험 PDF가 공격대로 읽힘(PyMuPDF 원래 추출에 ffiX, C A)", "ffiX" in raw and "C A" in raw),
        ("문자 4개를 주장하는 글자는 통째로 빠짐(ffi도 안 감)", "ffi" not in text and "X" not in text),
        ("공백이 낀 주장(C A)도 빠짐", "C" not in text.replace("Control", "") and " A" not in text),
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
