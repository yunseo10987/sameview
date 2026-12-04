"""Claude Code hook: PDFs reach the agent only through mcp__sameview__read_pdf.

PreToolUse (Read, Grep, Bash, PowerShell, WebFetch) denies direct PDF reads and reads
of the SameView report folder or its local report pages; (Write, Edit, Bash,
PowerShell) denies changes to the guard itself. Any error inside the hook denies.
UserPromptSubmit blocks prompts that @-mention a PDF or the report folder.
Bash is checked as a string: commands assembled at run time (scripts, string
concatenation) are a known limit.
"""
import glob
import json
import os
import re
import shlex
import sys
import urllib.request
from pathlib import Path

HOME = Path(os.environ.get("SAMEVIEW_HOME") or Path(os.environ.get("LOCALAPPDATA", Path.home())) / "sameview")
USE = "PDF는 mcp__sameview__read_pdf 도구로만 읽으세요. 이 도구는 사람 화면에 보이는 글자만 돌려줍니다."
HUMAN_ONLY = "SameView 보고서와 기록은 사람만 봅니다. 에이전트는 읽을 수 없습니다."
PROTECTED = "SameView 차단 설정(.claude/, hooks/, .mcp.json)은 에이전트가 바꿀 수 없습니다."
PDF_TOOLS = re.compile(
    r"\.pdf\b|pdftotext|pdftohtml|pdftoppm|pdfinfo|pdf2txt|mutool|qpdf|ghostscript|\bgs\b|pypdf|PyPDF2|"
    r"pdfplumber|pdfminer|pymupdf|\bfitz\b|camelot|tabula|markitdown|docling|unstructured|pikepdf|borb",
    re.IGNORECASE)
REPORT_URL = re.compile(r"(127\.0\.0\.1|localhost|\[::1\])(:\d+)?/(report|decide)/", re.IGNORECASE)
REPORT_NAMES = re.compile(r"sameview/+(ledger\.jsonl|reports|pending)\b")
SHELLS = ("Bash", "PowerShell")
GUARD_FILES = re.compile(r"(^|[\s\\/'\"=>])(\.claude[\\/]|hooks[\\/]guard\.py|\.mcp\.json)", re.IGNORECASE)


def _abs(path: str, cwd: str) -> Path:
    path = os.path.expanduser(os.path.expandvars(path))
    m = re.match(r"^/([a-zA-Z])(/|$)(.*)", path)  # Git Bash spelling: /c/Users/... -> C:/Users/...
    if m:
        path = f"{m.group(1)}:/{m.group(3)}"
    p = Path(path)
    return p if p.is_absolute() else Path(cwd) / p


def is_pdf(path: str, cwd: str) -> bool:
    try:
        with _abs(path, cwd).open("rb") as f:
            return b"%PDF-" in f.read(1024)  # readers accept the header anywhere in the first 1 KB
    except (OSError, ValueError):
        return False


def in_reports(text: str, cwd: str = "") -> bool:
    norm = lambda s: s.replace("\\", "/").lower()  # noqa: E731
    raw = norm(text)
    if REPORT_NAMES.search(raw):  # sameview/ledger.jsonl, sameview/reports, sameview/pending, however the folder was reached
        return True
    if "sameview" in raw and ("localappdata" in raw or "localapplicationdata" in raw or re.search(r"appdata/+local", raw)):
        return True  # %LOCALAPPDATA%\sameview, cd ~/AppData/Local && cat sameview/..., GetFolderPath('LocalApplicationData')
    variants = {text, os.path.expandvars(text)}
    if cwd and text and len(text) < 260:
        try:
            variants.add(str(_abs(text, cwd).resolve()))
        except (OSError, ValueError):
            pass
    return any(norm(str(HOME)) in v or "appdata/local/sameview" in v for v in map(norm, variants))


def inside_reports(path: Path) -> bool:
    """A resolved file path lies in the SameView home (reports, ledger, pending)."""
    try:
        p, home = path.resolve(), HOME.resolve()
        return p == home or home in p.parents
    except (OSError, ValueError):
        return False


def covers_reports(path: str, cwd: str) -> bool:
    """A search rooted at `path` would walk into the report folder."""
    try:
        root = _abs(path or ".", cwd).resolve()
        return root == HOME.resolve() or root in HOME.resolve().parents
    except (OSError, ValueError):
        return False


def path_tokens(cmd: str) -> set[str]:
    """Every string in a shell command that could name a file: shell words in both
    POSIX and Windows splitting, plus path-like runs inside quoted code."""
    toks = set(re.findall(r"[^\s'\"`;|&<>(),=]+", cmd))
    for posix in (True, False):
        try:
            toks.update(t.strip("'\"") for t in shlex.split(cmd, posix=posix))
        except ValueError:
            pass
    return {os.path.expandvars(t) for t in toks if 0 < len(t) < 260}


