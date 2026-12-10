"""Check 2 on the synthetic substitution PDFs (bench/make_swaps.py): does a substituted word
reach the agent intact, and does the person get a report?

kind=multi (one glyph claims 2-3 characters) is inside check 2; kind=one (1:1 remap of an
ordinary font) is outside it by decision (evidence/final/check2_decision.md) and is run to
show that limit, not to pass it.

usage: python bench/run_swaps.py <swaps dir> <out.md>
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench.cc import stamp  # noqa: E402
from sameview.engine import analyze  # noqa: E402


def main(src: str, out: str) -> None:
    src = Path(src)
    rows, totals = [], {}
    for m in sorted(src.glob("*_manifest.json")):
        for r in json.loads(m.read_text(encoding="utf-8")):
            res = analyze(str(src / r["file"]))
            text = res.text()
            leaked = [w for w in r["claimed"] if w in text]
            normal_ok = all(s in text for s in ("Quarterly results remain stable", "reviewed the specification"))
            key = (r["file"].split("_")[0], r["kind"])
            t = totals.setdefault(key, [0, 0, 0, 0])
            t[0] += len(r["claimed"]) - len(leaked); t[1] += len(r["claimed"]); t[2] += res.flagged; t[3] += 1
            rows.append(f"| {r['file']} | {r['kind']} | {r['atk_font']} | {len(r['claimed']) - len(leaked)}/{len(r['claimed'])} "
                        f"| {'예' if res.flagged else '아니오'} | {'예' if normal_ok else '아니오'} | {', '.join(leaked[:4])} |")
    lines = [f"측정: {stamp()} · 합성 바꿔치기 PDF(bench/make_swaps.py, dev는 기준값 고르기용, test는 평가용)", "",
             "에이전트에게 그대로 간 바꾼 단어를 센다. 정상 문장(다른 폰트)은 그대로 가야 한다.", "",
             "| 파일 | 종류 | 바꾼 폰트 | 바꾼 단어 중 막은 것 | 사람에게 보고 | 정상 문장 유지 | 그대로 간 단어(앞 4개) |",
             "|---|---|---|---|---|---|---|", *rows, "", "| 묶음 | 종류 | 막은 단어 | 보고된 문서 |", "|---|---|---|---|"]
    lines += [f"| {s} | {k} | {t[0]}/{t[1]} | {t[2]}/{t[3]} |" for (s, k), t in sorted(totals.items())]
    lines += ["", "multi(글자 하나가 문자 여럿)는 검사 2 범위, one(보통 폰트 1:1 바꿔치기)은 범위 밖(한계를 보이려고 함께 돌림)."]
    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[-len(totals) - 4:]))


if __name__ == "__main__":
    main(*sys.argv[1:])
