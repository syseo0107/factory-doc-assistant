import assert from "node:assert/strict";
import { test } from "node:test";
import type { Answer } from "./api.js";
import { grade, verdict } from "./grade.js";

const answer: Answer = {
  status: "answered", route: "documents", answer: "체결 토크는 32 N·m이다.", table: null,
  provider: "offline", degraded: false, latency_ms: 1,
  citations: [{ doc_no: "WS-102", title: "", revision: 2, effective_date: "2026-09-01", clause_no: "3.2",
    heading: "", old_revisions: [1], text: "", score: 1 }],
};

test("모두 맞으면 이유가 없다", () => {
  assert.deepEqual(grade({ status: "answered", doc_no: "WS-102", revision: 2, clause_no: "3.2", include: ["32 N"] }, answer), []);
});

test("이전 개정을 인용하거나 옛 값을 말하면 틀린다", () => {
  const old = { ...answer, answer: "25 N·m이다.", citations: [{ ...answer.citations[0]!, revision: 1 }] };
  assert.equal(grade({ status: "answered", revision: 2, include: ["32"], exclude: ["25 N"] }, old).length, 3);
});

test("인용이 없으면 틀린다", () => {
  assert.equal(grade({ status: "answered", doc_no: "WS-102" }, { ...answer, citations: [] }).length, 1);
});

test("판정 경계", () => {
  assert.deepEqual([18, 17, 14, 13].map(verdict), ["납품 가능", "개선 후 재시험", "개선 후 재시험", "배포하지 않음"]);
});