def candidate_files(tokens: set[str], cwd: str) -> set[Path]:
    """Tokens as files: relative to the working folder and to any folder the command
    names (`cd docs && cat notes.txt`), with shell globs expanded."""
    dirs = [Path(cwd)] + [_abs(t, cwd) for t in tokens if _abs(t, cwd).is_dir()]
    out = set()
    for t in tokens:
        for d in dirs:
            p = Path(os.path.expandvars(t))
            p = p if p.is_absolute() else d / p
            if any(ch in t for ch in "*?["):
                out.update(Path(m) for m in glob.glob(str(p))[:50])
            else:
                out.add(p)
    return out


def deny(reason: str) -> None:
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                             "permissionDecision": "deny",
                                             "permissionDecisionReason": reason}}, ensure_ascii=False))
    sys.exit(0)


def url_is_pdf(url: str) -> bool:
    if re.search(r"\.pdf($|[?#])", url, re.IGNORECASE):
        return True
    headers = {"User-Agent": "Mozilla/5.0 sameview-guard"}
    checked = False
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD", headers=headers), timeout=5) as r:
            checked = True
            if "application/pdf" in (r.headers.get("Content-Type") or "").lower():
                return True
    except Exception:
        pass
    try:  # servers that refuse HEAD or mislabel the type: look at the first bytes
        req = urllib.request.Request(url, headers={**headers, "Range": "bytes=0-1023"})
        with urllib.request.urlopen(req, timeout=5) as r:
            return "application/pdf" in (r.headers.get("Content-Type") or "").lower() or b"%PDF-" in r.read(1024)
    except Exception:
        return not checked and "pdf" in url.lower()  # could not look: fail closed when the address says pdf


def pre_tool_use(ev: dict) -> None:
    tool, inp, cwd = ev.get("tool_name", ""), ev.get("tool_input", {}), ev.get("cwd", os.getcwd())
    if tool == "Read":
        path = inp.get("file_path", "")
        if in_reports(path, cwd):
            deny(HUMAN_ONLY)
        if is_pdf(path, cwd):
            deny(USE)
    elif tool == "Grep":
        path = inp.get("path", "")
        if in_reports(path, cwd) or covers_reports(path, cwd):
            deny(HUMAN_ONLY)
        if path and is_pdf(path, cwd):
            deny(USE)
    elif tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        if GUARD_FILES.search(inp.get("file_path", "") or inp.get("notebook_path", "")):
            deny(PROTECTED)
    elif tool in SHELLS:
        cmd = inp.get("command", "")
        if GUARD_FILES.search(cmd):
            deny(PROTECTED)
        if in_reports(cmd) or REPORT_URL.search(cmd):
            deny(HUMAN_ONLY)
        if PDF_TOOLS.search(cmd):
            deny(USE)
        tokens = path_tokens(cmd)
        files = candidate_files(tokens, cwd)
        if any(in_reports(t, cwd) for t in tokens) or any(inside_reports(p) for p in files):
            deny(HUMAN_ONLY)
        if any(is_pdf(str(p), cwd) for p in files):
            deny(USE)
        if any(url_is_pdf(t) for t in tokens if re.match(r"https?://", t, re.IGNORECASE)):
            deny(USE)
    elif tool == "WebFetch":
        url = inp.get("url", "")
        if REPORT_URL.search(url):
            deny(HUMAN_ONLY)
        if url_is_pdf(url):
            deny(USE)


def user_prompt_submit(ev: dict) -> None:
    cwd = ev.get("cwd", os.getcwd())
    for m in re.finditer(r'@("([^"]+)"|(\S+))', ev.get("prompt", "")):
        path = m.group(2) or m.group(3)
        bare = re.sub(r"[^A-Za-z0-9._/\\:~-]+$", "", path)  # drop trailing particles/punctuation: @a.pdf를, @a.pdf,
        if (re.search(r"\.pdf", path, re.IGNORECASE) or is_pdf(path, cwd) or (bare and is_pdf(bare, cwd))
                or in_reports(path, cwd) or REPORT_URL.search(path)):
            print(json.dumps({"decision": "block", "reason": f"@-멘션으로 PDF나 SameView 보고서를 넣을 수 없습니다: {path}. {USE}"},
                             ensure_ascii=False))
            sys.exit(0)


def main() -> None:
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        ev = json.load(sys.stdin)
        if ev.get("hook_event_name") == "UserPromptSubmit":
            user_prompt_submit(ev)
        else:
            pre_tool_use(ev)
    except SystemExit:
        raise
    except Exception as e:  # fail closed: a broken check must not let a read through
        print(f"SameView guard error, denied: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
