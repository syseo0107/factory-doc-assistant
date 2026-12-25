# 제조 현장 문서 도우미

**[체험판 열기](https://uxdbea.com/factory-doc-assistant/)** (설치 없이 브라우저에서 바로 열립니다)

체험판의 한계: 예시 질문은 저장된 Gemini 실행 결과이고, 직접 입력한 질문은 AI 없이 문서 검색만 하므로 일상어를 자주 놓칩니다.

**체험판에 API 키가 필요 없는 이유:** 체험판은 Gemini를 실시간으로 부르지 않습니다. 저장된 답변은 개발할 때 n8n에 등록한 Gemini 키로 실제 실행해 얻었습니다. 키는 이 저장소와 체험판에 들어 있지 않습니다. 직접 설치해 Gemini를 연결하려면 본인의 키가 필요합니다. ([연결 방법](docs/06_n8n_모델연결.md))

작업표준서, 설비매뉴얼, 불량대응절차서에서 **최신 개정의 조항**을 찾아 근거와 함께 답하는 도구입니다. 문서에 없으면 "등록된 문서에서 찾지 못했습니다"라고 답합니다.

> 포트폴리오용 프로젝트입니다. 고객사 늘봄오토파츠는 **가상 회사**이고 문서와 불량 이력은 **합성 데이터**입니다. 실제 고객에게 납품하거나 현장에서 쓴 적이 없습니다. AI 코딩 도구(Claude Code)로 만들었습니다.

![답변 화면](docs/images/desktop-answer.png)

## 역할과 협업 범위

| 구분 | 내용 |
| --- | --- |
| 강점 | 문제 정의, 구조 설계, AI를 활용한 프로토타이핑, 워크플로우 연결 |
| 코드 작성 | AI 코딩 도구(Claude Code)로 작성 |
| 엔지니어와 협업이 필요한 일 | 코드의 직접 수정과 디버깅, 운영에 쓰기 전 검증 |

이 저장소는 프로토타입입니다. 아래 검증 상태는 시험 환경에서 확인한 결과이며, 운영 환경 검증을 대신하지 않습니다.

## 검증 상태

2026-12-25에 실제로 실행해 확인한 결과입니다. Docker와 Gemini는 macOS(Apple Silicon)의 Docker Desktop에서, 나머지는 따로 적지 않으면 Ubuntu 24.04에서 확인했습니다.

| 항목 | 결과 |
| --- | --- |
| 백엔드 테스트 (pytest) | 69개 통과 (Docker 안에서 임시 DB로 실행) |
| CLI 채점 규칙 테스트, CLI와 화면의 타입 검사, 빌드 | 통과 |
| 평가 20문항 (오프라인 모드) | 첫 실행 17, 수정 후 18 ([결과](eval/results/latest.md)), 동의어 추가 후 20 ([결과](eval/results/synonyms-01.md)). 틀린 문항을 보고 고친 뒤의 점수라 실력으로 보면 안 됨 |
| 평가 20문항 (Gemini 연결) | 처음 18/20 ([결과](eval/results/gemini-01.md)), 동의어와 검색어 바꾸기를 넣은 뒤 19/20 ([결과](eval/results/gemini-02.md)). 모델 호출 실패 0개 |
| 일상어로 새로 쓴 문항 (오프라인 모드) | **4/16** ([1차](eval/results/holdout-02.md)), **4/16** ([2차](eval/results/holdout-03-before.md)). 답이 있는 문항을 모두 놓침 |
| 일상어로 새로 쓴 문항 (Gemini가 검색어를 바꿈) | **16/16** ([2차](eval/results/holdout-03.md)). 코드를 확정한 뒤 처음 보는 문항으로 한 번 잰 점수 |
| 백업, 복원, DB 중단 후 자동 재연결, nginx 설정 | Linux에 직접 설치한 환경에서 확인 |
| Docker 이미지 빌드와 compose 실행 | 컨테이너 3개 정상, 색인, 질문, 화면까지 확인. **Linux 서버에서는 아직 확인하지 못함** |
| n8n을 거친 Gemini 호출 | n8n 2.22.6에서 `gemini-3.8-flash`의 실제 응답과 암호 확인(틀리면 403)까지 확인 ([연결 방법](docs/06_n8n_모델연결.md)) |
| 실제 Anthropic API, vLLM, Ollama 연결 | **확인하지 못함.** 가짜 응답으로 요청 모양과 오류 처리만 테스트함 |

## 구조

```mermaid
flowchart LR
  W[화면<br>React, nginx] -->|/api/ask| A
  C[CLI<br>TypeScript] --> A[API<br>FastAPI]
  A --> R{도구 선택<br>검색어 바꾸기}
  R -->|설비 제어, 안전 판단| P[담당자 안내]
  R -->|기준, 절차| S[문서 검색<br>최신 개정만]
  R -->|수량, 건수| Q[불량 이력 집계<br>정해 둔 SQL만]
  S --> D[(PostgreSQL<br>pgvector)]
  Q --> D
  S --> M[개인정보 가리기] --> L[모델<br>Anthropic, OpenAI 호환]
  S -->|오프라인 모드| E[조항 원문 발췌]
  F[md, docx, csv] -->|ingest| D
```

## 빠른 시작

### A. Docker

```bash
cp .env.example .env            # POSTGRES_PASSWORD, ADMIN_TOKEN 채우기 (openssl rand -hex 16)
docker compose up -d --build
docker compose exec api python -m app.ingest
```

http://localhost:8080 을 엽니다. 기본 설정(`LLM_PROVIDER=offline`)은 AI 모델을 부르지 않고 문서의 조항을 그대로 보여 주므로 API 키가 필요 없습니다. AI 답변을 쓰려면 `.env`에서 모델을 연결합니다. n8n에 등록한 Gemini 키를 쓰는 방법은 [n8n 모델 연결](docs/06_n8n_모델연결.md)에 있습니다.

### B. Docker 없이 (Ubuntu 24.04)

Python 3.12 이상, Node 22, PostgreSQL 16이 필요합니다. (3.12와 3.13에서 테스트했습니다)

```bash
sudo apt install python3-venv postgresql-16 postgresql-16-pgvector
export POSTGRES_PASSWORD=$(openssl rand -hex 16)
sudo POSTGRES_PASSWORD=$POSTGRES_PASSWORD scripts/native_db.sh
export DATABASE_URL=postgresql://factory:$POSTGRES_PASSWORD@localhost:5432/factory_docs

python3 -m venv venv && . venv/bin/activate
cd backend && pip install -r requirements-dev.txt
python -m app.ingest && uvicorn app.main:app --port 8000

# 다른 터미널에서
cd web && npm ci && npm run dev      # 표시된 주소를 연다
```

### CLI

```bash
cd cli && npm ci && npm run build
node dist/index.js health
node dist/index.js ask "M10 볼트 체결 토크가 얼마야?"
ADMIN_TOKEN=... node dist/index.js ingest
node dist/index.js eval
```

### 테스트

```bash
sudo POSTGRES_PASSWORD=$POSTGRES_PASSWORD scripts/native_db.sh factory_test   # 테스트 전용 DB
export TEST_DATABASE_URL=postgresql://factory:$POSTGRES_PASSWORD@localhost:5432/factory_test
cd backend && python -m pytest
```

### 체험판

`web/demo`는 오프라인 모드의 규칙을 브라우저로 옮긴 것입니다. 서버를 부르지 않습니다. main에 올리면 [GitHub Actions](.github/workflows/pages.yml)가 백엔드의 답 371개와 대조한 뒤 배포합니다.

```bash
cd web && npm ci && npm run test:demo && npm run build:demo
```

문서나 검색 규칙을 바꾸면 `scripts/export_demo.py`와 `scripts/record_demo_parity.py`로 자료와 대조 기준을 다시 만듭니다.

## 기능별 코드 위치

| 기능 | 이 저장소에서 볼 곳 |
| --- | --- |
| API, DB, 화면, CLI, 문서 색인 | [API](backend/app/main.py), [DB 구조](backend/app/schema.sql), [화면](web/src/App.tsx), [CLI](cli/src/index.ts), [색인](backend/app/ingest.py) |
| Docker 실행, 백업과 복원, 운영 | [compose](docker-compose.yml), [Dockerfile](backend/Dockerfile), [백업](scripts/backup.sh), [복원](scripts/restore.sh), [운영안내서](docs/03_운영안내서.md) |
| 모델 호출, 도구 선택, 근거 검색, 자동 평가 | [모델 호출](backend/app/llm.py), [도구 선택](backend/app/router.py), [검색](backend/app/search.py), [근거 확인](backend/app/answer.py), [평가 자동화](cli/src/eval.ts) |
| 문제 정의, 검수, 평가 문항 | [문제정의서](docs/01_문제정의서.md), [검수표](docs/02_검수표.md), [평가 문항](eval/questions.json) |
| AI 도구와 진행한 문제 해결 기록, 폐쇄망용 구성 | [문제해결기록](docs/04_문제해결기록.md), 폐쇄망용 오프라인 모드와 [이미지 묶음 스크립트](scripts/export_images.sh) |


## 오프라인 모드가 하는 일과 못 하는 일

- 키와 네트워크 없이 동작합니다. 모델을 쓰지 않으므로 없는 말을 지어내지 않고, 찾은 조항의 문장을 그대로 옮깁니다.
- 검색은 **글자가 겹치는 정도**로 합니다. "겨울"과 "동절기"처럼 [동의어 목록](backend/app/synonyms.py)에 적은 말만 이어 줍니다. 목록에 없는 일상어로 물으면 대부분 찾지 못합니다(새 문항 24개 중 0개). 모델을 연결하면 모델이 질문을 문서 용어로 바꾼 뒤 찾으므로 이 약점이 크게 줄어듭니다.
- 여러 조항을 종합하거나 질문에 맞춰 다시 설명하지 못합니다.
- 엉뚱한 조항을 고를 수는 있으므로 화면에 항상 조항 원문을 함께 보여 줍니다.

뜻으로 찾으려면 `EMBEDDING_PROVIDER=openai`로 실제 임베딩 모델을 연결해야 합니다. 이 경우의 정확도는 아직 재지 않았습니다.

## 알려진 한계

- 로그인과 권한 구분이 없습니다. 사내망 전용이며, 인터넷에 열면 안 됩니다.
- hwp, pdf, 스캔 문서는 읽지 못합니다. docx는 제목에 Word "제목" 스타일이 있어야 합니다.
- 안전 질문을 걸러 내는 규칙은 낱말 목록이라 빠져나가는 표현이 있을 수 있습니다.
- 조항 전체를 매번 비교하므로 문서가 수천 건이면 검색 방식을 바꿔야 합니다.
- 문서와 평가 문항을 같은 쪽에서 만들었습니다. 실제 현장 질문에서는 점수가 더 낮을 수 있습니다.

## 폴더

```
backend/  FastAPI, 색인, 검색, 테스트      cli/    TypeScript CLI, 평가 실행기
web/      React 화면, 체험판, nginx 설정           data/   합성 문서 8개, 불량 이력
eval/     문항과 결과                      scripts/ DB 준비, 백업, 복원, 이미지 묶음
docs/     문제정의서, 검수표, 운영안내서, 문제해결기록, n8n 모델 연결
```

글꼴 Pretendard는 SIL Open Font License 1.1로 배포되며 npm 패키지로 설치됩니다.
