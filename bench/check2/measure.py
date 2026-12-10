"""Dump check-2 prototype scores (hybrid+thin) per distinct glyph with font/gid, plus timing, for one labelled set.
usage: python bench/check2/measure.py <out.json> <label> <pdf>..."""
import sys, json, time
from pathlib import Path
sys.argv += ["--hybrid", "--thin"]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import prototype as C
from sameview import engine as E
out, label = sys.argv[1], sys.argv[2]
paths = [a for a in sys.argv[3:] if not a.startswith("--")]
t = time.perf_counter(); C.alphabet(); bank = time.perf_counter() - t
rows = []
for p in paths:
    t0 = time.perf_counter(); res = E.analyze(p); t1 = time.perf_counter()
    C.RESULTS.clear()
    _, total, nkeys, ta, tb, pages = C.run(p)
    t2 = time.perf_counter()
    rows.append({"set": label, "doc": p.replace("\\", "/").split("/")[-1], "pages": pages, "chars": sum(pg.chars for pg in res.pages),
                 "check1_hidden": res.hidden_count, "check1_sec": t1 - t0, "proto_sec": t2 - t1, "check2_judge_sec": tb,
                 "keys": [list(k) for k in C.RESULTS]})
    r = rows[-1]
    print(f"{label} {r['doc']}: {pages}쪽, 글자 {r['chars']}, 검사1만 {1000*r['check1_sec']/pages:.0f}ms/쪽, 시제품(검사1+2) {1000*r['proto_sec']/pages:.0f}ms/쪽", flush=True)
json.dump({"bank_sec": bank, "rows": rows}, open(out, "w", encoding="utf-8"), ensure_ascii=False)
