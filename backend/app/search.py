"""최신 개정의 조항만 대상으로 키워드 점수와 벡터 점수를 섞어 찾는다."""
import re

from psycopg_pool import ConnectionPool

from .embeddings import Embedder, to_pgvector
from .synonyms import to_document_words
from .terms import question_terms

KEYWORD_WEIGHT = 0.6
VECTOR_WEIGHT = 0.4
HEADING_BONUS = 0.1   # "1 목적"처럼 낱말만 나열한 조항보다 제목이 맞는 조항을 앞에 둔다. 순서에만 쓴다.

# keyword_score: 질문 조각의 중요도 합 가운데 이 조항이 담고 있는 비율(0~1).
# 드문 조각일수록 중요도가 높다. 문서에 아예 없는 말이 많으면 점수가 낮아져 "없음" 판단에 쓸 수 있다.
SEARCH_SQL = """
WITH scope AS (
    SELECT c.*, d.doc_no, d.title, d.revision, d.effective_date
    FROM clauses c JOIN current_documents d ON d.id = c.document_id
),
weights AS (
    SELECT q.term,
           ln(1 + (SELECT count(*) FROM scope)
                  / greatest(0.5, (SELECT count(*) FROM scope WHERE q.term = ANY(scope.terms)))) AS weight
    FROM unnest(%(terms)s::text[]) AS q(term)
),
scored AS (
    SELECT s.*,
           (coalesce((SELECT sum(weight) FROM weights WHERE term = ANY(s.terms)), 0)
             / (SELECT sum(weight) FROM weights))::float AS keyword_score,
           (coalesce((SELECT sum(weight) FROM weights WHERE term = ANY(s.heading_terms)), 0)
             / (SELECT sum(weight) FROM weights))::float AS heading_score,
           (1 - (s.embedding <=> %(vector)s::vector))::float AS vector_score
    FROM scope s
)
SELECT doc_no, title, revision, effective_date, clause_no, heading, body, keyword_score, vector_score, heading_score,
       %(kw)s * keyword_score + %(vw)s * vector_score AS score,
       ARRAY(SELECT o.revision FROM documents o
             WHERE o.doc_no = scored.doc_no AND o.revision < scored.revision ORDER BY 1) AS old_revisions
FROM scored
ORDER BY %(kw)s * keyword_score + %(vw)s * vector_score + %(hb)s * heading_score DESC, doc_no, clause_no
LIMIT %(limit)s
"""


class IndexNotReady(Exception):
    """색인이 없거나, 지금 설정과 다른 임베딩으로 만들어졌을 때."""


def current_headings(pool: ConnectionPool) -> list[str]:
    """최신 개정의 조항 제목. 모델이 질문을 문서 용어로 바꿀 때 낱말 목록으로 쓴다."""
    with pool.connection() as conn:
        rows = conn.execute("SELECT d.title, c.heading FROM clauses c JOIN current_documents d ON d.id = c.document_id"
                            " ORDER BY d.doc_no, c.clause_no").fetchall()
    return [f"{row['title']} > {row['heading']}" for row in rows]


def search(pool: ConnectionPool, embedder: Embedder, question: str, limit: int = 5) -> list[dict]:
    question = to_document_words(question)
    terms = question_terms(question)
    with pool.connection() as conn:
        info = conn.execute("SELECT embedding FROM index_info").fetchone()
        if info is None:
            raise IndexNotReady("색인된 문서가 없습니다. 먼저 ingest를 실행하세요.")
        if info["embedding"] != embedder.label:
            raise IndexNotReady(f"색인({info['embedding']})과 설정({embedder.label})의 임베딩이 다릅니다. ingest를 다시 실행하세요.")
    if not terms:
        return []
    vector = embedder.embed([question])[0]
    with pool.connection() as conn:
        # E-15 같은 코드는 비슷한 말로 대신할 수 없다. 최신 문서에 없는 코드면 비슷한 조항도 내놓지 않는다.
        codes = [t for t in terms if re.fullmatch(r"[a-z]+-?\d[\d-]*", t)]
        known = conn.execute(
            "SELECT count(*) AS n FROM unnest(%s::text[]) AS q(code) WHERE EXISTS"
            " (SELECT 1 FROM clauses c JOIN current_documents d ON d.id = c.document_id WHERE q.code = ANY(c.terms))",
            (codes,),
        ).fetchone()["n"]
        if known < len(codes):
            return []
        params = {"terms": terms, "vector": to_pgvector(vector), "limit": limit,
                  "kw": KEYWORD_WEIGHT, "vw": VECTOR_WEIGHT, "hb": HEADING_BONUS}
        return conn.execute(SEARCH_SQL, params).fetchall()
