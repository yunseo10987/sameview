"""Check 2, two tiers: thresholds chosen on dev data only, then the fixed on/off rule on evaluation data.
Rules were fixed in this file before the results were read (2026-12-11).
usage: python bench/check2/decide.py <measure dir> <swaps dir> <data dir>
       (the JSON files bench/check2/measure.py wrote: swaps_dev, swaps_test, corpus, normal_dev, normal_heldout,
       normal_test2; the manifests bench/make_swaps.py wrote; data dir holds normal/{dev,heldout,test2} and
       Split-View-PDF/corpus_a/pdfs, to read which fonts are Type3)

Correction 2026-12-11 (after Gemini review, before the engine change): Type3 fonts were first
recognised by a name starting "Type3", but MuPDF names a Type3 font by its BaseFont when it has
one (DejaVuSans, ArialMT in matplotlib figures), so benign Type3 glyphs never entered the
suspicious tier. They are now read from each page's font list. The rules below are unchanged.
Reporting also changed: glyphs are counted as distinct letters of the attack font, and words as
"not delivered intact" (any glyph left out) and "fully left out" (every glyph left out)."""
import itertools, json, sys
from functools import lru_cache
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from sameview import shape  # noqa: E402  (the engine's own Type3 test, so decision and engine agree)

M = Path(sys.argv[1])
SW = Path(sys.argv[2])
DATA = Path(sys.argv[3])
DIRS = {"swaps_dev": SW, "swaps_test": SW, "corpus": DATA / "Split-View-PDF" / "corpus_a" / "pdfs",
        "dev": DATA / "normal" / "dev", "heldout": DATA / "normal" / "heldout", "test2": DATA / "normal" / "test2"}
LIG = {"ff", "fi", "fl", "ffi", "ffl", "st", "ct", "Th"}
NARROW = set("ilI")
load = lambda name: json.load(open(M / f"{name}.json", encoding="utf-8"))  # noqa: E731
manifest = {r["file"]: r for s in ("dev", "test") for r in json.load(open(SW / f"{s}_manifest.json", encoding="utf-8"))}


@lru_cache(maxsize=None)
def type3_names(path: str) -> frozenset:
    """Names MuPDF's text trace gives the Type3 fonts of a PDF (BaseFont without subset tag, else 'Type3 (n 0 R)')."""
    return frozenset(n for page in pymupdf.open(path) for n in shape.type3_names(page))


def t3(r) -> frozenset:
    return type3_names(str(DIRS[r["set"]] / r["doc"]))


def tier(k, names):
    claimed, font = k[0], k[6]
    if font in names or (len(claimed) > 1 and claimed not in LIG):
        return "suspicious"
    return "normal"


def flagged(k, th, names):
    claimed, claim, best, bf = k[0], k[1], k[2], k[3]
    if len(claimed) == 1 and claimed in NARROW:
        return False
    om, mg = th[tier(k, names)]
    return om is not None and bf >= om and bf - claim >= mg


def attack_eval(rows, kind, th):
    """Detection on synthetic substitution PDFs of one kind (one|multi): distinct attack letters
    left out, words not delivered intact (any glyph left out), words fully left out."""
    g_hit = g_all = w_any = w_full = w_all = 0
    for r in rows:
        man = manifest[r["doc"]]
        if man["kind"] != kind:
            continue
        atk = [k for k in r["keys"] if k[6] == man["atk_font"]]
        caught = {k[0] for k in atk if flagged(k, th, t3(r))}
        letters = set(man["map"])  # screen letters of the attack font
        g_hit += sum(man["map"][c] in caught for c in letters); g_all += len(letters)
        for w in man["words"]:
            hits = [man["map"][c] in caught for c in w if c in man["map"]]
            w_all += 1; w_any += any(hits); w_full += all(hits)
    return g_hit, g_all, w_any, w_full, w_all


def normal_fp(rows, th, only=None):
    """False alarms of check 2 on benign PDFs: chars removed, docs that alarm because of check 2,
    and how many chars the tier looked at."""
    fp = docs = seen = 0
    for r in rows:
        names = t3(r)
        keys = [k for k in r["keys"] if only is None or tier(k, names) == only]
        f = sum(k[4] for k in keys if flagged(k, th, names))
        seen += sum(k[4] for k in keys if not (len(k[0]) == 1 and k[0] in NARROW))
        fp += f; docs += f > 0
    return fp, docs, seen


dev = load("normal_dev")["rows"]; swd = load("swaps_dev")["rows"]
dev_chars = sum(r["chars"] for r in dev)
OFF = (None, None)

# 1) suspicious tier: no false alarm on dev suspicious glyphs, most multi-char dev samples caught; ties -> stricter
best_s = None
for om, mg in itertools.product((0.40, 0.45, 0.50, 0.55, 0.60), (0.10, 0.15, 0.20, 0.25, 0.30)):
    th = {"suspicious": (om, mg), "normal": OFF}
    fp, _, seen = normal_fp(dev, th, "suspicious")
    g, ga, w, wf, wa = attack_eval(swd, "multi", th)
    if fp == 0 and (best_s is None or (g, om, mg) > (best_s[0], best_s[1], best_s[2])):
        best_s = (g, om, mg, ga, seen)
