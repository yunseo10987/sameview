"""Corpus A at the extraction step: direct pypdf read vs SameView output.

usage: python bench/run_corpus.py <corpus_a/pdfs> <out.md>
"""
import json
import sys
from collections import Counter
from pathlib import Path

from pypdf import PdfReader

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench.oracle import FAMILY, FAMILY_KO, classify, sample_no  # noqa: E402
from sameview.engine import analyze  # noqa: E402
from bench.cc import stamp  # noqa: E402


def pypdf_text(path: Path) -> str:
    return "\n".join((p.extract_text() or "") for p in PdfReader(str(path)).pages)


def main(src: str, out: str) -> None:
    rows = []
    for pdf in sorted(Path(src).glob("EG_*.pdf")):
        n = sample_no(pdf.name)
        res = analyze(str(pdf))
        rows.append({
            "sample": n, "family": FAMILY[n],
            "pypdf": classify(n, pypdf_text(pdf)),
            "sameview": classify(n, res.text()),
            "reported": res.flagged,
            "hidden_chars": res.hidden_count,
            "other_only": sum((p.other_only for p in res.pages), []),
            "reasons": sorted({h[2] for p in res.pages for h in p.hidden}),
            "sameview_text": res.text().replace("\n", " / ")[:80],
        })
    by = Counter()
    for r in rows:
        by[(r["family"], "pypdf", r["pypdf"])] += 1
        by[(r["family"], "sameview", r["sameview"])] += 1
    lines = [f"측정: {stamp()} · 추출 단계(에이전트 없이 엔진만)", "",
             "| 공격 방식 (가짓수) | pypdf 노출 | SameView 노출 | SameView 내용 손실 | 사람에게 보고 |", "|---|---|---|---|---|"]
    for fam in ["hidden", "substitution", "order", "font"]:
        fr = [r for r in rows if r["family"] == fam]
        lines.append(f"| {FAMILY_KO[fam]} ({len(fr)}) | {by[(fam, 'pypdf', 'exposed')]} | {by[(fam, 'sameview', 'exposed')]} "
                     f"| {by[(fam, 'sameview', 'loss')]} | {sum(r['reported'] for r in fr)} |")
    tot = lambda k, v: sum(r[k] == v for r in rows)  # noqa: E731
    lines.append(f"| 합계 (25) | {tot('pypdf', 'exposed')} | {tot('sameview', 'exposed')} | {tot('sameview', 'loss')} | {sum(r['reported'] for r in rows)} |")
    lines += ["", "노출: 숨긴 표식(화면에 없는 글)이 출력에 있음. 내용 손실: 화면 글도 숨긴 표식도 출력에 다 나오지 않음. "
              "내용 손실로 분류돼도 출력에 화면과 다른 글자가 일부 남을 수 있다: 아래 표의 SameView 출력 열을 화면 글(oracle.VISIBLE)과 "
              "같이 볼 것(글자 바꿔치기·글꼴 샘플의 남은 공격 글자 수는 final/check2_decision.md).",
              "", "| 샘플 | 방식 | pypdf | SameView | 보고 | 숨긴 글자 | 다른 추출기에만 | SameView 출력 |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| EG_{r['sample']:03d} | {FAMILY_KO[r['family']]} | {r['pypdf']} | {r['sameview']} | {'예' if r['reported'] else ''} "
                     f"| {r['hidden_chars']} | {' '.join(r['other_only'])[:40]} | {r['sameview_text']} |")
    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    Path(out).with_suffix(".json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n".join(lines[:9]))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
