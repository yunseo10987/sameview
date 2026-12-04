# 측정 환경

| 항목 | 값 |
|---|---|
| PC | Intel Core 5 120U (10코어/12스레드), RAM 15.7GB |
| OS | Windows 11 Home build 26300, 네이티브(WSL 아님) |
| Claude Code | 2.1.302 (과제1 계획서는 2.1.319 CHANGELOG 기준으로 썼다) |
| 모델 | claude-haiku-5-5 (대부분의 헤드리스 시험), claude-sonnet-5-5 (3단계 3종, 4단계 파일럿) |
| 실행 방식 | `claude -p` 헤드리스, `--setting-sources project,local --strict-mcp-config`, 허용 도구는 시험마다 명시 |
| Python | 3.14.7 (가상환경) |
| PyMuPDF | 2.2 (MuPDF 1.28.6) — 렌더링·글자 추출 |
| pypdf | 7.2.0 — 비교 기준(직접 읽기)과 다른 추출기 대조 |
| MCP Python SDK | 2.3.0 |
| Bash의 pdftotext | Git Bash에 든 xpdf pdftotext 4.00 |
| poppler(pdftoppm) | 없음 → Read에 쪽 범위를 주면 PDF를 못 연다 |
| Claude Code 샌드박스 | 없음(네이티브 Windows) → Bash 경로는 Hook의 문자열 검사로만 막는다 |
| PowerShell 도구 | 대화형 Claude Code에는 있고 헤드리스(`-p`)에는 나타나지 않는다 → Hook은 막도록 고쳤지만 E2E 시험은 단위 시험으로 대신했다 |
| MCP elicitation | URL mode·form mode 모두 `NoBackChannelError` → 서버가 브라우저 보고서를 확인 화면으로 쓴다 |
| 렌더링 해상도 | 200 dpi |
| 벤치마크 | Split-View-PDF 공개 저장소 Corpus A 25종(재배포하지 않음, 저장소 밖에 내려받아 씀) |
