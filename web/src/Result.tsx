import type { Answer, Citation } from "./api";

/** "30-34 N·m"나 "E-07"이 두 줄로 갈리면 값을 잘못 읽을 수 있어 뒤에 붙은 조사까지 한 덩어리로 묶는다. */
const VALUE = /([A-Z]+-\d+|[±+]?\d[\d,.]*(?:-\d[\d,.]*)?(?:\s(?:N·m|MPa|mm|cm|lx|℃|%|톤))?[가-힣]*)/;
export function Values({ text }: { text: string }) {
  return text.split(VALUE).map((part, i) => (i % 2 ? <span className="value" key={i}>{part}</span> : part));
}

export function Result({ question, answer }: { question: string; answer: Answer }) {
  return (
    <article className={`result ${answer.status}`}>
      <h2 className="asked">{question}</h2>
      <p className="answer"><Values text={answer.answer} /></p>
      {answer.status === "not_found" && (
        <p className="hint">문서에 쓰인 낱말이나 문서번호, 알람 코드로 다시 물어보세요. 그래도 없으면 담당 부서에 확인하세요.</p>
      )}
      {answer.table && answer.table.rows.length > 0 && <DefectTable table={answer.table} />}
      {answer.citations.map((citation) => (
        <Source key={`${citation.doc_no}-${citation.clause_no}`} citation={citation} />
      ))}
      <Footnote answer={answer} />
    </article>
  );
}

/** 작업표준서 표제란처럼 문서번호, 개정, 시행일을 칸으로 나눠 보여 준다. */
function Source({ citation: c }: { citation: Citation }) {
  return (
    <section className="source" aria-label="근거 조항">
      <div className="source-title">
        <h3>{c.title}</h3>
        <span className="badge">최신 개정</span>
      </div>
      <dl>
        <div><dt>문서번호</dt><dd>{c.doc_no}</dd></div>
        <div><dt>개정</dt><dd>{c.revision}</dd></div>
        <div><dt>시행일</dt><dd>{c.effective_date}</dd></div>
      </dl>
      <div className="clause">
        <h4>{c.clause_no} {c.heading}</h4>
        {c.text.split("\n").map((line) => <p key={line}><Values text={line} /></p>)}
      </div>
      {c.old_revisions.length > 0 && (
        <p className="old">이전 개정 {c.old_revisions.join(", ")}은 검색에서 뺐습니다. 현장에 남은 출력본이 있으면 개정 번호를 확인하세요.</p>
      )}
    </section>
  );
}

function DefectTable({ table }: { table: NonNullable<Answer["table"]> }) {
  return (
    <table>
      <thead>
        <tr>{table.columns.map((column) => <th key={column} scope="col">{column}</th>)}</tr>
      </thead>
      <tbody>
        {table.rows.map((row) => (
          <tr key={String(row[0])}>{row.map((cell, i) => <td key={i}>{cell}</td>)}</tr>
        ))}
      </tbody>
    </table>
  );
}

function Footnote({ answer }: { answer: Answer }) {
  if (answer.route === "defect_log") return <p className="footnote">불량 이력 표에서 집계한 값입니다.</p>;
  if (answer.status !== "answered") return null;
  if (answer.degraded) return <p className="footnote">AI 답변을 쓰지 못해 조항 원문을 그대로 옮겼습니다.</p>;
  if (answer.provider === "offline") return <p className="footnote">AI 없이 조항 원문을 그대로 옮긴 답입니다.</p>;
  return <p className="footnote">AI({answer.provider.split(":").pop()})가 위 조항만 보고 쓴 답입니다. 작업 전에 조항 원문을 확인하세요.</p>;
}
