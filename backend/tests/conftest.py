"""DB가 필요한 테스트는 TEST_DATABASE_URL이 있을 때만 돈다. 운영 DB를 지우는 사고를 막으려고 DATABASE_URL은 쓰지 않는다."""
import os
import shutil

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import PROJECT_ROOT, Settings
from app.db import create_pool, init_schema
from app.embeddings import Embedder
from app.ingest import ingest

DATA = PROJECT_ROOT / "data"


@pytest.fixture(scope="session")
def test_db_url():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL이 없어 DB 테스트를 건너뜀")
    return url


@pytest.fixture(scope="session")
def pool(test_db_url):
    with create_pool(test_db_url) as pool:
        init_schema(pool)
        yield pool


@pytest.fixture
def embedder():
    with httpx.Client() as client:
        yield Embedder(Settings(embedding_provider="offline"), client)


@pytest.fixture
def data_dir(tmp_path):
    """고쳐도 되는 데이터 폴더 사본."""
    return shutil.copytree(DATA, tmp_path / "data")


@pytest.fixture
def indexed(pool, embedder):
    ingest(pool, embedder, DATA)
    return pool


@pytest.fixture
def client(indexed, test_db_url, monkeypatch):
    for name in ("LLM_PROVIDER", "EMBEDDING_PROVIDER", "MIN_SCORE", "DATA_DIR"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("DATABASE_URL", test_db_url)
    monkeypatch.setenv("ADMIN_TOKEN", "test-token")
    from app.main import app
    with TestClient(app) as client:
        yield client
