"""진짜 모델은 부르지 않는다. 가짜 응답으로 요청 모양과 실패했을 때의 동작만 확인한다."""
import json
from datetime import date

import httpx
import pytest

from app.answer import ask
from app.config import Settings
from app.embeddings import Embedder
from app.llm import LLM
from app.router import choose_route


def fake_llm(replies, provider="openai"):
    """replies를 차례로 돌려주는 모델과, 받은 요청 목록."""
    sent, queue = [], list(replies)

    def handler(request):
        sent.append(request)
        reply = queue.pop(0)
        if isinstance(reply, int):
            return httpx.Response(reply)
        if provider == "anthropic":
            return httpx.Response(200, json={"content": [{"type": "thinking", "thinking": ""}, {"type": "text", "text": reply}]})
        return httpx.Response(200, json={"choices": [{"message": {"content": reply}}]})

    settings = Settings(llm_provider=provider, openai_model="local-model", anthropic_api_key="k", embedding_provider="offline")
    return LLM(settings, httpx.Client(transport=httpx.MockTransport(handler))), sent


def run(pool, llm, question):
    return ask(pool, llm.settings, Embedder(llm.settings, llm.client), llm, question, date(2026, 12, 1))


def answer_json(answer, used=(1,), found=True):
    return json.dumps({"found": found, "answer": answer, "used": list(used)}, ensure_ascii=False)


def test_모델_답변에_근거를_붙인다(indexed):
    llm, _ = fake_llm(["documents", "```json\n" + answer_json("32 N·m입니다.") + "\n```"])
    result = run(indexed, llm, "M10 볼트 체결 토크")
    assert (result["answer"], result["degraded"]) == ("32 N·m입니다.", False)
    assert result["citations"][0]["clause_no"] == "3.2"


@pytest.mark.parametrize("reply", [answer_json("35 N·m입니다."), answer_json("32 N·m입니다.", used=[]), "JSON이 아닌 답", 500])
def test_믿을_수_없는_답이나_오류면_원문을_발췌한다(indexed, reply):
    llm, _ = fake_llm(["documents", reply])
    result = run(indexed, llm, "M10 볼트 체결 토크")
    assert result["degraded"] is True and "32 N·m" in result["answer"]


def test_모델이_문서에_없다고_하면_그대로_따른다(indexed):
    llm, _ = fake_llm(["documents", answer_json("", used=[], found=False)])
    assert run(indexed, llm, "M10 볼트 체결 토크")["status"] == "not_found"


def test_모델에_보내기_전에_개인정보를_가린다(indexed):
    llm, sent = fake_llm(["documents", answer_json("", found=False)])
    run(indexed, llm, "품질관리팀 당직 연락처 010-1234-5678 맞아?")
    bodies = "".join(json.dumps(json.loads(r.content), ensure_ascii=False) for r in sent)
    assert len(sent) == 2 and "[전화번호]" in bodies
    assert "010-1234-5678" not in bodies and "010-0000-0000" not in bodies and "quality@example.com" not in bodies


def test_모델이_목록에_없는_도구를_고르면_규칙을_쓴다():
    llm, _ = fake_llm(["drop_table"])
    assert choose_route("지난달 불량 건수", llm) == ("defect_log", "지난달 불량 건수")


def test_범위_밖_질문은_모델을_부르지_않는다():
    llm, sent = fake_llm([])
    assert choose_route("프레스 꺼줘", llm)[0] == "refused" and sent == []


def test_anthropic_요청_모양():
    llm, sent = fake_llm(["documents"], provider="anthropic")
    assert llm.complete("규칙", "질문") == "documents"
    body = json.loads(sent[0].content)
    assert sent[0].headers["authorization"] == "Bearer k" and sent[0].headers["anthropic-version"]
    assert set(body) == {"model", "max_tokens", "system", "messages"}


def test_임베딩_서버에도_가린_글만_보내고_순서를_맞춘다():
    sent = []

    def handler(request):
        sent.append(json.loads(request.content))
        return httpx.Response(200, json={"data": [{"index": 1, "embedding": [2.0]}, {"index": 0, "embedding": [1.0]}]})

    settings = Settings(embedding_provider="openai", embedding_model="embed-model")
    embedder = Embedder(settings, httpx.Client(transport=httpx.MockTransport(handler)))
    assert embedder.embed(["010-1234-5678", "둘째"]) == [[1.0], [2.0]]
    assert sent[0]["input"] == ["[전화번호]", "둘째"]


def test_모델이_바꾼_검색어로_찾고_답은_원래_질문으로_만든다(indexed):
    question = "기름 걸러주는 거 언제 새 걸로 써요?"
    llm, sent = fake_llm(["documents\n유압 필터 교체 주기", answer_json("500시간 가동마다 교체합니다.")])
    result = run(indexed, llm, question)
    assert (result["citations"][0]["doc_no"], result["citations"][0]["clause_no"]) == ("EM-201", "2.2")
    first, second = (json.loads(r.content)["messages"][1]["content"] for r in sent)
    assert "유압 필터 교체" in first      # 조항 제목을 낱말 목록으로 준다
    assert question in second and "유압 필터 교체 주기" not in second


def test_검색어로_못_찾으면_원래_질문으로_다시_찾는다(indexed):
    llm, _ = fake_llm(["documents\n식당 메뉴", answer_json("32 N·m입니다.")])
    assert run(indexed, llm, "M10 볼트 체결 토크")["citations"][0]["clause_no"] == "3.2"
