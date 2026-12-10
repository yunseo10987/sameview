"""Check PDFs before they enter a repository (CI, pre-commit): fails when a PDF has
text a person cannot see, or words another extractor reads but the screen does not show.

Prints counts, pages and reasons only, never the hidden text, so a CI log does not
carry it to an agent that reads the log. Does not write the ledger: nothing is
handed to an agent here.

usage: python -m sameview.scan [path ...] [--summary out.md]
       (no path: every file tracked by git that starts like a PDF)
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from collections import Counter
from pathlib import Path

from .engine import analyze


def looks_pdf(p: Path) -> bool:
    try:
        with p.open("rb") as f:
            return b"%PDF-" in f.read(1024)
    except OSError:
        return False


def tracked() -> list[Path]:
    out = subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True).stdout.decode("utf-8")
    return [Path(f) for f in out.split("\0") if f]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--summary", help="결과 표를 이 파일에 덧붙인다 (예: $GITHUB_STEP_SUMMARY)")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    files = [p for p in (map(Path, a.paths) if a.paths else tracked()) if looks_pdf(p)]
    rows, bad = ["| PDF | 쪽 | 결과 | 숨은 글자 | 다른 추출기에만 | 쪽 번호 | 판정 이유 |", "|---|---|---|---|---|---|---|"], 0
    for p in files:
        try:
            res = analyze(str(p))
        except Exception as e:  # a PDF the engine cannot open is not let through
            bad += 1
            rows.append(f"| {p.as_posix()} | | 실패 | | | | 열 수 없음: {type(e).__name__} |")
            continue
        pages = sorted({pg.number for pg in res.pages if pg.hidden or pg.other_only})
        reasons = Counter(why for pg in res.pages for _, _, why in pg.hidden)
        bad += res.flagged
        rows.append(f"| {p.as_posix()} | {len(res.pages)} | {'실패' if res.flagged else '통과'} | {res.hidden_count} "
                    f"| {res.other_only_count} | {', '.join(map(str, pages))} | {'; '.join(f'{k} {v}' for k, v in reasons.items())} |")
    report = "\n".join(["## SameView PDF 검사", "", f"PDF {len(files)}개, 실패 {bad}개", "", *(rows if files else [])]) + "\n"
    print(report)
    if a.summary:
        with open(a.summary, "a", encoding="utf-8") as f:
            f.write(report)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
