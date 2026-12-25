"""문서와 불량 이력을 DB에 색인한다.

항상 전체를 다시 만들고 한 트랜잭션으로 묶는다. 파일 하나라도 잘못되면 아무것도 바꾸지 않아
기존 색인으로 계속 답할 수 있다.

실행: python -m app.ingest
"""
import csv
import sys
from pathlib import Path

import httpx
from psycopg_pool import ConnectionPool

from .config import Settings
from .db import create_pool, init_schema
from .documents import SUPPORTED, DocumentError, ParsedDocument, parse
from .embeddings import Embedder, to_pgvector
from .terms import document_terms


class IngestError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


def load_documents(folder: Path) -> tuple[list[ParsedDocument], list[str]]:
    documents, skipped, errors = [], [], []
    seen: dict[tuple[str, int], str] = {}
    for path in sorted(folder.iterdir()):
        if path.name.startswith((".", "~$")) or path.is_dir():   # ~$ 는 Word가 만드는 임시 파일
            continue
        if path.suffix.lower() not in SUPPORTED:
            skipped.append(path.name)
            continue
        try:
            document = parse(path)
        except DocumentError as error:
            errors.append(str(error))
            continue
        except Exception as error:   # 깨진 docx 등
            errors.append(f"{path.name}: 파일을 열지 못했습니다 ({type(error).__name__})")
            continue
        key = (document.doc_no, document.revision)
        if key in seen:
            errors.append(f"{path.name}: {seen[key]}와 문서번호, 개정이 같습니다")
        seen[key] = path.name
        documents.append(document)
    if not documents and not errors:
        errors.append(f"{folder}에 읽을 문서가 없습니다")
    if errors:
        raise IngestError(errors)
    return documents, skipped


def load_defects(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def ingest(pool: ConnectionPool, embedder: Embedder, data_dir: Path) -> dict:
    documents, skipped = load_documents(data_dir / "documents")
    defects = load_defects(data_dir / "defect_log.csv")

    # 외부 호출이 있을 수 있는 임베딩은 트랜잭션을 열기 전에 끝낸다.
    rows = [(d, c, f"{d.title} {c.heading}\n{c.body}") for d in documents for c in d.clauses]
    vectors = embedder.embed([text for _, _, text in rows])

    with pool.connection() as conn:   # 블록을 정상으로 나가면 커밋, 예외면 롤백
        conn.execute("DELETE FROM documents")
        conn.execute("DELETE FROM defect_log")
        ids = {}
        for d in documents:
            ids[d.doc_no, d.revision] = conn.execute(
                "INSERT INTO documents (doc_no, title, revision, effective_date, file_name)"
                " VALUES (%s, %s, %s, %s, %s) RETURNING id",
                (d.doc_no, d.title, d.revision, d.effective_date, d.file_name),
            ).fetchone()["id"]
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO clauses (document_id, clause_no, heading, body, terms, heading_terms, embedding)"
                " VALUES (%s, %s, %s, %s, %s, %s, %s::vector)",
                [
                    (ids[d.doc_no, d.revision], c.clause_no, c.heading, c.body,
                     sorted(set(document_terms(f"{d.doc_no} {text}"))), document_terms(c.heading), to_pgvector(vector))
                    for (d, c, text), vector in zip(rows, vectors)
                ],
            )
            cur.executemany(
                "INSERT INTO defect_log (occurred_on, line, product, defect_type, quantity, cause, action)"
                " VALUES (%(occurred_on)s, %(line)s, %(product)s, %(defect_type)s, %(quantity)s, %(cause)s, %(action)s)",
                defects,
            )
        conn.execute(
            "INSERT INTO index_info (embedding) VALUES (%s)"
            " ON CONFLICT (only_row) DO UPDATE SET embedding = excluded.embedding, ingested_at = now()",
            (embedder.label,),
        )
    return {"documents": len(documents), "clauses": len(rows), "defects": len(defects), "skipped": skipped}


if __name__ == "__main__":
    settings = Settings()
    with create_pool(settings.database_url) as pool, httpx.Client(timeout=settings.llm_timeout) as client:
        init_schema(pool)
        try:
            print(ingest(pool, Embedder(settings, client), settings.data_dir))
        except IngestError as error:
            sys.exit("색인하지 못했습니다. 기존 색인은 그대로입니다.\n- " + "\n- ".join(error.errors))
