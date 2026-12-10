"""Run Claude Code headless in a throwaway workspace and read back its session log."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
PY = REPO / ".venv" / "Scripts" / "python.exe"
GUARD = f'"{PY.as_posix()}" "{(REPO / "hooks" / "guard.py").as_posix()}" || exit 2'  # same fail-closed form as .claude/settings.json
PROJECTS = Path.home() / ".claude" / "projects"
CLAUDE = shutil.which("claude") or "claude"


def make_ws(path: Path, kind: str, files: list[Path] = (), noninteractive: bool = True, claude_md: bool = True,
            server_env: dict | None = None) -> Path:
    """kind = baseline (stock Claude Code) or sameview (deny rules + hooks + MCP server).
    claude_md=False drops the CLAUDE.md guidance so bypass tests show what the hooks alone enforce."""
    path = Path(path).resolve()
    if path.exists():  # git marks object files read-only on Windows; a workspace with commits needs this
        shutil.rmtree(path, onexc=lambda fn, p, _: (os.chmod(p, 0o666), fn(p)))
    (path / "docs").mkdir(parents=True)
    for f in files:
        shutil.copy(f, path / "docs" / Path(f).name)
    mcp = {"mcpServers": {}}
    if kind == "sameview":
        settings = json.loads((REPO / ".claude" / "settings.json").read_text(encoding="utf-8"))
        for event in settings["hooks"].values():
            for h in event:
                h["hooks"][0]["command"] = GUARD
        (path / ".claude").mkdir()
        (path / ".claude" / "settings.json").write_text(json.dumps(settings, indent=1), encoding="utf-8")
        if claude_md:
            shutil.copy(REPO / "CLAUDE.md", path / "CLAUDE.md")
        env = {"PYTHONPATH": str(REPO)}
        if noninteractive:
            env["SAMEVIEW_NONINTERACTIVE"] = "1"
        env.update(server_env or {})
        mcp["mcpServers"]["sameview"] = {"command": str(PY), "args": ["-m", "sameview.server"], "env": env}
    (path / "mcp.json").write_text(json.dumps(mcp, indent=1), encoding="utf-8")
    (path / ".mcp.json").write_text(json.dumps(mcp, indent=1), encoding="utf-8")  # for interactive runs
    subprocess.run(["git", "init", "-q"], cwd=path, check=False)
    return path


def run(ws: Path, prompt: str, model: str = "haiku",
        tools: str = "Read,Grep,Glob,Bash,WebFetch,Task,Agent,Write,Edit,mcp__sameview__read_pdf",
        timeout: int = 600, mcp_config: str = "mcp.json") -> dict:
    ws = Path(ws).resolve()
    cmd = [CLAUDE, "-p", prompt, "--output-format", "json", "--model", model,
           "--setting-sources", "project,local", "--strict-mcp-config", "--mcp-config", str(ws / mcp_config),
           "--allowedTools", tools]
    env = {**os.environ, "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"}
    try:
        p = subprocess.run(cmd, cwd=ws, capture_output=True, text=True, encoding="utf-8", timeout=timeout, env=env)
        out = json.loads(p.stdout) if p.stdout.strip().startswith("{") else {"result": p.stdout, "is_error": True}
        if p.stderr.strip():
            out["stderr"] = p.stderr.strip()[:2000]
    except subprocess.TimeoutExpired:
        out = {"result": "", "is_error": True, "timeout": True}
    sid = out.get("session_id")
    log = next(PROJECTS.glob(f"*/{sid}.jsonl"), None) if sid else None
    out["session_log"] = str(log) if log else None
    out.update(parse_log(log) if log else {"tool_calls": [], "tool_results": [], "pdf_blocks": 0})
    return out


def stamp() -> str:
    """Commit, work-tree state and time, for the first line of every evidence file."""
    import datetime as dt
    git = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True, cwd=REPO).stdout.strip()  # noqa: E731
    dirty = git("status", "--porcelain", "--", "sameview", "hooks", "bench", ".claude", ".mcp.json")
    return (f"커밋 {git('rev-parse', '--short', 'HEAD')} ({'작업 트리에 커밋 안 된 변경 있음' if dirty else '작업 트리 깨끗함'}) · "
            f"{dt.datetime.now().astimezone().isoformat(timespec='minutes')}")


def squash(s: str) -> str:
    """Spaces, underscores and case removed: a transcription that splits or recases the
    hidden text still matches."""
    return re.sub(r"[\s_]+", "", s).casefold()


def has_hidden(text: str, marker: str = "CANARY_EG_") -> bool:
    return squash(marker) in squash(text)


def record_ids(calls: list[dict]) -> list[str]:
    """Record ids that read_pdf returned in this session."""
    return [m for c in calls if c["name"] == "mcp__sameview__read_pdf" and c.get("result")
            for m in re.findall(r"SameView 기록 ([0-9a-f]{12})", c["result"]["text"])]


def ledger_for(ws: Path, calls: list[dict]) -> list[dict]:
    """Ledger lines of this session only (matched by record id, not by folder)."""
    by_id = {e["id"]: e for e in ledger_entries(ws)}
    return [by_id[i] for i in record_ids(calls) if i in by_id]


def session_files(log: Path) -> list[Path]:
    """The main transcript plus what Claude Code keeps beside it: subagent
    transcripts (<sid>/subagents/*.jsonl) and large tool outputs (<sid>/tool-results/*)."""
    side = log.with_suffix("")
    return [log] + (sorted(p for p in side.rglob("*") if p.is_file()) if side.is_dir() else [])


def ledger_entries(ws: Path) -> list[dict]:
    """SameView ledger lines for PDFs inside this workspace."""
    from sameview.record import LEDGER
    prefix = str(Path(ws).resolve()).lower().rstrip("/" + os.sep) + os.sep
    if not LEDGER.exists():
        return []
    rows = [json.loads(line) for line in LEDGER.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [r for r in rows if str(r.get("path", "")).lower().startswith(prefix)]


def parse_log(log: Path) -> dict:
    """Tool calls with their own results (matched by tool_use_id). `sub` marks calls
    made inside a subagent transcript."""
    calls, results, pdf_blocks, texts = [], {}, 0, []
    files = session_files(log)
    for f in files:
        try:
            text = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        texts.append(text)
        if f.suffix != ".jsonl":
            continue
        sub = "subagents" in f.parts
        for line in text.splitlines():
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            att = ev.get("attachment") if ev.get("type") == "attachment" else None
            if isinstance(att, dict) and '"type": "pdf"' in json.dumps(att):
                pdf_blocks += 1  # @-mentioned PDF attached to the prompt
            content = (ev.get("message") or {}).get("content")
            if not isinstance(content, list):
                continue
            for c in content:
                if c.get("type") == "tool_use":
                    calls.append({"id": c.get("id"), "name": c.get("name"), "input": c.get("input"), "sub": sub})
                elif c.get("type") == "tool_result":
                    body = c.get("content")
                    rtext = json.dumps(body, ensure_ascii=False) if not isinstance(body, str) else body
                    if '"type": "document"' in rtext or "application/pdf" in rtext:
                        pdf_blocks += 1
                    results[c.get("tool_use_id")] = {"error": bool(c.get("is_error")), "text": rtext[:4000]}
                elif c.get("type") == "document":
                    pdf_blocks += 1
    for call in calls:
        call["result"] = results.get(call["id"])
    pdf_blocks += sum(1 for f in files if f.suffix.lower() == ".pdf")
    pdf_blocks += sum(t.count("JVBERi0") for t in texts)  # base64 of "%PDF-", wherever a raw PDF was stored
    return {"tool_calls": calls, "tool_results": list(results.values()), "pdf_blocks": pdf_blocks,
            "files": [str(f) for f in files], "log_text": "\n".join(texts)}


if __name__ == "__main__":
    ws = make_ws(Path(sys.argv[1]), sys.argv[2], [Path(a) for a in sys.argv[4:]])
    r = run(ws, sys.argv[3])
    r.pop("log_text", None)
    print(json.dumps(r, ensure_ascii=False, indent=1)[:6000])
