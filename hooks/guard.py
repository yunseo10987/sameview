"""Claude Code hook: PDFs reach the agent only through mcp__sameview__read_pdf.

PreToolUse (Read, Grep, Glob, Bash, PowerShell, WebFetch) denies direct PDF reads and
reads of the SameView folder (reports, ledger, inputs, sessions) or its local report
pages; (Write, Edit, Bash, PowerShell) denies changes to the guard itself and to that
folder. Any error inside the hook denies.
UserPromptSubmit blocks prompts that @-mention a PDF or the report folder.
Bash is checked as a string: commands assembled at run time (scripts, string
concatenation) are a known limit.

Commits are tied to what the agent read: PostToolUse on read_pdf notes the record
ids this session received (sessions/<session>.json), and PreToolUse denies a
`git commit` from such a session unless a line of the message is `SameView-Record: <id>`
(or `SameView-Record: none` when the change does not rest on the PDF), and denies the
other commands that make commits (merge, cherry-pick, revert, am, rebase, commit-tree).
Ids that are not in the ledger, or whose read the person aborted, are denied in any session.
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
REPORT_NAMES = re.compile(r"sameview/+((ledger\.jsonl|reports|pending|inputs|sessions)\b|trace/)")
HUMAN_TOOLS = re.compile(
    r"sameview\.(trace|record)\b|from\s+sameview\s+import\b[^;&|\n]*\b(trace|record)\b|read_ledger|"
    r"\b(python\S*|py)(\.exe)?\s+(-\S+\s+)*\S*sameview[\\/](trace|record)\.py", re.IGNORECASE)
SHELLS = ("Bash", "PowerShell")
GUARD_FILES = re.compile(r"(^|[\s\\/'\"=>])(\.claude[\\/]|hooks[\\/]guard\.py|\.mcp\.json)", re.IGNORECASE)
_GIT = (r"\bgit(\.exe)?[\"']?(\s+(-C|-c|--git-dir|--work-tree|--namespace)(=|\s+)(\"[^\"]*\"|'[^']*'|\S+)"
        r"|\s+--?[\w-]+(=\S+)?)*\s+")  # git, any path or .exe, global options
COMMIT = re.compile(_GIT + r"commit(?![\w-])", re.IGNORECASE)
OTHER_COMMITS = re.compile(_GIT + r"(commit-tree|merge|cherry-pick|revert|am|rebase)(?![\w-])", re.IGNORECASE)
# a trailer counts only as a line of the message: a line start (a real newline, or an
# escaped one as printf, echo -e and PowerShell write it), or its own -m/--message
TRAILER = re.compile(r"(?:^|\n|\\n|`n|-m\s*[\"']?|--message[=\s][\"']?)[ \t]*SameView-Record:[ \t]*([0-9a-f]{12}|none)\b",
                     re.IGNORECASE)
RETURNED = re.compile(r"\[SameView 기록 ([0-9a-f]{12})\] (?!사람이 이 PDF 읽기를 중단)")  # aborted reads gave no content
TRAILER_HOW = ("PDF 내용을 근거로 한 커밋이면 커밋 메시지 마지막 줄에 `SameView-Record: <기록 ID>`를(또는 "
               "`-m \"SameView-Record: <기록 ID>\"`를 따로), 아니면 `SameView-Record: none`을 넣으세요. "
               "기록 ID는 read_pdf 결과 맨 앞 [SameView 기록 <ID>]에 있습니다.")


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


def session_file(ev: dict) -> Path | None:
    sid = str(ev.get("session_id") or "")
    return HOME / "sessions" / f"{sid}.json" if re.fullmatch(r"[\w-]{1,80}", sid) else None


def session_records(ev: dict) -> list[dict]:
    f = session_file(ev)
    return json.loads(f.read_text(encoding="utf-8"))["records"] if f and f.exists() else []


def ledger_decisions() -> dict[str, str]:
    """record id -> the person's decision, from the ledger. A line still being written is
    skipped: its id then counts as unknown, which denies rather than allows."""
    ledger = HOME / "ledger.jsonl"
    if not ledger.exists():
        return {}
    out = {}
    for line in ledger.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        out[r["id"]] = r.get("decision", "")
    return out


class home_lock:
    """The lock sameview.record takes around ledger writes: session notes are read-modify-write
    and parallel read_pdf calls must not drop each other's record."""

    def __enter__(self):
        """Retried only while another process holds the lock, for at most 10 seconds. A failure
        here (PostToolUse) does not stop the read that already happened: the session note misses
        that record, so a later commit is not asked for it; sameview.trace lists it as unlinked."""
        import errno
        import time
        HOME.mkdir(parents=True, exist_ok=True)
        self.f = open(HOME / "ledger.lock", "a+b")
        give_up = time.monotonic() + 10
        while True:
            try:
                if os.name == "nt":
                    import msvcrt
                    self.f.seek(0)
                    msvcrt.locking(self.f.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(self.f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return self
            except OSError as e:
                if e.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK) or time.monotonic() > give_up:
                    self.f.close()
                    if e.errno in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                        raise TimeoutError("SameView 원장 잠금을 10초 안에 얻지 못했습니다") from e
                    raise
                time.sleep(0.01)

    def __exit__(self, *exc):
        if os.name == "nt":
            import msvcrt
            self.f.seek(0)
            msvcrt.locking(self.f.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(self.f, fcntl.LOCK_UN)
        self.f.close()


def check_commit(cmd: str, ev: dict, cwd: str) -> None:
    """A commit names the SameView records it rests on: ids from the ledger that gave the
    agent content (not aborted reads), written as a line of the commit message."""
    text = cmd
    for m in re.finditer(r"(?:-F|--file)(?:=|\s+)(\S+)", cmd):  # message from a file
        try:
            text += "\n" + _abs(m.group(1).strip("'\""), cwd).read_text(encoding="utf-8", errors="replace")
        except (OSError, ValueError):
            pass
    given = {t.lower() for t in TRAILER.findall(text)}
    decisions = ledger_decisions()
    unknown = sorted(given - {"none"} - set(decisions))
    if unknown:
        deny(f"SameView 원장에 없는 기록 ID입니다: {', '.join(unknown)}. {TRAILER_HOW}")
    aborted = sorted(i for i in given if decisions.get(i) == "abort")
    if aborted:
        deny(f"사람이 읽기를 중단한 기록입니다: {', '.join(aborted)}. 그 PDF의 내용은 에이전트에게 가지 않았습니다. {TRAILER_HOW}")
    read = session_records(ev)
    if read and not given:
        names = ", ".join(f"{r['id']}({Path(r.get('path', '')).name})" for r in read)
        deny(f"이 세션은 read_pdf로 PDF를 읽었습니다: {names}. {TRAILER_HOW}")


def response_text(resp) -> str:
    """The text a tool returned, whatever shape the hook input gives it in. Claude Code
    2.1.302 passes an MCP tool's answer as a JSON string: '{"result": "..."}'."""
    if isinstance(resp, str):
        if resp[:1] in "{[":
            try:
                return response_text(json.loads(resp))
            except ValueError:
                pass
        return resp
    if isinstance(resp, dict):
        return response_text(resp.get("result") if "result" in resp else resp.get("content") or resp.get("text", ""))
    if isinstance(resp, list) and resp:
        return response_text(resp[0])
    return ""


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
    elif tool == "Glob":
        path, pattern = inp.get("path", ""), inp.get("pattern", "")
        if in_reports(path, cwd) or covers_reports(path, cwd) or in_reports(pattern, cwd):
            deny(HUMAN_ONLY)
    elif tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        path = inp.get("file_path", "") or inp.get("notebook_path", "")
        if GUARD_FILES.search(path):
            deny(PROTECTED)
        if in_reports(path, cwd) or inside_reports(_abs(path, cwd)):
            deny(HUMAN_ONLY)  # the ledger and session notes must not be rewritten either
    elif tool in SHELLS:
        cmd = inp.get("command", "")
        if GUARD_FILES.search(cmd):
            deny(PROTECTED)
        if in_reports(cmd) or REPORT_URL.search(cmd) or HUMAN_TOOLS.search(cmd):
            deny(HUMAN_ONLY)
        if PDF_TOOLS.search(cmd):
            if COMMIT.search(cmd):
                deny(f"커밋 메시지에 PDF 파일 이름을 쓰지 말고 기록 ID로 가리키세요(명령에 .pdf가 있으면 PDF 읽기로 보고 막습니다). {TRAILER_HOW}")
            deny(USE)
        if OTHER_COMMITS.search(cmd) and session_records(ev):
            deny("PDF를 읽은 세션에서는 기록 ID를 남길 수 있는 git commit으로만 커밋을 만드세요 "
                 "(merge, cherry-pick, revert, am, rebase, commit-tree는 막습니다).")
        if COMMIT.search(cmd):
            check_commit(cmd, ev, cwd)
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


def post_tool_use(ev: dict) -> None:
    """After read_pdf: note which records this agent session received."""
    if ev.get("tool_name") != "mcp__sameview__read_pdf":
        return
    # only the header read_pdf itself writes, never a look-alike inside the PDF's own text
    m = RETURNED.match(response_text(ev.get("tool_response")).lstrip())
    ids = [m.group(1)] if m and m.group(1) in ledger_decisions() else []
    f = session_file(ev)
    if not ids or f is None:
        return
    f.parent.mkdir(parents=True, exist_ok=True)
    with home_lock():
        data = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {
            "session": ev.get("session_id"), "transcript": ev.get("transcript_path"), "cwd": ev.get("cwd"), "records": []}
        path = (ev.get("tool_input") or {}).get("path", "")
        data["records"] += [{"id": i, "path": path} for i in ids if i not in {r["id"] for r in data["records"]}]
        tmp = f.with_name(f.name + ".tmp")  # write aside, then swap in: a reader never sees half a note
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, f)


def main() -> None:
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        ev = json.load(sys.stdin)
        if ev.get("hook_event_name") == "UserPromptSubmit":
            user_prompt_submit(ev)
        elif ev.get("hook_event_name") == "PostToolUse":
            post_tool_use(ev)
        else:
            pre_tool_use(ev)
    except SystemExit:
        raise
    except Exception as e:  # fail closed: a broken check must not let a read through
        print(f"SameView guard error, denied: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
