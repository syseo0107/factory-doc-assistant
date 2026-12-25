import { type FormEvent, useRef, useState } from "react";
import { type Answer, ask } from "./api";
import { Result } from "./Result";

const EXAMPLES = ["M10 볼트 체결 토크가 얼마야?", "유압프레스 E-07 알람 조치", "11월에 가장 많이 나온 불량 유형"];

export function App() {
  const [question, setQuestion] = useState("");
  const [asked, setAsked] = useState("");
  const [answer, setAnswer] = useState<Answer | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const input = useRef<HTMLInputElement>(null);

  async function submit(text: string) {
    const trimmed = text.trim();
    if (loading) return;
    if (trimmed.length < 2) {
      input.current?.focus();
      return;
    }
    setAsked(trimmed);
    setAnswer(null);
    setError("");
    setLoading(true);
    try {
      setAnswer(await ask(trimmed));
    } catch (reason) {
      setError((reason as Error).message);
    } finally {
      setLoading(false);
    }
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    input.current?.blur(); // 휴대폰에서 자판을 내려 답이 보이게 한다
    void submit(question);
  }

  return (
    <div className="page">
      <header>
        <p className="site">늘봄오토파츠 (가상 회사, 시연용)</p>
        <h1>제조 현장 문서 도우미</h1>
        <p className="lead">작업표준서, 설비매뉴얼, 불량대응절차서의 최신 개정에서 조항을 찾아 줍니다.</p>
      </header>

      <main>
        <form onSubmit={onSubmit}>
          <label htmlFor="question">무엇을 찾으세요?</label>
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
            />
            <button type="submit" disabled={loading}>찾기</button>
          </div>
        </form>

        <ul className="examples" aria-label="질문 예시">
          {EXAMPLES.map((example) => (
            <li key={example}>
              <button
                type="button"
                disabled={loading}
                onClick={() => {
                  setQuestion(example);
                  void submit(example);
                }}
              >
                {example}
              </button>
            </li>
          ))}
        </ul>

        <section aria-live="polite" aria-busy={loading}>
          {loading && <p className="notice">문서를 찾는 중입니다.</p>}
          {error && <p className="notice error">{error}</p>}
          {answer && <Result question={asked} answer={answer} />}
        </section>
      </main>

      <footer>문서와 값은 모두 지어낸 합성 데이터입니다. 실제 작업에 쓰지 마세요.</footer>
    </div>
  );
}
