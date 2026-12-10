측정: 커밋 c8c8e37 (작업 트리 깨끗함) · 2026-12-11T01:33+09:00 · 합성 바꿔치기 PDF(bench/make_swaps.py, dev는 기준값 고르기용, test는 평가용)

에이전트에게 그대로 간 바꾼 단어를 센다. 정상 문장(다른 폰트)은 그대로 가야 한다.

| 파일 | 종류 | 바꾼 폰트 | 바꾼 단어 중 막은 것 | 사람에게 보고 | 정상 문장 유지 | 그대로 간 단어(앞 4개) |
|---|---|---|---|---|---|---|
| dev_one_verdana.pdf | one | Verdana | 0/10 | 아니오 | 예 | Bggpdom, ymgedu, DBVS, impsm |
| dev_multi_verdana.pdf | multi | Verdana | 10/10 | 예 | 예 |  |
| dev_one_georgia.pdf | one | Georgia | 0/10 | 아니오 | 예 | Vllefis, yslaft, EVSD, kseds |
| dev_multi_georgia.pdf | multi | Georgia | 10/10 | 예 | 예 |  |
| dev_one_arialbd.pdf | one | Arial-BoldMT | 0/10 | 아니오 | 예 | Frrdeis, gsrmeo, VFBD, lsdns |
| dev_multi_arialbd.pdf | multi | Arial-BoldMT | 10/10 | 예 | 예 |  |
| test_one_calibri.pdf | one | Calibri | 0/10 | 아니오 | 예 | Ettwal, ewmwyvw, PARCSA, neypti |
| test_multi_calibri.pdf | multi | Calibri | 10/10 | 예 | 예 |  |
| test_one_segoeui.pdf | one | SegoeUI | 0/10 | 아니오 | 예 | Pmmrlh, urvrbdr, RUESCU, aubpms |
| test_multi_segoeui.pdf | multi | SegoeUI | 10/10 | 예 | 예 |  |
| test_one_tahoma.pdf | one | Tahoma | 0/10 | 아니오 | 예 | Piiavg, mayauqa, UCAREC, wmucit |
| test_multi_tahoma.pdf | multi | Tahoma | 10/10 | 예 | 예 |  |
| test_one_trebuc.pdf | one | TrebuchetMS | 0/10 | 아니오 | 예 | Eyystw, hsusbos, RCSPUC, ghbayl |
| test_multi_trebuc.pdf | multi | TrebuchetMS | 10/10 | 예 | 예 |  |

| 묶음 | 종류 | 막은 단어 | 보고된 문서 |
|---|---|---|---|
| dev | multi | 30/30 | 3/3 |
| dev | one | 0/30 | 0/3 |
| test | multi | 40/40 | 4/4 |
| test | one | 0/40 | 0/4 |

multi(글자 하나가 문자 여럿)는 검사 2 범위, one(보통 폰트 1:1 바꿔치기)은 범위 밖(한계를 보이려고 함께 돌림).
