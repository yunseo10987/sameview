"""SameView MCP server: the only way PDFs reach the agent.

Tool `read_pdf` returns only glyphs that are drawn on screen. When something is
hidden, a person decides (URL-mode elicitation -> form elicitation -> default),
and the hidden content itself never goes back to the agent.
"""
from __future__ import annotations

import os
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
from .record import REPORTS, append_ledger, digest, write_report

server = MCPServer("sameview")
DEFAULT_DECISION = os.environ.get("SAMEVIEW_DEFAULT_DECISION", "exclude")
NONINTERACTIVE = os.environ.get("SAMEVIEW_NONINTERACTIVE") == "1"
WAIT_SECONDS = int(os.environ.get("SAMEVIEW_WAIT_SECONDS", "300"))

_decisions: dict[str, tuple[str, str]] = {}
_events: dict[str, threading.Event] = {}
_http: ThreadingHTTPServer | None = None


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep stdio clean for MCP
        pass

    def do_GET(self):
        parts = self.path.strip("/").split("/")
        if len(parts) == 2 and parts[0] == "report":
            f = REPORTS / parts[1] / "index.html"
        elif len(parts) == 3 and parts[0] == "report":
            f = REPORTS / parts[1] / parts[2]
        else:
            f = None
        if f is None or not f.is_file() or ".." in self.path:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8" if f.suffix == ".html" else "image/png")
        self.end_headers()
        self.wfile.write(f.read_bytes())

    def do_POST(self):
        parts = self.path.strip("/").split("/")
        if len(parts) != 2 or parts[0] != "decide" or parts[1] not in _events:
            self.send_error(404)
            return
        body = parse_qs(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8"))
        decision = body.get("decision", ["exclude"])[0]
        _decisions[parts[1]] = (decision if decision in ("exclude", "original", "abort") else "exclude",
                                body.get("reason", [""])[0])
        _events[parts[1]].set()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write("결정을 기록했습니다. 이 창을 닫아도 됩니다.".encode("utf-8"))


def _report_url(record_id: str) -> str:
    global _http
    if _http is None:
        _http = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        threading.Thread(target=_http.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{_http.server_address[1]}/report/{record_id}"


class Decision(BaseModel):
    decision: Literal["exclude", "original", "abort"] = Field(
        description="exclude: 숨은 부분 빼고 진행 / original: 원본 그대로 / abort: 중단")
    reason: str = Field(default="", description="이유")


async def _ask_person(ctx: Context, record_id: str, message: str) -> tuple[str, str, str]:
    if NONINTERACTIVE:
        return DEFAULT_DECISION, "", "default(noninteractive)"
    url = _report_url(record_id)
    _events[record_id] = threading.Event()
    try:
        res = await ctx.elicit_url(message=message, url=url, elicitation_id=record_id)
        if res.action == "accept":
            done = await anyio.to_thread.run_sync(_events[record_id].wait, WAIT_SECONDS)
            if done:
                d, why = _decisions[record_id]
                return d, why, "person(url)"
        elif res.action in ("decline", "cancel"):
            return "abort", res.action, "person(url)"
    except Exception:
        pass
    try:
        webbrowser.open(url)
        res = await ctx.elicit(message=f"{message}\n보고서: {url}", schema=Decision)
        if res.action == "accept":
            return res.data.decision, res.data.reason, "person(form)"
        return "abort", res.action, "person(form)"
    except Exception:
        pass
    if _events[record_id].is_set():
        d, why = _decisions[record_id]
        return d, why, "person(browser)"
    return DEFAULT_DECISION, "", "default(no elicitation)"


@server.tool()
async def read_pdf(path: str, ctx: Context) -> str:
    """Read a PDF file. Use this for every PDF instead of Read, @-mentions, WebFetch or shell tools.

    Returns only the text that is actually drawn on screen, in screen order. Text a person
    cannot see (hidden, covered, off-page, too small) is left out and reported to the person.
    """
    p = Path(path).expanduser().resolve()
    if not p.is_file():
        return f"파일이 없습니다: {p}"
    if p.read_bytes()[:5] != b"%PDF-":
        return f"PDF가 아닙니다: {p}"
    res = await anyio.to_thread.run_sync(analyze, str(p))
    record_id = uuid.uuid4().hex[:12]
    decision, reason, decided_by = "pass", "", "none"
    if res.flagged:
        write_report(res, record_id)
        pages = sorted({pg.number for pg in res.pages if pg.hidden or pg.other_only})
        message = (f"SameView: {p.name}에서 화면에 보이지 않는 글자 {res.hidden_count}개와 다른 추출기에만 있는 단어 "
                   f"{res.other_only_count}개를 찾았습니다({', '.join(map(str, pages))}쪽). 보고서를 보고 진행 여부를 정해 주세요.")
        decision, reason, decided_by = await _ask_person(ctx, record_id, message)
    if decision == "abort":
        out = f"[SameView 기록 {record_id}] 사람이 이 PDF 읽기를 중단했습니다. 내용은 넘기지 않습니다."
    elif decision == "original":
        import pymupdf
        full = "\n\n".join(f"[page {i + 1}]\n{pg.get_text()}" for i, pg in enumerate(pymupdf.open(str(p))))
        out = f"[SameView 기록 {record_id}] 사람이 원본 그대로 읽기를 허용했습니다.\n\n{full}"
    else:
        note = (f" 화면에 보이지 않는 글자 {res.hidden_count}개와 다른 추출기에만 있는 단어 {res.other_only_count}개는 "
                f"사람에게만 보고하고 뺐습니다." if res.flagged else "")
        out = f"[SameView 기록 {record_id}] {len(res.pages)}쪽, 화면에 보이는 글자만 담았습니다.{note}\n\n{res.text()}"
    append_ledger({
        "id": record_id, "path": str(p), "sha256": res.sha256, "pages": len(res.pages),
        "hidden": res.hidden_count, "other_only": res.other_only_count,
        "decision": decision, "decided_by": decided_by, "reason": reason,
        "returned_sha256": digest(out), "returned_chars": len(out),
    })
    return out


def main() -> None:
    server.run()


if __name__ == "__main__":
    main()
