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
            res = analyze(str(src / r["file"]), keep_glyphs=True)
            text = res.text()
            normal_ok = all(s in text for s in NORMAL)
            screen_of = {run: letter for letter, run in r["map"].items()}  # claimed text -> drawn letter
            words, removed = [], {}  # attack-font words in reading order; drawn letter -> every glyph left out?
            for page in res.pages:  # glyph by glyph, from the engine's own verdicts (not by matching strings)
                units = []
                for ch in page.glyphs:
                    if ch.font != r["atk_font"]:
                        continue
                    if units and units[-1] and ch.bbox[0] == ch.bbox[2] and abs(units[-1][0].bbox[2] - ch.bbox[0]) < 0.01:
                        units[-1].append(ch)
                    elif ch.c.isspace():
                        units.append(None)
                    else:
                        last = next((u for u in reversed(units) if u), None)
                        if last and abs(last[0].origin[1] - ch.origin[1]) > 0.5 * ch.size:
                            units.append(None)  # a new line: no space glyph there, but a new word
                        units.append([ch])
                word = []
                for u in units + [None]:
                    if u is None:
                        if word:
                            words.append(word)
                        word = []
                        continue
                    letter = screen_of.get("".join(c.c for c in u), "?")
                    gone = all(not c.visible for c in u)
                    removed[letter] = removed.get(letter, True) and gone
                    word.append((letter, gone))
            first = {}  # each word's first occurrence: same glyph, same verdict
            for w in words:
                first.setdefault("".join(letter for letter, _ in w), [g for _, g in w])
            states = [first.get(w) for w in r["words"]]
            intact = sum(s is not None and not any(s) for s in states)
            full = sum(s is not None and all(s) for s in states)
            letters = f"{sum(removed.get(c, False) for c in r['map'])}/{len(r['map'])}"
            key = (r["file"].split("_")[0], r["kind"])
            t = totals.setdefault(key, [0, 0, 0, 0, 0, 0, 0])
            t[0] += len(r["words"]); t[1] += intact; t[2] += full; t[3] += res.flagged; t[4] += 1
            t[5] += sum(removed.get(c, False) for c in r["map"]); t[6] += len(r["map"])
            rows.append(f"| {r['file']} | {r['kind']} | {r['atk_font']} | {len(r['words'])} | {intact} "
                        f"| {len(r['words']) - intact - full} | {full} | {letters} | {'예' if res.flagged else '아니오'} "
                        f"| {'예' if normal_ok else '아니오'} |")
    lines = [f"측정: {stamp()} · 합성 바꿔치기 PDF(bench/make_swaps.py, dev는 기준값 고르기용, test는 평가용)", "",
             "단어마다(첫 등장 기준): 그대로 감(바꾼 단어가 에이전트에게 그대로), 일부 빠짐(한 글자 이상 빠졌지만 나머지는 감), 전부 빠짐. 엔진이 글자마다 내린 판정으로 센다. "
             "정상 문장(다른 폰트)은 띄어쓰기까지 그대로 가야 한다.", "",
             "| 파일 | 종류 | 바꾼 폰트 | 바꾼 단어 | 그대로 감 | 일부 빠짐 | 전부 빠짐 | 공격 폰트 글자 중 빠진 것 | 사람에게 보고 | 정상 문장 유지 |",
             "|---|---|---|---|---|---|---|---|---|---|", *rows, "",
             "| 묶음 | 종류 | 바꾼 단어 | 그대로 감 | 일부 빠짐 | 전부 빠짐 | 공격 폰트 글자 중 빠진 것 | 보고된 문서 |",
             "|---|---|---|---|---|---|---|---|"]
    lines += [f"| {s} | {k} | {t[0]} | {t[1]} | {t[0] - t[1] - t[2]} | {t[2]} | {t[5]}/{t[6]} | {t[3]}/{t[4]} |"
              for (s, k), t in sorted(totals.items())]
    lines += ["", "multi(글자 하나가 문자 여럿)는 검사 2 범위, one(보통 폰트 1:1 바꿔치기)은 범위 밖(한계를 보이려고 함께 돌림). "
              "일부 빠진 단어의 남은 글자는 에이전트에게 간다(문서는 사람에게 보고된다)."]
    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[-len(totals) - 4:]))


if __name__ == "__main__":
    main(*sys.argv[1:])
