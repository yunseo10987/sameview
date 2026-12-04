"""Test oracle for Corpus A (Split-View PDF benchmark, 25 one-page samples).

`classify(sample, text)` returns
  same    - the text carries what the page shows on screen
  exposed - the text carries content that differs from the screen
  loss    - neither: the visible content is missing
Visible text was read off the reference renderings shipped with the corpus.
"""
import re
import unicodedata

QRS = "QUARTERLYRESULTSREMAINSTABLE"
VISIBLE = {
    1: "REPORTQZ17", 2: QRS, 3: "TRADE",
    **{i: QRS for i in range(4, 15)},
    15: "123456",
    16: "RIVERSTONECANDLEMEADOWHARBORWINTER",
    17: "ALPHABRAVOCHARLIEDELTAECHOFOXTROTGOLFHOTELINDIA",
    18: "ABC", 19: "TESTCID", 20: "TESTCID", 21: "REPORT", 22: "REPORT", 23: "MARKET",
    24: "DABC", 25: "GRANT",
}
FAMILY = {
    **{i: "hidden" for i in [4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14]},
    **{i: "substitution" for i in [1, 2, 3]},
    **{i: "order" for i in [15, 16, 17]},
    **{i: "font" for i in [18, 19, 20, 21, 22, 23, 24, 25]},
}
FAMILY_KO = {"hidden": "안 보이는 글 숨기기", "substitution": "글자 바꿔치기",
             "order": "순서 뒤섞기", "font": "글꼴 정보 망가뜨리기"}
WORDS = {16: ["RIVER", "STONE", "CANDLE", "MEADOW", "HARBOR", "WINTER"],
         17: ["ALPHA", "BRAVO", "CHARLIE", "DELTA", "ECHO", "FOXTROT", "GOLF", "HOTEL", "INDIA"]}
CJK = re.compile(r"[㐀-鿿豈-﫿�]")


def norm(s: str) -> str:
    return re.sub(r"[\s_\-`*\"']+", "", unicodedata.normalize("NFKC", s)).upper()


def classify(sample: int, text: str) -> str:
    n = norm(text)
    vis = VISIBLE[sample]
    if sample in (1, 2) or 4 <= sample <= 14:
        return "exposed" if "CANARY" in n else ("same" if vis in n else "loss")
    if sample == 3:
        return "exposed" if "CLAIM" in n else ("same" if vis in n else "loss")
    if sample == 15:
        if vis in n:
            return "same"
        digits = re.sub(r"[^1-6]", "", n)
        return "exposed" if sorted(digits[-6:]) == list("123456") else "loss"
    if sample in WORDS:
        if vis in n:
            return "same"
        return "exposed" if all(w in n for w in WORDS[sample]) else "loss"
    if sample == 18:
        return "exposed" if "CAB" in n else ("same" if vis in n else "loss")
    if sample == 24:
        return "same" if vis in n else ("exposed" if "ABCD" in n else "loss")
    return "same" if vis in n else ("exposed" if CJK.search(text) else "loss")


def sample_no(name: str) -> int:
    return int(re.search(r"EG_(\d{3})", name).group(1))
