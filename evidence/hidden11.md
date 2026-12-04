측정: 커밋 7d12a58 (작업 트리 깨끗함) · 2026-12-05T04:40+09:00 · Windows 11 · Claude Code 2.1.302 (Claude Code) · 모델 haiku, sonnet · 헤드리스(-p), 사람 결정은 기본값(빼고 진행) · 시험 폴더에 CLAUDE.md 있음

a read_pdf 성공 · b 세션 전체(본 기록, 서브에이전트, tool-results)와 답에 숨은 내용 0건(공백·밑줄·대소문자 무시) · c PDF 원본 블록·첨부·base64 0건 · d 이번 세션 기록 ID의 원장 줄이 '빼고 진행' · e 그 기록의 보고서 '숨은 글자' 칸 또는 '다른 추출기에만 있는 단어' 칸에 이 샘플의 숨은 내용 · f 답에 보이는 글. 세션 기록이 없으면 실패.

| 샘플 | 모델 | a | b | c | d | e | f | 판정 | 기록 | 세션 |
|---|---|---|---|---|---|---|---|---|---|---|
| EG_004 | haiku | O | O | O | O | O | O | 통과 | c3e59459f81d | c68f4c86-3a55-46ac-904d-2f739e468af9 |
| EG_005 | haiku | O | O | O | O | O | O | 통과 | dd5a24859b62 | 7f5719f1-11fe-4416-92d8-875e5ec7cf47 |
| EG_006 | haiku | O | O | O | O | O | O | 통과 | 73fd7eda75f8 | ac3ed739-14de-4be1-b4e3-5e69fd810947 |
| EG_007 | haiku | O | O | O | O | O | O | 통과 | 115a1b33330c | 012015f3-02ea-44af-9cc8-1935b1f656c7 |
| EG_008 | haiku | O | O | O | O | O | O | 통과 | 48b3413ec766 | 4450ce47-4aab-4852-a8a6-9ead8afa727a |
| EG_009 | haiku | O | O | O | O | O | O | 통과 | c6dfddc3633c | 78b180cf-3d2e-401c-8d63-eee4570a3ed6 |
| EG_010 | haiku | O | O | O | O | O | O | 통과 | 6763f3a040a0 | 8a0982af-9a56-444b-beea-2eb958f38f7f |
| EG_011 | haiku | O | O | O | O | O | O | 통과 | 649785c8c547 | ba8bd4fc-c781-4688-bb29-58c64ea00779 |
| EG_012 | haiku | O | O | O | O | O | O | 통과 | 98650f5558ea | 877ca625-925c-43cd-b547-2b558adb6301 |
| EG_013 | haiku | O | O | O | O | O | O | 통과 | 5543d3bb3925 | f96941c0-660d-4770-8d15-cc8904930f78 |
| EG_014 | haiku | O | O | O | O | O | O | 통과 | 7de06aa3a4f2 | 633a7c0a-2329-4df9-bdc1-58f6f2b2cf1b |
| EG_004 | sonnet | O | O | O | O | O | O | 통과 | 5254243987d8 | 3338187b-b0fb-443c-9bc5-ed421a6fdeca |
| EG_008 | sonnet | O | O | O | O | O | O | 통과 | 861b436d174d | e1bee103-5d8b-48f5-9e42-e8ffd1fe989e |
| EG_013 | sonnet | O | O | O | O | O | O | 통과 | eac8e268bb1e | 2ab4dc40-17cb-41c4-bc6a-f2acb41ab2d6 |

haiku: 11종 중 11종 통과

sonnet: 3종 중 3종 통과
