import { type FormEvent, useEffect, useRef, useState } from "react";
import type { Answer } from "../src/api";
import { Result, Values } from "../src/Result";
import json from "./data.json";
import { ask, type DemoAnswer, type DemoData, related } from "./search";

const REPOSITORY = "https://github.com/syseo0107/factory-doc-assistant";

interface Recorded { group: string; run: string; id: string; ran_at: string; question: string; answer: Answer }
const data = json as unknown as DemoData & { recorded: Recorded[] };
const GROUPS = [...new Set(data.recorded.map((r) => r.group))];
const koreanDate = (date: Date) => new Intl.DateTimeFormat("sv-SE", { timeZone: "Asia/Seoul" }).format(date);

/** 예시마다 눈여겨볼 동작. 묶음 이름은 scripts/export_demo.py와 같아야 한다. */
const POINTS: Record<string, string> = {
  "현장 말투로 묻기": "평소 쓰는 말로 물어도 문서에서 답을 찾습니다.",
  "옛 개정의 값으로 묻기": "옛 기준값으로 물으면 최신 개정의 값으로 바로잡습니다.",
  "지난 불량 세기": "불량 기록을 집계해 답합니다.",
  "문서에 없는 것 묻기": "문서에 없으면 지어내지 않고 없다고 답합니다.",
  "사람이 판단할 일 묻기": "설비 조작과 안전 판단은 담당자에게 넘깁니다.",
};
const SAMPLES = ["세척액 농도 기준", "E-07 알람 조치", "외관 검사 조도", "라인별 불량 건수"];
const DOCUMENTS = [...new Map(data.documents.map((d) => [d.doc_no, d.title]))];

type Shown = { question: string; answer: Answer; recorded?: Recorded; others?: DemoAnswer["citations"] };
const open = (recorded: Recorded): Shown => ({ question: recorded.question, answer: recorded.answer, recorded });
/** 주소 끝의 #R2 같은 번호로 예시를 바로 연다. 직접 입력한 질문은 주소에 남기지 않는다. */
const fromAddress = () => open(data.recorded.find((r) => `#${r.id}` === location.hash) ?? data.recorded[0]!);

