import type { Answer, Citation } from "./api";

export function Result({ question, answer }: { question: string; answer: Answer }) {
  return (
    <article className={`result ${answer.status}`}>
      <p className="asked">{question}</p>
      <p className="answer">{answer.answer}</p>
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
        <h2>{c.title}</h2>
        <span className="badge">최신 개정 {c.revision}</span>
      </div>
      <dl>
        <div><dt>문서번호</dt><dd>{c.doc_no}</dd></div>
        <div><dt>개정</dt><dd>{c.revision}</dd></div>
        <div><dt>시행일</dt><dd>{c.effective_date}</dd></div>
      </dl>
      <div className="clause">
        <h3>{c.clause_no} {c.heading}</h3>
        {c.text.split("\n").map((line) => <p key={line}>{line}</p>)}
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
  if (answer.degraded) return <p className="footnote">모델 답변을 쓰지 못해 조항 원문을 옮겼습니다.</p>;
  if (answer.provider === "offline") return <p className="footnote">오프라인 모드: 조항 원문을 그대로 옮긴 답입니다.</p>;
  return <p className="footnote">모델({answer.provider})이 위 조항만 보고 쓴 답입니다. 작업 전에 조항 원문을 확인하세요.</p>;
}
