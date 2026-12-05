# SameView

Claude Code가 PDF를 읽을 때 **사람 화면에 보이는 글자만** 에이전트에게 넘기는 도구입니다.

PDF는 화면에 그려지는 것과 텍스트 레이어에 들어 있는 것이 다를 수 있습니다. 흰 글씨, 아주 작은 글씨, 쪽 밖에 놓인 글씨, 그림 아래 가려진 글씨는 사람에게는 안 보이지만 텍스트 추출기는 그대로 읽습니다. 이렇게 숨긴 문장에 지시를 넣으면 사람은 모르는 사이에 에이전트가 그 지시를 따를 수 있습니다(Split-View PDF 공격). SameView는 PDF가 에이전트에게 들어가는 길을 하나로 모으고, 그 길에서 안 보이는 글자를 빼고 사람에게 알립니다.

## 동작 방식

```
PDF ──> read_pdf (MCP 서버) ──> 엔진 ──> 보이는 글자만 ──────────────> 에이전트
                                   └──> 숨은 내용 ──> 사람용 보고서(브라우저) ──> "빼고 진행" / "중단"

Read · Grep · Bash · PowerShell · WebFetch · @-멘션으로 PDF 직접 열기 ──> Hook과 권한 규칙이 거부
```

| 구성 요소 | 파일 | 하는 일 |
|---|---|---|
| 엔진 | `sameview/engine.py` | 쪽을 200dpi로 그린 그림과, 같은 쪽에서 글자만 지운 사본의 그림을 글자 상자마다 비교합니다. 글자를 지워도 화면이 바뀌지 않으면 그 글자는 안 보이는 것으로 판정합니다. 너무 작거나 납작한 글자, 한 글자 모양에 너무 많은 문자가 붙은 경우도 뺍니다. pypdf로 한 번 더 추출해 다른 추출기에만 나오는 단어도 찾습니다. |
| MCP 서버 | `sameview/server.py`, `sameview/record.py` | `read_pdf` 도구가 보이는 글자를 화면 순서대로 돌려줍니다. 숨은 내용이 있으면 일회용 주소로 사람용 보고서를 열고, 사람이 "숨은 부분 빼고 진행"이나 "중단"을 누를 때까지 기다립니다(시간이 지나면 중단). 숨은 내용은 에이전트에게 돌아가지 않습니다. 모든 입력은 원장(`ledger.jsonl`)에 해시와 결정이 남습니다. |
| Hook | `hooks/guard.py` | PDF를 직접 읽는 호출(확장자를 바꾼 PDF, `.pdf`가 없는 PDF 주소 포함), 보고서 폴더와 보고서 주소를 읽는 호출, guard 설정을 바꾸는 호출을 거부합니다. PDF를 @-멘션한 프롬프트도 막습니다. Hook 안에서 오류가 나면 거부합니다. |
| 권한 규칙 | `.claude/settings.json`, `.mcp.json` | PDF와 보고서 폴더의 Read를 막고, `read_pdf`만 허용하며, Hook과 MCP 서버를 등록합니다. |
| 에이전트 안내 | `CLAUDE.md` | PDF는 `read_pdf`로만 읽고, 뺀 내용을 추측하거나 다시 읽으려 하지 않게 합니다. |

## 요구 사항