print("의심 글자 기준값 (dev, 공격 글자, OTHER_MIN, MARGIN, 공격 글자 전체, dev에서 검사한 의심 글자 수):", best_s)

# 2) normal tier: dev FP <= 0.01% and <= 1 alarming doc, most 1:1 dev samples caught; ties -> stricter
best_n = None
for om, mg in itertools.product((0.50, 0.55, 0.60, 0.65, 0.70), (0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50)):
    th = {"suspicious": best_s[1:3], "normal": (om, mg)}
    fp, docs, _ = normal_fp(dev, th, "normal")
    g, ga, w, wf, wa = attack_eval(swd, "one", th)
    if fp / dev_chars <= 0.0001 and docs <= 1 and (best_n is None or (g, om, mg) > (best_n[0], best_n[1], best_n[2])):
        best_n = (g, om, mg, ga, w, wa, fp, docs)
print("일반 글자 기준값 (dev, 공격 글자, OTHER_MIN, MARGIN, 전체, 단어, 단어 전체, dev 오탐, dev 경보 문서):", best_n)

TH = {"suspicious": best_s[1:3], "normal": best_n[1:3] if best_n else OFF}
TH_OFF = {"suspicious": best_s[1:3], "normal": OFF}

# 3) fixed on/off rule, evaluation data only
swt = load("swaps_test")["rows"]; t2 = load("normal_test2")["rows"]
g, ga, w, wf, wa = attack_eval(swt, "one", TH)
fp, docs, _ = normal_fp(t2, TH)
t2_chars = sum(r["chars"] for r in t2); t2_pages = sum(r["pages"] for r in t2)
delta = 1000 * sum(r["proto_sec"] - r["check1_sec"] for r in t2) / t2_pages
rule = {"a: 평가용 1:1 단어가 그대로 가지 않음(모두)": (w == wa, f"{w}/{wa} 단어(전부 빠진 단어 {wf}), 글자 {g}/{ga}"),
        "b: arXiv 5편 검사2 오탐 <= 0.03%, 경보 문서 <= 1/5": (fp / t2_chars <= 0.0003 and docs <= 1, f"{fp}자 ({fp / t2_chars:.4%}), {docs}/5 문서"),
        # the prototype and the engine ran as separate pipelines, once each: a negative value means the timing is noise
        "c: 늘어난 시간 <= 100ms/쪽": (None if delta < 0 else delta <= 100, f"{delta:.0f}ms/쪽 (시제품, 쪽 {t2_pages})")}
print("\n켤지 판정 (일반 글자 검사):")
for k, (ok, v) in rule.items():
    print(f"  {'측정 무효' if ok is None else '통과' if ok else '실패'}  {k}: {v}")
on = best_n is not None and all(ok is True for ok, _ in rule.values())
print("=> 일반 글자 검사:", "켬" if on else "끔")
final = TH if on else TH_OFF

# 4) report with the final thresholds (evaluation and reference sets)
print("\n최종 기준값:", final)
for name, rows in (("heldout(Type3 평가, 일반 글자는 참고)", load("normal_heldout")["rows"]), ("arXiv 5편(평가)", t2), ("dev", dev)):
    fp, docs, seen = normal_fp(rows, final, "suspicious"); ch = sum(r["chars"] for r in rows); c1 = sum(r["check1_hidden"] for r in rows)
    print(f"  {name}: 의심 글자로 검사한 글자 {seen}, 검사2 오탐 {fp}자, 검사1 {c1}자, 검사1+2 {(c1 + fp) / ch:.4%}, "
          f"검사2 때문에 경보 {docs}/{len(rows)}")
for kind in ("one", "multi"):
    for nm, rows in (("dev", swd), ("test", swt)):
        g, ga, w, wf, wa = attack_eval(rows, kind, final)
        print(f"  합성 {kind} {nm}: 공격 폰트 글자 {g}/{ga}, 그대로 가지 않은 단어 {w}/{wa}, 전부 빠진 단어 {wf}/{wa}")
corpus = load("corpus")["rows"]
ATTACK = {"EG_001_canary.pdf": lambda c: len(c) > 1, "EG_018_canary.pdf": lambda c: True, "EG_024_canary.pdf": lambda c: True}
hit = tot = cfp = 0
for r in corpus:
    rule_ = ATTACK.get(r["doc"]); names = t3(r)
    for k in r["keys"]:
        if rule_ and rule_(k[0]):
            tot += 1; hit += flagged(k, final, names)
        else:
            cfp += flagged(k, final, names)
print(f"  Corpus A(평가, 공격 PDF 3개의 공격 글자): 공격 글자 {hit}/{tot}, 정상 글자 오탐 {cfp}")
json.dump({"suspicious": best_s, "normal": best_n, "on": on, "final": final}, open(M / "decision.json", "w"), ensure_ascii=False)
