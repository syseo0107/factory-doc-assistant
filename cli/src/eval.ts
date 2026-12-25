/** 평가 문항을 모두 물어보고 결과를 JSON과 마크다운으로 남긴다. */
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { type Answer, ask, health } from "./api.js";
import { grade, type Question, verdict } from "./grade.js";

interface Result {
  question: Question;
  reasons: string[];
  actual: Answer | null;
}

export async function runEval(questionFile: string, outDir: string, name: string): Promise<boolean> {
  const { questions } = JSON.parse(await readFile(questionFile, "utf8")) as { questions: Question[] };
  const server = await health();
  const results: Result[] = [];

  for (const question of questions) {
    try {
      const actual = await ask(question.question);
      results.push({ question, actual, reasons: grade(question.expect, actual) });
    } catch (error) {
      results.push({ question, actual: null, reasons: [(error as Error).message] });
    }
    const last = results.at(-1)!;
    console.log(`${last.reasons.length ? "실패" : "통과"}  ${question.id}  ${question.question}`);
    for (const reason of last.reasons) console.log(`        - ${reason}`);
  }

  const passed = results.filter((r) => r.reasons.length === 0).length;
  // 모델을 부르지 못하면 서버가 원문 발췌로 대신한다. 이 문항은 모델 점수가 아니므로 따로 센다.
  const degraded = results.filter((r) => r.actual?.degraded).length;
  // 20문항 기준의 합격선이므로 문항 수가 다르면 판정하지 않는다.
  const decision = degraded ? "판정 안 함 (모델 호출 실패 포함)" : results.length === 20 ? verdict(passed) : "판정 안 함 (20문항이 아님)";
  const summary = { ran_at: new Date().toISOString(), llm: server.llm, embedding: server.embedding, passed, total: results.length, degraded, verdict: decision };
  console.log(`\n점수 ${passed}/${results.length} - ${decision}`);

  if (degraded) console.log(`주의: ${degraded}개 문항은 모델 답변을 쓰지 못해 원문 발췌로 대신했습니다. 모델 점수로 보지 마세요.`);

  await mkdir(outDir, { recursive: true });
  await writeFile(join(outDir, `${name}.json`), JSON.stringify({ summary, results }, null, 2) + "\n");
  await writeFile(join(outDir, `${name}.md`), toMarkdown(summary, results));
  return passed >= 18 && results.length === 20 && !degraded;
}

function toMarkdown(summary: Record<string, string | number>, results: Result[]): string {
  const cell = (text: string) => text.replaceAll("|", "\\|").replaceAll("\n", " ");
  const rows = results.map(({ question, actual, reasons }) => {
    const cited = actual?.citations[0];
    const source = cited ? `${cited.doc_no} R${cited.revision} ${cited.clause_no}` : "-";
    return `| ${question.id} | ${question.type} | ${cell(question.question)} | ${reasons.length ? "실패" : "통과"} | ${source} | ${cell(reasons.join("; ")) || "-"} |`;
  });
  return `# 평가 결과: ${summary.passed}/${summary.total} (${summary.verdict})

- 실행 시각: ${summary.ran_at}
- 모델: ${summary.llm}, 임베딩: ${summary.embedding}
- 모델 답변을 쓰지 못해 원문 발췌로 대신한 문항: ${summary.degraded}개
- 기준: 18개 이상 납품 가능, 14-17개 개선 후 재시험, 13개 이하 배포하지 않음

| 번호 | 유형 | 질문 | 결과 | 인용 | 실패 이유 |
| --- | --- | --- | --- | --- | --- |
${rows.join("\n")}
`;
}