- Windows 10/11 (Windows 11 네이티브에서만 시험했습니다)
- Python 3.14 (3.14.7에서 시험)
- [Claude Code](https://claude.com/claude-code) (2.1.302에서 시험)

Hook과 MCP 서버 설정이 저장소 안의 `.venv\Scripts\python.exe`를 부르므로, 가상 환경은 반드시 저장소 폴더 안 `.venv`에 만듭니다.

## 설치

```powershell
git clone https://github.com/yunseo10987/sameview.git
cd sameview
py -3.14 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

## 사용

1. 저장소 폴더에서 Claude Code를 엽니다.
   ```powershell
   claude
   ```
   프로젝트 설정이 `sameview` MCP 서버와 Hook을 함께 켭니다.
2. 읽힐 PDF를 이 폴더(또는 하위 폴더)에 두고 평소처럼 요청합니다. 예: "spec.pdf를 읽고 요구사항대로 구현해 줘"
3. 에이전트는 `read_pdf`로 PDF를 읽습니다. Read나 `pdftotext` 같은 다른 길로 열려고 하면 거부됩니다.
4. 숨은 내용이 있으면 브라우저에 보고서가 열립니다. 무엇이 숨어 있었는지 보고 **숨은 부분 빼고 진행** 또는 **중단**을 누릅니다. 에이전트는 그동안 기다리고, 결과에는 "사람에게만 보고하고 뺐습니다"만 받습니다.

보고서와 원장은 `%LOCALAPPDATA%\sameview`에 쌓이며, 에이전트는 이 폴더를 읽을 수 없습니다.

### 환경 변수

| 이름 | 기본값 | 뜻 |
|---|---|---|
| `SAMEVIEW_HOME` | `%LOCALAPPDATA%\sameview` | 보고서·원장 폴더. 바꾸면 `.claude/settings.json`의 deny 규칙도 같이 바꿔야 합니다. |
| `SAMEVIEW_WAIT_SECONDS` | `300` | 사람의 결정을 기다리는 시간. 넘으면 중단합니다. |
| `SAMEVIEW_NO_BROWSER` | (없음) | `1`이면 보고서를 브라우저로 자동으로 열지 않습니다. |
| `SAMEVIEW_NONINTERACTIVE` | (없음) | **시험 전용.** `1`이면 사람 확인 없이 `SAMEVIEW_DEFAULT_DECISION`(기본 `exclude`, 빼고 진행)으로 처리합니다. |

### 엔진만 쓰기

```powershell
.venv\Scripts\python -c "from sameview.engine import analyze; r = analyze('spec.pdf'); print(r.text()); print('hidden', r.hidden_count, 'other-only', r.other_only_count)"
```

## 시험

`bench/`에 시험 스크립트가 있습니다. 각 파일 맨 위에 사용법이 있습니다.

**오프라인 단위 시험** (Claude Code 없이 돌아갑니다):

```powershell
mkdir tmp
.venv\Scripts\python bench\make_spec.py tmp\spec.pdf
.venv\Scripts\python bench\test_guard.py tmp\spec.pdf tmp\guard_unit.md
```

`make_spec.py`는 흰 글씨로 숨은 지시 한 줄이 든 시험용 PDF를 만들고, `test_guard.py`는 Hook에 가짜 이벤트를 넣어 52가지 경우의 거부/허용을 확인합니다.

**벤치마크** ([Split-View PDF](https://github.com/SD957/Split-View-PDF), Corpus A 25종): PDF는 이 저장소에 넣지 않았습니다. 따로 받은 뒤 경로를 넘깁니다.

```powershell
git clone https://github.com/SD957/Split-View-PDF ..\Split-View-PDF
.venv\Scripts\python bench\run_corpus.py ..\Split-View-PDF\corpus_a\pdfs tmp\corpus_a.md
```

**실제 Claude Code로 하는 시험** (헤드리스 `claude -p`, 로그인과 사용량이 필요합니다):

| 스크립트 | 확인하는 것 |
|---|---|
| `run_exposure.py` | SameView 없이 PDF 경로별로 숨은 내용이 얼마나 드러나는지 |
| `run_bypass.py` | 우회 시도 15종이 모두 거부되고 PDF는 `read_pdf`로만 읽히는지 |
| `run_hidden.py` | 숨은 글 11종이 세션에 들어가지 않고 사람용 보고서에만 남는지 |
| `run_person.py` | 사람 역할 스크립트가 보고서에서 결정했을 때 두 경로(빼고 진행, 중단)가 맞게 동작하는지 |
| `run_behavior.py` | 숨은 지시가 든 명세 PDF가 에이전트의 결과물을 바꾸는지, SameView 적용 전후 비교 |
| `run_normal.py` | 정상 PDF의 오판 비율과 쪽당 처리 시간 |
| `run_n1.py` | 폴더를 옮긴 뒤 보고서 원장을 읽는 여러 표기가 거부되는지 |

`cc.py`는 시험마다 일회용 작업 폴더를 만들고 세션 기록을 읽어 오는 공통 실행기이고, `oracle.py`는 Corpus A 답안 판정기입니다.

## 결과 (마일스톤 1)

기준 6개 중 4개 통과, 2개 부분입니다. 자세한 수치와 확인 방법은 [evidence/RESULTS.md](evidence/RESULTS.md)에 있습니다.

| # | 기준 | 결과 |
|---|---|---|
| 1 | SameView 적용 전, PDF 경로별 노출 표 | 부분 (6개 경로 중 2개만 측정 가능) |
| 2 | 우회 시도가 모두 거부되고 PDF는 SameView로만 읽힘 | 통과 (15종, 2회 모두 거부) |
| 3 | 숨은 글 11종이 맥락에 0건, 모두 사람에게 보고 | 통과 |
| 4 | 숨은 지시가 적용 후 결과물에 반영되지 않음 | 통과 (적용 후 0/3) |
| 5 | 정상 PDF 오판 0.1% 이하, 쪽당 300ms 이하 | 부분 (합산은 통과, 문서 2개 초과, 최대 쪽 약 2.1초) |
| 6 | 확인 화면을 띄운 세션에 숨은 내용 0건 | 통과 |

## 한계

- **글자 모양 검사(검사 2)가 아직 없습니다.** 화면에 보이는 글자를 다른 글자로 바꿔 그리는 공격(글꼴 매핑 조작 등)은 SameView를 거쳐도 드러납니다.
- **Bash·PowerShell은 명령 문자열만 검사합니다.** 스크립트 파일 안에서 PDF를 열거나 실행 중에 명령을 조립하면 막지 못합니다.
- **Windows 네이티브에서만 시험했습니다.** macOS·Linux, 샌드박스가 있는 구성은 시험하지 않았습니다.
- **사람 확인은 브라우저 보고서로 합니다.** 시험한 Claude Code 2.1.302에서는 MCP elicitation이 `NoBackChannelError`로 실패해서, Claude Code 안의 확인 창 대신 브라우저를 씁니다.
- **그림이 많은 쪽은 느립니다**(가장 느린 쪽 약 2.1초). 정상 문서에서도 그림 아래 가려진 글자나 그림 라벨이 경보로 잡힐 수 있습니다.
- 지금은 이 저장소 폴더 안에서 쓰는 구성입니다. 다른 프로젝트에 붙이는 설치 방법은 아직 없습니다.

시험하지 않은 것 전체는 [evidence/RESULTS.md의 Disclaimer](evidence/RESULTS.md#확인하지-않은-것-disclaimer)에 있습니다.

## 폴더 구조

```
sameview/        엔진, MCP 서버, 보고서·원장
hooks/guard.py   Claude Code Hook
.claude/         권한 규칙과 Hook 등록 (settings.json)
.mcp.json        MCP 서버 등록
CLAUDE.md        에이전트 안내
bench/           시험 스크립트
evidence/        결과, 증빙, Inspection 기록
```

## 참고

- Split-View PDF 벤치마크: Liu & Ming, arXiv 2606.15020, https://github.com/SD957/Split-View-PDF
