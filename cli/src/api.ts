/** 백엔드 API 호출. 응답 모양은 backend/app/answer.py와 맞춘다. */

export interface Citation {
  doc_no: string;
  title: string;
  revision: number;
  effective_date: string;
  clause_no: string;
  heading: string;
  old_revisions: number[];
  text: string;
  score: number;
}

export interface Answer {
  status: "answered" | "not_found" | "out_of_scope";
  route: "documents" | "defect_log" | "refused";
  answer: string;
  citations: Citation[];
  table: { columns: string[]; rows: (string | number)[][] } | null;
  provider: string;
  degraded: boolean;
  latency_ms: number;
}

export interface Health {
  status: string;
  index_ready: boolean;
  documents: number;
  clauses: number;
  index_embedding: string | null;
  ingested_at: string | null;
  llm: string;
  embedding: string;
}

export interface DocumentRow {
  doc_no: string;
  title: string;
  revision: number;
  effective_date: string;
  file_name: string;
  is_current: boolean;
}

export interface IngestResult {
  documents: number;
  clauses: number;
  defects: number;
  skipped: string[];
}

const BASE_URL = process.env.API_URL ?? "http://localhost:8000";

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(BASE_URL + path, { ...init, signal: AbortSignal.timeout(120_000) });
  } catch {
    throw new Error(`API에 연결하지 못했습니다: ${BASE_URL}`);
  }
  const text = await response.text();
  if (!response.ok) throw new Error(`API 오류 ${response.status}: ${text}`);
  return JSON.parse(text) as T;
}

export const health = () => request<Health>("/health");
export const documents = () => request<DocumentRow[]>("/documents");
export const ingest = () =>
  request<IngestResult>("/ingest", {
    method: "POST",
    headers: { "x-admin-token": process.env.ADMIN_TOKEN ?? "" },
  });
export const ask = (question: string) =>
  request<Answer>("/ask", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ question }),
  });