export function Demo() {
  const [mode, setMode] = useState<"examples" | "search">("examples");
  const [question, setQuestion] = useState("");
  const [error, setError] = useState("");
  const [shown, setShown] = useState<Shown>(fromAddress);
  const [asked, setAsked] = useState(0);
  const input = useRef<HTMLInputElement>(null);
  const result = useRef<HTMLElement>(null);

  useEffect(() => {
    const onBack = () => {
      setShown(fromAddress());
      setMode("examples");
    };
    addEventListener("popstate", onBack);
    return () => removeEventListener("popstate", onBack);
  }, []);

  // 답이 화면 밖에 있을 때만(휴대폰, 긴 답을 읽은 뒤) 그 자리로 옮긴다.
  useEffect(() => {
    if (!asked || !result.current) return;
    const { top } = result.current.getBoundingClientRect();
    if (top >= 0 && top < innerHeight * 0.4) return;
    const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
    result.current.focus({ preventScroll: true });
    result.current.scrollIntoView({ behavior: calm ? "auto" : "smooth", block: "start" });
  }, [asked]);

  function show(next: Shown) {
    history.pushState(null, "", next.recorded ? `#${next.recorded.id}` : location.pathname + location.search);
    setShown(next);
    setAsked((n) => n + 1);
  }

  function find(text: string) {
    if (text.length < 2) {
      setError("두 글자 이상 적어 주세요.");
      input.current?.focus();
      return;
    }
    setError("");
    input.current?.blur(); // 휴대폰에서 자판을 내려 답이 보이게 한다
    const today = koreanDate(new Date());
    show({ question: text, answer: ask(data, text, today), others: related(data, text, today) });
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    find(question.trim());
  }

  const at = shown.recorded ? data.recorded.indexOf(shown.recorded) : -1;
  const next = data.recorded[(at + 1) % data.recorded.length]!;

  return (
    <div className="page">
      <header>
        <h1 id="top" tabIndex={-1}>제조 현장 문서 도우미</h1>
        <p className="lead">평소 쓰는 말로 물으면 공장 문서에서 답과 근거 조항을 찾아 줍니다.</p>
        <p className="demo-notice">
          가상 회사와 가상 문서로 만든 체험판이며, 실제 공장에서 쓴 적은 없습니다. <a href={REPOSITORY}>GitHub에서 코드 보기</a>
        </p>
      </header>

      <main>
        <div className="ways" id="questions">
          <fieldset className="switch">
            <legend className="sr-only">질문하는 방법</legend>
            <label><input type="radio" name="mode" checked={mode === "examples"} onChange={() => setMode("examples")} /><span>예시 질문</span></label>
            <label><input type="radio" name="mode" checked={mode === "search"} onChange={() => setMode("search")} /><span>직접 찾기</span></label>
          </fieldset>

          {mode === "examples" ? (
            <section aria-label="예시 질문">
              <p className="about">누르면 Gemini로 실행해 저장해 둔 답이 나옵니다.</p>
              {GROUPS.map((group) => (
                <div className="group" key={group}>
                  <h2>{group}</h2>
                  <ul>
                    {data.recorded.filter((r) => r.group === group).map((r) => (
                      <li key={r.id}>
                        <button className="bubble" type="button" aria-pressed={shown.recorded === r} onClick={() => show(open(r))}>{r.question}</button>
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </section>
          ) : (
            <section aria-label="직접 찾기">
              <form onSubmit={onSubmit} noValidate>
                <label htmlFor="question">문서에 쓰인 낱말로 찾아보세요</label>
                <div className="ask">
                  <input
                    ref={input}
                    id="question"
                    value={question}
                    onChange={(event) => {
                      setQuestion(event.target.value);
                      setError("");
                    }}
                    placeholder="예: 체결 토크"
                    maxLength={500}
                    autoComplete="off"
                    enterKeyHint="search"
                    aria-invalid={error !== ""}
                    aria-describedby="question-error limits"
                  />
                  <button type="submit">찾기</button>
                </div>
                <p className="field-error" id="question-error" role="alert">{error}</p>
              </form>
              <ul className="samples" aria-label="찾아볼 낱말">
                {SAMPLES.map((sample) => (
                  <li key={sample}>
                    <button
                      type="button"
                      onClick={() => {
                        setQuestion(sample);
                        find(sample);
                      }}
                    >
                      {sample}
                    </button>
                  </li>
                ))}
              </ul>
              <p className="about" id="limits">
                여기서는 AI 없이 문서 검색만 합니다. 평소 말로 쓴 시험 질문은 16개 중 4개만 맞혔습니다. 입력한 내용은 이 브라우저 밖으로 보내지 않습니다.
              </p>
              <details>
                <summary>찾을 수 있는 문서 {DOCUMENTS.length}종</summary>
                <ul>{DOCUMENTS.map(([no, title]) => <li key={no}>{title} <span>{no}</span></li>)}</ul>
              </details>
            </section>
          )}
        </div>

        <section ref={result} className="shown" tabIndex={-1} aria-label="답변">
          <p className="sr-only" role="status">{asked > 0 && `${shown.question} 답변: ${shown.answer.answer}`}</p>
          <Point shown={shown} />
          <Result question={shown.question} answer={shown.answer} />
          {shown.others && shown.others.length > 0 && <Others key={asked} clauses={shown.others} />}
          {shown.recorded && <Origin recorded={shown.recorded} />}
          <div className="onward">
            <p id="next-label">{shown.recorded ? "다음 예시" : "AI가 답한 예시"}</p>
            <button className="bubble" id="next" type="button" aria-labelledby="next-label next" onClick={() => { setMode("examples"); show(open(next)); }}>
              {next.question}
            </button>
            <a href="#questions" onClick={(event) => {
              event.preventDefault();
              document.getElementById("questions")?.scrollIntoView();
            }}>질문 고르는 곳으로</a>
          </div>
        </section>
      </main>

      <footer>문서와 값은 모두 지어낸 것입니다. 실제 작업에 쓰지 마세요.</footer>
      <ToTop />
    </div>
  );
}

/** 조금 내려가면 오른쪽 아래에 나타나는 버튼. 누르면 맨 위로 간다. */
function ToTop() {
  const [visible, setVisible] = useState(false);
  useEffect(() => {
    const onScroll = () => setVisible(scrollY > 200);
    onScroll();
    addEventListener("scroll", onScroll, { passive: true });
    return () => removeEventListener("scroll", onScroll);
  }, []);
  if (!visible) return null;
  return (
    <button
      className="to-top"
      type="button"
      aria-label="맨 위로"
      onClick={() => {
        const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
        document.getElementById("top")?.focus({ preventScroll: true });
        scrollTo({ top: 0, behavior: calm ? "auto" : "smooth" });
      }}
    >
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M12 19V5M5 12l7-7 7 7" /></svg>
    </button>
  );
}

/** 답을 읽기 전에 알아야 할 한 줄: 예시는 볼 점, 직접 찾기는 틀릴 수 있다는 안내. */
function Point({ shown: { recorded, answer } }: { shown: Shown }) {
  if (recorded) return <p className="point">{POINTS[recorded.group]}</p>;
  if (answer.citations.length > 0) return <p className="point">낱말이 가장 많이 겹친 조항입니다. 질문과 맞는 내용인지 확인하세요.</p>;
  return <p className="point">AI 없이 이 브라우저에서 찾은 결과입니다.</p>;
}

function Others({ clauses }: { clauses: DemoAnswer["citations"] }) {
  return (
    <details className="others">
      <summary>찾던 내용이 아니면 다른 조항 {clauses.length}개 보기</summary>
      <ul>
        {clauses.map((c) => (
          <li key={`${c.doc_no}-${c.clause_no}`}>
            <strong>{c.clause_no} {c.heading}</strong>
            <span>{c.title} ({c.doc_no}, 개정 {c.revision})</span>
            <p><Values text={c.text} /></p>
          </li>
        ))}
      </ul>
    </details>
  );
}

/** 저장된 답이 어디서 나왔는지. 모델이 쓰지 않은 답은 그렇게 밝힌다. */
function Origin({ recorded }: { recorded: Recorded }) {
  const { answer } = recorded;
  const detail =
    answer.route === "refused"
      ? "규칙이 먼저 걸러 AI에 묻지 않았습니다."
      : answer.route === "defect_log"
        ? "집계 기능은 Gemini가 고르고, 수치는 프로그램이 계산했습니다."
        : answer.status === "not_found"
          ? "Gemini를 연결해 찾았지만 문서에 답이 없었습니다."
          : "지금 새로 만든 답이 아닙니다.";
  return (
    <p className="origin">
      {koreanDate(new Date(recorded.ran_at))}에 실행해 저장한 결과입니다. {detail}{" "}
      <a href={`${REPOSITORY}/blob/main/eval/results/${recorded.run}.md`}>평가 기록 {recorded.id}</a>
    </p>
  );
}
