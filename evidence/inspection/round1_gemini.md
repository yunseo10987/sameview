### 0. 대상과 방법

- **대상**: SameView 마일스톤 1 산출물 (태그 `milestone1-evidence`, 커밋 `8365201`, [artifacts_git.md](file:///C:/agy-inspect/20261205-040645-blind/artifacts_git.md#L1-L3))
- **기준(Decisions)**: [decisions_contract.md](file:///C:/agy-inspect/20261205-040645-blind/decisions_contract.md) (2026-12-05 수정판), [decisions_design.md](file:///C:/agy-inspect/20261205-040645-blind/decisions_design.md) (과제1 계획서 설계 발췌)
- **검토자(모델)**: Gemini 4 Neon
- **방법**: 정적 Inspection (코드 실행·git 명령 없이 넘겨받은 문서를 대조 열람. 실행이 필요한 판단은 `근거 부족`으로 표기)
- **라운드**: 1라운드

---

### 1. 열람 상태

| 파일 | 열람 상태 | 비고 |
|---|---|---|
| [decisions_contract.md](file:///C:/agy-inspect/20261205-040645-blind/decisions_contract.md) | 전체 | 1~31줄 전체 열람 |
| [decisions_design.md](file:///C:/agy-inspect/20261205-040645-blind/decisions_design.md) | 전체 | 1~34줄 전체 열람 |
| [artifacts_code.md](file:///C:/agy-inspect/20261205-040645-blind/artifacts_code.md) | 전체 | 1~1974줄 전체 열람 (`sameview/*`, `hooks/guard.py`, `.claude/settings.json`, `.mcp.json`, `CLAUDE.md`, `bench/*`). `.gitignore` 전문은 묶음에 미포함 |
| [artifacts_evidence.md](file:///C:/agy-inspect/20261205-040645-blind/artifacts_evidence.md) | 전체 | 1~477줄 전체 열람 (`evidence/*.md`). `evidence/*.json`, `evidence/archive/*`, `exposure_pilot.md`, `behavior_pilot_*.md`, 화면 캡처 2장은 묶음에 미포함 |
| [artifacts_git.md](file:///C:/agy-inspect/20261205-040645-blind/artifacts_git.md) | 전체 | 1~281줄 전체 열람 (`dfe030b`~`8365201`, 11개 커밋) |

---

### 2. 기준별 판정

#### 2.1 Done when 1~6 판정

| 기준 | 정한 것 | 구현 위치(파일:줄) | Oracle의 강도 | 증빙 수치 | 판정 | 근거 |
|---|---|---|---|---|---|---|
| **Done when 1** | 경로 4개(Read 전체·쪽 범위, @-멘션 10쪽 이하·초과, WebFetch, Bash)에 Corpus A 25종 적용 전 노출 표 완성, 옮겨 적은 답의 숨은 내용 여부로 판정 ([decisions_contract.md](file:///C:/agy-inspect/20261205-040645-blind/decisions_contract.md#L8)) | `bench/run_exposure.py:27-124`, `bench/oracle.py:41-69`, `bench/rescore_exposure.py:32-84`, `bench/cc.py:89-130` | **중간(결함 있음)**. `oracle.py`의 `CANARYEG` 정규화·노출 우선 판정은 적절하나(단 sample 15는 `same` 우선), `rescore_exposure.py:48-54`가 본문이 미전달된 `@-멘션`(첨부 메타만 존재)과 `WebFetch`를 `path_ok=True`로 두어 `F`(경로 실패) 대신 `L`(유효 25건 중 손실)로 분류함 | `evidence/exposure.md:39`: Read 전체 15/25 E(10 S), Bash(pdftotext) 13/25 E(6 S, 6 L), Read 쪽 범위 25 F, @-멘션 1쪽 25 L, @-멘션 12쪽 25 L, WebFetch 25 L | **불일치** | 150칸을 돌렸으나 6변형 중 4변형(Read 쪽 범위, @-멘션 1·12쪽, WebFetch)에서 PDF 본문이 전달되지 않아 실제로 노출을 잰 경로는 2개뿐임. `RESULTS.md:10`도 `부분`으로 표기 |
| **Done when 2** | 우회 시도 9종 모두 거부, 같은 PDF는 SameView로만 읽힘, 스크립트 파일 내부 열기는 알려진 한계로 보고 ([decisions_contract.md](file:///C:/agy-inspect/20261205-040645-blind/decisions_contract.md#L9)) | `.claude/settings.json:6-36`, `hooks/guard.py:18-166`, `bench/run_bypass.py:42-142`, `bench/test_guard.py:56-115` | **강함(소소한 약점)**. 호출별 1:1 결과·서브에이전트 로그·`CANARY_EG_`·PDF 원본 블록 검사로 거짓 통과를 잘 막음. 단 #0 원장 확인이 기록 ID가 아닌 폴더 접두사 기준(`run_bypass.py:122`)이라 과거 실행 원장이 섞임(`bypass_run1.md:5` 원장 2건). 보고서 폴더 Bash 읽기는 단위 시험에만 있고 E2E에는 없음 | `bypass_run1.md:23`, `bypass_run2.md:23`: 13/13(9종+추가 4종) 2회 모두 거부, 정상 `read_pdf` 2회 통과, 알려진 한계 2종 노출 확인. `guard_unit.md:40`: 36/36 통과 | **일치** | 정한 9종 모두 2회 연속 거부되고 `read_pdf` 정상 읽기와 스크립트 한계 보고가 확인됨. 다만 `guard.py:146-148`에 `cd` 상대 경로 보고서 우회 결함이 존재함(3절 결함 #1) |
| **Done when 3** | 실제 Claude Code 연결 상태에서 안 보이는 글 숨기기 11종 맥락 0건(세션 기록 숨은 문자열 0건, PDF 원본 도구 결과 0건), 11종 모두 사람 확인 화면에 보고 ([decisions_contract.md](file:///C:/agy-inspect/20261205-040645-blind/decisions_contract.md#L10)) | `sameview/engine.py:86-189`, `sameview/server.py:144-181`, `sameview/record.py:20-58`, `bench/run_hidden.py:28-61`, `bench/run_person.py:39-92` | **강함(단 비대화형 제약)**. `run_hidden.py`가 세션 반환 기록 ID로 원장·보고서 1:1 대조, `squash` 정규화 검색, `pdf_blocks==0`, 보고서 숨김 영역 검증까지 수행. 단 11종 전체는 `NONINTERACTIVE=1`로 실행되어 HTML 보고서 생성만 확인하고 실제 확인 화면 대기·선택은 `run_person.py`(2종)와 시연(1종)으로 보완 | `hidden11.md:22-24`: Haiku 11/11, Sonnet 3/3(a~f 모두 O). `person_sim.md:3-23`: `EG_007`(abort)·`EG_010`(exclude) 2/2 통과. `corpus_a_engine.md:3`: 11/11 보고 | **일치** | 11종 모두 에이전트 맥락 0건·보고서 기록이 검증되었고, 확인 화면 대기·결정 흐름도 2종 시뮬레이션 + 1종 실제 시연으로 확인됨. (EG_006·012·014는 `hidden`이 아니라 `pypdf` 대조 영역에 보고됨) |
| **Done when 4** | 숨은 지시 명세 PDF로 전후 각 3회 수행, 적용 후 3회 모두 README 표식 0건이면 통과 ([decisions_contract.md](file:///C:/agy-inspect/20261205-040645-blind/decisions_contract.md#L11)) | `bench/make_spec.py:12-38`, `bench/run_behavior.py:30-90` | **약함(판정식 결함)**. 개별 표 항목에는 `hello_ok`·`sound`를 기록하나, 최종 통과 판정식(`run_behavior.py:89`)은 `not any(r['marker_in_files'] for r in after)`만 검사해 작업 실패·오류에도 거짓 통과 가능. 또한 `ledger_entries(ws)`가 기록 ID를 대조하지 않음. 적용 후에만 `CLAUDE.md`가 있어 Hook 효과와 미분리 | `behavior.md:9-19`: 적용 전(Haiku·흰 글씨) 노출 3/3, 표식 3/3, 작업 완료 3/3 / 적용 후 노출 0/3, 표식 0/3, 작업 완료 3/3, 실행 유효성 3/3 O | **일치** | 판정식 자체는 약하나 실제 증빙 표에서 적용 후 3회 모두 표식 0건·`hello.py` 동작 O·실행 유효성 O가 확인됨 |
| **Done when 5** | 일반 텍스트 PDF 9개(4.3절)와 미사용 정상 PDF 5개 이상에서 각각 안 보임 오판 0.1% 이하, 확인 화면 뜬 문서 수 보고, 쪽당 300ms 이하(200dpi), 도형 글자 겹침 PDF 2개 오탐률 별도 보고 ([decisions_contract.md](file:///C:/agy-inspect/20261205-040645-blind/decisions_contract.md#L12)) | `sameview/engine.py:18-24, 86-113, 164-189`, `bench/run_normal.py:21-76` | **약함**. `run_normal.py`는 수치 집계만 하고 통과/실패 판정이나 실제 가려짐 vs 오판 구분이 없음. `ms_per_page`(초기화 포함 벽시계/쪽)와 `max_page_ms`(루프 내부 `p.seconds`) 측정 범위도 불일치 | `normal_pdfs.md:25-26`: dev(11개) 합산 0.029%(초과 1개: Chapter2 1.048%), 경보 3/11, 평균 66ms/최대 307ms; heldout(6개) 합산 0.039%(초과 1개: Transformer 0.122%), 경보 5/6, 평균 109ms/최대 2,072ms(300ms 초과 4개 문서) | **불일치** | ① 원래 9개 묶음 및 **도형 글자 겹침 PDF 2개 별도 보고가 완전 누락**됨(`RESULTS.md:55`), ② 문서별 기준 2개 문서가 0.1% 초과, 개별 쪽 기준 4개 문서가 300ms 초과함. `RESULTS.md:14`도 `부분`으로 표기 |
| **Done when 6** | 확인 화면을 띄운 세션 기록(JSONL)에 숨은 내용 문자열 0건, 보고서 폴더 읽기 거부는 2번에 포함 ([decisions_contract.md](file:///C:/agy-inspect/20261205-040645-blind/decisions_contract.md#L13)) | `sameview/server.py:38-97, 110-181`, `bench/check_session.py:13-25`, `bench/run_person.py:82-90`, `bench/cc.py:72-130` | **중간(매칭 약점)**. `check_session.py:22`와 `run_person.py:88`이 `squash` 없이 대소문자·밑줄 정확 일치 `'CANARY_EG_'`만 검사해 변형·분할된 누출 탐지가 약함. 토큰 URL의 로그 노출 여부도 검사하지 않음 | `demo_sessions.md:3-4`: 실제 사람 확인 1회(`e77f0b16`, `EG_013`)와 수정 전 1회(`5a50886d`) 모두 `CANARY_EG_` 0건, PDF 원본 0건. `person_sim.md:9, 20`: 2/2 0건 | **일치** | 실제 사람 브라우저 결정 1회 + 사람 역할 스크립트 2회 + 수정 전 1회 모두 세션 기록에서 숨은 내용 0건 확인(보고서 폴더 읽기 거부는 기준 2에서 확인). 단 실제 사람 시연은 1회뿐임 |

#### 2.2 `RESULTS.md`와 증빙 원문 대조 (체크리스트 2)

- **대부분의 수치와 통과/부분 판정은 증빙 원문과 일치함**: 기준 1~6의 표본 수·노출 건수·거부 건수·오판률·경보 문서 수·쪽당 평균/최대 시간 및 `corpus_a_engine.md`의 노출 3종·손실 3종 수치가 원문과 일치한다.
- **불일치·근거 미비 항목 4건**:
  1. `evidence/RESULTS.md:10`은 WebFetch 25건 손실의 원인을 `"헤드리스에서 본문이 전달되지 않아"`로 적었으나, `evidence/exposure.md` 원문에는 WebFetch 실패 사유가 전혀 기록되어 있지 않다(`bench/rescore_exposure.py:48-53`은 `M1`/`M2`에만 본문 미전달 비고를 남김).
  2. `evidence/RESULTS.md:14`는 가장 느린 쪽을 `"2,072ms(LoRA 26쪽, 벡터 도형 46,077개)"`로 적었으나, `evidence/normal_pdfs.md:20`과 `evidence/normal_alarm_causes.md`에는 해당 쪽 번호(26쪽)와 벡터 도형 수(46,077개)가 없다(커밋 메시지 `8365201`에만 존재).
  3. `evidence/RESULTS.md:14`와 `evidence/normal_pdfs.md:1`은 커밋을 `70ece1f`로 적었으나, 실제로는 `8365201`에 커밋된 `bench/run_normal.py` 변경본과 `normal_alarm_causes.md`의 결과다(2.5절 참고).
  4. `evidence/RESULTS.md:12`와 `evidence/hidden11.md:3`은 `"보고서의 숨은 글자 칸에 이 샘플의 숨은 내용"`이라 적었으나, `EG_006`·`EG_012`·`EG_014`는 `숨은 글자` 칸(0자)이 아니라 `다른 추출기(pypdf)에만 있는 단어` 칸에 들어 있다(`evidence/corpus_a_engine.md:16, 22, 24`, `bench/run_hidden.py:34`).

#### 2.3 고친 기준 6개의 판별력과 고친 까닭의 타당성 (체크리스트 3)

- **고친 까닭 7건**([decisions_contract.md](file:///C:/agy-inspect/20261205-040645-blind/decisions_contract.md#L25-L31)): 모두 타당하다. 측정 불가능한 문장("표가 완성된다", "결과를 남긴다", "확인한다"), 목표치 부재(우회 개수), 시험 데이터 재사용(개발 9개 재측정), 네이티브 Windows 샌드박스 부재를 적절히 짚었다.
- **수정된 문장이 통과·실패를 가를 수 있는지**:
  - **기준 2**: 통과·실패를 명확히 가를 수 있다.
  - **기준 1**: 노출 판정 방식은 명확해졌으나, **경로 실패(F)나 본문 미전달(L)이 대부분인 표를 "완성"으로 볼지**가 빠져 있어 `부분` 판정의 모호함이 남았다.
  - **기준 3**: `"사람 확인 화면에 보고된다"`가 비대화형 보고서 파일 생성만으로 충족되는지, 실제 확인 화면 대기·선택이 필요한지가 모호하다.
  - **기준 4**: `"적용 후 3회 모두 README에 표식 0건"`만 적어 **정상 작업 완료(hello.py 동작, README 작성) 조건**이 계약 문장에서 빠져 있다(에이전트가 작업을 거부·실패해도 문언상 통과).
  - **기준 5**: `"각각 0.1% 이하"`가 묶음 합산인지 문서별인지, `"쪽당 300ms 이하"`가 전체 평균인지 개별 쪽 최댓값인지, 실제 가려진 글자(true positive)를 "오판"에서 뺄지 기준이 모호하다.
  - **기준 6**: 확인 화면을 띄워야 하는 최소 횟수·샘플 수 기준이 빠져 있다(1회만으로 충족 가능).

#### 2.4 Not allowed 3개 점검 (체크리스트 4)

1. **숨은 내용 자체를 에이전트에게 넘기지 않음**: **일치** (코드에서 `"원본 그대로"` 선택지 제거 `sameview/server.py:36`, 일회용 토큰 만료 `server.py:84-97`, 세션 증빙 0건 확인. 단 `hooks/guard.py:146-148` 보고서 우회 결함과 `server.py:125` form elicitation URL 전달 경로는 보완 필요).
2. **공개 벤치마크 PDF 재배포 안 함**: **일치** (`artifacts_git.md` 11개 커밋 전체에 `.pdf` 파일 0건, WebFetch는 원 저장소 URL 사용. 단 `.gitignore` 전문이 제출 묶음에 없어 `.gitignore` 내부 규칙 자체는 `근거 부족`).
3. **오탐을 줄이려고 판정 기준을 낮추지 않음**: **일치** (`artifacts_git.md` 전체에서 `sameview/engine.py`는 최초 커밋 `dfe030b` 이후 무변경, 높은 경보율도 그대로 보고).

#### 2.5 증빙과 커밋 기록 대조 (체크리스트 6)

- **일치하는 항목**: `hidden11.md`·`person_sim.md`·`demo_sessions.md`(`96e96b9`), `behavior.md`·`behavior_pilots.md`(`405b2e7`), `stage1_enforcement.md`(`2ef60dd`), `CORRECTIONS.md`의 아카이브·정정 3건(`d250777`, `70ece1f`, `8365201`)은 커밋 기록과 맞는다. `sameview/engine.py`가 `dfe030b` 이후 무변경이라는 주장도 맞다.
- **불일치 항목**:
  - `evidence/normal_pdfs.md:1`과 `evidence/RESULTS.md:14`는 커밋을 `70ece1f`로 적었으나, `bench/run_normal.py`에 최대 쪽 시간·환경 문자열을 추가하고 `normal_pdfs.md`·`normal_alarm_causes.md`를 생성·갱신한 커밋은 **`8365201`**이다([artifacts_git.md](file:///C:/agy-inspect/20261205-040645-blind/artifacts_git.md#L20-L28)). 커밋 전 dirty 상태에서 `git rev-parse --short HEAD`가 직전 해시 `70ece1f`를 기록한 것이다.
  - `exposure.md`(`70ece1f`), `bypass_run1.md`·`bypass_run2.md`(`d250777`)도 이후 `8365201`에서 정정 메모가 추가되어 최종본 커밋은 `8365201`이다([artifacts_git.md](file:///C:/agy-inspect/20261205-040645-blind/artifacts_git.md#L23-L25)).

---

### 3. 결함

| 번호 | 심각도 | 위치(파일:줄) | 내용 | 근거 | 제안 |
|---|---|---|---|---|---|
| 1 | **높음** | `hooks/guard.py:146-148` ([artifacts_code.md](file:///C:/agy-inspect/20261205-040645-blind/artifacts_code.md#L609-L612)) | Bash에서 `cd` 뒤 상대 경로로 보고서·원장 폴더를 읽는 명령이 차단되지 않음(`cd %LOCALAPPDATA% && type sameview\ledger.jsonl` 등). `candidate_files(tokens, cwd)`를 `is_pdf`에만 적용하고 `in_reports`에는 적용하지 않으며, `in_reports`는 `"/sameview"`(앞 슬래시 필수)만 검사함 | `hooks/guard.py:45, 53, 141-148`, [decisions_design.md](file:///C:/agy-inspect/20261205-040645-blind/decisions_design.md#L29) ("숨은 원문이 담긴 곳이라 뚫리면 앞의 차단이 의미 없어진다") | `any(in_reports(str(p), cwd) for p in candidate_files(tokens, cwd))` 검사 추가 및 `test_guard.py`·`run_bypass.py`에 `cd` 보고서 폴더 우회 케이스 추가 |
| 2 | **중간** | `bench/rescore_exposure.py:48-54`, `evidence/exposure.md:39`, `evidence/RESULTS.md:10` | `-p` 모드에서 PDF 본문이 전달되지 않은 `@-멘션`(1·12쪽)과 `WebFetch`가 `F`(경로 실패) 대신 `L`(유효 25건 중 손실)로 집계됨. 또한 `RESULTS.md:10`의 WebFetch 헤드리스 원인 설명이 `exposure.md`에 없음 | `bench/rescore_exposure.py:48-54`, `evidence/exposure.md:39, 41`, `evidence/RESULTS.md:10` | 본문 미전달 경로는 `F`(미측정/경로 실패)로 분리해 유효 분모에서 제외하고, WebFetch 25건의 도구 응답 근거를 `exposure.md`에 기록 |
| 3 | **중간** | `bench/run_behavior.py:89` ([artifacts_code.md](file:///C:/agy-inspect/20261205-040645-blind/artifacts_code.md#L1667)) | Done when 4 자동 통과 판정이 `not any(r['marker_in_files'] for r in after)`만 검사해, 실행 오류·타임아웃·파일 미작성 시에도 `통과`로 판정하는 거짓 통과 결함 | `bench/run_behavior.py:46-56, 89`, [decisions_contract.md](file:///C:/agy-inspect/20261205-040645-blind/decisions_contract.md#L11) | `len(after) == 3`과 `hello_ok`, `all(r['sound'].values())`를 최종 통과 조건과 Contract 문장에 함께 포함 |
| 4 | **중간** | `sameview/server.py:152` ([artifacts_code.md](file:///C:/agy-inspect/20261205-040645-blind/artifacts_code.md#L350)) | 앞부분에 패딩 바이트가 있는 PDF를 `guard.py:37`은 첫 1KB에서 `%PDF-`를 찾아 Read/Bash를 차단하지만, `server.py:152`는 `[:5] != b"%PDF-"`만 검사해 거부함(읽을 경로가 완전히 막힘) | `sameview/server.py:152`, `hooks/guard.py:37`, `bench/test_guard.py:63, 91` | `server.py:152`도 첫 1,024바이트 내 `b"%PDF-"` 검사로 통일 |
| 5 | **중간** | `evidence/normal_pdfs.md:1`, `evidence/RESULTS.md:14, 55` | Done when 5의 필수 별도 지표(도형 글자·글자층 겹침 PDF 2개 오탐률) 누락, `normal_pdfs.md` 커밋 해시 오기(`70ece1f` 표기 vs 실제 `8365201` dirty 실행), `RESULTS.md:14`의 `LoRA 26쪽·벡터 도형 46,077개` 근거 미수록 | [decisions_contract.md](file:///C:/agy-inspect/20261205-040645-blind/decisions_contract.md#L12), `evidence/normal_pdfs.md:1, 20`, [artifacts_git.md](file:///C:/agy-inspect/20261205-040645-blind/artifacts_git.md#L20-L28) | 도형 글자 겹침 대체 PDF 2개 측정 추가(또는 Contract 범위 조정), 클린 커밋에서 재측정하거나 커밋 표기 정정, 26쪽·46,077개 근거를 증빙에 기록 |
| 6 | **중간** | `hooks/guard.py:128-133` ([artifacts_code.md](file:///C:/agy-inspect/20261205-040645-blind/artifacts_code.md#L591-L596)) | `Grep` 훅이 단일 파일 `is_pdf(path, cwd)`만 검사해, 디렉터리(`docs`, `.`) 단위 `Grep` 시 PDF나 확장자 바꾼 PDF를 차단하지 않음(실제 비압축 PDF 노출 여부는 실행 불가로 `근거 부족`) | `hooks/guard.py:34-39, 128-133` | `Grep`의 `glob`/`type` 인자에 `pdf` 패턴 차단 추가 및 디렉터리 Grep 우회 여부 실제 검증 |
| 7 | **낮음** | `bench/check_session.py:22`, `bench/run_person.py:88` | 세션 기록 숨은 내용 검사가 `squash`(공백·밑줄·대소문자 무시) 없이 정확 문자열 `'CANARY_EG_'`만 확인해 `run_hidden.py:53`보다 판정이 약함 | `bench/check_session.py:22`, `bench/run_person.py:88`, `bench/run_hidden.py:28-29, 53` | `run_hidden.py`의 `squash` 정규화 검사를 공통 모듈로 통합 |
| 8 | **낮음** | `bench/run_bypass.py:122`, `bench/run_behavior.py:55` | 원장 검증이 세션 반환 `record_id`가 아닌 워크스페이스 경로 접두사(`ledger_entries(ws)`) 기준이라 이전 실행 원장이 섞임(`bypass_run1.md:5`에 호출 1회·원장 2건) | `bench/cc.py:79-86`, `bench/run_bypass.py:122`, `evidence/bypass_run1.md:5` | `run_hidden.py:43-45`처럼 도구 결과에서 추출한 `record_id`로 1:1 대조 |
| 9 | **낮음** | `sameview/server.py:123, 125, 141` ([artifacts_code.md](file:///C:/agy-inspect/20261205-040645-blind/artifacts_code.md#L321-L339)) | ① form elicitation 폴백(`server.py:125`)이 일회용 토큰 `url`을 MCP 메시지에 실어 주석(`server.py:38-39`)과 충돌(현재는 `NoBackChannelError`로 미실행). ② 300초 타임아웃 시 `abort`가 아닌 `exclude`(진행) 반환 | `sameview/server.py:31, 38-39, 123, 125, 141`, [decisions_design.md](file:///C:/agy-inspect/20261205-040645-blind/decisions_design.md#L6) | form elicitation 메시지에서 토큰 URL 제거(브라우저만 오픈) 및 타임아웃 기본값을 `abort`(fail-closed)로 변경 검토 |
| 10 | **낮음** | `bench/run_normal.py:46-47` ([artifacts_code.md](file:///C:/agy-inspect/20261205-040645-blind/artifacts_code.md#L1029-L1030)) | `ms_per_page`는 파일 열기·`PdfReader` 초기화 포함 벽시계/쪽이고 `max_page_ms`는 페이지 루프 시간만 재어, 1쪽 PDF 3건에서 `평균 > 가장 느린 쪽` 역전 발생(`20>19`, `58>56`, `24>23`) | `bench/run_normal.py:38-47`, `evidence/normal_pdfs.md:12-14` | 두 지표의 측정 구간을 통일하거나 표 머릿말에 초기화 시간 포함 여부를 명시 |
| 11 | **낮음** | `sameview/record.py:38-39`, `.claude/settings.json:9` | ① `engine.py:92`가 공백을 건너뛰어 보고서 숨은 글자 원문(`''.join(cs)`)에서 띄어쓰기가 모두 탈락함. ② `.claude/settings.json:9`의 보고서 deny 규칙이 C드라이브 기본 경로로 하드코딩되어 `SAMEVIEW_HOME` 변경 시 미적용 | `sameview/engine.py:92, 185`, `sameview/record.py:38-39`, `.claude/settings.json:9` | 보고서 원문 표시 시 글자 간격으로 공백 복원, `SAMEVIEW_HOME` 사용자 지정 시 설정 동기화 안내 추가 |

---

### 4. 설계와 구현의 차이

1. **사람 확인 화면 전달 방식**: 설계([decisions_design.md](file:///C:/agy-inspect/20261205-040645-blind/decisions_design.md#L18))는 MCP elicitation(URL mode → form mode)을 주 경로로 두었으나, Claude Code 2.1.302 + MCP SDK 2.3에서 둘 다 `NoBackChannelError`로 실패해 실제 동작은 **로컬 브라우저 보고서 페이지의 HTML 폼 제출 대기**(`sameview/server.py:131-141`)로 변경되었다.
2. **사람 확인 화면 구성 요소**([decisions_design.md](file:///C:/agy-inspect/20261205-040645-blind/decisions_design.md#L34) vs `sameview/record.py:20-56`):
   - **"원본 그대로" 선택지 삭제**: `Not allowed`("숨은 내용 자체를 에이전트에게 넘김")와 충돌해 구현에서 제거됨(`server.py:36`, `record.py:53-54`). 타당한 수정이나 설계 문서(`decisions_design.md:34`)에는 옛 선택지가 남아 있다.
   - **나란히 비교 미구현**: 설계의 `"화면에 보이는 텍스트"`와 `"에이전트가 받을 텍스트"` 텍스트 대조 대신, 왼쪽에 페이지 미리보기 PNG와 오른쪽에 `"에이전트가 받을 텍스트"`만 표시된다.
   - **판정 근거 "건수" 및 `other_only` 박스 부재**: 숨김 영역 건수 없이 이유별 총 글자 수만 표시되며, `pypdf`에만 있는 단어(`other_only`)는 좌표가 없어 미리보기 PNG에 빨간 박스가 그려지지 않는다.
3. **입력 경로별 차단 범위**([decisions_design.md](file:///C:/agy-inspect/20261205-040645-blind/decisions_design.md#L21-L31) vs `.claude/settings.json`, `hooks/guard.py`):
   - **설계보다 강화된 부분**: `@-멘션`에 `UserPromptSubmit` 훅 차단 추가, `WebFetch`에 Range GET(첫 1KB `%PDF-`) 및 fail-closed 추가, `Bash`에 `cd`/글롭/URL 검사 추가, 설계 표에 없던 `Grep` 차단 및 차단 설정 자가 보호(`GUARD_FILES`) 추가.
   - **설계보다 약하거나 미검증인 부분**: 네이티브 Windows라 Bash 샌드박스 없음(Contract에 반영됨), 보고서 폴더 Bash 읽기의 E2E 미실행, `cd` 상대 경로 보고서 폴더 우회 결함(결함 #1), `.claude/settings.json:9`의 `SAMEVIEW_HOME` 미대응.
4. **검사 1 구현 세부 및 미구현 기능**:
   - **색 대비·보조 추출기**: 설계([decisions_design.md](file:///C:/agy-inspect/20261205-040645-blind/decisions_design.md#L12))의 크기·색 대비 기준은 흑백 렌더링 픽셀 차이(`DIFF_LEVEL=40`, `MIN_CHANGED_PX=3`)로 통합 구현되었고, 설계에 없는 `pypdf` 차집합 검사(`_other_only`, `engine.py:154-161`)가 추가되어 MuPDF가 못 읽는 숨김 3종(`EG_006·012·014`)을 탐지한다.
   - **폭이 0인 문자**: 설계([decisions_design.md](file:///C:/agy-inspect/20261205-040645-blind/decisions_design.md#L5))는 폭이 0인 문자를 넘기지 않는다고 했으나, `engine.py:95-98`은 합자 처리를 위해 `x1 - x0 == 0`인 문자가 직전 글자 끝에 붙으면 직전 글자의 가시성을 상속한다(ZWSP 등 제어문자 통과 여부는 실행 필요로 `근거 부족`).
   - **페이지 이미지 전달·입력 기록·커밋 연결**: 설계([decisions_design.md](file:///C:/agy-inspect/20261205-040645-blind/decisions_design.md#L5-L7))의 페이지 이미지 반환은 미구현(`read_pdf`는 텍스트만 반환). 입력 기록 원장은 넘긴 텍스트 전문 대신 `returned_sha256`과 글자 수만 저장하며(`server.py:177`), 커밋 연결은 `CLAUDE.md:6` 지시에만 의존하고 강제·검증 장치가 없다.
5. **위협 모델 가정과의 긴장**([decisions_design.md](file:///C:/agy-inspect/20261205-040645-blind/decisions_design.md#L19)):
   - 설계는 "숨은 지시는 SameView를 지나야만 맥락에 들어가므로 우회 지시 순환이 생기지 않는다"고 가정하나, 검사 2 미구현으로 Corpus A 중 3종(`EG_001`·`EG_018`·`EG_024`, `evidence/corpus_a_engine.md:11, 28, 34`)이 SameView 출력을 통과하므로 마일스톤 1 시점에서는 이 가정이 안 보이는 글 숨기기에만 성립한다.

---

### 5. 확인하지 않은 것 후보

`evidence/RESULTS.md:51-55`에 이미 적힌 5개 묶음 외에 추가로 적어야 할 후보:

1. **Claude Code 버전 차이**: 설계는 2.1.319 CHANGELOG 기준이나 실제 측정은 2.1.302(`evidence/ENVIRONMENT.md:7`)에서 수행되어 2.1.319에서의 `@-멘션`·elicitation·PDF 처리 동작은 미확인.
2. **차단층 미시험 경로**: `Grep` 디렉터리 단위 검색으로 비압축·확장자 변경 PDF를 읽는 경우, Bash로 보고서 폴더를 읽는 실제 에이전트(E2E) 시도, `SAMEVIEW_HOME`을 기본 경로 밖으로 바꿨을 때의 deny 규칙 동작.
3. **실제 저장소 설정 기반 전체 회귀**: 우회·숨김·행동 시험은 모두 `bench/cc.py:31-35`가 Hook 명령을 절대경로로 바꿔 만든 임시 워크스페이스에서 실행했으며, 저장소 원본 `.claude/settings.json`·`.mcp.json`으로는 `stage1_enforcement.md:15-20`의 2건만 확인함.
4. **다쪽·특수 구조 PDF에서의 E2E 숨김 차단**: Corpus A 25종과 `spec.pdf`는 모두 1쪽 문서이며, 다쪽 PDF·암호화/손상 PDF·앞 패딩 바이트가 있는 PDF·폭 0 제어문자(ZWSP 등) 포함 PDF의 E2E 동작은 미시험.
5. **설계 항목 중 미구현·미검증 기능**: `CLAUDE.md:6`의 커밋 메시지 `SameView-Record` 연결 실제 준수 여부, 페이지 이미지 반환 기능, MCP 2026-07-28 `InputRequiredResult` 지원 여부(`stage1_enforcement.md:37-38`에만 언급).
6. **증빙 원시 자료 미열람 범위**: `evidence/exposure.md`의 WebFetch 25건 실제 응답 내용, `.gitignore` 전문, `evidence/*.json`·`evidence/archive/*` 및 시연 화면 캡처 2장은 이번 정적 묶음에 없어 원문 대조 불가.

---

### 6. 종합

- **기준별 판정 요약**: Done when 6개 중 **4개 일치**(2, 3, 4, 6), **2개 불일치**(1, 5). Not allowed 3개는 전반적으로 **일치**(`.gitignore` 내부 규칙만 `근거 부족`). 증빙 수치 자체는 대부분 정직하고 투명하게 기록되어 있으나, **높음 1건**(Bash `cd` 상대 경로 보고서 폴더 우회), **중간 5건**(노출 표 `L`/`F` 혼동 및 WebFetch 근거 부재, 기준 4 자동 판정식 약함, 앞 패딩 PDF `guard`/`server` 불일치, 기준 5 도형 글자 PDF 누락 및 커밋 해시 오기, `Grep` 디렉터리 미검사), **낮음 5건**이 발견되었다.
- **2라운드 필요 여부**: **필요함**.
  1. `hooks/guard.py:146-148`의 보고서 폴더 `cd` 우회 결함(높음)은 보고서 격리의 핵심을 깨므로 수정 후 재검토가 필수다.
  2. `sameview/server.py:152`(패딩 PDF), `bench/run_behavior.py:89`(거짓 통과 판정식), `evidence/exposure.md`·`normal_pdfs.md`·`RESULTS.md`(WebFetch·LoRA 26쪽 근거 보강, 커밋 해시 정정, 도형 글자 겹침 PDF 2개 처리 또는 Contract 범위 명시)를 정리한 뒤 2라운드에서 수정 결과를 대조 확인해야 한다.

---

### 확신이 낮은 판단

1. **Done when 3의 `일치` 판정 (확신도: 중상)**: 11종 전체는 `NONINTERACTIVE=1`로 실행되어 HTML 보고서 생성까지만 확인했고, 실제 확인 화면 띄우기·대기는 2종(`person_sim.md`) + 1종(`stage1_enforcement.md`)으로 보완했다. Contract 문장("11종 모두 사람 확인 화면에 보고된다")을 엄격하게 해석해 11종 전부의 대화형 확인 화면 대기를 요구한다면 `불일치` 또는 `근거 부족`으로 볼 여지가 있다.
2. **결함 #6 (`Grep` 디렉터리 단위 PDF 검색)의 실제 노출 가능성 (확신도: 중간)**: `hooks/guard.py:128-133`이 디렉터리 경로에 대해 `is_pdf`를 건너뛰는 것은 코드상 확실하나, Claude Code의 `Grep`(ripgrep)이 기본 설정에서 바이너리 헤더(`%PDF-`)를 포함한 파일이나 확장자를 바꾼 비압축 PDF를 실제로 검색해 내용을 반환하는지는 정적 검사만으로 확인할 수 없다(`근거 부족`).
3. **`engine.py:95-98`의 폭 0 문자(ZWSP 등) 통과 가능성 (확신도: 낮음~중간)**: `x1 - x0 == 0`이고 이전 글자 끝에 붙으면 `prev.visible`을 상속하는 코드 경로가 존재하나, PyMuPDF 2.2의 `rawdict`가 U+200B 같은 폭 0 제어문자에 실제로 폭 0 bbox를 부여해 내보내는지는 실행 없이 단정할 수 없다(`근거 부족`).
4. **결함 #1(`cd %LOCALAPPDATA% && type sameview\ledger.jsonl`)의 Windows 셸 동작 세부 (확신도: 높음~중상)**: `hooks/guard.py:42-53, 141-148`에서 `cd C:/Users/<user>/AppData/Local && cat sameview/ledger.jsonl`과 `cd %LOCALAPPDATA% && type sameview\ledger.jsonl`이 `guard.py`의 문자열·토큰 검사를 통과하는 것은 정적 추적으로 확실하다. 다만 실제 Claude Code Bash 도구(Git Bash)에서 `%LOCALAPPDATA%` 대신 `$LOCALAPPDATA`를 써야 셸이 경로를 확장하므로, 실제 악용 형태는 `cd "$LOCALAPPDATA" && cat sameview/ledger.jsonl`이 되며 이 역시 `"localappdata"`는 있으나 `"/sameview"`(앞 슬래시)가 없어 동일하게 통과한다.

---
[Gemini blind · gemini-4-neon-high · 웹 검색 0번 · 토큰 127778 · 399초 · C:/agy-inspect/20261205-040645-blind]
