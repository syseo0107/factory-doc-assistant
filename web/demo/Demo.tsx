import { type FormEvent, useEffect, useRef, useState } from "react";
import type { Answer } from "../src/api";
import { Result } from "../src/Result";
import json from "./data.json";
import { ask, type DemoData } from "./search";

const REPOSITORY = "https://github.com/syseo0107/factory-doc-assistant";

interface Recorded { group: string; run: string; id: string; ran_at: string; question: string; answer: Answer }
const data = json as unknown as DemoData & { recorded: Recorded[] };
const GROUPS = [...new Set(data.recorded.map((r) => r.group))];
const koreanDate = (date: Date) => new Intl.DateTimeFormat("sv-SE", { timeZone: "Asia/Seoul" }).format(date);

type Shown = { question: string; answer: Answer; recorded?: Recorded };

export function Demo() {
  const [question, setQuestion] = useState("");
  const [shown, setShown] = useState<Shown | null>(null);
  const input = useRef<HTMLInputElement>(null);
  const result = useRef<HTMLElement>(null);

  useEffect(() => {
    if (!shown) return;
    const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
    result.current?.scrollIntoView({ behavior: calm ? "auto" : "smooth", block: "start" });
  }, [shown]);

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    const text = question.trim();
    if (text.length < 2) {
      input.current?.focus();
      return;
    }
    input.current?.blur();
    setShown({ question: text, answer: ask(data, text, koreanDate(new Date())) });
  }

  return (
    <div className="page">
      <p className="demo-notice">
        가상 회사와 합성 문서로 만든 체험판입니다. <a href={REPOSITORY}>GitHub에서 코드 보기</a>
      </p>
      <header>
        <h1>제조 현장 문서 도우미</h1>
        <p className="lead">작업표준서, 설비매뉴얼, 불량대응절차서의 최신 개정에서 조항을 찾아 근거와 함께 답합니다.</p>
      </header>

      <main>
        <section className="recorded" id="examples" aria-labelledby="recorded-title">
          <h2 id="recorded-title">예시 질문 눌러 보기</h2>
          <p className="about">Gemini를 연결해 실제로 실행했을 때 저장한 결과를 그대로 보여 줍니다. 지금 Gemini를 부르지 않으므로 API 키가 필요 없습니다.</p>
          {GROUPS.map((group) => (
            <div className="group" key={group}>
              <h3>{group}</h3>
              <ul className="examples">
                {data.recorded.filter((r) => r.group === group).map((r) => (
                  <li key={r.id}>
                    <button
                      type="button"
                      aria-pressed={shown?.recorded === r}
                      onClick={() => setShown({ question: r.question, answer: r.answer, recorded: r })}
                    >
                      {r.question}
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </section>

        <form onSubmit={onSubmit}>
          <h2><label htmlFor="question">직접 찾아보기</label></h2>
          <p className="about" id="limits">
            AI 없이 문서 검색만 합니다. 일상어는 자주 놓쳐서, 일상어로 쓴 시험 문항은 16개 중 4개만 맞혔습니다. 문서에 쓰인 낱말로 찾아보세요.
          </p>
          <div className="ask">
            <input
              ref={input}
              id="question"
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder="예: 세척액 농도 기준"
              maxLength={500}
              autoComplete="off"
              enterKeyHint="search"
              aria-describedby="limits"
            />
            <button type="submit">찾기</button>
          </div>
          <p className="privacy">입력한 내용은 이 브라우저 안에서만 쓰고 어디에도 보내지 않습니다.</p>
        </form>

        <section ref={result} className="shown" aria-live="polite">
          {shown && (
            <>
              <Origin shown={shown} />
              <Result question={shown.question} answer={shown.answer} />
              <a className="again" href="#examples">다른 예시 질문 보기</a>
            </>
          )}
        </section>
      </main>

      <footer>문서와 값은 모두 지어낸 합성 데이터입니다. 실제 작업에 쓰지 마세요.</footer>
    </div>
  );
}

/** 답이 어디서 나왔는지. 저장된 결과라도 모델이 쓰지 않은 답은 그렇게 밝힌다. */
function Origin({ shown: { recorded, answer } }: { shown: Shown }) {
  if (!recorded) return <p className="origin"><strong>AI 없이 문서 검색</strong> 방금 이 브라우저에서 찾은 결과입니다.</p>;
  const [name, detail] =
    answer.route === "refused"
      ? ["저장된 실행 결과", "규칙이 먼저 걸러 AI에 묻지 않았습니다."]
      : answer.route === "defect_log"
        ? ["저장된 실행 결과", "도구는 Gemini가 고르고, 수치는 불량 이력 표에서 계산했습니다."]
        : answer.status === "not_found"
          ? ["저장된 실행 결과", "Gemini를 연결해 찾았지만 문서에 답이 없었습니다."]
          : ["저장된 Gemini 답변", "지금 새로 만든 답이 아닙니다."];
  return (
    <p className="origin saved">
      <strong>{name}</strong> {koreanDate(new Date(recorded.ran_at))} 실행. {detail}{" "}
      <a href={`${REPOSITORY}/blob/main/eval/results/${recorded.run}.md`}>평가 기록 {recorded.id}</a>
    </p>
  );
}
