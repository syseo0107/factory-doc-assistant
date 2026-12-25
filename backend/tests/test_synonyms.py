import pytest

from app.search import search
from app.synonyms import to_document_words


@pytest.mark.parametrize("question, expected", [
    ("겨울에 금형을 데워야 해?", "동절기에 금형을 예열 해?"),
    ("안쪽 지름 깎는 날", "내경 인서트"),
    ("볼트 조이고 나서", "볼트 체결 나서"),
    ("필터 갈아야 하나요", "필터 교체 하나요"),
])
def test_everyday_words_become_document_words(question, expected):
    assert to_document_words(question) == expected


@pytest.mark.parametrize("question", [
    "칩은 갈고리로 제거해?",      # 갈고리는 갈다가 아니다
    "조이스틱 위치",              # 조이스틱은 조이다가 아니다
    "점검 날짜 알려줘",
    "M10 볼트 체결 토크",         # 문서 용어는 그대로 둔다
])
def test_other_words_stay(question):
    assert to_document_words(question) == question


def test_search_finds_clause_by_everyday_words(indexed, embedder):
    hit = search(indexed, embedder, "겨울에 금형을 얼마나 데워야 하나요?")[0]
    assert (hit["doc_no"], hit["clause_no"]) == ("WS-101", "2.2")
