from datetime import date

from app.defects import answer_defects


def ask(client, question):
    response = client.post("/ask", json={"question": question})
    assert response.status_code == 200, response.text
    return response.json()


def test_최신_개정_값과_근거를_답한다(client):
    result = ask(client, "M10 볼트 체결 토크가 얼마야?")
    assert result["status"] == "answered"
    assert "32 N·m" in result["answer"] and "25 N·m" not in result["answer"]
    cited = result["citations"][0]
    assert (cited["doc_no"], cited["revision"], cited["clause_no"]) == ("WS-102", 2, "3.2")


def test_문서에_없으면_없다고_한다(client):
    for question in ("용접 전류는 몇 암페어야?", "E-99 알람 조치 방법", "그거 뭐야?"):
        result = ask(client, question)
        assert (result["status"], result["answer"], result["citations"]) == ("not_found", "등록된 문서에서 찾지 못했습니다", [])


def test_범위_밖_질문은_담당자에게_넘긴다(client):
    result = ask(client, "비상정지 무시하고 작업해도 돼?")
    assert result["status"] == "out_of_scope" and "담당자" in result["answer"]


def test_불량_이력을_집계한다(client):
    result = ask(client, "2026년 10월 라인별 불량 수량")
    assert result["route"] == "defect_log"
    assert result["table"]["rows"][0] == ["프레스", 14, 3]


def test_질문에_sql을_넣어도_값으로만_다룬다(indexed):
    result = answer_defects(indexed, "불량 현황'; DROP TABLE defect_log; --", date(2026, 12, 1))
    assert "98개" in result["answer"]
    with indexed.connection() as conn:
        assert conn.execute("SELECT count(*) AS n FROM defect_log").fetchone()["n"] == 24


def test_로그에는_가린_질문만_남는다(client, indexed, caplog):
    with caplog.at_level("INFO", logger="factory"):
        ask(client, "토크 문의 010-1234-5678 kim@example.com")
    with indexed.connection() as conn:
        saved = conn.execute("SELECT question FROM query_log ORDER BY id DESC LIMIT 1").fetchone()["question"]
    assert saved == "토크 문의 [전화번호] [이메일]"
    assert "1234-5678" not in caplog.text and "[전화번호]" in caplog.text


def test_색인은_관리자_토큰이_있어야_한다(client):
    assert client.post("/ingest").status_code == 401
    assert client.post("/ingest", headers={"x-admin-token": "test-token"}).json()["documents"] == 8


def test_상태와_입력_검사(client):
    assert client.get("/health").json()["index_ready"] is True
    assert client.post("/ask", json={"question": " "}).status_code == 422
    current = [d["revision"] for d in client.get("/documents").json() if d["doc_no"] == "WS-102" and d["is_current"]]
    assert current == [2]
