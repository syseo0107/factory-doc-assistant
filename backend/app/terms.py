"""한국어 문장을 검색용 조각으로 바꾼다.

형태소 분석기 없이 한글 두 글자 조각(예: 체결토크 -> 체결, 결토, 토크)을 쓴다.
설치할 것이 적고 폐쇄망에서도 똑같이 동작하는 대신, 뜻이 같은 다른 낱말은 찾지 못한다.
자주 쓰는 일상어는 synonyms.py에서 문서 용어로 바꾼 뒤 이 조각으로 나눈다.
"""
import re

WORD = re.compile(r"[a-z]+(?:-?\d+)+|[a-z]+|[가-힣]+")   # ws-102, e-07, m10 은 통째로 한 조각
JOSA = re.compile(
    r"(?<=[가-힣])(?:이었어|였어|인가요|에서는|에서|에는|으로|부터|까지|마다|이랑|하고)$"
    r"|(?<=[가-힣]{2})(?:이야|해야|해서|해|랑|은|는|이|가|을|를|의|에|로|와|과|도|만|야)$"   # 두 글자 낱말이 깨지지 않게
)
# 질문에만 나오고 문서 내용과는 관계없는 말
QUESTION_WORDS = re.compile(
    r"^(?:얼마.*|언제.*|어디.*|어떻게.*|어떤|무엇.*|뭐.*|뭘.*|몇|왜|알려.*|보여.*|주세요|해줘|해야|하나요|해요|해|돼|되나.*|되면"
    r"|되는|거|것|맞지|맞나.*|있나.*|있어.*|기준이|좀|나서|때|할|하는|한|나요|인가요|궁금.*"
    r"|나오면|생기면|뜨면|나면|봐야|개|번)$"
)


def _pieces(word: str) -> list[str]:
    if not re.match(r"[가-힣]", word) or len(word) <= 2:
        return [word]
    return [word[i:i + 2] for i in range(len(word) - 1)]


def document_terms(text: str) -> list[str]:
    return [piece for word in WORD.findall(text.lower()) for piece in _pieces(JOSA.sub("", word))]


def question_terms(text: str) -> list[str]:
    """숫자는 뺀다. 질문에 옛 개정 값이 들어 있어도 해당 조항을 찾아야 하기 때문이다."""
    words = [w for w in WORD.findall(text.lower()) if not QUESTION_WORDS.match(w)]
    pieces = [piece for word in words for piece in _pieces(JOSA.sub("", word))]
    return list(dict.fromkeys(pieces))
