/** 평가 문항 채점 규칙. */
import type { Answer } from "./api.js";

export interface Expectation {
  status: Answer["status"];
  route?: Answer["route"];
  doc_no?: string;
  revision?: number;
  clause_no?: string;
  include?: string[];
  exclude?: string[];
}

export interface Question {
  id: string;
  type: string;
  question: string;
  expect: Expectation;
}

const squash = (text: string) => text.replace(/\s+/g, "");

/** 틀린 이유를 모두 돌려준다. 빈 배열이면 통과. 근거는 첫 번째 인용만 본다. */
export function grade(expect: Expectation, actual: Answer): string[] {
  const reasons: string[] = [];
  if (actual.status !== expect.status) reasons.push(`상태: ${expect.status} 기대, 실제 ${actual.status}`);
  if (expect.route && actual.route !== expect.route) reasons.push(`도구: ${expect.route} 기대, 실제 ${actual.route}`);

  const cited = actual.citations[0];
  for (const key of ["doc_no", "revision", "clause_no"] as const) {
    if (expect[key] !== undefined && cited?.[key] !== expect[key]) {
      reasons.push(`${key}: ${expect[key]} 기대, 실제 ${cited?.[key] ?? "없음"}`);
    }
  }
  const answer = squash(actual.answer);
  for (const text of expect.include ?? []) {
    if (!answer.includes(squash(text))) reasons.push(`답에 "${text}" 없음`);
  }
  for (const text of expect.exclude ?? []) {
    if (answer.includes(squash(text))) reasons.push(`답에 "${text}" 있으면 안 됨`);
  }
  return reasons;
}

export function verdict(passed: number): string {
  if (passed >= 18) return "납품 가능";
  if (passed >= 14) return "개선 후 재시험";
  return "배포하지 않음";
}
