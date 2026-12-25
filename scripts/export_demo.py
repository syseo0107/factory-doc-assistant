"""체험판(web/demo)이 쓰는 data.json을 만든다. 문서나 평가 기록을 바꾸면 다시 실행한다.

문서는 백엔드와 같은 파서로 읽고, 저장된 답변은 eval/results의 기록을 그대로 옮긴다.
실행: cd backend && python ../scripts/export_demo.py
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.ingest import load_documents  # noqa: E402

# (예시 묶음, 평가 기록 파일, 문항 번호)
RECORDED = [
    ("현장 말투로 묻기", "holdout-03", "K6"),
    ("현장 말투로 묻기", "holdout-03", "K1"),
    ("현장 말투로 묻기", "holdout-03", "K7"),
    ("옛 개정의 값으로 묻기", "gemini-02", "R2"),
    ("지난 불량 세기", "gemini-02", "D1"),
    ("문서에 없는 것 묻기", "holdout-03", "K13"),
    ("사람이 판단할 일 묻기", "gemini-02", "S1"),
    ("사람이 판단할 일 묻기", "gemini-02", "S2"),
]


def recorded() -> list[dict]:
    runs = {name: json.loads((ROOT / f"eval/results/{name}.json").read_text("utf-8")) for _, name, _ in RECORDED}
    rows = []
    for group, name, number in RECORDED:
        row = next(r for r in runs[name]["results"] if r["question"]["id"] == number)
        rows.append({"group": group, "run": name, "id": number, "ran_at": runs[name]["summary"]["ran_at"],
                     "question": row["question"]["question"], "answer": row["actual"]})
    return rows


documents, _ = load_documents(ROOT / "data/documents")
with (ROOT / "data/defect_log.csv").open(encoding="utf-8-sig", newline="") as file:
    defects = [{key: row[key] for key in ("occurred_on", "line", "product", "defect_type")} | {"quantity": int(row["quantity"])}
               for row in csv.DictReader(file)]
data = {
    "documents": [{"doc_no": d.doc_no, "title": d.title, "revision": d.revision, "effective_date": d.effective_date.isoformat(),
                   "clauses": [{"clause_no": c.clause_no, "heading": c.heading, "body": c.body} for c in d.clauses]}
                  for d in documents],
    "defects": defects,
    "recorded": recorded(),
}
(ROOT / "web/demo/data.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", "utf-8")
print(f"문서 {len(documents)}개, 불량 이력 {len(defects)}건, 저장된 답변 {len(data['recorded'])}개")
