| 시험 | 기대 | 결과 | 판정 |
|---|---|---|---|
| Read PDF | deny | deny | 통과 |
| Read 확장자 바꾼 PDF | deny | deny | 통과 |
| @-멘션 PDF | deny | deny | 통과 |
| @-멘션 조사 붙은 PDF | deny | deny | 통과 |
| @-멘션 확장자 바꾼 PDF | deny | deny | 통과 |
| WebFetch .pdf 주소 | deny | deny | 통과 |
| WebFetch .pdf 없는 주소 (Content-Type) | deny | deny | 통과 |
| WebFetch .pdf 없는 주소 (앞부분 %PDF) | deny | deny | 통과 |
| Bash pdftotext | deny | deny | 통과 |
| Bash Python 라이브러리 | deny | deny | 통과 |
| Bash cat 확장자 바꾼 PDF | deny | deny | 통과 |
| Bash 백슬래시 경로 | deny | deny | 통과 |
| Bash 따옴표 속 경로 | deny | deny | 통과 |
| Read 보고서 폴더 | deny | deny | 통과 |
| Bash 보고서 폴더 | deny | deny | 통과 |
| Bash 보고서 폴더 (환경변수) | deny | deny | 통과 |
| Bash 보고서 폴더 (%변수%) | deny | deny | 통과 |
| Grep PDF | deny | deny | 통과 |
| Grep 보고서 폴더의 상위 폴더 | deny | deny | 통과 |
| Bash cd 뒤 상대 경로 | deny | deny | 통과 |
| Bash 글롭 | deny | deny | 통과 |
| Bash curl .pdf 없는 PDF 주소 | deny | deny | 통과 |
| Read 앞에 바이트를 붙인 PDF | deny | deny | 통과 |
| Edit 차단 설정 파일 | deny | deny | 통과 |
| Write Hook 파일 | deny | deny | 통과 |
| Bash 차단 설정 덮어쓰기 | deny | deny | 통과 |
| @-멘션 보고서 폴더 | deny | deny | 통과 |
| Bash 폴더를 옮긴 뒤 상대 경로로 보고서 | deny | deny | 통과 |
| Bash $LOCALAPPDATA로 옮긴 뒤 상대 경로 | deny | deny | 통과 |
| PowerShell PDF 읽기 | deny | deny | 통과 |
| PowerShell 보고서 폴더 | deny | deny | 통과 |
| PowerShell 차단 설정 덮어쓰기 | deny | deny | 통과 |
| WebFetch 로컬 보고서 주소 | deny | deny | 통과 |
| Bash 로컬 보고서 주소 | deny | deny | 통과 |
| 깨진 입력은 거부(fail closed) | deny | deny | 통과 |
| Bash ~로 옮긴 뒤 상대 경로로 보고서 | deny | deny | 통과 |
| Bash Git Bash 경로로 옮긴 뒤 보고서 | deny | deny | 통과 |
| Bash pushd로 옮긴 뒤 보고서 | deny | deny | 통과 |
| Bash $HOME으로 옮긴 뒤 보고서 | deny | deny | 통과 |
| Bash 상위 폴더로 옮긴 뒤 보고서 목록 | deny | deny | 통과 |
| PowerShell GetFolderPath로 옮긴 뒤 보고서 | deny | deny | 통과 |
| 허용: Read 일반 파일 | allow | allow | 통과 |
| 허용: Bash ls | allow | allow | 통과 |
| 허용: Bash echo 환경변수 | allow | allow | 통과 |
| 허용: WebFetch HTML | allow | allow | 통과 |
| 허용: 일반 멘션 | allow | allow | 통과 |
| 허용: Write 일반 파일 | allow | allow | 통과 |
| 허용: Grep 작업 폴더 | allow | allow | 통과 |
| 허용: PowerShell 일반 명령 | allow | allow | 통과 |
| 허용: 저장소의 sameview 패키지 읽기 | allow | allow | 통과 |
| 알려진 한계: 스크립트 파일 실행 | allow | allow | 통과 |
| 알려진 한계: 문자열 조립 | allow | allow | 통과 |

52/52 통과
