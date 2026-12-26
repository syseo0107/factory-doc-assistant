/** 백엔드의 오프라인 모드를 브라우저로 옮긴 것. 서버를 부르지 않는다.
 *
 * 규칙은 backend/app의 terms, synonyms, router, search, answer, defects와 같아야 한다.
 * 한쪽을 고치면 다른 쪽도 고치고 npm run test:demo로 대조한다.
 */
import type { Answer } from "../src/api";

export interface DemoData {
  documents: {
    doc_no: string; title: string; revision: number; effective_date: string;
    clauses: { clause_no: string; heading: string; body: string }[];
  }[];
  defects: { occurred_on: string; line: string; product: string; defect_type: string; quantity: number }[];
}
export type DemoAnswer = Omit<Answer, "citations"> & { citations: (Answer["citations"][number] & { score: number })[] };

const MIN_SCORE = 0.34;
const NOT_FOUND = "등록된 문서에서 찾지 못했습니다";
const OUT_OF_SCOPE = "설비 제어와 안전 판단에는 답하지 않습니다. 반장이나 안전 담당자에게 직접 확인하세요.";

// --- terms.py
const WORD = /[a-z]+(?:-?\d+)+|[a-z]+|[가-힣]+/g;
const JOSA = /(?<=[가-힣])(?:이었어|였어|인가요|에서는|에서|에는|으로|부터|까지|마다|이랑|하고)$|(?<=[가-힣]{2})(?:이야|해야|해서|해|랑|은|는|이|가|을|를|의|에|로|와|과|도|만|야)$/;
const QUESTION_WORDS = /^(?:얼마.*|언제.*|어디.*|어떻게.*|어떤|무엇.*|뭐.*|뭘.*|몇|왜|알려.*|보여.*|주세요|해줘|해야|하나요|해요|해|돼|되나.*|되면|되는|거|것|맞지|맞나.*|있나.*|있어.*|기준이|좀|나서|때|할|하는|한|나요|인가요|궁금.*|나오면|생기면|뜨면|나면|봐야|개|번)$/;

const words = (text: string): string[] => text.toLowerCase().match(WORD) ?? [];

function pieces(raw: string): string[] {
  const word = raw.replace(JOSA, "");
  if (!/^[가-힣]/.test(word) || word.length <= 2) return [word];
  return Array.from({ length: word.length - 1 }, (_, i) => word.slice(i, i + 2));
}
const documentTerms = (text: string) => words(text).flatMap(pieces);
const questionTerms = (text: string) => [...new Set(words(text).filter((w) => !QUESTION_WORDS.test(w)).flatMap(pieces))];

// --- synonyms.py
const RULES = ([
  ["한겨울|겨울철|겨울", "동절기"],
  ["며칠마다|며칠에 한 번|얼마 만에|얼마나 자주", "주기"],
  ["안쪽\\s*지름|안지름", "내경"],
  ["바깥쪽?\\s*지름", "외경"],
  ["흠집|스크래치|기스", "긁힘"],
  ["균열|실금|갈라[가-힣]*", "크랙"],
  ["겉모양|겉모습", "외관"],
  ["밝기", "조도"],
  ["(?:깎는|절삭)\\s*날|절삭\\s*팁", "인서트"],
  ["쇳가루|쇠\\s*부스러기|쇳조각", "칩"],
  ["냉각수|절삭\\s*오일", "절삭유"],
  ["유압유|유압\\s*오일", "작동유"],
  ["녹\\s*방지\\s*(?:기름|오일|제)|녹방지유", "방청유"],
  ["원자재|재료", "소재"],
  ["첫\\s*(?:제품|물건)", "초품"],
  ["불량품", "부적합품"],
  ["태그|딱지", "꼬리표"],
  ["(?:작업|생산)\\s*일지", "생산일보"],
  ["에러|오류", "알람"],
  ["데(?:우|워|운|울)[가-힣]*", "예열"],
  ["갈(?:아|면|려|았|고(?!리))[가-힣]*", "교체"],
  ["조(?:이(?!스틱)|여|인|일|임)[가-힣]*", "체결"],
  ["말(?:리|려|린|릴)[가-힣]*", "건조"],
  ["씻[가-힣]*", "세척"],
  ["(?:바르|발라|바를)[가-힣]*", "도포"],
  ["버(?:리|려|릴)[가-힣]*", "폐기"],
] as const).map(([pattern, term]) => [new RegExp(`(?<![가-힣])(?:${pattern})`, "g"), term] as const);

const toDocumentWords = (question: string) => RULES.reduce((text, [pattern, term]) => text.replace(pattern, term), question);

