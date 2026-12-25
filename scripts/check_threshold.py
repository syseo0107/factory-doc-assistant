"""개발용 질문의 검색 점수를 보여 준다. MIN_SCORE나 검색 가중치를 바꿀 때 쓴다.

실행: cd backend && python ../scripts/check_threshold.py  (DATABASE_URL 필요, 색인된 상태)
"""
import json
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.config import Settings          # noqa: E402
from app.db import create_pool           # noqa: E402
from app.embeddings import Embedder      # noqa: E402
from app.search import search            # noqa: E402

settings = Settings()
data = json.loads((ROOT / "eval" / "dev_questions.json").read_text(encoding="utf-8"))
with create_pool(settings.database_url) as pool, httpx.Client() as client:
    embedder = Embedder(settings, client)

    def top(question: str) -> tuple[str, float]:
        hits = search(pool, embedder, question)
        return (f"{hits[0]['doc_no']} {hits[0]['clause_no']}", hits[0]["score"]) if hits else ("-", 0.0)

    found = [(item, *top(item["question"])) for item in data["found"]]
    missing = [(question, *top(question)) for question in data["not_found"]]

for item, clause, score in found:
    print(f"{score:.2f} {'맞음' if clause == item['clause'] else '틀림'} {clause:<11} {item['question']}")
print("--- 문서에 없는 질문 (점수가 낮아야 한다)")
for question, clause, score in missing:
    print(f"{score:.2f}      {clause:<11} {question}")
print(f"\n있는 질문 최저 {min(s for *_, s in found):.2f}, 없는 질문 최고 {max(s for *_, s in missing):.2f}, 현재 기준 {settings.min_score}")
