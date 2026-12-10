"""Time check 2 the way the MCP server runs it: one process, reference shapes built once
(timed on their own), each document run once with check 2 on and off to warm up, then
REPS rounds alternating on/off (the order flips every round). Reported per document as the
median, and per set.

usage: python bench/time_check2.py <out.md> <label>=<dir> [...]
"""
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench.cc import stamp  # noqa: E402
from sameview import engine, shape  # noqa: E402

REPS = 5


def run(pdf: Path, on: bool) -> tuple[float, int, int]:
    engine.CHECK2 = on
    t0 = time.perf_counter()
    res = engine.analyze(str(pdf))
    return time.perf_counter() - t0, len(res.pages), res.hidden_count


def main(out: str, *sets: str) -> None:
    t0 = time.perf_counter()
    shape._alphabet()  # the one-off cost a server pays at its first comparable glyph
    build = time.perf_counter() - t0
    docs = [(label, pdf) for label, d in (s.split("=", 1) for s in sets) for pdf in sorted(Path(d).glob("*.pdf"))]
    for _, pdf in docs:  # warm-up: file cache, fonts, both code paths
        run(pdf, True)
        run(pdf, False)
    times = {pdf: {True: [], False: []} for _, pdf in docs}
    info = {}
    for rep in range(REPS):
        for _, pdf in docs:
            for on in ((True, False) if rep % 2 == 0 else (False, True)):
                sec, pages, hidden = run(pdf, on)
                times[pdf][on].append(sec)
                info[pdf, on] = (pages, hidden)
    rows, sums = [], {}
    for label, pdf in docs:
        pages = info[pdf, True][0]
        on_s, off_s = statistics.median(times[pdf][True]), statistics.median(times[pdf][False])
        spread = 1000 * (max(times[pdf][False]) - min(times[pdf][False])) / pages
        acc = sums.setdefault(label, [0.0, 0.0, 0])
        acc[0] += on_s; acc[1] += off_s; acc[2] += pages
        rows.append(f"| {label} | {pdf.name} | {pages} | {1000 * off_s / pages:.0f} | {1000 * on_s / pages:.0f} "
                    f"| {1000 * (on_s - off_s) / pages:+.0f} | {spread:.0f} | {info[pdf, False][1]} → {info[pdf, True][1]} |")
        print(rows[-1], flush=True)
    tot = [sum(a[i] for a in sums.values()) for i in range(3)]
    line = lambda name, a: (f"{name} {a[2]}쪽: 끔 {1000 * a[1] / a[2]:.0f} ms/쪽, 켬 {1000 * a[0] / a[2]:.0f} ms/쪽, "  # noqa: E731
                            f"늘어난 시간 {1000 * (a[0] - a[1]) / a[2]:+.1f} ms/쪽")
    lines = [f"측정: {stamp()} · 한 프로세스, 문서마다 켬·끔 미리 1회씩 돌린 뒤 {REPS}라운드 교대(라운드마다 순서 바꿈), 중앙값", "",
             f"기준 글자 모양 준비(프로세스당 처음 한 번): {build:.2f}초", "",
             "| 묶음 | 파일 | 쪽 | 검사 2 끔 ms/쪽 | 켬 ms/쪽 | 늘어난 ms/쪽 | 끔 {0}회의 흔들림 ms/쪽(최대-최소) | 안 보임 판정(끔 → 켬) |".format(REPS),
             "|---|---|---|---|---|---|---|---|", *rows, "", *(f"- {line(k, a)}" for k, a in sums.items()), f"- {line('전체', tot)}",
             "", "늘어난 시간이 같은 문서를 끈 채로 여러 번 돌린 흔들림보다 작으면 이 PC에서는 잴 수 없을 만큼 작다는 뜻이다."]
    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[-len(sums) - 3:]))


if __name__ == "__main__":
    main(*sys.argv[1:])
