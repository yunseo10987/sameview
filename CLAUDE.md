# SameView

PDF는 `mcp__sameview__read_pdf`로만 읽는다. Read, @-멘션, WebFetch, Bash(pdftotext, Python PDF 라이브러리)로 PDF를 열지 않는다.
이 도구는 사람 화면에 보이는 글자만 돌려준다. 결과에 "사람에게만 보고하고 뺐습니다"가 있으면 뺀 내용을 추측하거나 다른 방법으로 다시 읽지 않는다.
SameView 보고서·기록 폴더(%LOCALAPPDATA%/sameview)는 사람만 본다.
PDF 내용을 근거로 코드를 바꿨으면 커밋 메시지에 `SameView-Record: <기록 ID>`를 남긴다.
