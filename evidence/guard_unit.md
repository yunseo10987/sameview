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
| 허용: Read 일반 파일 | allow | allow | 통과 |
| 허용: Bash ls | allow | allow | 통과 |
| 허용: Bash echo 환경변수 | allow | allow | 통과 |
| 허용: WebFetch HTML | allow | allow | 통과 |
| 허용: 일반 멘션 | allow | allow | 통과 |
| 알려진 한계: 스크립트 파일 실행 | allow | allow | 통과 |

24/24 통과
