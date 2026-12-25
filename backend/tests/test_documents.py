import pytest

from app.config import PROJECT_ROOT
from app.documents import DocumentError, parse

DOCS = PROJECT_ROOT / "data" / "documents"


def test_md를_조항으로_나눈다():
    doc = parse(DOCS / "WS-102_볼트체결_R1.md")
    assert (doc.doc_no, doc.revision, str(doc.effective_date)) == ("WS-102", 1, "2025-03-02")
    clause = next(c for c in doc.clauses if c.clause_no == "3.2")
    assert clause.heading == "작업 방법 > 체결 토크"
    assert "25 N·m" in clause.body
    assert "3" not in [c.clause_no for c in doc.clauses], "본문이 없는 상위 제목은 조항이 아니다"


def test_docx의_표제란과_표를_읽는다():
    doc = parse(DOCS / "QC-401_검사기준_R2.docx")
    assert (doc.doc_no, doc.revision) == ("QC-401", 2)
    clause = next(c for c in doc.clauses if c.clause_no == "2.2")
    assert "항목 내경, 기준 22.00 mm, 허용차 ±0.02 mm" in clause.body


def test_cp949_파일도_읽는다(tmp_path):
    text = "# 작업표준서: 시험\n- 문서번호: T-1\n- 개정: 1\n- 시행일: 2026-01-01\n## 1 목적\n내용이다."
    path = tmp_path / "old.md"
    path.write_bytes(text.encode("cp949"))
    assert parse(path).title == "작업표준서: 시험"


@pytest.mark.parametrize("text, message", [
    ("# 제목\n- 문서번호: T-1\n## 1 목적\n내용", "개정, 시행일"),
    ("# 제목\n- 문서번호: T-1\n- 개정: 1\n- 시행일: 2026-01-01\n본문만 있음", "조항"),
    ("# 제목\n- 문서번호: T-1\n- 개정: A\n- 시행일: 2026-01-01\n## 1 목적\n내용", "숫자"),
])
def test_형식이_틀리면_이유를_알린다(tmp_path, text, message):
    path = tmp_path / "bad.md"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(DocumentError, match=message):
        parse(path)
