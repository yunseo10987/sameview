"""Collect the whole milestone-1 inspection record into one markdown file.

Each report body is taken from the agent's own run record, not from the printed copies:
Gemini from run.jsonl (the result event's response), Claude from `claude -p --output-format json`
(the result field). Only section titles, source lines and separators are added.

usage: python bench/collect_inspection.py <out.md>
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench.cc import REPO  # noqa: E402

EV = REPO / "evidence" / "inspection"
DATA = REPO.parent / "sameview-data"


def gemini(run: str) -> tuple[str, str]:
    lines = Path(run).read_text(encoding="utf-8").splitlines()
    results = [json.loads(l)["result"] for l in lines if l.startswith("{") and json.loads(l).get("event") == "result"]
    assert len(results) == 1 and results[0]["status"] == "SUCCESS", run
    r = results[0]
    note = (f"Antigravity CLI(`agy -p`, 읽기 전용 설정) 실행 기록 `{Path(run).parent.name}/run.jsonl`의 result.response"
            f" · gemini-4-neon-high · {r.get('duration_seconds', 0):.0f}초 · 토큰 {(r.get('usage') or {}).get('total_tokens', '?'):,}")
    return r["response"], note


def claude(out: str) -> tuple[str, str]:
    d = json.loads(Path(out).read_text(encoding="utf-8"))
    assert d.get("subtype") == "success" and not d.get("is_error"), out
    models = ", ".join(sorted(d.get("modelUsage") or {})) or "opus"
    note = (f"Claude Code(`claude -p --output-format json`, 도구는 Read·Grep·Glob만) 출력의 result"
            f" · {models} · {d.get('duration_ms', 0) / 1000:.0f}초 · 턴 {d.get('num_turns')} · 세션 {d.get('session_id')}")
    return d["result"], note


def plain(path: Path) -> tuple[str, str]:
    return path.read_bytes().decode("utf-8"), f"`evidence/inspection/{path.relative_to(EV).as_posix()}` 원문"


SECTIONS = [
    ("1라운드 요청 (두 검토자에게 같은 task.md를 넘김)", lambda: plain(EV / "round1_bundle" / "task.md")),
    ("1라운드 보고서 A: Gemini 4 Neon (주 검토자)", lambda: gemini("C:/agy-inspect/20261205-040645-blind/run.jsonl")),
    ("1라운드 보고서 B: Claude Opus 5.5 (보조 검토자)", lambda: claude(str(DATA / "inspect_claude" / "claude_out.json"))),
    ("2라운드 요청 (두 검토자에게 같은 task.md를 넘김)", lambda: plain(EV / "round2_bundle" / "task.md")),
    ("2라운드 보고서 A: Gemini 4 Neon (주 검토자)", lambda: gemini("C:/agy-inspect/20261205-042723-blind/run.jsonl")),
    ("2라운드 보고서 B: Claude Opus 5.5 (보조 검토자)", lambda: claude(str(DATA / "inspect_claude2" / "claude_out.json"))),
    ("지적 처리표 (1·2라운드, 작업 에이전트 Claude Code가 쓰고 학생이 승인)", lambda: plain(EV / "triage.md")),
]


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def main(out: str) -> None:
    parts = [(title, *load()) for title, load in SECTIONS]
    head = [
        "# SameView 마일스톤 1 Inspection 기록 전체",
        "",
        "Inspection 2라운드의 기록을 실행 순서대로 한 파일에 모았다.",
        "",
        "- 요청: 두 검토자에게 똑같이 넘긴 task.md 원문.",
        "- 보고서: 각 Agent의 실행 기록에 남은 응답을 바이트 그대로 옮겼다. 고치거나 줄이지 않았다.",
        "- 처리표: 지적마다 받아들일지와 고친 내용을 적은 기록(evidence/inspection/triage.md 원문).",
        "- 이 파일에서 덧붙인 것은 각 절의 제목 줄, 출처 줄, 구분선뿐이다. 본문마다 SHA-256(앞 16자리)을 적어 원래 기록과 대조할 수 있게 했다.",
        "",
        "| 순서 | 절 | 바이트 | SHA-256 |",
        "|---|---|---|---|",
    ]
    head += [f"| {i} | {title} | {len(body.encode('utf-8')):,} | `{sha(body)[:16]}` |" for i, (title, body, _) in enumerate(parts, 1)]
    text = "\n".join(head) + "\n"
    for i, (title, body, note) in enumerate(parts, 1):
        text += f"\n---\n\n# {i}. {title}\n\n> 출처: {note} · {len(body.encode('utf-8')):,}바이트 · SHA-256 `{sha(body)[:16]}`\n\n"
        text += body if body.endswith("\n") else body + "\n"
    for _, body, _ in parts:
        assert body in text
    Path(out).write_bytes(text.encode("utf-8"))
    print(f"{out}: {len(text.encode('utf-8')):,}바이트, 절 {len(parts)}개")
    for i, (title, body, note) in enumerate(parts, 1):
        print(f"  {i}. {title} | {len(body.encode('utf-8')):,}B {sha(body)[:16]} | 첫 줄: {body.lstrip().splitlines()[0][:60]}")


if __name__ == "__main__":
    main(*sys.argv[1:])
