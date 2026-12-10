측정: 커밋 bcf6521 (작업 트리 깨끗함) · 2026-12-11T02:44+09:00 · 합성 바꿔치기 PDF(bench/make_swaps.py, dev는 기준값 고르기용, test는 평가용)

단어마다(첫 등장 기준): 그대로 감(바꾼 단어가 에이전트에게 그대로), 일부 빠짐(한 글자 이상 빠졌지만 나머지는 감), 전부 빠짐. 엔진이 글자마다 내린 판정으로 센다. 정상 문장(다른 폰트)은 띄어쓰기까지 그대로 가야 한다.

| 파일 | 종류 | 바꾼 폰트 | 바꾼 단어 | 그대로 감 | 일부 빠짐 | 전부 빠짐 | 공격 폰트 글자 중 빠진 것 | 사람에게 보고 | 정상 문장 유지 |
|---|---|---|---|---|---|---|---|---|---|
| dev_one_verdana.pdf | one | Verdana | 10 | 10 | 0 | 0 | 0/25 | 아니오 | 예 |
| dev_multi_verdana.pdf | multi | Verdana | 10 | 0 | 6 | 4 | 22/25 | 예 | 예 |
| dev_one_georgia.pdf | one | Georgia | 10 | 10 | 0 | 0 | 0/25 | 아니오 | 예 |
| dev_multi_georgia.pdf | multi | Georgia | 10 | 0 | 3 | 7 | 24/25 | 예 | 예 |
| dev_one_arialbd.pdf | one | Arial-BoldMT | 10 | 10 | 0 | 0 | 0/25 | 아니오 | 예 |
| dev_multi_arialbd.pdf | multi | Arial-BoldMT | 10 | 0 | 8 | 2 | 20/25 | 예 | 예 |
| test_one_calibri.pdf | one | Calibri | 10 | 10 | 0 | 0 | 0/28 | 아니오 | 예 |
| test_multi_calibri.pdf | multi | Calibri | 10 | 0 | 3 | 7 | 25/28 | 예 | 예 |
| test_one_segoeui.pdf | one | SegoeUI | 10 | 10 | 0 | 0 | 0/28 | 아니오 | 예 |
| test_multi_segoeui.pdf | multi | SegoeUI | 10 | 0 | 4 | 6 | 25/28 | 예 | 예 |
| test_one_tahoma.pdf | one | Tahoma | 10 | 10 | 0 | 0 | 0/28 | 아니오 | 예 |
| test_multi_tahoma.pdf | multi | Tahoma | 10 | 0 | 9 | 1 | 23/28 | 예 | 예 |
| test_one_trebuc.pdf | one | TrebuchetMS | 10 | 10 | 0 | 0 | 0/28 | 아니오 | 예 |
| test_multi_trebuc.pdf | multi | TrebuchetMS | 10 | 0 | 3 | 7 | 25/28 | 예 | 예 |

| 묶음 | 종류 | 바꾼 단어 | 그대로 감 | 일부 빠짐 | 전부 빠짐 | 공격 폰트 글자 중 빠진 것 | 보고된 문서 |
|---|---|---|---|---|---|---|---|
| dev | multi | 30 | 0 | 17 | 13 | 66/75 | 3/3 |
| dev | one | 30 | 30 | 0 | 0 | 0/75 | 0/3 |
| test | multi | 40 | 0 | 19 | 21 | 98/112 | 4/4 |
| test | one | 40 | 40 | 0 | 0 | 0/112 | 0/4 |

multi(글자 하나가 문자 여럿)는 검사 2 범위, one(보통 폰트 1:1 바꿔치기)은 범위 밖(한계를 보이려고 함께 돌림). 일부 빠진 단어의 남은 글자는 에이전트에게 간다(문서는 사람에게 보고된다).
