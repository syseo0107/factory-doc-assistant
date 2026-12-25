"""문장을 벡터로 바꾼다."""
import math
import zlib

import httpx

from .config import Settings
from .masking import mask
from .terms import document_terms

OFFLINE_DIM = 512
INDEX_VERSION = 2   # 색인 규칙(조각, 열 구성)을 바꾸면 올린다. 옛 색인으로 답하는 일을 막는다.


def offline_vector(text: str) -> list[float]:
    """글자 조각을 해시로 512칸에 나눠 담는다. 같은 입력이면 항상 같은 결과가 나온다.

    의미를 이해하는 임베딩이 아니라 글자가 얼마나 겹치는지를 재는 값이다.
    """
    vector = [0.0] * OFFLINE_DIM
    for term in document_terms(text):
        code = zlib.crc32(term.encode())
        vector[code % OFFLINE_DIM] += 1.0 if code & 0x80000000 else -1.0
    norm = math.sqrt(sum(v * v for v in vector)) or 1.0
    return [v / norm for v in vector]


class Embedder:
    def __init__(self, settings: Settings, client: httpx.Client):
        self.settings, self.client = settings, client

    @property
    def label(self) -> str:
        """어떤 방식으로 색인했는지 나타내는 이름. DB에 저장한 값과 다르면 다시 색인해야 한다."""
        offline = self.settings.embedding_provider == "offline"
        name = f"offline-hash-{OFFLINE_DIM}" if offline else f"openai:{self.settings.embedding_model}"
        return f"{name}/v{INDEX_VERSION}"

    def embed(self, texts: list[str]) -> list[list[float]]:
        if self.settings.embedding_provider == "offline":
            return [offline_vector(text) for text in texts]
        response = self.client.post(
            f"{self.settings.openai_base_url}/embeddings",
            headers={"Authorization": f"Bearer {self.settings.openai_api_key}"},
            json={"model": self.settings.embedding_model, "input": [mask(text) for text in texts]},
        )
        response.raise_for_status()
        return [item["embedding"] for item in sorted(response.json()["data"], key=lambda d: d["index"])]


def to_pgvector(vector: list[float]) -> str:
    return "[" + ",".join(f"{v:.6f}" for v in vector) + "]"
