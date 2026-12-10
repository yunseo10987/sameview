"""Check 2 on the synthetic substitution PDFs (bench/make_swaps.py): does a substituted word
reach the agent intact, partly, or not at all, and does the person get a report?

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
from bench.make_swaps import NORMAL  # noqa: E402
from sameview.engine import analyze  # noqa: E402


def main(src: str, out: str) -> None:
    src = Path(src)
    rows, totals = [], {}
    for m in sorted(src.glob("*_manifest.json")):
        for r in json.loads(m.read_text(encoding="utf-8")):
            res = analyze(str(src / r["file"]))
            text = res.text()
            normal_ok = all(s.replace(" ", "") in text.replace(" ", "") and s in text for s in NORMAL)
            attack = text
            for s in NORMAL:
                attack = attack.replace(s, "")
            intact = [w for w in r["claimed"] if w in attack]
            if r["kind"] == "multi":  # each screen letter claims a 2-3 character run: gone when the run is gone
                gone = {c for c, run in r["map"].items() if run not in attack}
                full = sum(all(c in gone for c in w) for w in r["words"])
                letters = f"{len(gone)}/{len(r['map'])}"
            else:  # 1:1 letters cannot be told from other text by string; check 2 does not look at them
                full, letters = 0, "-"
            key = (r["file"].split("_")[0], r["kind"])
            t = totals.setdefault(key, [0, 0, 0, 0, 0])
            t[0] += len(r["claimed"]); t[1] += len(intact); t[2] += full; t[3] += res.flagged; t[4] += 1
            rows.append(f"| {r['file']} | {r['kind']} | {r['atk_font']} | {len(r['claimed'])} | {len(intact)} "
                        f"| {len(r['claimed']) - len(intact) - full} | {full} | {letters} | {'예' if res.flagged else '아니오'} "
                        f"| {'예' if normal_ok else '아니오'} |")
    lines = [f"측정: {stamp()} · 합성 바꿔치기 PDF(bench/make_swaps.py, dev는 기준값 고르기용, test는 평가용)", "",
             "단어마다: 그대로 감(바꾼 단어가 에이전트에게 그대로), 일부 빠짐(한 글자 이상 빠졌지만 나머지는 감), 전부 빠짐. "
             "정상 문장(다른 폰트)은 띄어쓰기까지 그대로 가야 한다.", "",
             "| 파일 | 종류 | 바꾼 폰트 | 바꾼 단어 | 그대로 감 | 일부 빠짐 | 전부 빠짐 | 공격 폰트 글자 중 빠진 것 | 사람에게 보고 | 정상 문장 유지 |",
             "|---|---|---|---|---|---|---|---|---|---|", *rows, "",
             "| 묶음 | 종류 | 바꾼 단어 | 그대로 감 | 일부 빠짐 | 전부 빠짐 | 보고된 문서 |", "|---|---|---|---|---|---|---|"]
    lines += [f"| {s} | {k} | {t[0]} | {t[1]} | {t[0] - t[1] - t[2]} | {t[2]} | {t[3]}/{t[4]} |" for (s, k), t in sorted(totals.items())]
    lines += ["", "multi(글자 하나가 문자 여럿)는 검사 2 범위, one(보통 폰트 1:1 바꿔치기)은 범위 밖(한계를 보이려고 함께 돌림). "
              "일부 빠진 단어의 남은 글자는 에이전트에게 간다(문서는 사람에게 보고된다)."]
    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[-len(totals) - 4:]))


if __name__ == "__main__":
    main(*sys.argv[1:])
