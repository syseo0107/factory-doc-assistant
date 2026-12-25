"""불량 이력 조회.

SQL은 아래 REPORTS에 적힌 것만 실행한다. 모델이 SQL을 쓰는 일은 없고,
질문에서 뽑은 기간, 라인, 제품, 유형은 모두 파라미터로만 들어간다.
"""
import re
from datetime import date

from psycopg_pool import ConnectionPool

FILTER = """
FROM defect_log
WHERE (%(start)s::date IS NULL OR occurred_on >= %(start)s)
  AND (%(end)s::date IS NULL OR occurred_on < %(end)s)
  AND (%(line)s::text IS NULL OR line = %(line)s)
  AND (%(product)s::text IS NULL OR product = %(product)s)
  AND (%(defect_type)s::text IS NULL OR defect_type = %(defect_type)s)
"""
REPORTS = {
    "by_type": ("불량 유형", "SELECT defect_type AS name, sum(quantity)::int AS quantity, count(*)::int AS cases"
                + FILTER + "GROUP BY defect_type ORDER BY quantity DESC, name"),
    "by_line": ("라인", "SELECT line AS name, sum(quantity)::int AS quantity, count(*)::int AS cases"
                + FILTER + "GROUP BY line ORDER BY quantity DESC, name"),
    "by_month": ("월", "SELECT to_char(occurred_on, 'YYYY-MM') AS name, sum(quantity)::int AS quantity, count(*)::int AS cases"
                 + FILTER + "GROUP BY 1 ORDER BY 1"),
}


def choose_report(question: str) -> str:
    if re.search(r"월별|추이", question):
        return "by_month"
    if re.search(r"라인\s*별|(어느|어떤|무슨)\s*라인", question):
        return "by_line"
    return "by_type"


def parse_month(question: str, today: date) -> tuple[date | None, date | None]:
    """'2026년 11월', '2026-11', '11월', '이번 달', '지난달'을 기간으로 바꾼다."""
    if match := re.search(r"(20\d{2})\s*[년-]\s*(1[0-2]|0?[1-9])(?!\d)", question):
        year, month = int(match[1]), int(match[2])
    elif match := re.search(r"(?<!\d)(1[0-2]|0?[1-9])월", question):
        month = int(match[1])
        year = today.year if month <= today.month else today.year - 1   # 가장 최근에 지난 그 달
    elif re.search(r"이번\s*달", question):
        year, month = today.year, today.month
    elif re.search(r"지난\s*달", question):
        year, month = (today.year, today.month - 1) if today.month > 1 else (today.year - 1, 12)
    else:
        return None, None
    end = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return date(year, month, 1), end


def answer_defects(pool: ConnectionPool, question: str, today: date) -> dict:
    report = choose_report(question)
    label, sql = REPORTS[report]
    start, end = parse_month(question, today)
    params = {"start": start, "end": end}
    with pool.connection() as conn:
        conn.execute("SET TRANSACTION READ ONLY")
        for column in ("line", "product", "defect_type"):   # 열 이름은 코드에 고정된 값이다
            values = [r["v"] for r in conn.execute(f"SELECT DISTINCT {column} AS v FROM defect_log")]
            params[column] = next((v for v in values if v.lower().replace(" ", "") in question.lower().replace(" ", "")), None)
        rows = conn.execute(sql, params).fetchall()

    filters = [params["line"] and f"{params['line']} 라인", params["product"], params["defect_type"]]
    condition = ", ".join([f"{start:%Y년 %m월}" if start else "전체 기간", *filter(None, filters)])
    if not rows:
        text = f"{condition} 조건에 맞는 불량 이력이 없습니다."
    else:
        total = sum(r["quantity"] for r in rows)
        text = f"{condition} 기준 불량 수량은 모두 {total}개입니다."
        if len(rows) > 1 and report != "by_month":
            best = rows[0]["quantity"]
            names = ", ".join(r["name"] for r in rows if r["quantity"] == best)
            text = f"가장 많은 {label}: {names}({best}개). {text}"
    return {
        "answer": text,
        "table": {"columns": [label, "수량(개)", "발생(건)"], "rows": [[r["name"], r["quantity"], r["cases"]] for r in rows]},
    }
