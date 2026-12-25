"""개인정보 가리기. 외부 모델 호출 전과 로그 저장 전에 쓴다."""
import re

# 주민등록번호를 먼저 처리한다. 전화번호 패턴이 숫자 일부를 먼저 가져가지 않게 하기 위해서다.
PATTERNS = [
    (re.compile(r"(?<!\d)\d{6}[-\s]?[1-8]\d{6}(?!\d)"), "[주민번호]"),
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", re.ASCII), "[이메일]"),
    (re.compile(r"(?<!\d)(?:\+82[-.\s]?|0)1[016789][-.\s]?\d{3,4}[-.\s]?\d{4}(?!\d)"), "[전화번호]"),
    (re.compile(r"(?<!\d)(?:\+82[-.\s]?|0)(?:2|[3-6]\d|70)[-.\s]\d{3,4}[-.\s]\d{4}(?!\d)"), "[전화번호]"),
]


def mask(text: str) -> str:
    for pattern, label in PATTERNS:
        text = pattern.sub(label, text)
    return text
