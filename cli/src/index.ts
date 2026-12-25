#!/usr/bin/env node
import { parseArgs } from "node:util";
import { type Answer, ask, documents, health, ingest } from "./api.js";
import { runEval } from "./eval.js";

const HELP = `제조 현장 문서 도우미 CLI

사용법: node dist/index.js <명령>
  health                 서버, DB, 색인 상태
  ingest                 data 폴더의 문서와 불량 이력을 다시 색인
  docs                   등록 문서와 최신 개정 여부
  ask "질문"             질문하기 (--json 이면 원본 응답 출력)
  eval                   평가 실행 (--file 문항, --out 결과 폴더, --name 결과 파일 이름)

환경변수: API_URL (기본 http://localhost:8000), ADMIN_TOKEN`;

function printAnswer(result: Answer): void {
  console.log(result.answer);
  if (result.table) console.table(result.table.rows.map((row) => Object.fromEntries(result.table!.columns.map((c, i) => [c, row[i]]))));
  for (const c of result.citations) {
    console.log(`\n근거: ${c.doc_no} ${c.title} / 개정 ${c.revision} (시행 ${c.effective_date}) / ${c.clause_no} ${c.heading}`);
    if (c.old_revisions.length) console.log(`      이전 개정 ${c.old_revisions.join(", ")}은 검색에서 제외됨`);
    console.log(c.text.split("\n").map((line) => `  | ${line}`).join("\n"));
  }
  if (result.degraded) console.log("\n주의: 모델 답변을 쓰지 못해 조항 원문을 발췌했습니다.");
}

async function main(): Promise<void> {
  const { positionals, values } = parseArgs({
    allowPositionals: true,
    options: {
      json: { type: "boolean", default: false },
      help: { type: "boolean", short: "h", default: false },
      file: { type: "string", default: "../eval/questions.json" },
      out: { type: "string", default: "../eval/results" },
      name: { type: "string", default: "latest" },
    },
  });
  const [command, ...rest] = positionals;
  if (values.help || !command) return console.log(HELP);

  switch (command) {
    case "health": {
      const state = await health();
      console.log(state);
      if (!state.index_ready) process.exitCode = 1;
      return;
    }
    case "ingest":
      return console.log(await ingest());
    case "docs":
      return console.table(await documents());
    case "ask": {
      const question = rest.join(" ");
      if (!question) throw new Error('질문을 적어 주세요. 예: ask "M10 볼트 토크 얼마야?"');
      const result = await ask(question);
      return values.json ? console.log(JSON.stringify(result, null, 2)) : printAnswer(result);
    }
    case "eval":
      if (!(await runEval(values.file, values.out, values.name))) process.exitCode = 1;
      return;
    default:
      throw new Error(`모르는 명령입니다: ${command}\n\n${HELP}`);
  }
}

main().catch((error: Error) => {
  console.error(error.message);
  process.exitCode = 2;
});
