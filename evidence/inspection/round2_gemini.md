### 0. 대상과 방법

- **대상**: SameView 마일스톤 1의 Inspection 1라운드 수정분 및 재작성 증빙 — 1라운드 원문([a386f16](file:///C:/agy-inspect/20261205-042723-blind/git_after.md#L79-L98)), 코드·설정 수정([a6b1254](file:///C:/agy-inspect/20261205-042723-blind/git_after.md#L40-L77)), 증빙·처리표·결과표 갱신([84d6a29](file:///C:/agy-inspect/20261205-042723-blind/git_after.md#L3-L38)).
- **기준**: [decisions_contract.md](file:///C:/agy-inspect/20261205-042723-blind/decisions_contract.md) (2026-12-05 수정판), 1라운드 원문 보고서([round1_gemini.md](file:///C:/agy-inspect/20261205-042723-blind/round1_gemini.md), [round1_claude.md](file:///C:/agy-inspect/20261205-042723-blind/round1_claude.md)), 지적 처리표([triage.md](file:///C:/agy-inspect/20261205-042723-blind/triage.md)).
- **검토 범위 및 방법**: 정적 Inspection 2라운드. 코드를 실행하거나 수정하지 않고 넘겨받은 diff·증빙·커밋 기록만 대조했다. 실행이 필요한 판단은 `근거 부족`으로 표기했다.

---

### 1. 열람 상태

| 파일 | 열람 상태 | 비고 |
|---|---|---|
| [task.md](file:///C:/agy-inspect/20261205-042723-blind/task.md) | 전체 | 1~32줄 |
| [decisions_contract.md](file:///C:/agy-inspect/20261205-042723-blind/decisions_contract.md) | 전체 | 1~31줄 |
| [round1_gemini.md](file:///C:/agy-inspect/20261205-042723-blind/round1_gemini.md) | 전체 | 1~138줄 |
| [round1_claude.md](file:///C:/agy-inspect/20261205-042723-blind/round1_claude.md) | 전체 | 1~219줄 |
| [triage.md](file:///C:/agy-inspect/20261205-042723-blind/triage.md) | 전체 | 1~36줄 (T1~T23) |
| [diff_code.md](file:///C:/agy-inspect/20261205-042723-blind/diff_code.md) | 전체 | 1~534줄 (`8365201..84d6a29`, 14개 파일 diff) |
| [evidence_after.md](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md) | 전체 | 1~544줄 (`RESULTS.md` 외 12개 증빙 파일, 두 번에 나눠 전문 열람) |
| [git_after.md](file:///C:/agy-inspect/20261205-042723-blind/git_after.md) | 전체 | 1~98줄 (`a386f16`, `a6b1254`, `84d6a29` 3개 커밋) |
| 미포함 파일 | 안 읽음 | `.gitignore`, `evidence/*.json` 전문, `evidence/stage1_enforcement.md`, `evidence/behavior_pilots.md`, Grep 시험 세션 `9c3d3ff9` 기록, 전체 소스 파일(diff 외 문맥) |

---

### 2. 처리 확인

#### 2.1 처리표(T1~T23) 대조

| 처리표 ID | 처리 | diff·증빙 위치 | 확인 결과(해결 / 부분 / 미해결 / 근거 부족) | 근거 |
|---|---|---|---|---|
| **T1** | 수용 | [diff_code.md:382,402-403](file:///C:/agy-inspect/20261205-042723-blind/diff_code.md#L382-L403), [diff_code.md:200-202,334-335](file:///C:/agy-inspect/20261205-042723-blind/diff_code.md#L334-L335), [evidence_after.md:145-146,188,217](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L145-L146) | **해결** | `hooks/guard.py`에서 `in_reports` 조건을 `"sameview"`(앞 슬래시 제거)로 넓히고 `candidate_files(tokens, cwd)` 결과마다 `in_reports(str(p))`를 검사하도록 수정. 단위 시험 2건(`guard_unit.md:30-31`)과 우회 14번 2회(`bypass_run1.md:20`, `bypass_run2.md:20`) 모두 거부 통과. |
| **T2** | 수용 | [diff_code.md:11,373,391](file:///C:/agy-inspect/20261205-042723-blind/diff_code.md#L11), [diff_code.md:336-338,349](file:///C:/agy-inspect/20261205-042723-blind/diff_code.md#L336-L338), [evidence_after.md:68,108,147-149,160](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L147-L149) | **부분** | `.claude/settings.json` matcher와 `guard.py` `SHELLS`에 `PowerShell`을 추가하고 단위 시험 4건(`guard_unit.md:32-34,45`) 통과. 다만 헤드리스 미노출로 실제 PowerShell 도구 E2E 및 입력 필드명(`command`) 일치 여부는 미확인(`근거 부족`, `RESULTS.md:63`·`ENVIRONMENT.md:17`에 명시). |
| **T3** | 수용 | [diff_code.md:16,25,46,320-326,341,437-447](file:///C:/agy-inspect/20261205-042723-blind/diff_code.md#L437-L447), [evidence_after.md:68,152](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L152), [git_after.md:18,63](file:///C:/agy-inspect/20261205-042723-blind/git_after.md#L18) | **부분** | `guard.py` 예외 시 `sys.exit(2)`와 깨진 입력 단위 시험(`guard_unit.md:37`), `.claude/settings.json`의 `\|\| exit 2` 반영 확인. 그러나 `bench/cc.py`의 `\|\| exit 2`는 `a6b1254`가 아니라 증빙 커밋 `84d6a29`에 반영되어 `a6b1254` E2E 실행에서 검증되지 않았고, Python 부재·실제 Claude Code의 exit code 2 차단도 미검증(새 결함 #1). |
| **T4** | 수용 | [diff_code.md:203-205,339-340,372,396,413,424,496,500-510,522](file:///C:/agy-inspect/20261205-042723-blind/diff_code.md#L496-L522), [evidence_after.md:66,150-151,189,218](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L150-L151) | **해결** | form elicitation 메시지에서 보고서 URL 제거, `REPORT_URL` 정규식으로 `SHELLS`·`WebFetch`·`UserPromptSubmit` 차단 추가(단위 시험 2건·우회 15번 2회 통과), 타임아웃 반환을 `"abort"`로 변경. 타임아웃 실실행 미시험은 `RESULTS.md:61`에 명시(단, form 성공 시 `PENDING`/브라우저 정리 여부는 새 결함 #4). |
| **T5** | 수용 | [diff_code.md:531](file:///C:/agy-inspect/20261205-042723-blind/diff_code.md#L531), [triage.md:14](file:///C:/agy-inspect/20261205-042723-blind/triage.md#L14) | **부분** | `sameview/server.py`를 앞 1,024바이트 내 `b"%PDF-"` 검사로 고쳐 `guard.py`와 규칙 불일치는 해결됨. 그러나 처리표의 `"엔진이 그런 파일을 정상으로 여는 것 확인"` 주장을 뒷받침하는 시험 코드나 증빙 파일이 제출 묶음에 없어 엔진(`PyMuPDF`+`pypdf`) 동작은 `근거 부족`(새 결함 #5). |
| **T6** | 수용(부분) | [diff_code.md:459,468-483](file:///C:/agy-inspect/20261205-042723-blind/diff_code.md#L459-L483), [evidence_after.md:45,451-476](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L45) | **부분** | `MAX_GLYPH_CHARS = 3`과 `riders` 카운터가 1개 기본 글자 + 최대 2개 폭 0 문자(총 3자)만 상속하고 4번째부터 숨김 처리하도록 정확히 구현됨. `normal_pdfs.md` 재실행 결과 무변경 확인. 다만 상한 초과 케이스 단위 시험이 없고, 글리프당 폭 0 문자 2개 상속·ZWSP 등 잔여 한계가 Disclaimer에 미기재. |
| **T7** | 보류(시험함) | [triage.md:16](file:///C:/agy-inspect/20261205-042723-blind/triage.md#L16), [evidence_after.md:69](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L69), [round1_claude.md:99](file:///C:/agy-inspect/20261205-042723-blind/round1_claude.md#L99) | **부분** | `RESULTS.md:64` Disclaimer에 `Grep` 도구 시험 사실과 원인 미확인이 들어갔다. 그러나 ① `Grep`/`Glob`이 파일을 못 본 원인(예: `.gitignore`의 `*.pdf` 제외 가능성)을 규명하지 않았고 확장자 변경 비압축 PDF도 미시험이라 보류 근거가 약하며, ② C 결함 1의 **Bash 재귀 검색(`grep -ra`, `rg`, `findstr /s`)**이 시험·Disclaimer 모두 누락되었고, ③ 세션 `9c3d3ff9` 증빙도 없음(새 결함 #3). |
| **T8** | 수용 | [diff_code.md:127-133](file:///C:/agy-inspect/20261205-042723-blind/diff_code.md#L127-L133), [evidence_after.md:15,84,412-446](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L439-L446) | **해결** | `rescore_exposure.py`가 `M1`·`M2`·`W`의 `loss` 75칸을 `fail(F)`로 재판정하고 사유 비고(파일 정보만 50건, 압축된 원본 바이트만 25건)를 기록. `exposure.md`와 `RESULTS.md:10`에 정확히 반영됨(사소: `exposure.md:2` 범례 줄 자체에는 '본문 미전달' 미추가, 3행에만 반영). |
| **T9** | 수용 | [diff_code.md:127-133](file:///C:/agy-inspect/20261205-042723-blind/diff_code.md#L127-L133), [evidence_after.md:82,84,446](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L82-L84) | **해결** | `CORRECTIONS.md:8,10`과 `exposure.md:41` 모두 50건(49+1)으로 정합성을 맞췄고 기존 36건의 원인(좁은 집계 규칙)을 설명함. 다만 `exposure.json` 전문이 없어 50건 원답 분류 자체는 `근거 부족`. |
| **T10** | 수용 | [diff_code.md:176-179](file:///C:/agy-inspect/20261205-042723-blind/diff_code.md#L176-L179), [evidence_after.md:18,31,382-401](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L382-L401) | **해결** | `run_behavior.py` 판정식이 `len(after) == int(runs)`, `marker_in_files` 0건, `hello_ok`, `all(r["sound"].values())`를 모두 검사하도록 수정되었고 `a6b1254` 재실행(`behavior.md`)에서 3/3 통과 확인. |
| **T11** | 수용 | [diff_code.md:64-73,167,222,296-297](file:///C:/agy-inspect/20261205-042723-blind/diff_code.md#L64-L73), [evidence_after.md:173,202](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L173) | **해결** | `bench/cc.py`에 `record_ids`, `ledger_for`를 추가해 `run_behavior.py`, `run_bypass.py`, `run_person.py` 모두 세션 반환 기록 ID로 1:1 대조하도록 통일. `bypass_run1.md:5`·`bypass_run2.md:5`에서 `원장 1건`으로 정상화됨. |
| **T12** | 수용 | [diff_code.md:54-61,88,97,192,214,269,284,306](file:///C:/agy-inspect/20261205-042723-blind/diff_code.md#L54-L61) | **해결** | `bench/cc.py`의 `squash`/`has_hidden`으로 `check_session.py`, `run_bypass.py`, `run_person.py` 정규화 통일. (참고: `run_behavior.py:58`의 `MARKER in log_text`는 미정규화 상태이며 `demo_sessions.md`는 diff가 없어 재실행 여부는 `근거 부족`.) |
| **T13** | 수용 | [diff_code.md:249-253](file:///C:/agy-inspect/20261205-042723-blind/diff_code.md#L249-L253), [evidence_after.md:19,85,451,495-497](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L451) | **해결** | `run_normal.py`에 `sameview`/`bench` 작업 트리 dirty 검사 추가, 깨끗한 커밋 `a6b1254`에서 재측정(`normal_pdfs.md:1`), LoRA 26쪽·벡터 도형 46,077개 근거 수록(`normal_alarm_causes.md:15`), `RESULTS.md:14`에 9개 묶음 대체 및 겹침 PDF 2개 부재 명시 완료. |
| **T14** | 수용 | [diff_code.md:256](file:///C:/agy-inspect/20261205-042723-blind/diff_code.md#L256), [evidence_after.md:453](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L453) | **해결** | `normal_pdfs.md:3` 표 머릿말에 `(평균, 파일 열기 포함)`과 `(쪽 처리만)` 구간 차이를 명시함. |
| **T15** | 수용 | [evidence_after.md:46](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L46), [decisions_contract.md:9](file:///C:/agy-inspect/20261205-042723-blind/decisions_contract.md#L9) | **부분** | `RESULTS.md:41`에 학생이 2단계에서 `"동적 조립은 한계로 보고하자"`고 결정한 경위를 기록함. 다만 `decisions_contract.md` 본문에는 아직 반영되지 않았고 2단계 승인 원시 기록은 묶음에 없어 서술만 확인 가능. |
| **T16** | 수용 | [diff_code.md:142-145](file:///C:/agy-inspect/20261205-042723-blind/diff_code.md#L142-L145), [evidence_after.md:408](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L408) | **해결** | `rescore_exposure.py`와 `exposure.md:3` 머리말을 정정 내용(`Read 전체`만 원본 API 전달, `F`에 본문 미전달 포함)에 맞게 수정. |
| **T17** | 수용 | [diff_code.md:107](file:///C:/agy-inspect/20261205-042723-blind/diff_code.md#L107) | **해결** | `bench/make_spec.py:1` 설명을 `"white text by default, or render mode 3"`으로 정정. |
| **T18** | 수용 | [diff_code.md:235](file:///C:/agy-inspect/20261205-042723-blind/diff_code.md#L235), [evidence_after.md:17,229](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L229) | **해결** | `run_hidden.py`, `hidden11.md:3`, `RESULTS.md:12` 모두 `'숨은 글자' 칸 또는 '다른 추출기에만 있는 단어' 칸`으로 정확히 수정. |
| **T19** | 수용 | [diff_code.md:275](file:///C:/agy-inspect/20261205-042723-blind/diff_code.md#L275), [evidence_after.md:17,253-377](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L253-L377) | **해결** | `run_person.py`를 `EG_004`~`EG_014` 11종 전부(`abort` 2, `exclude` 9)로 확장하고 11/11 전 항목(화면 열기·숨은 내용 표시·결정·404 만료·대기 목록 삭제·세션 0건·답 일치) 통과 확인. |
| **T20** | 보류 | [triage.md:29](file:///C:/agy-inspect/20261205-042723-blind/triage.md#L29), [evidence_after.md:57,68](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L57) | **해결** | 마일스톤 1 Contract 범위 밖이라는 보류 까닭이 타당하며, `RESULTS.md:52`(설계 차이)와 `RESULTS.md:63`(Disclaimer 6, `--strict-mcp-config`)에 반영됨. |
| **T21** | 보류 | [triage.md:30](file:///C:/agy-inspect/20261205-042723-blind/triage.md#L30), [evidence_after.md:59-70](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L59-L70) | **미해결** | 낮음 심각도라 기말과제 보완으로 보류하는 까닭 자체는 타당하나, 처리표에서 약속한 `"기본 위치가 아닌 곳을 쓰려면 규칙도 바꿔야 한다는 점을 Disclaimer에 적는다"`가 `RESULTS.md` 전체에 실제로 들어가지 않았음(새 결함 #2). |
| **T22** | 보류 | [triage.md:31](file:///C:/agy-inspect/20261205-042723-blind/triage.md#L31), [evidence_after.md:55-57](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L55-L57) | **해결** | 마일스톤 1 Contract 범위 밖(5주차 이후 계획)이라는 보류 까닭이 타당하며, `RESULTS.md:50-52`에 4개 항목(나란히 비교, 다른 추출기 단어 위치 표시, 페이지 이미지 반환, 커밋 강제 연결)이 모두 반영됨. |
| **T23** | 수용 | [triage.md:32](file:///C:/agy-inspect/20261205-042723-blind/triage.md#L32), [evidence_after.md:57,63-70](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L63-L70) | **부분** | 11개 항목 중 9개는 `RESULTS.md`에 반영됨. 그러나 처리표에 적은 `"다쪽·특수 PDF"`는 정상 PDF의 `"수백 쪽 문서"`(`RESULTS.md:62`)만 들어가고 1라운드 Gemini 5절 4번의 다쪽·특수 구조 PDF E2E 숨김 차단 미시험은 빠졌으며, `matcher 밖 도구`의 `--allowedTools` 고정으로 인한 도구 전환 미시험도 누락됨(새 결함 #2). |

#### 2.2 1라운드 지적 중 처리표에서 빠진 항목

1. **Bash 재귀 검색 우회** ([round1_claude.md:99](file:///C:/agy-inspect/20261205-042723-blind/round1_claude.md#L99), C 결함 1 후반): T7 제목에 `"재귀 grep"`을 적었으나 실제 시험과 `RESULTS.md:64`에는 `Grep` 도구만 다뤄 `grep -ra . docs`, `rg`, `findstr /s` 등 Bash 재귀 검색 경로가 실질적으로 누락됨.
2. **기준 5 대체 문서의 사람 승인 및 해석 확정** ([round1_claude.md:105,214](file:///C:/agy-inspect/20261205-042723-blind/round1_claude.md#L105), C 결함 7): T13은 결과표 누락 기재만 수용했고, 4.3절 9개 대체 문서와 겹침 PDF 2개 처리에 대한 사람 승인 기록은 빠짐(`RESULTS.md:26`에 다음 마일스톤 문장 수정만 언급).
3. **Not allowed 2의 `.gitignore` 원문 증빙 부재** ([round1_gemini.md:59](file:///C:/agy-inspect/20261205-042723-blind/round1_gemini.md#L59), [round1_claude.md:66-68](file:///C:/agy-inspect/20261205-042723-blind/round1_claude.md#L66-L68)): 2라운드 묶음에도 `.gitignore`가 없어 여전히 `근거 부족`.
4. **설계 차이 소항목 2건** (사소): Hook이 승인 전 임의 URL에 직접 Range GET 요청을 보내는 부작용([round1_claude.md:130](file:///C:/agy-inspect/20261205-042723-blind/round1_claude.md#L130)), `Glob` 도구가 PreToolUse matcher 밖인 점([round1_claude.md:141](file:///C:/agy-inspect/20261205-042723-blind/round1_claude.md#L141)), `decisions_design.md:34`에 `"원본 그대로"` 문구 잔존([round1_gemini.md:93](file:///C:/agy-inspect/20261205-042723-blind/round1_gemini.md#L93)).

---

### 3. 새 결함

| 번호 | 심각도 | 위치 | 내용 | 근거 | 다음 마일스톤으로 넘겨도 되는가 |
|---|---|---|---|---|---|
| 1 | **낮음** | `bench/cc.py:15` ([diff_code.md:46](file:///C:/agy-inspect/20261205-042723-blind/diff_code.md#L46)), [git_after.md:18,63](file:///C:/agy-inspect/20261205-042723-blind/git_after.md#L18) | `GUARD` 명령의 `\|\| exit 2` 수정이 코드 커밋 `a6b1254`가 아니라 증빙 커밋 `84d6a29`에 포함됨. `triage.md:6`·`RESULTS.md:4`의 코드 커밋 범위 표기와 어긋나고, `a6b1254`에서 돌린 모든 E2E 증빙이 `\|\| exit 2` 없이 실행되어 래퍼의 실제 Claude Code 동작이 한 번도 실행 검증되지 않음 | `a6b1254`에서 `bench/cc.py`는 23줄 삽입·0줄 삭제(`squash`~`ledger_for`와 `import re`)만 포함했고, `GUARD` 1줄 치환(`2 +-`)은 `84d6a29`에서 이뤄짐([git_after.md:12-13,18,63](file:///C:/agy-inspect/20261205-042723-blind/git_after.md#L12-L18)) | **예** — `.claude/settings.json`에는 `a6b1254`에 반영되었고 `guard.py` 내부 fail-closed는 단위 시험 통과. 다음 마일스톤 첫 E2E에서 자연 검증 가능 |
| 2 | **낮음** | `evidence/RESULTS.md:54-65` ([evidence_after.md:59-70](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L59-L70)), [triage.md:30,32](file:///C:/agy-inspect/20261205-042723-blind/triage.md#L30-L32) | 처리표에서 Disclaimer에 적겠다고 명시한 항목이 실제 `RESULTS.md`에서 누락됨: ① T21의 보고서 폴더 기본 위치 고정(`SAMEVIEW_HOME` 변경 시 권한 규칙 수정 필요), ② T23의 다쪽·특수 구조 PDF E2E 숨김 차단 미시험 | `RESULTS.md` 1~65줄 전체에 `SAMEVIEW_HOME`/보고서 경로 고정 기재가 없고, `RESULTS.md:62`는 정상 PDF 범위의 `"수백 쪽 문서"`만 언급 | **예** — 문서 기재 누락이며 코드 결함이 아님(제출 전 2줄 보완 권장) |
| 3 | **중간** | [triage.md:16](file:///C:/agy-inspect/20261205-042723-blind/triage.md#L16), `evidence/RESULTS.md:64` ([evidence_after.md:69](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L69)) | T7 보류 과정에서 C 결함 1의 Bash 재귀 검색(`grep -ra . docs`, `rg`, `findstr /s`)이 시험·차단·Disclaimer 모두 누락됨. 또한 `Grep`/`Glob`이 압축 푼 PDF를 못 본 원인(`.gitignore` 제외 가능성)을 확인하지 않아 확장자 변경 비압축 PDF 노출 여부가 미검증이며, 세션 `9c3d3ff9` 증빙 파일도 없음 | [round1_claude.md:99](file:///C:/agy-inspect/20261205-042723-blind/round1_claude.md#L99), [triage.md:16](file:///C:/agy-inspect/20261205-042723-blind/triage.md#L16), [evidence_after.md:69](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L69) | **예** — 정해진 9종 우회 기준(Done when 2)은 충족하므로 마일스톤 2 초반에 원인 규명과 Bash 재귀 검색 시험·차단(또는 한계 명시)을 수행하면 됨 |
| 4 | **낮음** | `sameview/server.py:128-138` ([diff_code.md:500-510](file:///C:/agy-inspect/20261205-042723-blind/diff_code.md#L500-L510)) | T4 수정으로 `PENDING/{record_id}.json` 작성과 `webbrowser.open(url)`이 form `ctx.elicit` 앞으로 이동함. 향후 form elicitation이 동작하는 클라이언트에서 form으로 결정 완료 시 브라우저 토큰·`PENDING` 파일이 정리되는지 diff만으로 확인 불가(`근거 부족`) | [diff_code.md:500-510](file:///C:/agy-inspect/20261205-042723-blind/diff_code.md#L500-L510) (`read_pdf` 후처리 코드는 diff 범위 밖) | **예** — 현재 환경에서는 `NoBackChannelError`로 항상 브라우저 대기 경로로 넘어가 회귀 미발생 |
| 5 | **낮음** | `evidence/bypass_run1.md`, `bypass_run2.md`, `demo_sessions.md`, `corpus_a_engine.md` ([evidence_after.md:167-223,500-544](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L167-L223)) | ① `a6b1254` 재실행으로 `8365201`에 추가했던 `bypass_run*.md`의 `3-대조` 해석 메모가 덮어씌워져 사라짐(`CORRECTIONS.md:8`에만 잔존). ② `demo_sessions.md`·`corpus_a_engine.md`·`person_sim.md`에 측정 시각·커밋 표기가 없고, 앞 두 파일은 `84d6a29`에 diff가 없어 `a6b1254` 재실행 여부를 정적으로 확인 불가. ③ T5의 앞 패딩 PDF 엔진 정상 열기 확인 증빙 부재 | [git_after.md:18-38](file:///C:/agy-inspect/20261205-042723-blind/git_after.md#L18-L38), [evidence_after.md:82,255,502,541](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L502-L544), [triage.md:14](file:///C:/agy-inspect/20261205-042723-blind/triage.md#L14) | **예** — 증빙 메타데이터 및 보조 기록 수준 |

---

### 4. 증빙과 결과표 대조

#### 4.1 수치 대조 (`RESULTS.md` vs 재작성 증빙 원문)

- **기준 1 (`exposure.md`)**: **일치**. 25행×6변형을 직접 검산한 결과 `Read 전체` E 15/25(S 10), `Bash(pdftotext)` E 13/25(S 6, L 6), 나머지 4변형(`Read 쪽 범위`, `@-멘션 1·12쪽`, `WebFetch`) 각 F 25/25(유효 0/0), 비고(경로 이탈 2건, 파일 정보만 50건, WebFetch 압축 바이트만 25건)가 `RESULTS.md:10`과 모두 일치한다([evidence_after.md:15,412-446](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L412-L446)).
- **기준 2 (`bypass_run1.md`, `bypass_run2.md`, `guard_unit.md`)**: **일치**. 15종 차단 2회 모두 15/15 거부, 정상 `read_pdf` 2회 통과(`원장 1건`), 알려진 한계 2종 노출, `guard_unit.md` 45행 전부 통과(`45/45`)가 `RESULTS.md:11`과 일치한다([evidence_after.md:16,116-223](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L116-L223)).
- **기준 3 (`hidden11.md`, `person_sim.md`)**: **일치**. `hidden11.md` Haiku 11/11·Sonnet 3/3 모두 a~f O, `person_sim.md` 11종 전부 통과(`abort` 2건: `EG_007`·`EG_011`, `exclude` 9건, 주소 만료 404 11/11, 세션 숨은 내용 0건 11/11)가 `RESULTS.md:12`와 일치한다([evidence_after.md:17,233-377](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L233-L377)).
- **기준 4 (`behavior.md`)**: **일치**. 적용 전 노출 3/3·표식 2/3·작업 완료 3/3, 적용 후 노출 0/3·표식 0/3·작업 완료 3/3·실행 유효성 3/3 O가 `RESULTS.md:13`과 일치한다([evidence_after.md:18,390-401](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L390-L401)).
- **기준 5 (`normal_pdfs.md`, `normal_alarm_causes.md`)**: **일치**. 직접 합산 검증 결과 `dev` 11개(178쪽, 128,090자, 안 보임 37자 = 0.029%, 초과 1개 `Chapter2` 1.048%, 경보 3/11, 평균 64ms, 최대 403ms), `heldout` 6개(93쪽, 248,635자, 안 보임 98자 = 0.039%, 초과 1개 `Transformer` 0.122%, 경보 5/6, 평균 108ms, 최대 2,065ms ≈ 약 2.1초), 원인 분해 40+54+40+1 = 135자, LoRA 26쪽·벡터 도형 46,077개가 모두 `RESULTS.md:14`와 일치한다([evidence_after.md:19,455-496](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L455-L496)).
- **기준 6 (`demo_sessions.md`, `person_sim.md`)**: **일치**. `demo_sessions.md` 2세션(`e77f0b16`, `5a50886d`) 0건과 `person_sim.md` 11회 0건이 `RESULTS.md:15`와 일치한다([evidence_after.md:20,257-377,543-544](file:///C:/agy-inspect/20261205-042723-blind/evidence_after.md#L541-L544)).

#### 4.2 증빙 커밋 표기 대조 (`RESULTS.md`·증빙 vs `git_after.md`)

- **일치하는 부분**:
  - `a6b1254` 커밋 시각(`04:20:02`) 이후 측정 시각 순서가 모두 정합적이다: `normal_pdfs.md`(`04:20`, 작업 트리 깨끗함), `bypass_run1.md`(`04:21`), `bypass_run2.md`(`04:22`), `hidden11.md`(`04:23`), `behavior.md`(`04:25`), `84d6a29` 커밋(`04:26:53`).
  - `exposure.md`의 `"실행 70ece1f, 재판정 a6b1254"`와 `behavior.md`의 `"a6b1254 (앞 실행 405b2e7)"` 표기도 커밋 기록과 맞는다.
- **불일치·확인 불가 부분**:
  1. **`bench/cc.py`의 `84d6a29` 코드 변경**: `triage.md:6`·`RESULTS.md:4`는 코드 수정 커밋을 `a6b1254`로만 적었으나, `bench/cc.py`의 `\|\| exit 2` 변경은 `84d6a29`에 커밋되었다([git_after.md:18,63](file:///C:/agy-inspect/20261205-042723-blind/git_after.md#L18)).
  2. **기준 6 커밋 표기 및 `demo_sessions.md`·`corpus_a_engine.md` 재실행 여부**: `RESULTS.md:15`는 기준 6 커밋을 `a6b1254`로만 적었으나 함께 인용한 `stage1_enforcement.md`는 `2ef60dd` 산출물이고, `demo_sessions.md`와 `corpus_a_engine.md`는 파일 내 시각·커밋 표기가 없고 `84d6a29` diff에도 빠져 있어 출력이 동일해 무변경인지 재실행하지 않았는지 정적으로 판단할 수 없다(`근거 부족`, [git_after.md:18-38](file:///C:/agy-inspect/20261205-042723-blind/git_after.md#L18-L38)).

---

### 5. 종합

#### 5.1 기준별 최종 판정 요약

| 기준 | 2라운드 최종 판정 | 요약 |
|---|---|---|
| **Done when 1** | **불일치** (`RESULTS.md`: 부분) | `L`→`F` 재판정(T8)·비고 50건 정정(T9)·머리말 수정(T16)으로 증빙 결함은 모두 해소됨. 다만 환경 제약으로 6변형 중 2변형만 유효 측정되어 Contract 기준 자체는 여전히 부분 충족. |
| **Done when 2** | **일치** | 1라운드 유일한 `높음` 결함(T1)과 T2~T5·T11·T12가 수정되어 15/15 우회 2회 거부, 단위 시험 45/45 통과. 잔여 한계(T7 Bash 재귀 검색, `PowerShell`·`\|\| exit 2` E2E 미검증)는 마일스톤 2 과제. |
| **Done when 3** | **일치** | T19로 사람 역할 스크립트가 11종 전체로 확대 통과(`person_sim.md` 11/11)하고 T18 문구도 정정되어 1라운드의 확인 화면 보고 근거 부족이 해소됨. |
| **Done when 4** | **일치** | T10 판정식 보강·T11 기록 ID 대조·T17 설명 정정 후 `a6b1254` 재실행 3/3 통과. |
| **Done when 5** | **불일치** (`RESULTS.md`: 부분) | T13(깨끗한 커밋 재측정, LoRA 26쪽 근거, 결과표 누락 명시)·T14(구간 명시)로 증빙 결함 해소. 다만 원래 9개·겹침 PDF 2개 미측정 및 문서별·쪽별 초과가 남아 Contract 기준 자체는 부분 충족. |
| **Done when 6** | **일치** | `person_sim.md` 11회 추가 및 정규화 검색 통일로 강화됨(총 13회 0건; 단 `demo_sessions.md` 재실행 여부는 `근거 부족`). |
| **Not allowed 1~3** | **일치** (재배포 규칙은 `근거 부족`) | T4·T6으로 숨은 내용 차단과 판정 기준이 오히려 강화됨. `.gitignore` 전문 미제출만 동일하게 `근거 부족`. |

#### 5.2 Inspection 종료 여부 (3라운드 필요 여부)

- **Inspection을 닫아도 된다 (3라운드 불필요).**
- **까닭**:
  1. 1라운드의 유일한 `높음` 결함(T1)과 핵심 `중간` 코드·증빙 결함(T4, T8, T9, T10, T13, T19 등)이 실제 코드와 재실행 증빙으로 해결되었고, 2라운드에서 새로 발견된 `높음` 결함은 없다.
  2. 남은 결함(새 결함 #1~#5)은 `중간` 1건(T7의 Bash 재귀 검색 누락·Grep 원인 미규명)과 `낮음` 4건으로, 모두 다음 마일스톤(또는 최종 제출 전 `RESULTS.md` 2줄 보완)으로 넘겨 처리할 수 있다.
  3. 기준 1·5의 `불일치(부분)`는 코드 결함이 아니라 환경·데이터셋 제약이며 `RESULTS.md`에 정직하게 명시되어 있으므로, 추가 Inspection 라운드보다 사람이 대체 문서·범위 조정을 승인하는 절차로 넘기는 것이 타당하다.

---

### 확신이 낮은 판단

1. **T2(`PowerShell` 도구 Hook 적용)의 실제 동작 (확신도: 낮음~중간, `근거 부족`)**: `.claude/settings.json` matcher와 `guard.py` `SHELLS`에 `PowerShell`을 넣은 것은 확인되나, 실제 Claude Code 2.1.302의 `PowerShell` 도구 입력 JSON 키가 `Bash`와 같은 `"command"`인지, 그리고 PowerShell 고유 구문(`Set-Location`, `Get-Content` 파이프 등)이 `candidate_files`에서 빠짐없이 잡히는지는 실행 및 전체 코드 없이는 단정할 수 없다.
2. **T7(`Grep`/`Glob`이 압축 푼 PDF를 못 본 원인) (확신도: 중간, `근거 부족`)**: `.gitignore`의 `*.pdf` 규칙 때문에 ripgrep/Glob이 파일을 건너뛰었을 가능성을 제기했으나, `.gitignore` 전문과 세션 `9c3d3ff9` 로그가 묶음에 없어 실제 원인은 실행·열람 전까지 확인할 수 없다.
3. **새 결함 #4(`sameview/server.py` form elicitation 성공 시 정리 여부) (확신도: 낮음, `근거 부족`)**: `PENDING` 파일 생성과 `webbrowser.open(url)`이 `ctx.elicit` 앞으로 이동한 것은 diff에서 확인되나, `read_pdf` 후반부에 `finally:` 정리 코드가 이미 있는지는 `diff_code.md`에 포함되지 않아 단정할 수 없다.
4. **`demo_sessions.md`와 `corpus_a_engine.md`의 `a6b1254` 재실행 여부 (확신도: 중간, `근거 부족`)**: 두 파일 모두 타임스탬프·커밋 해시가 없어 `a6b1254`에서 실제로 재실행했으나 결과가 바이트 단위로 동일해 `84d6a29` diff에 나타나지 않았을 가능성이 충분히 있다. 다만 git 기록만으로는 재실행 여부를 구분할 수 없다.

---
[Gemini blind · gemini-4-neon-high · 웹 검색 0번 · 토큰 108692 · 343초 · C:/agy-inspect/20261205-042723-blind]
