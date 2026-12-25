/** 백엔드 응답 모양. backend/app/answer.py와 맞춘다. */
export interface Citation {
  doc_no: string;
  title: string;
  revision: number;
  effective_date: string;
  clause_no: string;
  heading: string;
  old_revisions: number[];
  text: string;
}

export interface Answer {
  status: "answered" | "not_found" | "out_of_scope";
  route: "documents" | "defect_log" | "refused";
  answer: string;
  citations: Citation[];
  table: { columns: string[]; rows: (string | number)[][] } | null;
  provider: string;
  degraded: boolean;
}

export async function ask(question: string): Promise<Answer> {
  let response: Response;
  try {
    response = await fetch("/api/ask", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ question }),
      signal: AbortSignal.timeout(90_000),
    });
  } catch {
    throw new Error("서버에 연결하지 못했습니다. 네트워크를 확인한 뒤 다시 시도하세요.");
  }
  if (response.status === 409) throw new Error("문서가 아직 색인되지 않았습니다. 관리자에게 색인을 요청하세요.");
  if (response.status === 422) throw new Error("질문은 2자 이상 500자 이하로 적어 주세요.");
  if (!response.ok) throw new Error("서버에 문제가 있어 답하지 못했습니다. 잠시 뒤 다시 시도하세요.");
  return (await response.json()) as Answer;
}
