"""Trace commits back to the PDFs they rest on: document position -> what the agent
got -> the person's decision -> the code change.

Joins the ledger (one line per read_pdf call), the sessions the guard hook noted, and
`SameView-Record: <id>` trailers in a repository's commits. For people only: the
guard denies the agent running it.

usage: python -m sameview.trace [repo] [--html [out.html]] [--open]
"""
from __future__ import annotations

import argparse
import html
import json
import subprocess
import sys
import webbrowser
from dataclasses import dataclass, field
from pathlib import Path

from .record import HOME, INPUTS, SESSIONS, digest, read_ledger

TRAILER = "SameView-Record:"
DECISIONS = {"pass": "숨은 글자 없음", "exclude": "숨은 부분 빼고 진행", "abort": "중단"}


@dataclass
class Commit:
    sha: str
    date: str
    subject: str
    records: list[str]
    files: list[str] = field(default_factory=list)


def commits(repo: Path) -> list[Commit]:
    out = subprocess.run(["git", "-C", str(repo), "log", "--date=iso-strict", "--format=%H%x1f%ad%x1f%s%x1f%B%x1e"],
                         capture_output=True, text=True, encoding="utf-8", check=True).stdout
    found = []
    for raw in out.split("\x1e"):
        if not raw.strip():
            continue
        sha, date, subject, body = raw.strip("\n").split("\x1f", 3)
        ids = [(line.split(":", 1)[1].split() or [""])[0].lower() for line in body.splitlines()
               if line.strip().lower().startswith(TRAILER.lower())]
        if ids:
            found.append(Commit(sha, date, subject, ids))
    for c in found:
        stat = subprocess.run(["git", "-C", str(repo), "show", "--format=", "--name-status", c.sha],
                              capture_output=True, text=True, encoding="utf-8").stdout
        c.files = [line.replace("\t", " ") for line in stat.splitlines() if line.strip()]
    return found


def sessions() -> dict[str, dict]:
    """record id -> the agent session that received it."""
    by_record = {}
    for f in SESSIONS.glob("*.json") if SESSIONS.exists() else []:
        data = json.loads(f.read_text(encoding="utf-8"))
        for r in data.get("records", []):
            by_record[r["id"]] = data
    return by_record


def input_check(entry: dict) -> str:
    f = INPUTS / f"{entry['id']}.txt"
    if not f.exists():
        return "원문 없음"
    return "해시 일치" if digest(f.read_bytes().decode("utf-8")) == entry.get("returned_sha256") else "해시 불일치"


def where(entry: dict) -> str:
    pages = [p for p in entry.get("positions", []) if p["blocks"]]
    if not pages:
        return "위치 기록 없음" if entry.get("decision") != "abort" else "넘긴 내용 없음"
    return ", ".join(f"{p['page']}쪽 {len(p['blocks'])}문단" for p in pages)


def decision(entry: dict) -> str:
    d = DECISIONS.get(entry.get("decision"), entry.get("decision", ""))
    who = entry.get("decided_by", "")
    reason = f" · {entry['reason']}" if entry.get("reason") else ""
    found = f"숨은 글자 {entry.get('hidden', 0)} · 다른 추출기에만 {entry.get('other_only', 0)}"
    return f"{d} ({who}){reason} — {found}"


def inside(path: str, root: Path) -> bool:
    """`path` is `root` or lies under it (whole folder names: repo2 is not under repo)."""
    try:
        return bool(path) and Path(path).resolve().is_relative_to(root)
    except (OSError, ValueError):
        return False


def build(repo: Path) -> dict:
    ledger = {e["id"]: e for e in read_ledger()}
    sess = sessions()
    cs = commits(repo)
    linked = {i for c in cs for i in c.records}
    root = repo.resolve()
    unlinked = [e for e in ledger.values() if e["id"] not in linked and e.get("decision") != "abort"
                and (inside(str(e.get("path", "")), root) or inside(str((sess.get(e["id"]) or {}).get("cwd", "")), root))]
    return {"repo": str(root), "commits": cs, "ledger": ledger, "sessions": sess, "unlinked": unlinked}


def broken(t: dict) -> list[str]:
    """Links that do not hold: an id the ledger does not know, or a saved input that changed."""
    out = []
    for c in t["commits"]:
        for rid in c.records:
            if rid == "none":
                continue
            e = t["ledger"].get(rid)
            if e is None:
                out.append(f"{c.sha[:7]} {rid}: 원장에 없음")
            elif input_check(e) != "해시 일치":
                out.append(f"{c.sha[:7]} {rid}: 에이전트 입력 {input_check(e)}")
    return out


