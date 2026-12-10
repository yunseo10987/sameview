측정: 커밋 b17a15a (작업 트리 깨끗함) · 2026-12-11T02:14+09:00 · 같은 쪽의 보이는 글자로 예전 규칙과 새 규칙의 글을 만들어 MuPDF 단어 목록과 비교

기준이 MuPDF 단어 목록이라 정답지가 아니라 MuPDF와 맞는 정도다(MuPDF도 PDF의 공백 글자로 단어를 나눈다).

| 묶음 | 예전 규칙 정밀도 / 재현율 / F1 | 새 규칙 정밀도 / 재현율 / F1 | 늘어난 단어 수 | 새 규칙이 깨뜨린 단어(예전엔 MuPDF와 맞음) |
|---|---|---|---|---|
| dev | 0.868 / 0.726 / 0.791 | 0.945 / 0.976 / 0.960 | +4322 | 0 |
| heldout | 0.854 / 0.659 / 0.744 | 0.945 / 0.971 / 0.958 | +12553 | 0 |
| test2 | 0.903 / 0.686 / 0.780 | 0.970 / 0.922 / 0.945 | +8352 | 1 |

예전 규칙에서 붙어 있다가 새 규칙에서 나뉜 글(묶음마다 무작위 5개):

- dev Chapter7-1.pdf: `(예제)UMLState`
- dev Chapter2.pdf: `willbedeliveredontime,ormeetthecustomer’sneeds,orthatit`
- dev Chapter8.pdf: `thana`
- dev Chapter9-1.pdf: `Datamodel`
- dev Chapter1 (2).pdf: `SoftwareEngineering:`
- heldout arxiv_1412.6980.pdf: `aconference`
- heldout assignment1_ko.pdf: `숨기기는논문에서가장넓게노출된공격이다.그래서2주차에는일반텍스트PDF와이공격에집중하`
- heldout arxiv_1512.03385.pdf: `weightlayer`
- heldout arxiv_2106.09685.pdf: `modelbyconstruction.`
- heldout arxiv_1412.6980.pdf: `paperatICLR`
- test2 arxiv_2401.00005.pdf: `&B`
- test2 arxiv_2401.00004.pdf: `accuracyofrealityprediction`
- test2 arxiv_2401.00003.pdf: `Likelihood:0.334`
- test2 arxiv_2401.00001.pdf: `byobservingthecomparisonoffluctuationsbetweenindustries,`
- test2 arxiv_2401.00002.pdf: `P.`
