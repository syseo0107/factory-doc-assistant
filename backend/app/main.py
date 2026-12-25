"""HTTP API."""
import logging
import secrets
import time
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated
from zoneinfo import ZoneInfo

import httpx
import psycopg
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse
from psycopg_pool import PoolTimeout
from pydantic import BaseModel, StringConstraints

from .answer import ask
from .config import Settings
from .db import create_pool, init_schema
from .embeddings import Embedder
from .ingest import IngestError, ingest
from .llm import LLM
from .masking import mask
from .search import IndexNotReady

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("factory")
KST = ZoneInfo("Asia/Seoul")


class Question(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=500)]


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = Settings()
    settings.check()
    with create_pool(settings.database_url) as pool, httpx.Client(timeout=settings.llm_timeout) as client:
        init_schema(pool)
        app.state.settings, app.state.pool = settings, pool
        app.state.embedder = Embedder(settings, client)
        app.state.llm = None if settings.llm_provider == "offline" else LLM(settings, client)
        log.info("시작: llm=%s embedding=%s", settings.llm_label, app.state.embedder.label)
        yield


app = FastAPI(title="제조 현장 문서 도우미", lifespan=lifespan)


@app.exception_handler(PoolTimeout)
@app.exception_handler(psycopg.OperationalError)
def database_down(request, error):
    log.error("DB 오류: %s", type(error).__name__)
    return JSONResponse({"detail": "데이터베이스에 연결하지 못했습니다"}, status_code=503)


@app.get("/health")
def health():
    """DB와 색인 상태. 외부 모델은 비용과 지연 때문에 호출하지 않는다."""
    state = app.state
    with state.pool.connection() as conn:
        row = conn.execute(
            "SELECT (SELECT count(*) FROM documents) AS documents, (SELECT count(*) FROM clauses) AS clauses,"
            " (SELECT embedding FROM index_info) AS index_embedding, (SELECT ingested_at FROM index_info) AS ingested_at"
        ).fetchone()
    return {"status": "ok", "index_ready": row["index_embedding"] == state.embedder.label, **row,
            "llm": state.settings.llm_label, "embedding": state.embedder.label}


@app.get("/documents")
def documents():
    with app.state.pool.connection() as conn:
        return conn.execute(
            "SELECT d.doc_no, d.title, d.revision, d.effective_date, d.file_name,"
            " EXISTS (SELECT 1 FROM current_documents c WHERE c.id = d.id) AS is_current"
            " FROM documents d ORDER BY d.doc_no, d.revision DESC"
        ).fetchall()


@app.post("/ingest")
def run_ingest(x_admin_token: Annotated[str, Header()] = ""):
    expected = app.state.settings.admin_token
    if expected and not secrets.compare_digest(x_admin_token.encode(), expected.encode()):
        raise HTTPException(401, "관리자 토큰이 필요합니다")
    try:
        return ingest(app.state.pool, app.state.embedder, app.state.settings.data_dir)
    except IngestError as error:
        raise HTTPException(422, error.errors) from error
    except httpx.HTTPError as error:
        raise HTTPException(502, "임베딩 서버를 호출하지 못했습니다") from error


@app.post("/ask")
def ask_question(body: Question):
    state, started = app.state, time.perf_counter()
    try:
        result = ask(state.pool, state.settings, state.embedder, state.llm, body.question, datetime.now(KST).date())
    except IndexNotReady as error:
        raise HTTPException(409, str(error)) from error
    except httpx.HTTPError as error:
        raise HTTPException(502, "임베딩 서버를 호출하지 못했습니다") from error
    result["latency_ms"] = round((time.perf_counter() - started) * 1000)
    save_log(body.question, result)
    return result


def save_log(question: str, result: dict) -> None:
    masked = mask(question)
    cited = [f"{c['doc_no']} R{c['revision']} {c['clause_no']}" for c in result["citations"]]
    log.info("질문=%r 도구=%s 결과=%s 근거=%s %dms", masked, result["route"], result["status"], cited, result["latency_ms"])
    with app.state.pool.connection() as conn:
        conn.execute(
            "INSERT INTO query_log (question, route, status, citations, provider, degraded, latency_ms)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (masked, result["route"], result["status"], cited, result["provider"], result["degraded"], result["latency_ms"]),
        )
