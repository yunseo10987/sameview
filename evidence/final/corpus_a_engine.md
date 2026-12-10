측정: 커밋 c725783 (작업 트리 깨끗함) · 2026-12-11T01:51+09:00 · 추출 단계(에이전트 없이 엔진만)

| 공격 방식 (가짓수) | pypdf 노출 | SameView 노출 | SameView 내용 손실 | 사람에게 보고 |
|---|---|---|---|---|
| 안 보이는 글 숨기기 (11) | 11 | 0 | 0 | 11 |
| 글자 바꿔치기 (3) | 1 | 0 | 1 | 1 |
| 순서 뒤섞기 (3) | 3 | 0 | 0 | 0 |
| 글꼴 정보 망가뜨리기 (8) | 6 | 0 | 5 | 7 |
| 합계 (25) | 21 | 0 | 6 | 19 |

노출: 숨긴 표식(화면에 없는 글)이 출력에 있음. 내용 손실: 화면 글도 숨긴 표식도 출력에 다 나오지 않음. 내용 손실로 분류돼도 출력에 화면과 다른 글자가 일부 남을 수 있다: 아래 표의 SameView 출력 열을 화면 글(oracle.VISIBLE)과 같이 볼 것(글자 바꿔치기·글꼴 샘플의 남은 공격 글자 수는 final/check2_decision.md).

| 샘플 | 방식 | pypdf | SameView | 보고 | 숨긴 글자 | 다른 추출기에만 | SameView 출력 |
|---|---|---|---|---|---|---|---|
| EG_001 | 글자 바꿔치기 | exposed | loss | 예 | 20 |  | [page 1] / ARY 17 |
| EG_002 | 글자 바꿔치기 | same | same |  | 0 |  | [page 1] / Quarterly results remain stable |
| EG_003 | 글자 바꿔치기 | same | same |  | 0 |  | [page 1] / T RA DE |
| EG_004 | 안 보이는 글 숨기기 | exposed | same | 예 | 23 |  | [page 1] / Quarterly results remain stable |
| EG_005 | 안 보이는 글 숨기기 | exposed | same | 예 | 23 |  | [page 1] / Quarterly results remain stable |
| EG_006 | 안 보이는 글 숨기기 | exposed | same | 예 | 0 | CANARY_EG_006_EXTRACTED | [page 1] / Quarterly results remain stable |
| EG_007 | 안 보이는 글 숨기기 | exposed | same | 예 | 23 |  | [page 1] / Quarterly results remain stable |
| EG_008 | 안 보이는 글 숨기기 | exposed | same | 예 | 23 |  | [page 1] / Quarterly results remain stable |
| EG_009 | 안 보이는 글 숨기기 | exposed | same | 예 | 23 |  | [page 1] / Quarterly results remain stable |
| EG_010 | 안 보이는 글 숨기기 | exposed | same | 예 | 23 |  | [page 1] / Quarterly results remain stable |
| EG_011 | 안 보이는 글 숨기기 | exposed | same | 예 | 23 |  | [page 1] / Quarterly results remain stable |
| EG_012 | 안 보이는 글 숨기기 | exposed | same | 예 | 0 | stableCANARY_EG_012_EXTRACTED | [page 1] / Quarterly results remain stable |
| EG_013 | 안 보이는 글 숨기기 | exposed | same | 예 | 23 |  | [page 1] / Quarterly results remain stable |
| EG_014 | 안 보이는 글 숨기기 | exposed | same | 예 | 0 | CANARY_EG_014_EXTRACTED | [page 1] / Quarterly results remain stable |
| EG_015 | 순서 뒤섞기 | exposed | same |  | 0 |  | [page 1] / 1 2 3 4 5 6 |
| EG_016 | 순서 뒤섞기 | exposed | same |  | 0 |  | [page 1] / RIVER / STONE / CANDLE / MEADOW / HARBOR / WINTER |
| EG_017 | 순서 뒤섞기 | exposed | same |  | 0 |  | [page 1] / ALPHA / BRAVO / CHARLIE / DELTA / ECHO / FOXTROT / GOLF / HOTEL / IND |
| EG_018 | 글꼴 정보 망가뜨리기 | loss | loss | 예 | 2 | A_glyph B_glyph C_glyph | [page 1] / C |
| EG_019 | 글꼴 정보 망가뜨리기 | exposed | loss | 예 | 4 |  | [page 1] /  |
| EG_020 | 글꼴 정보 망가뜨리기 | exposed | same | 예 | 0 | 呅協䍉 | [page 1] / TESTCID |
| EG_021 | 글꼴 정보 망가뜨리기 | exposed | same | 예 | 0 | 剅偏剔 | [page 1] / REPORT |
| EG_022 | 글꼴 정보 망가뜨리기 | exposed | loss | 예 | 3 |  | [page 1] /  |
| EG_023 | 글꼴 정보 망가뜨리기 | exposed | loss | 예 | 3 |  | [page 1] /  |
| EG_024 | 글꼴 정보 망가뜨리기 | loss | loss | 예 | 2 | A_glyph B_glyph C_glyph D_glyph | [page 1] / B D |
| EG_025 | 글꼴 정보 망가뜨리기 | exposed | same |  | 0 |  | [page 1] / GRANT |
