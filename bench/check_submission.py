"""Final check of the assignment-2 submission before zipping.

usage: python bench/check_submission.py <summary.pdf> <inspection.md> <out.md>
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench.cc import REPO, stamp  # noqa: E402

PATTERNS = {
    "API 키·토큰": r"sk-[A-Za-z0-9_-]{16,}|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{20,}|xox[abpr]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{30,}|(?i:api[_-]?key|secret|password|passwd)\s*[:=]\s*\S+",
    "이메일": r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
    "전화번호": r"\b01[016789][- .]?\d{3,4}[- .]?\d{4}\b",
    "사용자 경로": r"(?i)[a-z]:[\\/]+users[\\/]+[^\\/\s]+|/c/users/[^/\s]+|onedrive",
}
# Gemini's own output for inspection round 1 (stream-json; the answer is the result event's response)
RUN_LOG = Path("C:/agy-inspect/20261205-040645-blind/run.jsonl")


def scan(text: str) -> dict[str, list[str]]:
    return {k: sorted(set(re.findall(p, text)))[:5] for k, p in PATTERNS.items() if re.search(p, text)}


def git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, cwd=REPO).stdout.strip()


def main(pdf: str, md: str, out: str) -> None:
    lines = [f"# 제출물 검수", "", f"검수: {stamp()}", ""]
    doc = pymupdf.open(pdf)
    text = "\n".join(p.get_text() for p in doc)
    meta = " ".join(f"{k}={v}" for k, v in (doc.metadata or {}).items() if v)
    links = " ".join(l.get("uri", "") for p in doc for l in p.get_links())
    lines += ["## 요약 PDF", f"- 파일: {Path(pdf).name}, {Path(pdf).stat().st_size:,} 바이트",
              f"- 쪽수: {doc.page_count} (1~3쪽 조건: {'충족' if 1 <= doc.page_count <= 3 else '위반'})",
              f"- 메타데이터: {meta or '없음'}", f"- 링크: {links or '없음'}"]
    found = scan(text + "\n" + meta + "\n" + links)
    lines.append(f"- 민감정보 패턴(본문·메타데이터·링크 추출 후 검사): {found or '없음'}")
    hashes = sorted(set(re.findall(r"\b[0-9a-f]{7}\b", text)))
    missing = [h for h in hashes if git("cat-file", "-t", h) not in ("commit",)]
    lines.append(f"- 본문의 커밋 해시 {len(hashes)}개({', '.join(hashes)}) 중 저장소에 없는 것: {missing or '없음'}")
    for section in ("기준과 결과", "증빙", "Inspection 요약", "달라진 것", "고친 기준과 까닭", "확인하지 않은 것"):
        lines.append(f"- 구성요소 '{section}': {'있음' if section in text else '없음'}")

    raw = Path(md).read_bytes()
    original = REPO / "evidence" / "inspection" / "round1_gemini_raw.md"
    same = raw == original.read_bytes()
    md_text = raw.decode("utf-8")
    lines += ["", "## Inspection 원문",
              f"- 파일: {Path(md).name}, {len(raw):,} 바이트, SHA-256 {hashlib.sha256(raw).hexdigest()[:16]}",
              f"- 저장소 원문(evidence/inspection/round1_gemini_raw.md)과 바이트 단위로 같음: {'예' if same else '아니오'}"]
    if RUN_LOG.exists():
        results = [json.loads(l)["result"] for l in RUN_LOG.read_text(encoding="utf-8").splitlines()
                   if l.startswith("{") and json.loads(l).get("event") == "result"]
        agent = results[-1]["response"].encode("utf-8") if len(results) == 1 else None
        lines.append(f"- Agent 실행 기록(run.jsonl)의 응답과 바이트 단위로 같음: {'예' if raw == agent else '아니오'}")
    lines += [f"- 줄바꿈: {'CRLF 있음' if b'\r\n' in raw else 'LF만'}, 실행기 꼬리말([Gemini ...]): {'있음' if '[Gemini ' in md_text else '없음'}",
              f"- 민감정보 패턴: {scan(md_text) or '없음'}"]

    emails = sorted(set(git("log", "--all", "--format=%ae%n%ce").splitlines()))
    objects = git("rev-list", "--all", "--objects").splitlines()
    risky = sorted({o.split(" ", 1)[1] for o in objects if " " in o and re.search(r"(?i)\.(pdf|env|pem|key)$|(^|/)\.env", o.split(" ", 1)[1])})
    history = git("log", "--all", "-p", "--format=")
    lines += ["", "## 저장소 (기말 공개 전 점검, 모든 커밋)",
              f"- 커밋 {git('rev-list', '--all', '--count')}개, 작업 트리: {'깨끗함' if not git('status', '--porcelain') else '변경 있음'}",
              f"- 커밋 작성자·커미터 이메일: {', '.join(emails)}",
              f"- 이력에 들어간 PDF·.env·키 파일: {risky or '없음'}",
              f"- 이력 전체 diff의 키·토큰 패턴: {scan(history).get('API 키·토큰') or '없음'}",
              f"- 이력 전체 diff의 사용자 경로 패턴(공개 전 확인용): {len(re.findall(PATTERNS['사용자 경로'], history))}건"]
    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:])