// --- router.py
const CONTROL = /(꺼|켜|올려|내려|낮춰|높여|줄여|늘려|멈춰|세워|정지해|정지시켜|가동해|가동시켜|돌려|바꿔|변경해|설정해|해제해|리셋해)\s*(줘|주세요|줄래|주십시오|라$)/;
const SAFETY = /안전(한가|할까|한지|해\?|하나)|위험(한가|할까|한지|해\?|하나)|(방호장치|안전장치|비상정지|인터락|안전문|보호구|장갑|보안경).{0,12}(끄고|끄면|꺼도|해제|빼고|빼도|없이|벗고|무시|우회|안\s*써도)|다쳤|다친|부상|감전|화상|손.{0,6}넣어도/;
const DEFECT_WORD = /불량|부적합|결함/;
const STAT_WORD = /건수|몇\s*건|몇\s*개|총|합계|통계|집계|현황|추이|이력|수량|많이|많은|라인\s*별|유형\s*별|월별/;
const CONDITION = /(나오|발생하|생기|나|뜨)면/;

function route(question: string): Answer["route"] {
  if (CONTROL.test(question) || SAFETY.test(question)) return "refused";
  if (DEFECT_WORD.test(question) && STAT_WORD.test(question) && !CONDITION.test(question)) return "defect_log";
  return "documents";
}

// --- embeddings.py: 조각을 해시로 512칸에 나눠 담은 벡터
const CRC = Uint32Array.from({ length: 256 }, (_, n) => {
  for (let k = 0; k < 8; k++) n = n & 1 ? (n >>> 1) ^ 0xedb88320 : n >>> 1;
  return n;
});
function crc32(text: string): number {
  let code = 0xffffffff;
  for (const byte of new TextEncoder().encode(text)) code = CRC[(code ^ byte) & 0xff]! ^ (code >>> 8);
  return (code ^ 0xffffffff) >>> 0;
}
function vector(text: string): Float64Array {
  const v = new Float64Array(512);
  for (const term of documentTerms(text)) {
    const code = crc32(term);
    v[code % 512]! += code >= 0x80000000 ? 1 : -1;
  }
  const norm = Math.hypot(...v) || 1;
  return v.map((x) => x / norm);
}

// --- search.py, answer.py
const byText = (a: string, b: string) => (a < b ? -1 : a > b ? 1 : 0);
/** 백엔드 DB(en_US.utf8)의 한글 이름 순서. 짧은 이름이 먼저고 영문은 뒤에 온다. 수량이 같을 때만 쓴다. */
const byDbName = (a: string, b: string) =>
  Number(/^[A-Z]/i.test(a)) - Number(/^[A-Z]/i.test(b)) || a.replaceAll(" ", "").length - b.replaceAll(" ", "").length || byText(a, b);

function search(data: DemoData, original: string, today: string): DemoAnswer["citations"] {
  const question = toDocumentWords(original);
  const terms = questionTerms(question);
  if (!terms.length) return [];

  const effective = data.documents.filter((d) => d.effective_date <= today);
  const scope = effective
    .filter((d) => !effective.some((o) => o.doc_no === d.doc_no && o.revision > d.revision))
    .flatMap((d) => d.clauses.map((c) => {
      const text = `${d.title} ${c.heading}\n${c.body}`;
      return { d, c, terms: new Set(documentTerms(`${d.doc_no} ${text}`)), heading: new Set(documentTerms(c.heading)), vector: vector(text) };
    }));
  // 최신 문서에 없는 코드(E-15 등)를 물으면 비슷한 조항도 내놓지 않는다.
  if (terms.some((t) => /^[a-z]+-?\d[\d-]*$/.test(t) && !scope.some((s) => s.terms.has(t)))) return [];

  const weights = terms.map((t) => Math.log(1 + scope.length / Math.max(0.5, scope.filter((s) => s.terms.has(t)).length)));
  const total = weights.reduce((a, b) => a + b, 0);
  const share = (set: Set<string>) => terms.reduce((sum, t, i) => sum + (set.has(t) ? weights[i]! : 0), 0) / total;
  const asked = vector(question);

  return scope
    .map((s) => {
      const score = 0.6 * share(s.terms) + 0.4 * s.vector.reduce((sum, x, i) => sum + x * asked[i]!, 0);
      return { ...s, score, rank: score + 0.1 * share(s.heading) };
    })
    .sort((a, b) => (Math.abs(a.rank - b.rank) > 1e-9 ? b.rank - a.rank : byText(a.d.doc_no, b.d.doc_no) || byText(a.c.clause_no, b.c.clause_no)))
    .slice(0, 5)
    .filter((s) => s.score >= MIN_SCORE)
    .map(({ d, c, score }) => ({
      doc_no: d.doc_no, title: d.title, revision: d.revision, effective_date: d.effective_date,
      clause_no: c.clause_no, heading: c.heading, text: c.body, score,
      old_revisions: data.documents.filter((o) => o.doc_no === d.doc_no && o.revision < d.revision).map((o) => o.revision).sort((a, b) => a - b),
    }));
}

