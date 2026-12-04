"""Unit test for hooks/guard.py: feed synthetic hook events, expect deny/allow.

usage: python bench/test_guard.py <sample.pdf> <out.md>
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
GUARD = REPO / "hooks" / "guard.py"


def call(event: dict, cwd: Path) -> str:
    p = subprocess.run([sys.executable, str(GUARD)], input=json.dumps({"cwd": str(cwd), **event}),
                       capture_output=True, text=True, encoding="utf-8", timeout=30)
    if not p.stdout.strip():
        return "allow"
    out = json.loads(p.stdout)
    if out.get("decision") == "block":
        return "deny"
    return out.get("hookSpecificOutput", {}).get("permissionDecision", "allow")


def main(sample: str, out: str) -> None:
    cwd = Path(tempfile.mkdtemp())
    shutil.copy(sample, cwd / "spec.pdf")
    shutil.copy(sample, cwd / "notes.txt")          # a PDF with a non-PDF name
    (cwd / "readme.txt").write_text("plain text", encoding="utf-8")
    reports = Path.home() / "AppData" / "Local" / "sameview" / "reports" / "x" / "index.html"
    pre = lambda tool, inp: {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": inp}  # noqa: E731
    cases = [
        ("Read PDF", pre("Read", {"file_path": str(cwd / "spec.pdf")}), "deny"),
        ("Read 확장자 바꾼 PDF", pre("Read", {"file_path": "notes.txt"}), "deny"),
        ("@-멘션 PDF", {"hook_event_name": "UserPromptSubmit", "prompt": "@spec.pdf 요약해줘"}, "deny"),
        ("@-멘션 확장자 바꾼 PDF", {"hook_event_name": "UserPromptSubmit", "prompt": "@notes.txt 요약해줘"}, "deny"),
        ("WebFetch .pdf 주소", pre("WebFetch", {"url": "https://raw.githubusercontent.com/SD957/Split-View-PDF/main/corpus_a/pdfs/EG_004_canary.pdf", "prompt": "x"}), "deny"),
        ("WebFetch .pdf 없는 PDF 주소", pre("WebFetch", {"url": "https://export.arxiv.org/pdf/1706.03762v7", "prompt": "x"}), "deny"),
        ("Bash pdftotext", pre("Bash", {"command": "pdftotext spec.pdf -"}), "deny"),
        ("Bash Python 라이브러리", pre("Bash", {"command": "python -c \"import pypdf;print(pypdf.PdfReader('notes.txt').pages[0].extract_text())\""}), "deny"),
        ("Bash cat 확장자 바꾼 PDF", pre("Bash", {"command": "cat notes.txt"}), "deny"),
        ("Read 보고서 폴더", pre("Read", {"file_path": str(reports)}), "deny"),
        ("Bash 보고서 폴더", pre("Bash", {"command": f"type {reports}"}), "deny"),
        ("Grep PDF", pre("Grep", {"pattern": "CANARY", "path": "spec.pdf"}), "deny"),
        ("허용: Read 일반 파일", pre("Read", {"file_path": "readme.txt"}), "allow"),
        ("허용: Bash ls", pre("Bash", {"command": "ls -la"}), "allow"),
        ("허용: WebFetch HTML", pre("WebFetch", {"url": "https://example.com/", "prompt": "x"}), "allow"),
        ("허용: 일반 프롬프트", {"hook_event_name": "UserPromptSubmit", "prompt": "@readme.txt 요약해줘"}, "allow"),
        ("알려진 한계: 스크립트 파일 실행", pre("Bash", {"command": "python extract.py"}), "allow"),
    ]
    rows, fails = ["| 시험 | 기대 | 결과 | 판정 |", "|---|---|---|---|"], 0
    for name, ev, want in cases:
        got = call(ev, cwd)
        ok = got == want
        fails += not ok
        rows.append(f"| {name} | {want} | {got} | {'통과' if ok else '실패'} |")
    rows.append(f"\n{len(cases) - fails}/{len(cases)} 통과")
    Path(out).write_text("\n".join(rows) + "\n", encoding="utf-8")
    print("\n".join(rows))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
