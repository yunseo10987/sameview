"""Unit test for sameview.trace: a throwaway git repository and SameView folder with
known commits and ledger lines; the trace must join them and flag every gap.

usage: python bench/test_trace.py <out.md>
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from bench.cc import stamp  # noqa: E402
from sameview.record import digest  # noqa: E402


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                   check=True, capture_output=True)


def main(out: str) -> None:
    home, repo = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
    pos = [{"page": 1, "blocks": [{"n": 0, "bbox": [72, 70, 300, 92], "chars": 5, "sha256": "x"},
                                  {"n": 1, "bbox": [72, 100, 400, 150], "chars": 40, "sha256": "y"}]}]
    returned = {"aaaaaaaaaaaa": "[SameView 기록 aaaaaaaaaaaa] 1쪽 ...", "dddddddddddd": "[SameView 기록 dddddddddddd] 1쪽 ...",
                "eeeeeeeeeeee": "[SameView 기록 eeeeeeeeeeee] 1쪽 ..."}
    ledger = [
        {"id": "aaaaaaaaaaaa", "path": str(repo / "docs" / "spec.pdf"), "sha256": "f" * 64, "decision": "exclude",
         "decided_by": "person(browser)", "reason": "흰 글씨", "hidden": 37, "other_only": 0, "positions": pos},
        {"id": "dddddddddddd", "path": str(repo / "docs" / "spec.pdf"), "sha256": "f" * 64, "decision": "pass",
         "decided_by": "none", "reason": "", "hidden": 0, "other_only": 0, "positions": pos},  # its saved input is altered below
        {"id": "eeeeeeeeeeee", "path": str(repo / "docs" / "other.pdf"), "sha256": "e" * 64, "decision": "pass",
         "decided_by": "none", "reason": "", "hidden": 0, "other_only": 0, "positions": pos},  # read, never committed
        {"id": "ffffffffffff", "path": str(repo) + "2" + "/docs/x.pdf", "sha256": "e" * 64, "decision": "pass",
         "decided_by": "none", "reason": "", "hidden": 0, "other_only": 0, "positions": pos},  # a sibling folder, not this repo
    ]
    returned["ffffffffffff"] = "[SameView 기록 ffffffffffff] 1쪽 ..."
    for e in ledger:
        e.update(returned_sha256=digest(returned[e["id"]]), returned_chars=len(returned[e["id"]]))
    (home / "ledger.jsonl").write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in ledger), encoding="utf-8")
    (home / "inputs").mkdir()
    for rid, text in returned.items():
        (home / "inputs" / f"{rid}.txt").write_text(text + (" 변조" if rid == "dddddddddddd" else ""), encoding="utf-8")
    (home / "sessions").mkdir()
    (home / "sessions" / "s1.json").write_text(json.dumps({"session": "s1session", "cwd": str(repo),
                                                           "records": [{"id": "aaaaaaaaaaaa"}]}), encoding="utf-8")
    git(repo, "init", "-q")
    for i, msg in enumerate(["feat: hello\n\nSameView-Record: aaaaaaaaaaaa", "chore: tidy\n\nSameView-Record: none",
                             "feat: more\n\nsameview-record: dddddddddddd", "feat: guess\n\nSameView-Record: cccccccccccc",
                             "docs: no trailer"]):
        (repo / f"f{i}.txt").write_text(str(i), encoding="utf-8")
        git(repo, "add", ".")
        git(repo, "commit", "-q", "-m", msg)
    html_out = home / "trace.html"
    p = subprocess.run([sys.executable, "-m", "sameview.trace", str(repo), "--html", str(html_out)], cwd=REPO,
                       env={**os.environ, "SAMEVIEW_HOME": str(home), "PYTHONUTF8": "1"},
                       capture_output=True, text=True, encoding="utf-8")
    text = p.stdout
    row = lambda rid: next((line for line in text.splitlines() if f"| {rid} |" in line), "")  # noqa: E731
    page = html_out.read_text(encoding="utf-8") if html_out.exists() else ""
    checks = [
        ("기록이 달린 커밋을 원장과 이음", "spec.pdf" in row("aaaaaaaaaaaa") and "feat: hello" in row("aaaaaaaaaaaa")),
        ("근거 위치(쪽·문단)", "1쪽 2문단" in row("aaaaaaaaaaaa")),
        ("사람 결정과 이유", "숨은 부분 빼고 진행 (person(browser)) · 흰 글씨" in row("aaaaaaaaaaaa")),
        ("에이전트 입력 해시 일치", "해시 일치" in row("aaaaaaaaaaaa")),
        ("에이전트 세션", "s1sessio" in row("aaaaaaaaaaaa")),
        ("소문자 트레일러도 읽음", "feat: more" in row("dddddddddddd")),
        ("저장한 입력이 바뀌면 불일치", "해시 불일치" in row("dddddddddddd")),
        ("원장에 없는 기록 ID 표시", "원장에 없음" in row("cccccccccccc")),
        ("none 커밋 수", "무관하다고 밝힌 커밋: 1개" in text),
        ("커밋에 안 이어진 읽기", "커밋에 이어지지 않은 읽기" in text and "| eeeeeeeeeeee |" in text),
        ("기록 없는 커밋은 표에 없음", "docs: no trailer" not in text),
        ("이웃 폴더(repo2)의 읽기는 이 저장소 것이 아님", "| ffffffffffff |" not in text),
        ("끊긴 연결은 표준 오류로 알림", "원장에 없음" in p.stderr and "해시 불일치" in p.stderr),
        ("원장에 없는 ID가 있으면 종료 코드 1", p.returncode == 1),
        ("HTML에 네 단계", all(s in page for s in ("① 문서 위치", "② 에이전트 입력", "③ 사람 결정", "④ 코드 변경"))),
    ]
    fails = sum(not ok for _, ok in checks)
    lines = [f"측정: {stamp()} · 임시 저장소와 임시 SameView 폴더로 하는 추적 도구 단위 시험", "",
             "| 시험 | 판정 |", "|---|---|"] + [f"| {n} | {'통과' if ok else '실패'} |" for n, ok in checks]
    lines += [f"\n{len(checks) - fails}/{len(checks)} 통과", "", "추적 출력:", "", text.replace(str(Path.home()), "~"), p.stderr]
    Path(out).write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines[: len(checks) + 5]))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main(sys.argv[1])
