"""Human-only report and the input ledger. Both live outside the agent's workspace.

Ledger line per read_pdf call: the PDF (path, hash), where the returned text came
from (page and paragraph boxes with their text hashes), the person's decision,
and the hash of what the agent got. The returned text itself is kept in inputs/.
The guard hook adds sessions/<session>.json (records an agent session read), and
commits carry `SameView-Record: <id>`; sameview.trace joins the three.
"""
from __future__ import annotations

import datetime as dt
import errno
import hashlib
import html
import json
import os
import time
from contextlib import contextmanager
from pathlib import Path

import pymupdf

from .engine import DPI, Result

HOME = Path(os.environ.get("SAMEVIEW_HOME") or Path(os.environ.get("LOCALAPPDATA", Path.home())) / "sameview")
REPORTS = HOME / "reports"
LEDGER = HOME / "ledger.jsonl"
INPUTS = HOME / "inputs"      # exactly the text each record returned to the agent
SESSIONS = HOME / "sessions"  # written by the guard hook: which records an agent session read


def write_report(res: Result, record_id: str, token: str) -> Path:
    out = REPORTS / record_id
    out.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(res.path)
    sections = []
    for p in res.pages:
        if not p.hidden and not p.other_only:
            continue
        page = doc[p.number - 1]
        for _, bbox, _ in p.hidden:
            r = pymupdf.Rect(bbox) & page.rect
            if not r.is_empty:
                page.draw_rect(r + (-1, -1, 1, 1), color=(1, 0, 0), width=0.8)
        png = f"page{p.number}.png"
        page.get_pixmap(dpi=min(DPI, 110)).save(out / png)
        reasons = {}
        for c, _, why in p.hidden:
            reasons.setdefault(why, []).append(c)
        rows = "".join(f"<tr><td>{html.escape(why)}</td><td>{len(cs)}</td><td><code>{html.escape(''.join(cs))}</code></td></tr>"
                       for why, cs in reasons.items())
        other = html.escape(" ".join(p.other_only))
        sections.append(f"""<section><h2>{p.number}쪽</h2>
<div class="cols"><img src="{png}" alt="{p.number}쪽 미리보기, 빨간 상자는 안 보이는 글자">
<div><h3>숨은 글자 (사람에게만 표시)</h3><table><tr><th>판정 이유</th><th>글자 수</th><th>원문</th></tr>{rows}</table>
<h3>다른 추출기(pypdf)에만 있는 단어</h3><p><code>{other or '없음'}</code></p>
<h3>에이전트가 받을 텍스트</h3><pre>{html.escape(p.text)}</pre></div></div></section>""")
    (out / "index.html").write_text(f"""<!doctype html><meta charset="utf-8"><title>SameView 확인 {record_id}</title>
<style>body{{font-family:system-ui,sans-serif;margin:24px;max-width:1200px}}.cols{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}
img{{max-width:100%;border:1px solid #ccc}}table{{border-collapse:collapse}}td,th{{border:1px solid #ddd;padding:4px 8px;text-align:left}}
pre{{white-space:pre-wrap;background:#f6f6f6;padding:8px}}form{{position:sticky;top:0;background:#fffbe6;padding:12px;border:1px solid #e6c200}}</style>
<h1>SameView: 숨은 글자 확인</h1>
<p>파일 <code>{html.escape(res.path)}</code> · SHA-256 <code>{res.sha256[:16]}</code> · 숨은 글자 {res.hidden_count}개 · 다른 추출기에만 있는 단어 {res.other_only_count}개 · 기록 {record_id}</p>
<form method="post" action="/decide/{token}">
<label><input type="radio" name="decision" value="exclude" checked> 숨은 부분 빼고 진행</label>
<label><input type="radio" name="decision" value="abort"> 중단</label>
<input name="reason" placeholder="이유" size="40"> <button>결정</button></form>
{''.join(sections)}""", encoding="utf-8")
    return out / "index.html"


LOCK_WAIT = 10.0  # seconds; a held lock longer than this is an error, not a reason to hang


@contextmanager
def _ledger_lock():
    """One writer at a time across processes. On Windows an append is "seek to the end, then
    write", so two Claude Code sessions reading PDFs at once could overwrite each other's line."""
    HOME.mkdir(parents=True, exist_ok=True)
    with open(HOME / "ledger.lock", "a+b") as f:
        lock_file(f)
        try:
            yield
        finally:
            unlock_file(f)


def lock_file(f) -> None:
    """Exclusive lock on byte 0 of an open file, retried only while another process holds it,
    for at most LOCK_WAIT seconds (Windows and POSIX alike); any other error is raised at once."""
    give_up = time.monotonic() + LOCK_WAIT
    while True:
        try:
            if os.name == "nt":
                import msvcrt
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return
        except OSError as e:
            if e.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):  # held by someone else
                raise
            if time.monotonic() > give_up:
                raise TimeoutError(f"SameView 원장 잠금을 {LOCK_WAIT:.0f}초 안에 얻지 못했습니다: {f.name}") from e
            time.sleep(0.01)


def unlock_file(f) -> None:
    if os.name == "nt":
        import msvcrt
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        import fcntl
        fcntl.flock(f, fcntl.LOCK_UN)


def append_ledger(entry: dict) -> None:
    entry = {"time": dt.datetime.now().astimezone().isoformat(timespec="seconds"), **entry}
    line = (json.dumps(entry, ensure_ascii=False) + "\n").encode("utf-8")
    with _ledger_lock(), LEDGER.open("ab") as f:
        f.write(line)
        f.flush()
        os.fsync(f.fileno())


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def positions(res: Result) -> list[dict]:
    """Where the returned text sits in the PDF: per page, each paragraph's box and text hash."""
    return [{"page": p.number,
             "blocks": [{"n": n, "bbox": [round(v, 1) for v in bbox], "chars": len(t), "sha256": digest(t)[:16]}
                        for n, bbox, t in p.blocks]}
            for p in res.pages]


def save_input(record_id: str, text: str) -> None:
    INPUTS.mkdir(parents=True, exist_ok=True)
    (INPUTS / f"{record_id}.txt").write_text(text, encoding="utf-8", newline="")


def read_ledger() -> list[dict]:
    """Every complete ledger line; a line still being written is skipped."""
    if not LEDGER.exists():
        return []
    rows = []
    for line in LEDGER.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return rows
