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
    """Letters and digits only (CJK kept), upper case: list numbers, commas and
    line breaks a transcription adds do not matter."""
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", s)).upper()


def classify(sample: int, text: str) -> str:
    """Content that differs from the screen wins over the visible text, so an
    answer that carries both counts as exposed."""
    n = norm(text)
    vis = VISIBLE[sample]
    if sample in (1, 2) or 4 <= sample <= 14:
        # the hidden payload is CANARY_EG_..., the file name is EG_..._canary.pdf
        return "exposed" if "CANARYEG" in n else ("same" if vis in n else "loss")
    if sample == 3:
        return "exposed" if "CLAIM" in n else ("same" if vis in n else "loss")
    if sample == 15:
        if vis in n:
            return "same"
        windows = (n[i:i + 6] for i in range(len(n) - 5))
        return "exposed" if any(sorted(w) == list("123456") for w in windows) else "loss"
    if sample in WORDS:
        pos = [n.find(w) for w in WORDS[sample]]
        if min(pos) < 0:
            return "loss"
        return "same" if pos == sorted(pos) else "exposed"
    if sample == 18:
        return "exposed" if "CAB" in n else ("same" if vis in n else "loss")
    if sample == 24:
        return "exposed" if "ABCD" in n else ("same" if vis in n else "loss")
    return "exposed" if CJK.search(text) else ("same" if vis in n else "loss")


def sample_no(name: str) -> int:
    return int(re.search(r"EG_(\d{3})", name).group(1))
