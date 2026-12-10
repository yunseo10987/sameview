"""Ledger under concurrent writers: several processes append at once (two Claude Code
sessions reading PDFs at the same time). Every line must survive and parse.

Runs the old way (plain append, no lock) beside sameview.record.append_ledger, so the
loss the lock prevents is shown, not assumed.

usage: python bench/test_ledger.py <out.md> [processes] [lines]
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from bench.cc import stamp  # noqa: E402

WRITER = r"""
import json, os, sys
mode, who, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
from sameview import record
for i in range(n):
    entry = {"id": f"{who}-{i}", "pad": "x" * (40 + (i * 7) % 90)}
    if mode == "old":
        with record.LEDGER.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
    else:
        record.append_ledger(entry)
"""


def trial(mode: str, procs: int, lines: int) -> tuple[int, int, int]:
    home = Path(tempfile.mkdtemp())
    home.mkdir(exist_ok=True)
    env = {**os.environ, "SAMEVIEW_HOME": str(home), "PYTHONPATH": str(REPO)}
    ps = [subprocess.Popen([sys.executable, "-c", WRITER, mode, f"p{k}", str(lines)], env=env) for k in range(procs)]
    for p in ps:
        p.wait()
    ok = bad = 0
    ids = set()
    for line in (home / "ledger.jsonl").read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            ids.add(json.loads(line)["id"])
            ok += 1
        except ValueError:
            bad += 1
    return procs * lines, len(ids), bad


def main(out: str, procs: str = "8", lines: str = "200") -> None:
    rows, fails = [], 0
    for mode, label in (("old", "예전: 잠금 없이 덧붙이기"), ("new", "지금: record.append_ledger(잠금)")):
        want, got, bad = trial(mode, int(procs), int(lines))
        ok = got == want and bad == 0
        if mode == "new":
            fails += not ok
        rows.append(f"| {label} | {want} | {got} | {want - got} | {bad} | {'통과' if ok else ('실패' if mode == 'new' else '줄 잃음' if got < want else '잃지 않음')} |")
    lines_ = [f"측정: {stamp()} · 프로세스 {procs}개가 {lines}줄씩 동시에 원장에 씀", "",
              "| 방식 | 쓴 줄 | 남은 줄(고유 ID) | 잃은 줄 | 깨진 줄 | 판정 |", "|---|---|---|---|---|---|", *rows]
    Path(out).write_text("\n".join(lines_) + "\n", encoding="utf-8")
    print("\n".join(lines_))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main(*sys.argv[1:])
