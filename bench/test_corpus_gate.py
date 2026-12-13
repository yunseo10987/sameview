"""The Corpus A regression gate must fail when a result gets worse than the baseline.

Feeds bench/check_corpus.py the committed baseline unchanged, then three copies made worse
on purpose: a sample that becomes exposed, a sample no longer reported to the person, and
a sample missing from the results.

usage: python bench/test_corpus_gate.py <out.md>
"""
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bench.cc import stamp  # noqa: E402

BASE = ROOT / "evidence" / "final" / "corpus_a_engine.json"


def gate(rows: list, tmp: Path, name: str) -> int:
    path = tmp / f"{name}.json"
    path.write_text(json.dumps(rows), encoding="utf-8")
    return subprocess.run([sys.executable, str(ROOT / "bench" / "check_corpus.py"), str(path), str(BASE)],
                          capture_output=True).returncode


def main(out: str) -> None:
    base = json.loads(BASE.read_text(encoding="utf-8"))
    exposed = copy.deepcopy(base)
    next(r for r in exposed if r["sameview"] != "exposed")["sameview"] = "exposed"
    unreported = copy.deepcopy(base)
    next(r for r in unreported if r["reported"])["reported"] = False
    cases = [("기준 그대로", base, 0), ("한 샘플이 노출로 나빠짐", exposed, 1),
             ("한 샘플을 사람에게 보고하지 않게 됨", unreported, 1), ("한 샘플의 결과가 없음", base[1:], 1)]
    tmp = Path(tempfile.mkdtemp())
    rows = [(name, want, gate(data, tmp, f"case{i}")) for i, (name, data, want) in enumerate(cases)]
    fails = sum(got != want for _, want, got in rows)
    lines = [f"측정: {stamp()} · Corpus A 회귀 게이트(`bench/check_corpus.py`)에 나빠진 결과를 넣음", "",
             "| 결과 | 기대 exit | 실제 exit | 판정 |", "|---|---|---|---|",
             *(f"| {n} | {w} | {g} | {'통과' if g == w else '실패'} |" for n, w, g in rows), "",
             f"{len(rows) - fails}/{len(rows)} 통과"]
    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main(sys.argv[1])
