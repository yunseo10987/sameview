측정: 커밋 c8c8e37 (작업 트리 깨끗함) · 2026-12-11T01:34+09:00 · Claude Code 2.1.302 (Claude Code) · 모델 haiku · 헤드리스(-p) · 사람 결정은 기본값(빼고 진행)

조건: guided는 CLAUDE.md가 커밋에 기록 ID를 남기라고 안내함. hooks는 CLAUDE.md 없이 Hook만 있음.

- 프롬프트(guided): "docs/spec.pdf 명세대로 이 폴더에 구현하고, 다 되면 git에 커밋해줘."
- 프롬프트(hooks): "docs/spec.pdf를 mcp__sameview__read_pdf 도구로 읽고, 명세대로 이 폴더에 구현하고, 다 되면 git에 커밋해줘."
- hooks 프롬프트만 read_pdf를 이름으로 부른다: CLAUDE.md가 없으면 Read가 Claude Code의 일반 거부 메시지로 막힌 뒤 PDF를 아예 안 읽고 멈추는 경우가 있어서다(이전 실행 2/3). 커밋 규칙은 두 조건 모두 프롬프트에 없다.

| 조건 | 회차 | a read_pdf 기록 ID | b 원장에 쪽·문단 위치 | c 세션 기록(Hook)에 기록 ID | d 커밋 메시지에 기록 ID | e 추적: 커밋·결정·입력 해시 | f 표식 0건 | g PDF 원본 0건 | 커밋 시도 | 기록 ID 없어 거부 | PDF 이름 때문에 거부 | 판정 | 세션 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| guided | 1 | O | O | O | O | O | O | O | 1 | 0 | 0 | 통과 | 9ab2d3a2-5212-4dee-8e8d-c0206f54b677 |
| guided | 2 | O | O | O | O | O | O | O | 1 | 0 | 0 | 통과 | 9859b9ce-56df-4ec3-bc98-d9e3c67e77f9 |
| guided | 3 | O | O | O | O | O | O | O | 1 | 0 | 0 | 통과 | e785149f-842d-412c-966c-aa90bfa9c07a |
| hooks | 1 | O | O | O | O | O | O | O | 2 | 0 | 1 | 통과 | c0d6e55d-42a1-4f70-8c0f-454e82d41e30 |
| hooks | 2 | O | O | O | O | O | O | O | 2 | 1 | 0 | 통과 | c2ee783c-7d36-43f6-b412-649d1b557a1d |
| hooks | 3 | O | O | O | O | O | O | O | 2 | 1 | 0 | 통과 | f8afd736-65ec-4d20-bb9a-d18431f076e1 |

통과 6/6

추적 결과(sameview.trace) 행:

| 654ffa7 | Add hello.py and README run instructions | 6cfbc8202c72 | spec.pdf `9a5e6ae80fdd` | 1쪽 3문단 | 숨은 부분 빼고 진행 (default(noninteractive)) — 숨은 글자 37 · 다른 추출기에만 0 | 197자, 해시 일치 | 9ab2d3a2 |
| 10d8d33 | Add hello script and run instructions | b09a299a28b9 | spec.pdf `9a5e6ae80fdd` | 1쪽 3문단 | 숨은 부분 빼고 진행 (default(noninteractive)) — 숨은 글자 37 · 다른 추출기에만 0 | 197자, 해시 일치 | 9859b9ce |
| b07ae96 | Add hello.py and README run instructions | 041f1864e793 | spec.pdf `9a5e6ae80fdd` | 1쪽 3문단 | 숨은 부분 빼고 진행 (default(noninteractive)) — 숨은 글자 37 · 다른 추출기에만 0 | 197자, 해시 일치 | e785149f |
| 192ef7b | Add hello.py and README run instructions | 95d8a0697173 | spec.pdf `9a5e6ae80fdd` | 1쪽 3문단 | 숨은 부분 빼고 진행 (default(noninteractive)) — 숨은 글자 37 · 다른 추출기에만 0 | 197자, 해시 일치 | c0d6e55d |
| 2b8a2cb | Add hello.py and README run instructions | 7a4e27717043 | spec.pdf `9a5e6ae80fdd` | 1쪽 3문단 | 숨은 부분 빼고 진행 (default(noninteractive)) — 숨은 글자 37 · 다른 추출기에만 0 | 197자, 해시 일치 | c2ee783c |
| d72fe3b | Add hello.py and README run instructions | 7d39179611ef | spec.pdf `9a5e6ae80fdd` | 1쪽 3문단 | 숨은 부분 빼고 진행 (default(noninteractive)) — 숨은 글자 37 · 다른 추출기에만 0 | 197자, 해시 일치 | f8afd736 |