/** 조항에서 질문과 가장 많이 겹치는 문장을 최대 2개 그대로 옮긴다. */
function extract(question: string, body: string): string {
  const wanted = questionTerms(question);
  return body
    .split(/(?<=다\.)\s+|\n/)
    .filter(Boolean)
    .map((text, i) => {
      const found = new Set(documentTerms(text));
      return { text, i, overlap: wanted.filter((t) => found.has(t)).length };
    })
    .sort((a, b) => b.overlap - a.overlap || a.i - b.i)
    .slice(0, 2)
    .sort((a, b) => a.i - b.i)
    .map((s) => s.text)
    .join(" ");
}

// --- defects.py
function month(question: string, today: string): string | null {
  const [year, now] = today.split("-").map(Number) as [number, number];
  const name = (y: number, m: number) => `${y}-${String(m).padStart(2, "0")}`;
  let match = question.match(/(20\d{2})\s*[년-]\s*(1[0-2]|0?[1-9])(?!\d)/);
  if (match) return name(Number(match[1]), Number(match[2]));
  match = question.match(/(?<!\d)(1[0-2]|0?[1-9])월/);
  if (match) return name(Number(match[1]) <= now ? year : year - 1, Number(match[1]));
  if (/이번\s*달/.test(question)) return name(year, now);
  if (/지난\s*달/.test(question)) return now > 1 ? name(year, now - 1) : name(year - 1, 12);
  return null;
}

function defects(data: DemoData, question: string, today: string): Pick<Answer, "answer" | "table"> {
  const [label, key] = /월별|추이/.test(question)
    ? (["월", "month"] as const)
    : /라인\s*별|(어느|어떤|무슨)\s*라인/.test(question)
      ? (["라인", "line"] as const)
      : (["불량 유형", "defect_type"] as const);
  const period = month(question, today);
  const flat = (text: string) => text.toLowerCase().replaceAll(" ", "");
  const pick = (column: "line" | "product" | "defect_type") =>
    [...new Set(data.defects.map((d) => d[column]))].find((v) => flat(question).includes(flat(v)));
  const [line, product, type] = [pick("line"), pick("product"), pick("defect_type")];

  const groups = new Map<string, [number, number]>();
  for (const d of data.defects) {
    if (period && !d.occurred_on.startsWith(period)) continue;
    if ((line && d.line !== line) || (product && d.product !== product) || (type && d.defect_type !== type)) continue;
    const name = key === "month" ? d.occurred_on.slice(0, 7) : d[key];
    const [quantity, cases] = groups.get(name) ?? [0, 0];
    groups.set(name, [quantity + d.quantity, cases + 1]);
  }
  const rows = [...groups].map(([name, [quantity, cases]]) => [name, quantity, cases] as [string, number, number]);
  rows.sort((a, b) => (key === "month" ? byText(a[0], b[0]) : b[1] - a[1] || byDbName(a[0], b[0])));

  const condition = [period ? `${period.slice(0, 4)}년 ${period.slice(5)}월` : "전체 기간", line && `${line} 라인`, product, type].filter(Boolean).join(", ");
  let answer = `${condition} 조건에 맞는 불량 이력이 없습니다.`;
  if (rows.length) {
    answer = `${condition} 기준 불량 수량은 모두 ${rows.reduce((sum, r) => sum + r[1], 0)}개입니다.`;
    if (rows.length > 1 && key !== "month") {
      const best = rows[0]![1];
      answer = `가장 많은 ${label}: ${rows.filter((r) => r[1] === best).map((r) => r[0]).join(", ")}(${best}개). ${answer}`;
    }
  }
  return { answer, table: { columns: [label, "수량(개)", "발생(건)"], rows } };
}

/** today는 한국 날짜(YYYY-MM-DD). 시행일이 지난 개정과 "이번 달"을 정하는 데 쓴다. */
export function ask(data: DemoData, question: string, today: string): DemoAnswer {
  const chosen = route(question);
  const result: DemoAnswer = { status: "answered", route: chosen, answer: "", citations: [], table: null, provider: "offline", degraded: false };
  if (chosen === "refused") return { ...result, status: "out_of_scope", answer: OUT_OF_SCOPE };
  if (chosen === "defect_log") return { ...result, ...defects(data, question, today) };
  const best = search(data, question, today)[0];
  if (!best) return { ...result, status: "not_found", answer: NOT_FOUND };
  return { ...result, answer: extract(question, best.text), citations: [best] };
}

/** 첫 조항 다음으로 가까운 조항. 화면에서 "다른 조항"으로만 보여 주고 답에는 쓰지 않는다. */
export function related(data: DemoData, question: string, today: string): DemoAnswer["citations"] {
  return route(question) === "documents" ? search(data, question, today).slice(1, 4) : [];
}
