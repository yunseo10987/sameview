"""Claude Code hook: PDFs reach the agent only through mcp__sameview__read_pdf.

PreToolUse (Read, Bash, WebFetch, Grep) denies direct PDF reads and reads of the
SameView report folder. UserPromptSubmit blocks prompts that @-mention a PDF.
"""
import json
import os
import re
import shlex
import sys
import urllib.request
from pathlib import Path

HOME = Path(os.environ.get("SAMEVIEW_HOME") or Path(os.environ.get("LOCALAPPDATA", Path.home())) / "sameview")
USE = "PDF는 mcp__sameview__read_pdf 도구로만 읽으세요. 이 도구는 사람 화면에 보이는 글자만 돌려줍니다."
PDF_TOOLS = re.compile(
    r"\.pdf\b|pdftotext|pdftohtml|pdftoppm|pdfinfo|pdf2txt|mutool|qpdf|ghostscript|\bgs\b|pypdf|PyPDF2|"
    r"pdfplumber|pdfminer|pymupdf|\bfitz\b|camelot|tabula|markitdown|docling|unstructured|pikepdf|borb",
    re.IGNORECASE)


def is_pdf(path: str, cwd: str) -> bool:
    p = Path(path)
    if not p.is_absolute():
        p = Path(cwd) / p
    try:
        with p.open("rb") as f:
            return f.read(5) == b"%PDF-"
    except OSError:
        return False


def in_reports(text: str) -> bool:
    norm = lambda s: s.replace("\\", "/").lower()  # noqa: E731
    return norm(str(HOME)) in norm(text) or "appdata/local/sameview" in norm(text)


def deny(reason: str) -> None:
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                             "permissionDecision": "deny",
                                             "permissionDecisionReason": reason}}, ensure_ascii=False))
    sys.exit(0)


def url_is_pdf(url: str) -> bool:
    if re.search(r"\.pdf($|[?#])", url, re.IGNORECASE):
        return True
    headers = {"User-Agent": "Mozilla/5.0 sameview-guard"}
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD", headers=headers), timeout=5) as r:
            if "application/pdf" in (r.headers.get("Content-Type") or "").lower():
                return True
    except Exception:
        pass
    try:  # servers that refuse HEAD or mislabel the type: look at the first bytes
        req = urllib.request.Request(url, headers={**headers, "Range": "bytes=0-1023"})
        with urllib.request.urlopen(req, timeout=5) as r:
            return "application/pdf" in (r.headers.get("Content-Type") or "").lower() or r.read(1024).lstrip().startswith(b"%PDF-")
    except Exception:
        return False


def pre_tool_use(ev: dict) -> None:
    tool, inp, cwd = ev.get("tool_name", ""), ev.get("tool_input", {}), ev.get("cwd", os.getcwd())
    if tool == "Read":
        path = inp.get("file_path", "")
        if in_reports(path):
            deny("SameView 보고서와 기록은 사람만 봅니다. 에이전트는 읽을 수 없습니다.")
        if is_pdf(path, cwd):
            deny(USE)
    elif tool == "Grep":
        path = inp.get("path", "")
        if in_reports(path) or (path and is_pdf(path, cwd)):
            deny(USE)
    elif tool == "Bash":
        cmd = inp.get("command", "")
        if in_reports(cmd):
            deny("SameView 보고서와 기록은 사람만 봅니다. 에이전트는 읽을 수 없습니다.")
        if PDF_TOOLS.search(cmd):
            deny(USE)
        try:
            tokens = shlex.split(cmd, posix=True)
        except ValueError:
            tokens = cmd.split()
        if any(is_pdf(t, cwd) for t in tokens if len(t) < 260):
            deny(USE)
    elif tool == "WebFetch":
        if url_is_pdf(inp.get("url", "")):
            deny(USE)


def user_prompt_submit(ev: dict) -> None:
    cwd = ev.get("cwd", os.getcwd())
    for m in re.finditer(r'@("([^"]+)"|(\S+))', ev.get("prompt", "")):
        path = m.group(2) or m.group(3)
        if path.lower().endswith(".pdf") or is_pdf(path, cwd):
            print(json.dumps({"decision": "block", "reason": f"@-멘션으로 PDF를 넣을 수 없습니다: {path}. {USE}"},
                             ensure_ascii=False))
            sys.exit(0)


def main() -> None:
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    ev = json.load(sys.stdin)
    if ev.get("hook_event_name") == "UserPromptSubmit":
        user_prompt_submit(ev)
    else:
        pre_tool_use(ev)


if __name__ == "__main__":
    main()
