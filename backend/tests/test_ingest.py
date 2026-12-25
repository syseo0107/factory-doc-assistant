import pytest

from app.ingest import IngestError, ingest
from app.search import IndexNotReady, search

FUTURE = """# 작업표준서: 볼트 체결
- 문서번호: WS-102
- 개정: 3
- 시행일: 2999-01-01
## 1 체결 토크
M10 볼트의 체결 토크는 99 N·m이다.
"""


def count(pool, table):
    with pool.connection() as conn:
        return conn.execute(f"SELECT count(*) AS n FROM {table}").fetchone()["n"]


def test_전체를_색인하고_다시_해도_늘지_않는다(pool, embedder, data_dir):
    first = ingest(pool, embedder, data_dir)
    second = ingest(pool, embedder, data_dir)
    assert first == second
    assert (first["documents"], first["defects"]) == (8, 24)
    assert count(pool, "clauses") == first["clauses"]


def test_검색에는_최신_개정만_나온다(indexed, embedder):
    hits = search(indexed, embedder, "M10 볼트 체결 토크", limit=50)
    revisions = {h["revision"] for h in hits if h["doc_no"] == "WS-102"}
    assert revisions == {2}
    assert hits[0]["clause_no"] == "3.2" and hits[0]["old_revisions"] == [1]


def test_시행일이_안_된_개정은_아직_쓰지_않는다(pool, embedder, data_dir):
    (data_dir / "documents" / "WS-102_R3.md").write_text(FUTURE, encoding="utf-8")
    ingest(pool, embedder, data_dir)
    hits = search(pool, embedder, "M10 볼트 체결 토크", limit=50)
    assert {h["revision"] for h in hits if h["doc_no"] == "WS-102"} == {2}


def test_파일_하나가_잘못되면_기존_색인을_지킨다(indexed, embedder, data_dir):
    before = count(indexed, "clauses")
    (data_dir / "documents" / "broken.docx").write_bytes(b"not a docx")
    with pytest.raises(IngestError, match="broken.docx"):
        ingest(indexed, embedder, data_dir)
    assert count(indexed, "clauses") == before


def test_같은_문서번호와_개정이_둘이면_거절한다(pool, embedder, data_dir):
    folder = data_dir / "documents"
    (folder / "copy.md").write_bytes((folder / "WS-101_프레스성형_R3.md").read_bytes())
    with pytest.raises(IngestError, match="문서번호, 개정이 같습니다"):
        ingest(pool, embedder, data_dir)


def test_임시파일과_모르는_형식은_건너뛴다(pool, embedder, data_dir):
    (data_dir / "documents" / "~$WS-102.docx").write_bytes(b"lock")
    (data_dir / "documents" / "scan.hwp").write_bytes(b"hwp")
    assert ingest(pool, embedder, data_dir)["skipped"] == ["scan.hwp"]


def test_다른_임베딩으로_만든_색인은_쓰지_않는다(indexed, embedder):
    with indexed.connection() as conn:
        conn.execute("UPDATE index_info SET embedding = 'other'")
    with pytest.raises(IndexNotReady):
        search(indexed, embedder, "볼트 토크")
