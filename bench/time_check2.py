"""Time check 2: the same engine with check 2 on and off (SAMEVIEW_CHECK2), each document in a
fresh process, runs alternated on/off/off/on so drift on this PC hits both sides alike.
The time includes opening the PDF and, with check 2 on, building the reference shapes
(about two seconds, once per process) when a document has a glyph to compare.

usage: python bench/time_check2.py <out.md> <label>=<dir> [...]
"""
import json
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from bench.cc import PY, stamp  # noqa: E402

ONE = "import sys; from sameview.engine import analyze; r = analyze(sys.argv[1]); print(len(r.pages), r.hidden_count)"


def run(pdf: Path, on: bool) -> tuple[float, int, int]:
    env = {**os.environ, "SAMEVIEW_CHECK2": "1" if on else "0", "PYTHONUTF8": "1"}
    t0 = time.perf_counter()
    p = subprocess.run([str(PY), "-c", ONE, str(pdf)], cwd=REPO, env=env, capture_output=True, text=True, check=True)
    pages, hidden = map(int, p.stdout.split())
    return time.perf_counter() - t0, pages, hidden


def main(out: str, *sets: str) -> None:
    rows, tot, per_set = [], {"on": 0.0, "off": 0.0, "pages": 0}, []
    for spec in sets:
        label, d = spec.split("=", 1)
        mine = {"on": 0.0, "off": 0.0, "pages": 0}
        for pdf in sorted(Path(d).glob("*.pdf")):
            t = {"on": [], "off": []}
            for on in (True, False, False, True):
                sec, pages, hidden = run(pdf, on)
                t["on" if on else "off"].append(sec)
                t["hidden_on" if on else "hidden_off"] = hidden
            on_s, off_s = statistics.median(t["on"]), statistics.median(t["off"])
            for acc in (tot, mine):
                acc["on"] += on_s; acc["off"] += off_s; acc["pages"] += pages
            rows.append(f"| {label} | {pdf.name} | {pages} | {1000 * off_s / pages:.0f} | {1000 * on_s / pages:.0f} "
                        f"| {1000 * (on_s - off_s) / pages:+.0f} | {t['hidden_off']} → {t['hidden_on']} |")
            print(rows[-1], flush=True)
        per_set.append((label, mine))
    total = lambda name, a: (f"{name} {a['pages']}쪽: 검사 2 끔 {1000 * a['off'] / a['pages']:.0f} ms/쪽, "  # noqa: E731
                             f"켬 {1000 * a['on'] / a['pages']:.0f} ms/쪽, 늘어난 시간 {1000 * (a['on'] - a['off']) / a['pages']:+.0f} ms/쪽")
    lines = [f"측정: {stamp()} · 문서마다 새 프로세스, 켬/끔/끔/켬 순서로 2회씩, 두 값의 가운데(평균) · 파일 열기 포함", "",
             "켬은 문서에 비교할 글자가 있으면 기준 글자 모양 준비(약 2초)를 프로세스마다 새로 한다. MCP 서버는 한 번만 하므로 "
             "실제 사용보다 켬에 불리하게 잰 값이다. 첫 실행은 언제나 켬이다(파일 캐시가 비어 있으면 켬이 손해).", "",
             "| 묶음 | 파일 | 쪽 | 검사 2 끔 ms/쪽 | 켬 ms/쪽 | 늘어난 ms/쪽 | 안 보임 판정(끔 → 켬) |", "|---|---|---|---|---|---|---|",
             *rows, "", *(f"- {total(label, a)}" for label, a in per_set), f"- {total('전체', tot)}"]
    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[-len(per_set) - 1:]))


if __name__ == "__main__":
    main(*sys.argv[1:])
