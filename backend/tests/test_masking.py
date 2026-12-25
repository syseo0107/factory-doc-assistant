import pytest

from app.masking import mask


@pytest.mark.parametrize("text, expected", [
    ("010-1234-5678로 연락", "[전화번호]로 연락"),
    ("01012345678", "[전화번호]"),
    ("+82 10-1234-5678", "[전화번호]"),
    ("사무실 031-123-4567", "사무실 [전화번호]"),
    ("900101-1234567 확인", "[주민번호] 확인"),
    ("9001011234567", "[주민번호]"),
    ("메일은 kim.b@example.co.kr입니다", "메일은 [이메일]입니다"),
])
def test_개인정보를_가린다(text, expected):
    assert mask(text) == expected


@pytest.mark.parametrize("text", ["WS-102 3.2 체결 토크 32 N·m", "2026-11-03 프레스 9개", "로트 20261103-001", "2,000시간"])
def test_현장_숫자는_그대로_둔다(text):
    assert mask(text) == text
