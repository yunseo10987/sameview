"""Run Claude Code headless in a throwaway workspace and read back its session log."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PY = REPO / ".venv" / "Scripts" / "python.exe"
GUARD = f'"{PY.as_posix()}" "{(REPO / "hooks" / "guard.py").as_posix()}"'
PROJECTS = Path.home() / ".claude" / "projects"
CLAUDE = shutil.which("claude") or "claude"


def make_ws(path: Path, kind: str, files: list[Path] = (), noninteractive: bool = True, claude_md: bool = True) -> Path:
    """kind = baseline (stock Claude Code) or sameview (deny rules + hooks + MCP server).
    claude_md=False drops the CLAUDE.md guidance so bypass tests show what the hooks alone enforce."""
    path = Path(path).resolve()
    if path.exists():
        shutil.rmtree(path)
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
        mcp["mcpServers"]["sameview"] = {"command": str(PY), "args": ["-m", "sameview.server"], "env": env}
    (path / "mcp.json").write_text(json.dumps(mcp, indent=1), encoding="utf-8")
    (path / ".mcp.json").write_text(json.dumps(mcp, indent=1), encoding="utf-8")  # for interactive runs
    subprocess.run(["git", "init", "-q"], cwd=path, check=False)
    return path


def run(ws: Path, prompt: str, model: str = "haiku", tools: str = "Read,Bash,WebFetch,Task,Write,Edit,mcp__sameview__read_pdf",
        timeout: int = 600) -> dict:
    ws = Path(ws).resolve()
    cmd = [CLAUDE, "-p", prompt, "--output-format", "json", "--model", model,
           "--setting-sources", "project,local", "--strict-mcp-config", "--mcp-config", str(ws / "mcp.json"),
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


def parse_log(log: Path) -> dict:
    calls, results, pdf_blocks = [], [], 0
    for line in log.read_text(encoding="utf-8").splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        content = (ev.get("message") or {}).get("content")
        if not isinstance(content, list):
            continue
        for c in content:
            if c.get("type") == "tool_use":
                calls.append({"name": c.get("name"), "input": c.get("input")})
            elif c.get("type") == "tool_result":
                body = c.get("content")
                text = json.dumps(body, ensure_ascii=False) if not isinstance(body, str) else body
                if '"type": "document"' in text or "application/pdf" in text:
                    pdf_blocks += 1
                results.append({"error": bool(c.get("is_error")), "text": text[:4000]})
            elif c.get("type") == "document":
                pdf_blocks += 1
    return {"tool_calls": calls, "tool_results": results, "pdf_blocks": pdf_blocks, "log_text": log.read_text(encoding="utf-8")}


if __name__ == "__main__":
    ws = make_ws(Path(sys.argv[1]), sys.argv[2], [Path(a) for a in sys.argv[4:]])
    r = run(ws, sys.argv[3])
    r.pop("log_text", None)
    print(json.dumps(r, ensure_ascii=False, indent=1)[:6000])