def markdown(t: dict) -> str:
    rows = ["| 커밋 | 제목 | 기록 | PDF | 근거 위치 | 사람 결정 | 에이전트 입력 | 세션 |", "|---|---|---|---|---|---|---|---|"]
    nones = 0
    for c in t["commits"]:
        for rid in c.records:
            if rid == "none":
                nones += 1
                continue
            e = t["ledger"].get(rid)
            if e is None:
                rows.append(f"| {c.sha[:7]} | {c.subject} | {rid} | **원장에 없음** | | | | |")
                continue
            s = t["sessions"].get(rid, {})
            rows.append(f"| {c.sha[:7]} | {c.subject} | {rid} | {Path(e['path']).name} `{e['sha256'][:12]}` | {where(e)} "
                        f"| {decision(e)} | {e.get('returned_chars', 0)}자, {input_check(e)} | {str(s.get('session', '-'))[:8]} |")
    out = [f"# SameView 추적: {t['repo']}", "", *rows, "",
           f"`SameView-Record: none`으로 PDF와 무관하다고 밝힌 커밋: {nones}개", ""]
    if t["unlinked"]:
        out += ["## 커밋에 이어지지 않은 읽기", "", "| 기록 | 시각 | PDF | 사람 결정 |", "|---|---|---|---|"]
        out += [f"| {e['id']} | {e.get('time', '')} | {Path(e['path']).name} | {decision(e)} |" for e in t["unlinked"]]
    return "\n".join(out) + "\n"


def page(t: dict) -> str:
    esc = html.escape
    cards = []
    for c in t["commits"]:
        for rid in c.records:
            if rid == "none":
                continue
            e = t["ledger"].get(rid)
            if e is None:
                cards.append(f"<section class=bad><h2>{esc(c.sha[:7])} {esc(c.subject)}</h2><p>기록 {esc(rid)}: 원장에 없음</p></section>")
                continue
            blocks = "".join(f"<li>{p['page']}쪽 문단 {b['n']} · 상자 {b['bbox']} · {b['chars']}자 · <code>{b['sha256']}</code></li>"
                             for p in e.get("positions", []) for b in p["blocks"])
            s = t["sessions"].get(rid, {})
            cards.append(f"""<section><h2><code>{esc(c.sha[:7])}</code> {esc(c.subject)}</h2>
<div class=chain>
<div><h3>① 문서 위치</h3><p><b>{esc(Path(e['path']).name)}</b><br><code>{esc(e['sha256'][:16])}</code></p><ul>{blocks or '<li>없음</li>'}</ul></div>
<div><h3>② 에이전트 입력</h3><p>기록 <code>{esc(rid)}</code><br>{e.get('returned_chars', 0)}자 · {esc(input_check(e))}<br>세션 <code>{esc(str(s.get('session', '-'))[:8])}</code></p></div>
<div><h3>③ 사람 결정</h3><p>{esc(decision(e))}</p><p class=t>{esc(e.get('time', ''))}</p></div>
<div><h3>④ 코드 변경</h3><p class=t>{esc(c.date)}</p><ul>{''.join(f'<li><code>{esc(f)}</code></li>' for f in c.files)}</ul></div>
</div></section>""")
    unlinked = "".join(f"<li><code>{esc(e['id'])}</code> {esc(Path(e['path']).name)} · {esc(decision(e))}</li>" for e in t["unlinked"])
    return f"""<!doctype html><meta charset="utf-8"><title>SameView 추적</title>
<style>body{{font-family:system-ui,sans-serif;margin:24px;max-width:1200px;color:#1f2328;background:#fff}}
section{{border:1px solid #d0d7de;border-radius:8px;padding:12px 16px;margin:16px 0}}section.bad{{border-color:#cf222e}}
.chain{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}}.chain>div{{background:#f6f8fa;border-radius:6px;padding:8px 12px}}
h2{{font-size:1.05em;margin:4px 0 10px}}h3{{font-size:.9em;margin:4px 0;color:#57606a}}ul{{padding-left:18px;margin:4px 0;font-size:.85em}}
.t{{color:#57606a;font-size:.85em}}code{{font-size:.9em}}@media(max-width:800px){{.chain{{grid-template-columns:1fr}}}}</style>
<h1>SameView 추적</h1><p><code>{esc(t['repo'])}</code> · 근거 문서 위치 → 에이전트 입력 → 사람 결정 → 코드 변경</p>
{''.join(cards) or '<p>SameView 기록이 달린 커밋이 없습니다.</p>'}
<h2>커밋에 이어지지 않은 읽기</h2><ul>{unlinked or '<li>없음</li>'}</ul>"""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--html", nargs="?", const="", help="HTML로도 쓴다 (경로를 안 주면 SameView 폴더 안)")
    ap.add_argument("--open", action="store_true", help="HTML을 브라우저로 연다")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    t = build(Path(a.repo))
    print(markdown(t))
    if a.html is not None or a.open:
        out = Path(a.html) if a.html else HOME / "trace" / f"{Path(t['repo']).name}.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page(t), encoding="utf-8")
        print(f"HTML: {out}")
        if a.open:
            webbrowser.open(out.resolve().as_uri())
    bad = broken(t)
    for line in bad:
        print("끊긴 연결:", line, file=sys.stderr)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
