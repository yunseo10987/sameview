측정: 커밋 b17a15a (작업 트리 깨끗함) · 2026-12-11T02:13+09:00 · 임시 저장소와 임시 SameView 폴더로 하는 추적 도구 단위 시험

| 시험 | 판정 |
|---|---|
| 기록이 달린 커밋을 원장과 이음 | 통과 |
| 근거 위치(쪽·문단) | 통과 |
| 사람 결정과 이유 | 통과 |
| 에이전트 입력 해시 일치 | 통과 |
| 에이전트 세션 | 통과 |
| 소문자 트레일러도 읽음 | 통과 |
| 저장한 입력이 바뀌면 불일치 | 통과 |
| 원장에 없는 기록 ID 표시 | 통과 |
| none 커밋 수 | 통과 |
| 커밋에 안 이어진 읽기 | 통과 |
| 기록 없는 커밋은 표에 없음 | 통과 |
| 이웃 폴더(repo2)의 읽기는 이 저장소 것이 아님 | 통과 |
| 끊긴 연결은 표준 오류로 알림 | 통과 |
| 원장에 없는 ID가 있으면 종료 코드 1 | 통과 |
| HTML에 네 단계 | 통과 |

15/15 통과

추적 출력:

# SameView 추적: ~\AppData\Local\Temp\tmp53ern_c_

| 커밋 | 제목 | 기록 | PDF | 근거 위치 | 사람 결정 | 에이전트 입력 | 세션 |
|---|---|---|---|---|---|---|---|
| 9165e58 | feat: guess | cccccccccccc | **원장에 없음** | | | | |
| 9dc3c57 | feat: more | dddddddddddd | spec.pdf `ffffffffffff` | 1쪽 2문단 | 숨은 글자 없음 (none) — 숨은 글자 0 · 다른 추출기에만 0 | 33자, 해시 불일치 | - |
| 7390e48 | feat: hello | aaaaaaaaaaaa | spec.pdf `ffffffffffff` | 1쪽 2문단 | 숨은 부분 빼고 진행 (person(browser)) · 흰 글씨 — 숨은 글자 37 · 다른 추출기에만 0 | 33자, 해시 일치 | s1sessio |

`SameView-Record: none`으로 PDF와 무관하다고 밝힌 커밋: 1개

## 커밋에 이어지지 않은 읽기

| 기록 | 시각 | PDF | 사람 결정 |
|---|---|---|---|
| eeeeeeeeeeee |  | other.pdf | 숨은 글자 없음 (none) — 숨은 글자 0 · 다른 추출기에만 0 |

HTML: ~\AppData\Local\Temp\tmp8zowwbc3\trace.html

끊긴 연결: 9165e58 cccccccccccc: 원장에 없음
끊긴 연결: 9dc3c57 dddddddddddd: 에이전트 입력 해시 불일치
