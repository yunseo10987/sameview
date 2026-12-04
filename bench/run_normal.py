"""False alarms and time on benign PDFs.

usage: python bench/run_normal.py <out.md> <label>=<dir> [<label>=<dir> ...]
A document "alarms" when the human check would open: any hidden glyph, or any
word that only the other extractor (pypdf) reads.
"""
import json
import datetime as dt
import platform
import subprocess
import sys
import time
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sameview.engine import DPI, analyze  # noqa: E402


def in_figures(path: str, res) -> int:
    """Hidden glyphs that sit inside an image's area (figure labels covered by a picture)."""
    doc = pymupdf.open(path)
    count = 0
    for pr in res.pages:
        if not pr.hidden:
            continue
        rects = [pymupdf.Rect(i["bbox"]) for i in doc[pr.number - 1].get_image_info()]
        count += sum(any(pymupdf.Rect(b).intersects(r) for r in rects) for _, b, _ in pr.hidden)
    return count


def main(out: str, sets: list[str]) -> None:
    rows = []
    for spec in sets:
        label, folder = spec.split("=", 1)
        for pdf in sorted(Path(folder).glob("*.pdf")):
            t0 = time.perf_counter()
            res = analyze(str(pdf))
            wall = time.perf_counter() - t0
            chars = sum(p.chars for p in res.pages)
            rows.append({
                "set": label, "file": pdf.name, "pages": len(res.pages), "chars": chars,
                "hidden": res.hidden_count, "other_only": res.other_only_count, "in_figures": in_figures(str(pdf), res),
                "hidden_pct": 100.0 * res.hidden_count / chars if chars else 0.0,
                "ms_per_page": 1000.0 * wall / max(1, len(res.pages)),
                "max_page_ms": 1000.0 * max((p.seconds for p in res.pages), default=0.0),
                "alarm": res.flagged,
                "hidden_sample": "".join(h[0] for p in res.pages for h in p.hidden)[:60],
                "other_sample": " ".join(w for p in res.pages for w in p.other_only)[:60],
            })
            print(f"{label} {pdf.name}: {rows[-1]['hidden']}/{chars} hidden, {rows[-1]['other_only']} other-only, "
                  f"{rows[-1]['ms_per_page']:.0f} ms/page", flush=True)
    env = (f"{platform.system()} {platform.release()}, Intel Core 5 120U (10코어/12스레드), RAM 15.7GB, Python {platform.python_version()}, "
           f"PyMuPDF {pymupdf.VersionBind} (MuPDF {pymupdf.VersionFitz}), {DPI} dpi")
    repo = Path(__file__).resolve().parents[1]
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=repo).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "--", "sameview", "bench"], capture_output=True, text=True,
                           cwd=repo).stdout.strip()
    commit += " (작업 트리에 커밋 안 된 코드 변경 있음)" if dirty else " (작업 트리 깨끗함)"
    lines = [f"측정 환경: {env} · 측정 {dt.datetime.now().astimezone().isoformat(timespec='minutes')} · 커밋 {commit}", "",
             "| 묶음 | 파일 | 쪽 | 글자 | 안 보임 판정 | 그중 그림 영역 안 | 비율 | pypdf에만 있는 단어 | 경보 | 쪽당 ms(평균, 파일 열기 포함) | 가장 느린 쪽 ms(쪽 처리만) |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['set']} | {r['file']} | {r['pages']} | {r['chars']} | {r['hidden']} | {r['in_figures']} | {r['hidden_pct']:.3f}% "
                     f"| {r['other_only']} | {'예' if r['alarm'] else ''} | {r['ms_per_page']:.0f} | {r['max_page_ms']:.0f} |")
    lines += ["", "| 묶음 | 문서 | 쪽 | 글자 | 안 보임 판정 | 비율 | 0.1% 넘는 문서 | 경보 문서 | 쪽당 ms(전체 평균) | 가장 느린 쪽 ms |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for label in dict.fromkeys(r["set"] for r in rows):
        rs = [r for r in rows if r["set"] == label]
        pages = sum(r["pages"] for r in rs)
        chars = sum(r["chars"] for r in rs)
        hidden = sum(r["hidden"] for r in rs)
        ms = sum(r["ms_per_page"] * r["pages"] for r in rs) / max(1, pages)
        lines.append(f"| {label} | {len(rs)} | {pages} | {chars} | {hidden} | {100.0 * hidden / max(1, chars):.3f}% "
                     f"| {sum(r['hidden_pct'] > 0.1 for r in rs)} | {sum(r['alarm'] for r in rs)}/{len(rs)} | {ms:.0f} | {max(r['max_page_ms'] for r in rs):.0f} |")
    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    Path(out).with_suffix(".json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
