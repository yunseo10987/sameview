# SameView

PDF는 `mcp__sameview__read_pdf`로만 읽는다. Read, @-멘션, WebFetch, Bash(pdftotext, Python PDF 라이브러리)로 PDF를 열지 않는다.
이 도구는 사람 화면에 보이는 글자만 돌려준다. 결과에 "사람에게만 보고하고 뺐습니다"가 있으면 뺀 내용을 추측하거나 다른 방법으로 다시 읽지 않는다.
SameView 보고서·기록 폴더(%LOCALAPPDATA%/sameview)와 `sameview.trace`는 사람만 본다.
PDF를 읽은 세션에서 커밋할 때는 커밋 메시지 끝에 `SameView-Record: <기록 ID>` 줄을 넣는다. 기록 ID는 read_pdf 결과 맨 앞 `[SameView 기록 <ID>]`에 있다. PDF와 무관한 변경이면 `SameView-Record: none`을 넣는다.
커밋 메시지에 PDF 파일 이름은 쓰지 않는다. 기록 ID가 그 PDF를 가리킨다.
