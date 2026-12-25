"""체험판 검색이 백엔드와 같은 답을 내는지 견줄 기준을 만든다.

오프라인 모드로 실행 중인 백엔드에 질문을 보내고 답을 web/demo/parity.json에 적는다.
검색 규칙이나 문서를 바꾸면 다시 실행한다. 비교는 web에서 npm run test:demo로 한다.
실행: python scripts/record_demo_parity.py http://localhost:8080/api
"""
import json
import re
import sys
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
API = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"


def call(path: str, body: dict | None = None) -> dict:
    data = json.dumps(body).encode() if body else None
    with urllib.request.urlopen(urllib.request.Request(API + path, data, {"content-type": "application/json"})) as response:
        return json.load(response)


def questions() -> list[str]:
    found = []
    for path in sorted((ROOT / "eval").glob("*questions.json")):
        file = json.loads(path.read_text("utf-8"))   # 개발용 문항만 found, not_found로 나뉘어 있다
        found += [q if isinstance(q, str) else q["question"] for key in ("questions", "found", "not_found") for q in file.get(key, [])]
    demo = json.loads((ROOT / "web/demo/data.json").read_text("utf-8"))
    for d in demo["documents"]:   # 옛 개정의 조항도 넣어 최신 개정으로 이어지는지 본다
        for c in d["clauses"]:
            leaf = c["heading"].split(" > ")[-1]
            found += [f"{leaf} 알려줘", f"{d['title'].split(': ')[-1]} {leaf}", f"{d['doc_no']} {leaf} 기준이 뭐야?",
                      re.split(r"(?<=다\.)\s+|\n", c["body"])[0][:200]]
    names = {key: sorted({row[key] for row in demo["defects"]}) for key in ("line", "product", "defect_type")}
    for period in ("", "9월", "2026년 10월", "이번 달", "지난달", "2025-12", "1월"):
        found += [f"{period} 불량 {kind}".strip() for kind in ("현황", "라인별 수량", "월별 추이")]
        found += [f"{period} {name} 불량 몇 개야?".strip() for values in names.values() for name in values]
    return list(dict.fromkeys(q for q in found if len(q) >= 2))


if __name__ == "__main__":
    if (llm := call("/health")["llm"]) != "offline":
        sys.exit(f"오프라인 모드에서만 기준을 만듭니다 (지금 {llm})")
    today = datetime.now(ZoneInfo("Asia/Seoul")).date().isoformat()
    cases = []
    for question in questions():
        a = call("/ask", {"question": question})
        cases.append({"question": question, "status": a["status"], "route": a["route"], "answer": a["answer"], "table": a["table"],
                      "citations": [[c["doc_no"], c["revision"], c["clause_no"], c["old_revisions"], c["score"]] for c in a["citations"]]})
    lines = ",\n".join(json.dumps(case, ensure_ascii=False) for case in cases)
    (ROOT / "web/demo/parity.json").write_text(f'{{"today": "{today}", "cases": [\n{lines}\n]}}\n', "utf-8")
    print(f"{len(cases)}개 질문")
