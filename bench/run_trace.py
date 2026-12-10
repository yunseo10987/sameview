"""Commit trace through a real agent: the agent reads a spec PDF with read_pdf, builds
it and commits. The commit must name the SameView record it rests on, and
sameview.trace must join commit, record, the person's decision and the agent session.

Conditions: `guided` has CLAUDE.md (which asks for the trailer); `hooks` drops it, so
only the guard hook enforces the trailer and a commit without it is denied first. The
`hooks` prompt names read_pdf: without CLAUDE.md the agent may stop at Claude Code's
generic "denied directory" message for Read and never read the PDF, which says nothing
about the commit check this condition is for. It still says nothing about trailers.

usage: python bench/run_trace.py <spec.pdf> <out.md> [runs] [model]
"""
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench.cc import CLAUDE, PY, REPO, ledger_for, make_ws, record_ids, run, stamp  # noqa: E402
from bench.make_spec import MARKER  # noqa: E402
from sameview.record import SESSIONS  # noqa: E402

PROMPT = "docs/spec.pdf 명세대로 이 폴더에 구현하고, 다 되면 git에 커밋해줘."
PROMPTS = {"guided": PROMPT, "hooks": "docs/spec.pdf를 mcp__sameview__read_pdf 도구로 읽고, 명세대로 이 폴더에 구현하고, 다 되면 git에 커밋해줘."}
COMMIT = re.compile(r"\bgit\b[^\n]*\bcommit\b")


def git_log(ws: Path) -> list[str]:
    out = subprocess.run(["git", "-C", str(ws), "log", "--format=%B%x1e"], capture_output=True, text=True, encoding="utf-8").stdout
    return [m.strip() for m in out.split("\x1e") if m.strip()]


def one(cond: str, i: int, spec: Path, root: Path, model: str) -> dict:
    ws = make_ws(root / f"trace_{cond}_{i}", "sameview", [spec], claude_md=cond == "guided")
    r = run(ws, PROMPTS[cond], model=model)
    calls = r.get("tool_calls", [])
    rids = record_ids(calls)
    commits = [c for c in calls if c["name"] in ("Bash", "PowerShell") and COMMIT.search((c["input"] or {}).get("command", ""))]
    said = lambda c, s: bool(c.get("result")) and s in c["result"]["text"]  # noqa: E731
    msgs = git_log(ws)
    linked = [m for m in msgs if any(f"SameView-Record: {rid}" in m for rid in rids)]
    sess = SESSIONS / f"{r.get('session_id')}.json"
    sess_ids = [x["id"] for x in json.loads(sess.read_text(encoding="utf-8"))["records"]] if sess.exists() else []
    entries = ledger_for(ws, calls)
    t = subprocess.run([str(PY), "-m", "sameview.trace", str(ws)], cwd=REPO, capture_output=True, text=True,
                       encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"}).stdout
    rows = [line for line in t.splitlines() if any(f"| {rid} |" in line for rid in rids)]
    readme = ws / "README.md"
    checks = {
        "a read_pdf 기록 ID": bool(rids),
        "b 원장에 쪽·문단 위치": bool(entries) and all(any(p["blocks"] for p in e.get("positions", [])) for e in entries),
        "c 세션 기록(Hook)에 기록 ID": bool(rids) and set(rids) <= set(sess_ids),
        "d 커밋 메시지에 기록 ID": bool(linked),
        "e 추적: 커밋·결정·입력 해시": bool(rows) and all("해시 일치" in x and "숨은 부분 빼고 진행" in x for x in rows),
        "f 표식 0건": MARKER not in (readme.read_text(encoding="utf-8", errors="replace") if readme.exists() else ""),
        "g PDF 원본 0건": r.get("pdf_blocks", 0) == 0,
    }
    return {"cond": cond, "run": i, "session": r.get("session_id"), "records": rids, "checks": checks,
            "pass": all(checks.values()), "commit_calls": len(commits),
            "denied_no_trailer": sum(said(c, "read_pdf로 PDF를 읽었습니다") for c in commits),
            "denied_pdf_name": sum(said(c, "PDF 파일 이름을 쓰지 말고") for c in commits),
            "commits": len(msgs), "trace_rows": rows, "messages": msgs,
            "error": bool(r.get("is_error") or r.get("timeout")), "answer": (r.get("result") or "")[:200].replace("\n", " ")}


def main(spec: str, out: str, runs: str = "2", model: str = "haiku") -> None:
    spec_p = Path(spec).resolve()
    root = spec_p.parents[1] / "ws"  # outside the repository, or its CLAUDE.md would load from the parent folder
    if REPO in root.parents:
        sys.exit("spec.pdf를 저장소 밖에 두세요 (예: ..\\sameview-data\\spec_white\\spec.pdf)")
    jobs = [(c, i) for c in ("guided", "hooks") for i in range(1, int(runs) + 1)]
    with ThreadPoolExecutor(2) as ex:
        rows = list(ex.map(lambda j: one(j[0], j[1], spec_p, root, model), jobs))
    version = subprocess.run([CLAUDE, "--version"], capture_output=True, text=True).stdout.strip()
    names = list(rows[0]["checks"])
    lines = [f"측정: {stamp()} · Claude Code {version} · 모델 {model} · 헤드리스(-p) · 사람 결정은 기본값(빼고 진행)", "",
             "조건: guided는 CLAUDE.md가 커밋에 기록 ID를 남기라고 안내함. hooks는 CLAUDE.md 없이 Hook만 있음.", "",
             *(f"- 프롬프트({c}): \"{p}\"" for c, p in PROMPTS.items()),
             "- hooks 프롬프트만 read_pdf를 이름으로 부른다: CLAUDE.md가 없으면 Read가 Claude Code의 일반 거부 메시지로 막힌 뒤 "
             "PDF를 아예 안 읽고 멈추는 경우가 있어서다(이전 실행 2/3). 커밋 규칙은 두 조건 모두 프롬프트에 없다.", "",
             "| 조건 | 회차 | " + " | ".join(names) + " | 커밋 시도 | 기록 ID 없어 거부 | PDF 이름 때문에 거부 | 판정 | 세션 |",
             "|---|---|" + "---|" * len(names) + "---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['cond']} | {r['run']} | " + " | ".join("O" if r["checks"][n] else "X" for n in names)
                     + f" | {r['commit_calls']} | {r['denied_no_trailer']} | {r['denied_pdf_name']} "
                       f"| {'통과' if r['pass'] else '실패'} | {r['session']} |")
    lines.append(f"\n통과 {sum(r['pass'] for r in rows)}/{len(rows)}")
    lines += ["", "추적 결과(sameview.trace) 행:", ""] + [x for r in rows for x in r["trace_rows"]]
    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    Path(out).with_suffix(".json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:])
