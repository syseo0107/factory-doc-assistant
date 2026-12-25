CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS documents (
    id             serial PRIMARY KEY,
    doc_no         text NOT NULL,
    title          text NOT NULL,
    revision       integer NOT NULL,
    effective_date date NOT NULL,
    file_name      text NOT NULL,
    UNIQUE (doc_no, revision)
);

CREATE TABLE IF NOT EXISTS clauses (
    id            serial PRIMARY KEY,
    document_id   integer NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    clause_no     text NOT NULL,
    heading       text NOT NULL,
    body          text NOT NULL,
    terms         text[] NOT NULL,   -- 키워드 검색용 조각 (문서번호, 제목, 본문)
    heading_terms text[] NOT NULL,   -- 조항 제목만의 조각
    embedding     vector NOT NULL    -- 차원은 임베딩 모델에 따라 달라지므로 고정하지 않는다
);

-- 이미 만들어진 DB를 위한 변경. CREATE TABLE IF NOT EXISTS는 기존 표에 열을 더해 주지 않는다.
ALTER TABLE clauses ADD COLUMN IF NOT EXISTS heading_terms text[] NOT NULL DEFAULT '{}';

-- 검색은 항상 이 뷰만 본다. 시행일이 지난 개정 가운데 번호가 가장 큰 것이 최신본이다.
CREATE OR REPLACE VIEW current_documents AS
SELECT DISTINCT ON (doc_no) *
FROM documents
WHERE effective_date <= (now() AT TIME ZONE 'Asia/Seoul')::date
ORDER BY doc_no, revision DESC;

CREATE TABLE IF NOT EXISTS defect_log (
    id          serial PRIMARY KEY,
    occurred_on date NOT NULL,
    line        text NOT NULL,
    product     text NOT NULL,
    defect_type text NOT NULL,
    quantity    integer NOT NULL CHECK (quantity >= 0),
    cause       text NOT NULL,
    action      text NOT NULL
);

-- 어떤 임베딩으로 색인했는지 남긴다. 설정과 다르면 검색을 막는다.
CREATE TABLE IF NOT EXISTS index_info (
    only_row    boolean PRIMARY KEY DEFAULT true CHECK (only_row),
    embedding   text NOT NULL,
    ingested_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS query_log (
    id         bigserial PRIMARY KEY,
    asked_at   timestamptz NOT NULL DEFAULT now(),
    question   text NOT NULL,      -- 개인정보를 가린 뒤 저장한다
    route      text NOT NULL,
    status     text NOT NULL,
    citations  text[] NOT NULL,
    provider   text NOT NULL,
    degraded   boolean NOT NULL,
    latency_ms integer NOT NULL
);
