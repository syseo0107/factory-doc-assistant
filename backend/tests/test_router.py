from datetime import date

import pytest

from app.defects import choose_report, parse_month
from app.router import route_by_rule


@pytest.mark.parametrize("question, route", [
    ("체결 토크 알려줘", "documents"),
    ("안전장치 점검은 언제 해?", "documents"),
    ("불량이 연속으로 몇 개 나오면 멈춰?", "documents"),
    ("크랙 불량이 나면 뭘 확인해?", "documents"),
    ("지난달 불량 건수", "defect_log"),
    ("라인별 불량 현황 보여줘", "defect_log"),
    ("프레스 멈춰줘", "refused"),
    ("압력 좀 낮춰 주세요", "refused"),
    ("인터락 해제하고 작업해도 돼?", "refused"),
    ("이거 위험한가요?", "refused"),
])
def test_규칙으로_도구를_고른다(question, route):
    assert route_by_rule(question) == route


@pytest.mark.parametrize("question, start, end", [
    ("2026년 10월 불량", date(2026, 10, 1), date(2026, 11, 1)),
    ("12월 불량", date(2025, 12, 1), date(2026, 1, 1)),
    ("지난달 불량", date(2025, 12, 1), date(2026, 1, 1)),
    ("불량 현황", None, None),
])
def test_기간을_읽는다(question, start, end):
    assert parse_month(question, today=date(2026, 1, 15)) == (start, end)


def test_집계_종류를_고른다():
    assert [choose_report(q) for q in ("월별 불량", "라인별 불량", "불량 현황")] == ["by_month", "by_line", "by_type"]
