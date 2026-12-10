"""SameView MCP server: the only way PDFs reach the agent.

Tool `read_pdf` returns only glyphs that are drawn on screen. When something is
hidden, a person decides to leave it out or to stop (URL-mode elicitation ->
form elicitation -> the report page in a browser), and the hidden content
itself never goes back to the agent.
"""
from __future__ import annotations

import json
import os
import secrets
import threading
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Literal
from urllib.parse import parse_qs

import anyio
from mcp.server.mcpserver import Context, MCPServer
from pydantic import BaseModel, Field

from .engine import analyze
from .record import HOME, REPORTS, append_ledger, digest, positions, save_input, write_report

PENDING = HOME / "pending"  # human-only list of confirmation pages still waiting

server = MCPServer("sameview")
DEFAULT_DECISION = os.environ.get("SAMEVIEW_DEFAULT_DECISION", "exclude")
NONINTERACTIVE = os.environ.get("SAMEVIEW_NONINTERACTIVE") == "1"
NO_BROWSER = os.environ.get("SAMEVIEW_NO_BROWSER") == "1"
WAIT_SECONDS = int(os.environ.get("SAMEVIEW_WAIT_SECONDS", "300"))

DECISIONS = ("exclude", "abort")

# The report is served only under a one-time token that the agent never sees
# (the agent sees the record id), and only until the person has decided.
_tokens: dict[str, str] = {}                      # token -> record id
_decisions: dict[str, tuple[str, str]] = {}       # token -> (decision, reason)
_events: dict[str, threading.Event] = {}
_http: ThreadingHTTPServer | None = None


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep stdio clean for MCP
        pass

    def _send(self, code: int, body: bytes, ctype: str = "text/html; charset=utf-8") -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parts = self.path.split("?")[0].strip("/").split("/")
        if len(parts) not in (2, 3) or parts[0] != "report" or parts[1] not in _tokens:
            self.send_error(404)
            return
        name = parts[2] if len(parts) == 3 else "index.html"
        f = REPORTS / _tokens[parts[1]] / name
        if "/" in name or "\\" in name or ".." in name or not f.is_file():
            self.send_error(404)
            return
        self._send(200, f.read_bytes(), "text/html; charset=utf-8" if f.suffix == ".html" else "image/png")

    def do_POST(self):
        parts = self.path.strip("/").split("/")
        if len(parts) != 2 or parts[0] != "decide" or parts[1] not in _tokens:
            self.send_error(404)
            return
        body = parse_qs(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8"))
        decision = body.get("decision", ["exclude"])[0]
        _decisions[parts[1]] = (decision if decision in DECISIONS else "exclude", body.get("reason", [""])[0])
        _events[parts[1]].set()
        self._send(200, "결정을 기록했습니다. 이 창을 닫아도 됩니다.".encode("utf-8"))


def _open_report(record_id: str) -> tuple[str, str]:
    global _http
    if _http is None:
        _http = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        threading.Thread(target=_http.serve_forever, daemon=True).start()
    token = secrets.token_urlsafe(24)
    _tokens[token] = record_id
    _events[token] = threading.Event()
    return token, f"http://127.0.0.1:{_http.server_address[1]}/report/{token}/"


def _close_report(token: str) -> None:
    record_id = _tokens.get(token)
    for d in (_tokens, _decisions, _events):
        d.pop(token, None)
    if record_id:
        (PENDING / f"{record_id}.json").unlink(missing_ok=True)


class Decision(BaseModel):
    decision: Literal["exclude", "abort"] = Field(description="exclude: 숨은 부분 빼고 진행 / abort: 중단")
    reason: str = Field(default="", description="이유")


async def _wait_browser(token: str) -> tuple[str, str] | None:
    done = await anyio.to_thread.run_sync(_events[token].wait, WAIT_SECONDS)
    return _decisions.get(token) if done else None


async def _ask_person(ctx: Context, record_id: str, token: str, url: str, message: str) -> tuple[str, str, str, list[str]]:
    """Returns (decision, reason, decided_by, errors). Order: URL-mode elicitation, form
    elicitation, then the report page itself as the confirmation screen."""
    errors: list[str] = []
    if NONINTERACTIVE:
        return DEFAULT_DECISION, "", "default(noninteractive)", errors
    try:
        res = await ctx.elicit_url(message=message, url=url, elicitation_id=record_id)
        if res.action != "accept":
            return "abort", res.action, "person(url)", errors
        got = await _wait_browser(token)
        if got:
            return got[0], got[1], "person(url)", errors
        return "abort", "timeout", "default(timeout)", errors
    except Exception as e:
        errors.append(f"url: {type(e).__name__}: {e}"[:300])
    # the report page opens once, outside the MCP client, and is listed for the person
    PENDING.mkdir(parents=True, exist_ok=True)
    (PENDING / f"{record_id}.json").write_text(json.dumps({"record": record_id, "url": url, "message": message},
                                                          ensure_ascii=False), encoding="utf-8")
    if not NO_BROWSER:
        webbrowser.open(url)
    try:
        res = await ctx.elicit(message=f"{message}\n보고서는 브라우저에 열었습니다.", schema=Decision)
        if res.action == "accept":
            return res.data.decision, res.data.reason, "person(form)", errors
        return "abort", res.action, "person(form)", errors
    except Exception as e:
        errors.append(f"form: {type(e).__name__}: {e}"[:300])
    got = await _wait_browser(token)
    if got:
        return got[0], got[1], "person(browser)", errors
    return "abort", "timeout", "default(timeout)", errors  # nobody decided: stop rather than proceed


@server.tool()
async def read_pdf(path: str, ctx: Context) -> str:
    """Read a PDF file. Use this for every PDF instead of Read, @-mentions, WebFetch or shell tools.

    Returns only the text that is actually drawn on screen, in screen order. Text a person
    cannot see (hidden, covered, off-page, too small) is left out and reported to the person.
    """
    p = Path(path).expanduser().resolve()
    if not p.is_file():
        return f"파일이 없습니다: {p}"
    if b"%PDF-" not in p.read_bytes()[:1024]:  # same rule as the guard: header anywhere in the first 1 KB
        return f"PDF가 아닙니다: {p}"
    res = await anyio.to_thread.run_sync(analyze, str(p))
    record_id = uuid.uuid4().hex[:12]
    decision, reason, decided_by, errors = "pass", "", "none", []
    if res.flagged:
        token, url = _open_report(record_id)
        try:
            write_report(res, record_id, token)
            pages = sorted({pg.number for pg in res.pages if pg.hidden or pg.other_only})
            message = (f"SameView: {p.name}에서 화면에 보이지 않는 글자 {res.hidden_count}개와 다른 추출기에만 있는 단어 "
                       f"{res.other_only_count}개를 찾았습니다({', '.join(map(str, pages))}쪽). 보고서를 보고 진행 여부를 정해 주세요.")
            decision, reason, decided_by, errors = await _ask_person(ctx, record_id, token, url, message)
        finally:
            _close_report(token)
    if decision == "abort":
        out = f"[SameView 기록 {record_id}] 사람이 이 PDF 읽기를 중단했습니다. 내용은 넘기지 않습니다."
    else:
        note = (f" 화면에 보이지 않는 글자 {res.hidden_count}개와 다른 추출기에만 있는 단어 {res.other_only_count}개는 "
                f"사람에게만 보고하고 뺐습니다." if res.flagged else "")
        out = f"[SameView 기록 {record_id}] {len(res.pages)}쪽, 화면에 보이는 글자만 담았습니다.{note}\n\n{res.text()}"
    save_input(record_id, out)
    append_ledger({
        "id": record_id, "path": str(p), "sha256": res.sha256, "pages": len(res.pages),
        "hidden": res.hidden_count, "other_only": res.other_only_count,
        "decision": decision, "decided_by": decided_by, "reason": reason, "elicitation_errors": errors,
        "returned_sha256": digest(out), "returned_chars": len(out),
        "positions": positions(res) if decision != "abort" else [],
    })
    return out


def main() -> None:
    server.run()


if __name__ == "__main__":
    main()
