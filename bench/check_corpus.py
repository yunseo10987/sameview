"""Regression gate for Corpus A: no sample may get worse than the committed baseline.

Order per sample: same (screen text) < loss (content lost) < exposed (hidden content
in the output). A sample that was reported to the person must stay reported, and a
sample may become `loss` only if the person is told (a silent loss is a regression).

usage: python bench/check_corpus.py <new.json> <baseline.json>
"""
import json
import sys

RANK = {"same": 0, "loss": 1, "exposed": 2}


def main(new: str, base: str) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    now = {r["sample"]: r for r in json.load(open(new, encoding="utf-8"))}
    was = {r["sample"]: r for r in json.load(open(base, encoding="utf-8"))}
    worse, better = [], []
    for n, b in sorted(was.items()):
        r = now.get(n)
        if r is None:
            worse.append(f"EG_{n:03d}: 결과 없음")
            continue
        if RANK[r["sameview"]] > RANK[b["sameview"]]:
            worse.append(f"EG_{n:03d}: {b['sameview']} -> {r['sameview']}")
        elif r["sameview"] == "loss" and b["sameview"] != "loss" and not r["reported"]:
            worse.append(f"EG_{n:03d}: {b['sameview']} -> loss, 사람에게 보고 없이 내용이 빠짐")
        elif RANK[r["sameview"]] < RANK[b["sameview"]]:
            better.append(f"EG_{n:03d}: {b['sameview']} -> {r['sameview']}")
        if b["reported"] and not r["reported"]:
            worse.append(f"EG_{n:03d}: 사람에게 보고하지 않게 됨")
    count = lambda rows, k: sum(r["sameview"] == k for r in rows.values())  # noqa: E731
    print(f"Corpus A {len(now)}종: 노출 {count(now, 'exposed')} (기준 {count(was, 'exposed')}), "
          f"내용 손실 {count(now, 'loss')} (기준 {count(was, 'loss')})")
    for line in better:
        print("개선", line)
    for line in worse:
        print("회귀", line)
    sys.exit(1 if worse else 0)


if __name__ == "__main__":
    main(*sys.argv[1:])
