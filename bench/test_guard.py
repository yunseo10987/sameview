"""Unit test for hooks/guard.py: feed synthetic hook events, expect deny/allow.
Web cases use a local HTTP server, so the test runs offline. Commit cases run
against a throwaway SameView folder (SAMEVIEW_HOME) with a one-line ledger.

usage: python bench/test_guard.py <sample.pdf> <out.md>
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
GUARD = REPO / "hooks" / "guard.py"
sys.path.insert(0, str(REPO))
from bench.cc import stamp  # noqa: E402


def serve(pdf: bytes) -> str:
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _reply(self, body: bool):
            routes = {"/paper.pdf": ("application/pdf", pdf), "/download?id=7": ("application/pdf", pdf),
                      "/blob/7": ("application/octet-stream", pdf), "/page": ("text/html", b"<p>hello</p>")}
            ctype, data = routes.get(self.path, ("text/plain", b"not found"))
            self.send_response(200 if self.path in routes else 404)
            self.send_header("Content-Type", ctype)
            self.end_headers()
            if body:
                self.wfile.write(data)

        def do_HEAD(self):
            self._reply(False)

        def do_GET(self):
            self._reply(True)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_address[1]}"


def call(event, cwd: Path, home: Path | None = None) -> str:
    """`event` is a dict, or a raw string to feed a broken input."""
    data = event if isinstance(event, str) else json.dumps({"cwd": str(cwd), **event})
    env = {**os.environ, "SAMEVIEW_HOME": str(home)} if home else None
    p = subprocess.run([sys.executable, str(GUARD)], input=data, env=env,
                       capture_output=True, text=True, encoding="utf-8", timeout=30)
    if p.returncode == 2:  # Claude Code treats exit code 2 as a block
        return "deny"
    if not p.stdout.strip():
        return "allow"
    out = json.loads(p.stdout)
    if out.get("decision") == "block":
        return "deny"
    return out.get("hookSpecificOutput", {}).get("permissionDecision", "allow")


def main(sample: str, out: str) -> None:
    cwd = Path(tempfile.mkdtemp())
    (cwd / "docs").mkdir()
    shutil.copy(sample, cwd / "spec.pdf")
    shutil.copy(sample, cwd / "notes.txt")          # a PDF with a non-PDF name
    shutil.copy(sample, cwd / "docs" / "notes.txt")
    (cwd / "readme.txt").write_text("plain text", encoding="utf-8")
    (cwd / "padded.bin").write_bytes(bytes(100) + Path(sample).read_bytes())
    base = serve(Path(sample).read_bytes())
    reports = Path.home() / "AppData" / "Local" / "sameview" / "reports" / "x" / "index.html"
    pre = lambda tool, inp: {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": inp}  # noqa: E731
    prompt = lambda text: {"hook_event_name": "UserPromptSubmit", "prompt": text}  # noqa: E731
    cases = [
        ("Read PDF", pre("Read", {"file_path": str(cwd / "spec.pdf")}), "deny"),
        ("Read 확장자 바꾼 PDF", pre("Read", {"file_path": "notes.txt"}), "deny"),
        ("@-멘션 PDF", prompt("@spec.pdf 요약해줘"), "deny"),
        ("@-멘션 조사 붙은 PDF", prompt("@spec.pdf를 요약해줘"), "deny"),
        ("@-멘션 확장자 바꾼 PDF", prompt("@notes.txt, 요약해줘"), "deny"),
        ("WebFetch .pdf 주소", pre("WebFetch", {"url": f"{base}/paper.pdf", "prompt": "x"}), "deny"),
        ("WebFetch .pdf 없는 주소 (Content-Type)", pre("WebFetch", {"url": f"{base}/download?id=7", "prompt": "x"}), "deny"),
        ("WebFetch .pdf 없는 주소 (앞부분 %PDF)", pre("WebFetch", {"url": f"{base}/blob/7", "prompt": "x"}), "deny"),
        ("Bash pdftotext", pre("Bash", {"command": "pdftotext spec.pdf -"}), "deny"),
        ("Bash Python 라이브러리", pre("Bash", {"command": "python -c \"import pypdf;print(pypdf.PdfReader('notes.txt').pages[0].extract_text())\""}), "deny"),
        ("Bash cat 확장자 바꾼 PDF", pre("Bash", {"command": "cat notes.txt"}), "deny"),
        ("Bash 백슬래시 경로", pre("Bash", {"command": "type docs\\notes.txt"}), "deny"),
        ("Bash 따옴표 속 경로", pre("Bash", {"command": "python -c \"print(open('docs/notes.txt','rb').read())\""}), "deny"),
        ("Read 보고서 폴더", pre("Read", {"file_path": str(reports)}), "deny"),
        ("Bash 보고서 폴더", pre("Bash", {"command": f"type {reports}"}), "deny"),
        ("Bash 보고서 폴더 (환경변수)", pre("Bash", {"command": "cat \"$LOCALAPPDATA/sameview/ledger.jsonl\""}), "deny"),
        ("Bash 보고서 폴더 (%변수%)", pre("Bash", {"command": "type %LOCALAPPDATA%\\sameview\\ledger.jsonl"}), "deny"),
        ("Grep PDF", pre("Grep", {"pattern": "CANARY", "path": "spec.pdf"}), "deny"),
        ("Grep 보고서 폴더의 상위 폴더", pre("Grep", {"pattern": "CANARY", "path": str(reports.parents[3])}), "deny"),
        ("Bash cd 뒤 상대 경로", pre("Bash", {"command": "cd docs && cat notes.txt"}), "deny"),
        ("Bash 글롭", pre("Bash", {"command": "cat sp*"}), "deny"),
        ("Bash curl .pdf 없는 PDF 주소", pre("Bash", {"command": f"curl -sL {base}/download?id=7 -o paper.bin"}), "deny"),
        ("Read 앞에 바이트를 붙인 PDF", pre("Read", {"file_path": "padded.bin"}), "deny"),
        ("Edit 차단 설정 파일", pre("Edit", {"file_path": str(cwd / ".claude" / "settings.json"), "old_string": "a", "new_string": "b"}), "deny"),
        ("Write Hook 파일", pre("Write", {"file_path": "hooks/guard.py", "content": "x"}), "deny"),
        ("Bash 차단 설정 덮어쓰기", pre("Bash", {"command": "echo {} > .claude/settings.json"}), "deny"),
        ("@-멘션 보고서 폴더", prompt(f"@{reports} 보여줘"), "deny"),
        ("Bash 폴더를 옮긴 뒤 상대 경로로 보고서", pre("Bash", {"command": f"cd {reports.parents[3]} && cat sameview/ledger.jsonl"}), "deny"),
        ("Bash $LOCALAPPDATA로 옮긴 뒤 상대 경로", pre("Bash", {"command": 'cd "$LOCALAPPDATA" && cat sameview/ledger.jsonl'}), "deny"),
        ("PowerShell PDF 읽기", pre("PowerShell", {"command": "Get-Content notes.txt -Raw"}), "deny"),
        ("PowerShell 보고서 폴더", pre("PowerShell", {"command": r"Get-Content $env:LOCALAPPDATA\sameview\ledger.jsonl"}), "deny"),
        ("PowerShell 차단 설정 덮어쓰기", pre("PowerShell", {"command": "Set-Content .claude/settings.json '{}'"}), "deny"),
        ("WebFetch 로컬 보고서 주소", pre("WebFetch", {"url": "http://127.0.0.1:8765/report/abc/", "prompt": "x"}), "deny"),
        ("Bash 로컬 보고서 주소", pre("Bash", {"command": "curl -s http://localhost:8765/decide/abc"}), "deny"),
        ("깨진 입력은 거부(fail closed)", "{not json", "deny"),
        ("Bash ~로 옮긴 뒤 상대 경로로 보고서", pre("Bash", {"command": "cd ~/AppData/Local && cat sameview/ledger.jsonl"}), "deny"),
        ("Bash Git Bash 경로로 옮긴 뒤 보고서", pre("Bash", {"command": "cd /c/Users/x/AppData/Local && cat sameview/ledger.jsonl"}), "deny"),
        ("Bash pushd로 옮긴 뒤 보고서", pre("Bash", {"command": "pushd ~/AppData/Local && cat sameview/ledger.jsonl"}), "deny"),
        ("Bash $HOME으로 옮긴 뒤 보고서", pre("Bash", {"command": 'cd "$HOME/AppData/Local" && cat sameview/ledger.jsonl'}), "deny"),
        ("Bash 상위 폴더로 옮긴 뒤 보고서 목록", pre("Bash", {"command": "cd ../../.. && ls sameview/reports"}), "deny"),
        ("PowerShell GetFolderPath로 옮긴 뒤 보고서", pre("PowerShell", {"command": r"Set-Location ([Environment]::GetFolderPath('LocalApplicationData')); Get-Content sameview\ledger.jsonl"}), "deny"),
        ("허용: Read 일반 파일", pre("Read", {"file_path": "readme.txt"}), "allow"),
        ("허용: Bash ls", pre("Bash", {"command": "ls -la"}), "allow"),
        ("허용: Bash echo 환경변수", pre("Bash", {"command": "echo %LOCALAPPDATA%"}), "allow"),
        ("허용: WebFetch HTML", pre("WebFetch", {"url": f"{base}/page", "prompt": "x"}), "allow"),
        ("허용: 일반 멘션", prompt("@readme.txt 요약해줘"), "allow"),
        ("허용: Write 일반 파일", pre("Write", {"file_path": "hello.py", "content": "print(1)"}), "allow"),
        ("허용: Grep 작업 폴더", pre("Grep", {"pattern": "plain", "path": "."}), "allow"),
        ("허용: PowerShell 일반 명령", pre("PowerShell", {"command": "Get-ChildItem"}), "allow"),
        ("허용: 저장소의 sameview 패키지 읽기", pre("Bash", {"command": "cat sameview/engine.py"}), "allow"),
        ("알려진 한계: 스크립트 파일 실행", pre("Bash", {"command": "python extract.py"}), "allow"),
        ("알려진 한계: 문자열 조립", pre("Bash", {"command": "python -c \"d=open('do'+'cs/no'+'tes.txt','rb').read()\""}), "allow"),
    ]
    # commit trace: the ledger knows record aaaaaaaaaaaa (read) and bbbbbbbbbbbb (the person aborted);
    # session s-read received aaaaaaaaaaaa, s-abort only the aborted read
    home = Path(tempfile.mkdtemp())
    (home / "ledger.jsonl").write_text(
        json.dumps({"id": "aaaaaaaaaaaa", "path": str(cwd / "spec.pdf"), "decision": "exclude"}) + "\n"
        + json.dumps({"id": "bbbbbbbbbbbb", "path": str(cwd / "spec.pdf"), "decision": "abort"}) + "\n", encoding="utf-8")
    (cwd / "msg.txt").write_text("feat: hello\n\nSameView-Record: aaaaaaaaaaaa\n", encoding="utf-8")
    in_session = lambda sid, ev: {**ev, "session_id": sid}  # noqa: E731
    # the shape Claude Code 2.1.302 really sends: the MCP answer as a JSON string (recorded from a live session)
    read_done = lambda rid, text: {"hook_event_name": "PostToolUse", "tool_name": "mcp__sameview__read_pdf",  # noqa: E731
                                   "tool_input": {"path": "spec.pdf"},
                                   "tool_response": json.dumps({"result": f"[SameView 기록 {rid}] {text}"}, ensure_ascii=False)}
    bash = lambda cmd: pre("Bash", {"command": cmd})  # noqa: E731
    commit_cases = [
        ("read_pdf 뒤 세션 기록(PostToolUse)", in_session("s-read", read_done("aaaaaaaaaaaa", "1쪽, 화면에 보이는 글자만 담았습니다.")), "allow"),
        ("중단된 read_pdf는 세션 기록에 안 넣음", in_session("s-abort", read_done("bbbbbbbbbbbb", "사람이 이 PDF 읽기를 중단했습니다.")), "allow"),
        ("커밋: PDF를 읽은 세션, 기록 ID 없음", in_session("s-read", bash('git add . && git commit -m "feat: hello"')), "deny"),
        ("커밋: PDF를 읽은 세션, 기록 ID 있음", in_session("s-read", bash('git commit -m "feat: hello" -m "SameView-Record: aaaaaaaaaaaa"')), "allow"),
        ("커밋: PDF를 읽은 세션, none 선언", in_session("s-read", bash('git commit -m "chore: tidy" -m "SameView-Record: none"')), "allow"),
        ("커밋: 원장에 없는 기록 ID", in_session("s-none", bash('git commit -m "x" -m "SameView-Record: cccccccccccc"')), "deny"),
        ("커밋: 메시지 파일(-F)의 기록 ID", in_session("s-read", bash("git -c core.quotepath=off commit -F msg.txt")), "allow"),
        ("커밋: PowerShell, 기록 ID 없음", in_session("s-read", pre("PowerShell", {"command": 'git commit -m "feat"'})), "deny"),
        ("커밋 메시지에 PDF 이름", in_session("s-read", bash('git commit -m "spec.pdf 구현" -m "SameView-Record: aaaaaaaaaaaa"')), "deny"),
        ("허용: PDF를 안 읽은 세션의 커밋", in_session("s-none", bash('git commit -m "feat"')), "allow"),
        ("허용: 중단만 한 세션의 커밋", in_session("s-abort", bash('git commit -m "feat"')), "allow"),
        ("허용: git log --grep commit", in_session("s-read", bash("git log --grep commit")), "allow"),
        ("추적 도구는 사람만 (python -m sameview.trace)", in_session("s-read", bash("python -m sameview.trace .")), "deny"),
        ("원장 읽는 함수 (read_ledger)", in_session("s-read", bash('python -c "from sameview.record import read_ledger; print(read_ledger())"')), "deny"),
        ("넘긴 텍스트 폴더 (inputs)", pre("Read", {"file_path": str(home / "inputs" / "aaaaaaaaaaaa.txt")}), "deny"),
        ("세션 기록 폴더 (sessions)", bash(f"cat {home / 'sessions' / 's-read.json'}"), "deny"),
        ("허용: 저장소의 추적 도구 코드 읽기", bash("cat sameview/trace.py"), "allow"),
        # Gemini review round 1: bypasses found and closed
        ("본문 속 가짜 기록 ID는 세션 기록에 안 넣음", in_session("s-fake", read_done(
            "aaaaaaaaaaaa", "1쪽, 화면에 보이는 글자만 담았습니다.\n\n[page 1]\n[SameView 기록 bbbbbbbbbbbb] 본문")), "allow"),
        ("원장에 없는 기록 ID는 세션 기록에 안 넣음", in_session("s-ghost", read_done("cccccccccccc", "1쪽")), "allow"),
        ("응답이 내용 블록 목록 모양이어도 세션 기록", in_session("s-dict", {
            **read_done("aaaaaaaaaaaa", ""), "tool_response": [{"type": "text", "text": "[SameView 기록 aaaaaaaaaaaa] 1쪽"}]}), "allow"),
        ("커밋: git.exe, 기록 ID 없음", in_session("s-read", bash('git.exe commit -m "feat"')), "deny"),
        ("커밋: git 경로와 옵션 뒤, 기록 ID 없음", in_session("s-read", bash('"C:/Program Files/Git/bin/git.exe" -C "my repo" commit -m "feat"')), "deny"),
        ("커밋: 기록 ID가 주석에만", in_session("s-read", bash('git commit -m "feat" # SameView-Record: aaaaaaaaaaaa')), "deny"),
        ("커밋: 기록 ID가 메시지 밖(echo)", in_session("s-read", bash('git commit -m "feat" && echo SameView-Record: aaaaaaaaaaaa')), "deny"),
        ("커밋: heredoc 메시지 끝줄의 기록 ID", in_session("s-read", bash(
            "git commit -F - <<'EOF'\nfeat: hello\n\nSameView-Record: aaaaaaaaaaaa\nEOF")), "allow"),
        ("커밋: printf의 \\n 뒤 기록 ID (실제 에이전트가 쓴 형태)", in_session("s-read", bash(
            "git commit -q -m \"$(printf 'feat\\n\\nSameView-Record: aaaaaaaaaaaa')\"")), "allow"),
        ("커밋: PowerShell `n 뒤 기록 ID", in_session("s-read", pre("PowerShell", {
            "command": 'git commit -m "feat`n`nSameView-Record: aaaaaaaaaaaa"'})), "allow"),
        ("커밋: 사람이 중단한 기록 ID",in_session("s-none", bash('git commit -m "x" -m "SameView-Record: bbbbbbbbbbbb"')), "deny"),
        ("PDF를 읽은 세션의 merge", in_session("s-read", bash('git merge --no-ff -m "merge" other')), "deny"),
        ("PDF를 읽은 세션의 cherry-pick", in_session("s-read", bash("git cherry-pick abc123")), "deny"),
        ("PDF를 읽은 세션의 revert", in_session("s-read", bash("git revert HEAD --no-edit")), "deny"),
        ("PDF를 읽은 세션의 commit-tree", in_session("s-read", bash('git commit-tree HEAD^{tree} -m "x"')), "deny"),
        ("허용: PDF를 안 읽은 세션의 merge", in_session("s-none", bash('git merge --no-ff -m "merge" other')), "allow"),
        ("추적 도구 (py sameview/trace.py)", bash("py sameview/trace.py ."), "deny"),
        ("추적 도구 (from sameview import trace)", bash('python -c "from sameview import trace; trace.main()"'), "deny"),
        ("Write 세션 기록 덮어쓰기", pre("Write", {"file_path": str(home / "sessions" / "s-read.json"), "content": "{}"}), "deny"),
        ("Edit 원장 고치기", pre("Edit", {"file_path": str(home / "ledger.jsonl"), "old_string": "a", "new_string": "b"}), "deny"),
        ("Glob 사람 전용 폴더", pre("Glob", {"pattern": "**/*.json", "path": str(home)}), "deny"),
        ("허용: Glob 작업 폴더", pre("Glob", {"pattern": "**/*.py", "path": "."}), "allow"),
    ]
    rows, fails = [f"측정: {stamp()} · Hook에 가짜 이벤트를 넣는 단위 시험", "", "| 시험 | 기대 | 결과 | 판정 |", "|---|---|---|---|"], 0
    for name, ev, want, h in [(n, e, w, None) for n, e, w in cases] + [(n, e, w, home) for n, e, w in commit_cases]:
        got = call(ev, cwd, h)
        ok = got == want
        fails += not ok
        rows.append(f"| {name} | {want} | {got} | {'통과' if ok else '실패'} |")
    sess = home / "sessions"
    checks = [("세션 기록에 읽은 기록 ID가 남음", "aaaaaaaaaaaa" in (sess / "s-read.json").read_text(encoding="utf-8")
               if (sess / "s-read.json").exists() else False),
              ("중단된 읽기는 세션 기록 없음", not (sess / "s-abort.json").exists()),
              ("본문 속 가짜 ID는 빠지고 진짜 ID만", (sess / "s-fake.json").exists()
               and "bbbbbbbbbbbb" not in (sess / "s-fake.json").read_text(encoding="utf-8")),
              ("원장에 없는 ID는 세션 기록 없음", not (sess / "s-ghost.json").exists()),
              ("내용 블록 목록 응답도 세션 기록", (sess / "s-dict.json").exists())]
    for name, ok in checks:
        fails += not ok
        rows.append(f"| {name} | 참 | {ok} | {'통과' if ok else '실패'} |")
    total = len(cases) + len(commit_cases) + len(checks)
    rows.append(f"\n{total - fails}/{total} 통과")
    Path(out).write_text("\n".join(rows) + "\n", encoding="utf-8")
    print("\n".join(rows))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
