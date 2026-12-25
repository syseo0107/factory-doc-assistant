/** 체험판 검색을 백엔드가 낸 답(parity.json)과 대조하고, 저장된 답변이 평가 기록과 같은지 본다. */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { ask, type DemoAnswer, type DemoData } from "./search.ts";

const read = (path: string) => JSON.parse(readFileSync(new URL(path, import.meta.url), "utf8"));
const data = read("./data.json") as DemoData & { recorded: { run: string; id: string; question: string; answer: unknown }[] };
type Cite = [string, number, string, number[], number];
type Case = Pick<DemoAnswer, "status" | "route" | "answer" | "table"> & { question: string; citations: Cite[] };
const parity = read("./parity.json") as { today: string; cases: Case[] };

test(`백엔드와 같은 답 (${parity.cases.length}개 질문)`, () => {
  const wrong: string[] = [];
  for (const { question, citations, ...expected } of parity.cases) {
    const { status, route, answer, table, citations: found } = ask(data, question, parity.today);
    try {
      assert.deepEqual({ status, route, answer, table }, expected);
      assert.deepEqual(found.map((c) => [c.doc_no, c.revision, c.clause_no, c.old_revisions]), citations.map((c) => c.slice(0, 4)));
      found.forEach((c, i) => assert.ok(Math.abs(c.score - citations[i]![4]) < 0.001, `점수 ${c.score} / ${citations[i]![4]}`));
    } catch (error) {
      wrong.push(`${question}\n    ${(error as Error).message.replaceAll("\n", "\n    ")}`);
    }
  }
  assert.equal(wrong.length, 0, `다른 답 ${wrong.length}개\n${wrong.slice(0, 5).join("\n")}`);
});

test("저장된 답변이 평가 기록과 같음", () => {
  for (const { run, id, question, answer } of data.recorded) {
    const row = read(`../../eval/results/${run}.json`).results.find((r: { question: { id: string } }) => r.question.id === id);
    assert.equal(question, row.question.question);
    assert.deepEqual(answer, row.actual);
  }
});
