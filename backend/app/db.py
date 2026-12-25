"""PostgreSQL 연결."""
from pathlib import Path

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool


def create_pool(database_url: str) -> ConnectionPool:
    return ConnectionPool(
        database_url,
        min_size=1,
        max_size=5,
        timeout=5,                               # DB가 죽으면 5초 뒤 오류를 낸다
        check=ConnectionPool.check_connection,   # DB 재시작 뒤 끊긴 연결을 걸러 낸다
        kwargs={"row_factory": dict_row, "options": "-c statement_timeout=5000"},
        open=False,
    )


def init_schema(pool: ConnectionPool) -> None:
    sql = (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8")
    with pool.connection() as conn:
        conn.execute(sql)
