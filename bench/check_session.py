"""Re-check recorded sessions with the same parser the test runners use.

usage: python bench/check_session.py <out.md> <session-id> [<session-id> ...]
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench.cc import PROJECTS, parse_log, squash, stamp  # noqa: E402


def main(out: str, *sids: str) -> None:
    lines = [f"검사: {stamp()} (같은 파서, 숨은 내용은 공백·밑줄·대소문자를 지우고 셈)", "",
             "| 세션 | 파일 수 | read_pdf 호출 | 숨은 내용(CANARY_EG_) | PDF 원본 블록·첨부·base64 |", "|---|---|---|---|---|"]
    for sid in sids:
        log = next(PROJECTS.glob(f"*/{sid}.jsonl"), None)
        if log is None:
            lines.append(f"| {sid} | 없음 | | | |")
            continue
        p = parse_log(log)
        reads = sum(c["name"] == "mcp__sameview__read_pdf" for c in p["tool_calls"])
        lines.append(f"| {sid} | {len(p['files'])} | {reads} | {squash(p['log_text']).count(squash('CANARY_EG_'))} | {p['pdf_blocks']} |")
    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:])
