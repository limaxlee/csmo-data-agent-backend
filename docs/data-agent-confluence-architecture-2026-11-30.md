# 데이터 에이전트 - 아키텍처

## 1. 목적

- 데이터 Feature Hub 구축을 통한 데이터 정제 고도화
- 자연어 기반으로 데이터 분석 기능 제공: 검사 현황 및 배포 모델 조회, 데이터셋 현황 조회, 학습 데이터 선별, 유사 데이터 탐색, data drift 분석
- 위 기능을 chat 형태의 서비스로 제공 (세션 관리, artifact 업로드/다운로드, 대화 이력 관리)
- DICE SSO 기반 사용자 인증 및 관리자 승인 방식의 접근 제어 제공

## 2. 전체 아키텍처

### 2.1 구조도

```mermaid
flowchart TD
    User["사용자 (Browser)"] --> GW["DICE Gateway<br/>dice.gtrai.sec.samsung.net"]
    GW -->|"/auth/..."| WA["DICE web-auth<br/>SSO login, service JWT 발급"]
    GW -->|"/data-agent"| FE["Data Agent Frontend<br/>Next.js"]
    FE -->|"REST + Bearer service JWT"| BE

    subgraph BE["Data Agent Backend (FastAPI)"]
        Root["root_orchestrator"] --> MongoA["mongodb_scanner"]
        Root --> MilvusA["milvus_scanner"]
        Title["title_agent"]
    end

    BE --> LLM["LLM Serving API<br/>Gauss Portal"]
    BE --> PG[("PostgreSQL<br/>세션, run lock, 사용자")]
    BE --> OS[("Object Storage (S3)<br/>artifact")]

    MongoA -->|"MCP (Streamable HTTP)"| MMCP["MongoDB MCP Server"]
    MilvusA -->|"MCP (Streamable HTTP)"| VMCP["Milvus MCP Server"]

    MMCP --> Mongo[("MongoDB<br/>모델 metadata, 검사 결과 요약,<br/>검사 통계, 데이터셋")]
    VMCP --> Milvus[("Milvus<br/>feature vector")]
    VMCP --> FAPI["VFM Feature Extractor API<br/>DINOv3 ViT"]
    VMCP --> OS

    Pipe["Feature Vector 추출 Pipeline<br/>Data Service, batch"] --> FAPI
    Pipe --> Milvus
    Mongo -.->|"inspection document"| Pipe
    OS -.->|"검사 이미지"| Pipe
```

### 2.2 Component별 역할

| Type | Component | 역할 | 기술 |
|---|---|---|---|
| FE | Data Agent Frontend | Chat UI, 세션 sidebar, admin page, Backend 호출 proxy | Next.js 16, React 19, TypeScript, Tailwind CSS |
| BE | Data Agent Backend | REST API, 인증 (service JWT 검증), 사용자/관리자 관리, 세션 lifecycle, agent 실행, artifact 처리 | FastAPI + Uvicorn, Python 3.13 |
| Agents | root_orchestrator | 사용자 의도 해석, specialist agent로 routing, 최종 답변 생성 | Google ADK |
| | mongodb_scanner | 배포 모델 metadata, 일별 검사 결과 요약, 데이터셋 현황 조회, data drift 분석 | Google ADK + MCPToolset |
| | milvus_scanner | 수집 데이터 현황 조회, 유사도 검색, coreset sampling | Google ADK + MCPToolset |
| | title_agent (기존 system_agent) | 대화 제목 생성 | Google ADK |
| MCP Servers | MongoDB MCP Server | mongodb_scanner에 MongoDB tool 제공 | external 서비스, Streamable HTTP |
| | Milvus MCP Server | milvus_scanner에 Milvus tool 제공 | external 서비스, Streamable HTTP |
| Session Services | PostgreSQL DB | Agent 세션 / 이벤트 / state 영속화, 세션 run lock, 사용자 계정 / 관리자 / 접속 이력 | Google ADK, asyncpg |
| | Object Storage | 사용자가 업로드한 이미지 artifact, sampling 결과 zip 파일 | Google ADK, S3, aiobotocore |
| Auth | DICE web-auth | SSO login, service JWT 발급 | DICE 공통 서비스 (external) |
| Feature Extractor | VFM Feature Extractor API | 이미지 1장의 feature vector 추출 | FastAPI + DINOv3 ViT |
| | Feature Vector 추출 Pipeline | 검사 document를 읽어 이미지별 feature vector를 추출하고 Milvus에 저장 | Python batch (Data Service) |
| Data Service | 검사 통계 집계 | 검사 결과를 기간 단위로 사전 집계하여 `inspectionStatistics` collection에 저장 (data drift 분석의 입력) | Python batch (Data Service) |

### 2.3 Backend API Endpoint

| 구분 | Method | Path | 설명 | 권한 |
|---|---|---|---|---|
| Health | GET | `/health` | 서버 / PostgreSQL / Object Storage 상태 확인 | - |
| Logs | GET | `/logs` | 서버 로그 zip 다운로드 | 관리자 |
| Auth | GET | `/auth/me` | 현재 사용자 정보 및 승인 여부 조회, 접속 이력 기록 | login 사용자 |
| Session | POST / GET | `/apps/users/{user_id}/sessions` | 세션 생성 / 목록 조회 | 본인 |
| | GET / DELETE | `/apps/users/{user_id}/sessions/{session_id}` | 세션 상세 조회 / 삭제 | 본인 |
| | GET | `.../sessions/{session_id}/artifact` | Artifact 다운로드 | 본인 |
| | GET | `.../sessions/{session_id}/run-state` | Run 진행 여부 (`idle` / `running`) 조회 | 본인 |
| | POST / PATCH | `.../sessions/{session_id}/title` | 세션 제목 생성 / 변경 | 본인 |
| | POST | `.../sessions/{session_id}/run` | 사용자 prompt (+ 이미지 1장)로 agent 실행 | 본인 |
| Admin | GET | `/admin/users` | 사용자 목록 조회 (filter, paging) | 관리자 |
| | PATCH | `/admin/users/{user_id}` | 사용자 활성화 / 비활성화 | 관리자 |
| | GET | `/admin/users/{user_id}/access-log`, `/admin/access-log` | 사용자별 / 전체 접속 이력 조회 | 관리자 |
| | GET | `/admin/sessions` | 전체 사용자의 세션 목록 조회 | 관리자 |
| | GET / PUT / DELETE | `/admin/admins`, `/admin/admins/{user_id}` | 관리자 목록 조회 / 추가 / 삭제 | 관리자 |

## 3. Agents

- Central Data Agent가 User의 자연어 요청을 해석하고 전체 workflow를 orchestration하는 역할을 한다
- 역할별 책임을 명확히 분리하기 위해 modular multi-agent 구조 사용
  - root_orchestrator: specialist agent 관리, task delegation 및 전체 workflow 관리 담당
  - Specialist agents: 각 agent가 단일 도메인 담당
    - mongodb_scanner (MongoDB Agent): 법인에 배포된 모델 정보 조회 (모델 이름/버전/task/배포 날짜 등 metadata 정보), 일별 검사 결과 요약 조회, 데이터셋 현황 조회, data drift 분석
    - milvus_scanner (Milvus Agent): 유사도 검색 등 feature vector에 관련된 operation 수행

### 3.1 root_orchestrator

- Orchestrator는 데이터에 직접 접근하지 않는다
- 담당하는 부분은 아래와 같다
  - routing
  - 모델 identity 확정
  - 최종 답변 formatting
- Specialist agent는 AgentTool로 연결되어 있어 delegation이 일반 tool call로 수행된다
- 현재 시간이 instruction 앞에 자동으로 추가되므로 "지난주", "이번 달" 등 relative 기간을 agent가 직접 계산한다

Routing table은 아래와 같다

| 사용자 질문 유형 | Delegate 대상 |
|---|---|
| 어떤 모델이 배포되었는지, 모델 버전/task/법인/공정/날짜 | mongodb_scanner |
| 검사 현황/결과: class별 데이터 수, NG rate, confidence, inference time, 성능 추이 | mongodb_scanner |
| 데이터셋 현황: dataset family 및 version별 데이터 수, 라벨 분포, finalize/사용 여부 | mongodb_scanner |
| Data drift: 입력 데이터 또는 모델 출력 분포의 변화 여부, 변화 시점 (change point), 기간 간 비교 | mongodb_scanner |
| 수집 데이터 내용: 전체 데이터 수, 라벨 분포, 유사 이미지 검색, coreset sampling | milvus_scanner |

Model Identity Contract (모든 milvus_scanner delegation 및 drift 분석 이전 필수)

- milvus_scanner는 모델 단위로 데이터를 관리하므로 저장된 정확한 identity가 필요하다: modelName, modelVersion, process
- Drift 분석도 모델을 이름과 버전으로 exact match하므로 동일하게 적용된다 (modelName, modelVersion만 필수)
- 절차
  - 대화 내에 이미 확정된 identity가 있으면 그대로 재사용한다
  - 없으면 mongodb_scanner로 조회하여 정확히 하나의 저장 레코드로 확정한다
  - 후보가 여러 개이면 목록을 제시하고 사용자에게 선택을 요청한다
  - 모델을 추측하지 않으며, 이미지 파일명으로부터 유추하지 않는다

Dataset Routing Contract (모든 데이터셋 조회 이전 필수)

- 데이터셋은 name + version으로 식별된다
- name과 version을 모두 알면 해당 version의 dataset을 조회한다
- version을 모르면 dataset family를 조회하여 version 목록을 제시하고 사용자에게 선택을 요청한다

Workflow은 아래와 같다

| ID | Workflow | 경로 | 제약 |
|---|---|---|---|
| W1 | 검사 현황 조회 | mongodb_scanner | time window 최대 2주 |
| W2 | 성능 추이 / 비교 | mongodb_scanner × N, 판정은 orchestrator가 계산 | 쿼리당 time window 최대 2주 |
| W3 | 배포 모델 목록 | mongodb_scanner | |
| W4 | 수집 데이터 현황 | 모델 identity 확정 → milvus_scanner | time 제약 없음 (모델이 수집한 전체 데이터) |
| W5 | 유사도 검색 | 모델 identity 확정 → milvus_scanner | 이미지는 자동 첨부됨, 결과 기본 5건 / 최대 10건 |
| W6 | Coreset sampling | 모델 identity 확정 → milvus_scanner | 라벨별 sample 수 사전 확인 |
| W7 | 데이터셋 현황 조회 | mongodb_scanner (Dataset Routing Contract) | |
| W8 | Drift detection | 모델 identity 확정 → mongodb_scanner, 최종 판정은 orchestrator가 수행 | window 합계 최대 35일, 기간 미지정 시 최근 30일, cls/det만 지원 |

응답 규칙은 아래와 같다

- DB, tool, collection, field 이름 등 내부 동작을 언급하지 않는다
- 모든 목록은 테이블로 제시한다
- 데이터 link는 tool이 반환한 link ID를 그대로 사용한다 (실제 URL로의 치환은 Backend가 수행, 5장 참조)
- 조회 결과가 없는 것도 유효한 답변이다: 사용자가 지정한 기간/filter를 임의로 넓혀서 재조회하지 않는다

### 3.2 mongodb_scanner

네 가지 질문 유형만 담당한다:

- A. 어떤 검사 모델이 존재/배포되어 있는가 (metadata: 이름, 버전, task, 법인, 공정, mode, 날짜)
- B. 해당 모델들이 생성한 일별 검사 결과 요약 (class별 데이터 수, confidence 통계, inference time 통계)
- C. 데이터셋 catalog: dataset family (한 데이터셋의 모든 version 묶음) 및 version별 dataset (데이터 수, 라벨 분포, finalize/사용 여부, 학습 이력)
- D. Data drift 분석: 특정 모델의 입력 데이터 또는 출력 분포의 변화 여부, 변화 시점, 두 기간 비교

| 질문 유형 | MCP tool |
|---|---|
| A. 모델 조회 | `mcp_mongodb_find_inspection_models` |
| B. 검사 결과 요약 | `mcp_mongodb_find_inspection_summary_documents` |
| C. 데이터셋 (name + version 확정) | `mcp_mongodb_find_dataset_documents` |
| C. 데이터셋 (version 미확정) | `mcp_mongodb_find_dataset_families_documents` |
| D. Data drift | `mcp_mongodb_analyze_data_drift` |

- 날짜 형식: `%Y-%m-%d %H:%M:%S`
- "지난주", "최근 7일" 등 relative 기간은 agent가 명시적인 start/end 날짜로 변환한다
- 식별자 (모델, 데이터셋 이름)는 대소문자 무시 + 부분 매칭으로 조회한다. 단, drift 분석은 모델 이름/버전을 exact match로 사용한다
- 결과 제한: 응답당 최대 15건
- Drift 분석은 요청당 tool을 1회만 호출하며, scanner는 판정하지 않고 결과를 그대로 orchestrator에 전달한다

### 3.3 milvus_scanner

수집 이미지 데이터만 다룬다

- 수집 데이터 현황 조회 (데이터 수, 라벨 분포)
- 유사도 검색
- Coreset sampling

| Operation | MCP tool |
|---|---|
| 수집 데이터 현황 | `mcp_milvus_get_collection_info` |
| 유사도 검색 | `mcp_milvus_extract_embeddings_and_vector_search` |
| Coreset sampling | `mcp_milvus_get_k_center_sampled_data_as_zip_file` |

Collection 이름 규칙

- Agent는 모델 identity만 전달한다: `{process}_{modelName}_{modelVersion}`
- 실제 collection은 Milvus MCP 서버가 결정한다
  - 검사 모델 자체가 추출한 feature의 collection이 있으면 그것을 사용한다
  - 없으면 VFM으로 추출한 `VFM_` prefix collection을 사용한다
  - 둘 다 없으면 error를 반환하며, agent는 "해당 모델의 수집 데이터 없음"으로 답변한다
- Milvus collection 이름은 영문, 숫자, underscore만 허용하므로 그 외 문자는 `_`로 치환된다
- 예시: modelName=EpoxyClassifier, modelVersion=v1.1, process=SMD -> `SMD_EpoxyClassifier_v1_1` (없으면 `VFM_SMD_EpoxyClassifier_v1_1`)
- VFM collection이 사용된 경우 agent는 범용 foundation model feature 기반의 결과임을 답변에 안내한다

VFM Feature Extractor가 적재하는 collection은 아래와 같다. 모든 feature vector는 동일한 VFM (DINOv3 ViT)으로 추출되므로 vector 차원은 2048로 동일하다

```
VFM_{process}_{modelName}_{modelVersion}          cls·det: prediction당 row 1개 (이미지 전체)
VFM_{process}_{modelName}_{modelVersion}_object   det만:   detection당 row 1개 (bbox crop 이미지)
```

- `_object` collection이 있는 모델 (det)은 수집 데이터 현황 조회와 coreset sampling을 `_object` collection 기준으로 수행한다
- 유사도 검색은 이미지 전체 기준의 main collection에서 수행한다

Collection schema는 아래와 같다:

| # | Field | 설명 |
|---|---|---|
| 1 | pk | Primary key (자동 생성) |
| 2 | filename | 데이터 파일명 |
| 3 | data_uri | 데이터의 고유한 S3 object key |
| 4 | gbm | 데이터가 수집된 법인 |
| 5 | process | 데이터가 수집된 공정 라인 |
| 6 | location | 법인 내 공정 라인의 위치 |
| 7 | equipment_id | 데이터가 수집된 설비 |
| 8 | task | 검사 모델의 task (cls / det) |
| 9 | created_at | 검사 document의 생성 시각 |
| 10 | prediction | 모델이 검사 후 예측한 라벨 |
| 11 | product_id | 제품 ID |
| 12 | confidence | prediction의 confidence |
| 13 | elapsed_time | 전체 검사 소요 시간 |
| 14 | bbox | detection의 bbox (`_object` collection만) |
| 15 | feature_vector | 데이터의 feature vector (2048차원, COSINE) |

유사도 검색

- 사용자가 업로드한 query 이미지는 Backend가 Object Storage에 저장하고, object key를 prompt에 자동 첨부한다
- Milvus MCP 서버가 Object Storage에서 이미지를 retrieve하여 VFM Feature API로 embedding한 후, 대상 collection에서 COSINE 유사도로 검색한다
- Query 이미지와 VFM collection의 데이터가 동일한 VFM으로 embedding되므로 같은 feature space에서 비교된다
- 결과 이미지는 presigned URL로 제공된다 (유효 시간 2시간)

Coreset sampling: 사용자가 레이블과 각 레이블의 sample 수를 지정한다

- 예: Good 100 + NG 200 → 최대 300건
- 선택적으로 "keep" 레이블을 지정하면 sampling 없이 전량 포함된다
- sample/keep 어디에도 없는 레이블은 제외된다
- Sampling은 feature vector를 기준으로 k-center greedy 방식으로 수행된다
- 결과는 zip 파일로 Object Storage에 업로드되고 presigned URL로 제공된다

### 3.4 title_agent (기존 system_agent)

- Session의 첫 번째 사용자 메시지로부터 짧은 대화 제목(2–8 단어) 생성
- 임시 InMemorySessionService를 사용하며, 임시 세션은 제목 생성 직후 삭제된다
- 생성된 제목은 세션 state의 session_title 키에 기록된다
- 제목은 사용자의 메시지와 동일한 언어로 작성된다
- Frontend가 새 세션의 첫 대화 완료 후 제목 생성 endpoint를 호출한다. 사용자가 제목을 직접 변경할 수도 있다
- Run 진행 중인 세션은 제목 생성/변경이 불가하다

## 4. 언어 모델

- Gauss Portal에서 제공하는 모델 활용
- Gauss Portal에서 LLM Serving API Trial 접근 신청
- 모든 agent는 OpenAI 호환 LLM Serving API를 LiteLlm으로 호출한다
  - root_orchestrator, mongodb_scanner, milvus_scanner는 동일한 모델 설정을 사용한다 (reasoning effort: orchestrator medium, scanner low)
  - title_agent는 별도의 모델 설정을 사용하므로 다른 모델로 운영할 수 있다

모델 성능 비교

| 모델 | 평가 | 이미지 입력 | 사용 agent |
|---|---|---|---|
| Gauss / Gauss Think (LLM) | 복잡한 질의에서 성능 낮음 | 미지원 | |
| GaussO / GaussO Think / GaussO Think Beta (LLM) | 안정적, 이미지 입력 불가 | 미지원 | title_agent (GaussO 모델) |
| Gemma4 (VLM) | 안정적, 응답 지연 발생하는 경우 있음 | 지원 | |
| Qwen3.8-Flash (VLM) | 안정적, 응답 내 한자 혼입 발생하는 경우 있음 | 지원 | root_orchestrator, mongodb_scanner, milvus_scanner |

## 5. MCP 서버

- 두 MCP 서버는 모두 외부 서비스이며, 백엔드는 ADK MCPToolset + StreamableHTTPConnectionParams를 사용해 Streamable HTTP로 연결한다
- Endpoint 형식: `http://{host}:{port}/mcp`
- Download link 전달 방식
  - Milvus MCP 서버는 presigned URL을 직접 반환하지 않고 짧은 link ID (`link-XXXXXXXXXX`)와 link ID → URL mapping을 함께 반환한다
  - Agent는 답변에 link ID만 사용하고, Backend가 최종 답변의 link ID를 실제 URL로 치환한다
  - 긴 URL을 LLM이 변형하거나 잘못 복사하는 문제를 방지한다

### 5.1 MongoDB MCP 서버

- 법인에 배포된 AI 검사 모델 metadata가 Data Service MongoDB에 존재하여 agent가 DB에 접근 필요 → MCP 서버를 통해 실제 배포 모델 정보 조회 가능
- 법인에서 수집된 검사 결과가 Data Service MongoDB에 존재하여 agent가 DB에 접근 필요 → MCP 서버를 통해 실제 배포 검사 결과 summary 조회 가능
  - MCP 서버 접근 전에 Data Service가 수집한 검사 결과가 convert된다
  - 상세 내용: [데이터 서비스] 검사 결과 → 검사 결과 요약 (검사 현황 조회)
- 데이터셋 정보 (dataset family, version별 dataset)가 Data Service MongoDB에 존재 → MCP 서버를 통해 데이터셋 현황 조회 가능
- Data drift 분석
  - Data Service가 검사 결과를 기간 단위 (hourly, shift, daily, weekly)로 사전 집계한 `inspectionStatistics` collection을 읽는다 (원본 inspection document는 읽지 않음)
  - Range mode: 지정 기간의 period별 통계와 연속 period 간 divergence를 계산하고, 분포가 가장 크게 변한 시점 (change point)을 탐색한다
  - Comparison mode: reference 기간과 current 기간을 비교한다
  - 지표: confidence 분포, class 분포, boxes-per-image (det)에 대한 PSI, JS divergence, chi-square
  - 설정 변경 (backend, threshold, class 목록)은 hard break로 별도 보고한다
  - Tool은 결정적 규칙으로 flag와 pre-verdict만 생성하며, 최종 판정은 LLM이 숫자를 읽고 수행한다
  - Classification 및 detection 모델만 지원한다
- Tool 구성: 일반 tool 20개, special tool 5개 (모델 조회, 검사 결과 요약 조회, dataset family 조회, dataset 조회, data drift 분석)
- 구현 상태: 핵심 toolset 구현 완료, 서버 구축 완료 (host: 10.240.35.180, port: 10420)
- MongoDB MCP 서버 Tool 목록

### 5.2 Milvus MCP 서버

- 검사 이미지의 feature vector가 Milvus에 존재하여 agent가 DB에 접근해야 한다 → MCP 서버를 통해 feature vector 관련 operation 수행
- 주요 operation: 수집 데이터 현황 조회, 데이터 유사도 검색, 데이터 sampling
  - 유사도 검색: query 이미지를 VFM Feature API로 embedding한 후 대상 collection에서 검색
  - Data sampling: feature vector 기반 coreset sampling (k-center greedy), classification 및 detection task만 지원
  - 상세 내용: Coreset Sampling
- Collection 결정: 모델 자체 feature의 collection이 있으면 사용하고, 없으면 `VFM_*` collection을 사용한다 (3.3 참조)
- Object Storage 연동: query 이미지 retrieve, sampling 결과 zip 파일 업로드, presigned URL 생성
- 구현 상태: 핵심 toolset 구현 완료, 서버 구축 완료 (host: 10.240.35.180, port: 10422)
- Milvus MCP 서버 Tool 목록

## 6. VFM Feature Extractor

### 6.1 배경 및 VFM 사용 이유

- 데이터 Feature Hub의 유사도 검색과 coreset sampling을 위해서는 모든 검사 이미지의 feature vector가 Milvus에 있어야 한다
- Edge에서 feature vector를 추출하여 데이터와 함께 전송하는 것은 현재 어려운 상태이다. 따라서 수원 서버에서 배치 파이프라인으로 추출한다
- 이상적으로는 해당 검사 데이터로 학습된 실제 검사 모델로 feature를 추출해야 하지만, 모델별로 서버 환경을 구성하는 것이 어렵다
- 따라서 범용 Vision Foundation Model(DINOv3 ViT)을 단일 Feature API로 운영하여 모든 모델의 데이터에 동일하게 적용한다
  - 장점: 모델 종류와 무관하게 단일 API로 일관된 feature 추출, 모든 collection의 vector 차원 통일(2048)
  - Trade-off: 검사 모델 자체의 feature 대비 도메인 특화 정확도가 낮아질 수 있음
- VFM으로 추출된 데이터임을 구분하기 위해 collection 이름에 `VFM_` prefix를 붙인다
- 검사 모델 자체 feature의 collection이 추가되면 Milvus MCP 서버가 해당 collection을 우선 사용한다

### 6.2 구성

VFM Feature Extractor API

- 이미지 1장을 입력 받아 feature vector를 반환하는 FastAPI service
- 처리: 이미지를 512×512로 resize → DINOv3 모델 → layer 20, 24의 patch mean을 L2-normalize 후 concat → 2048차원 feature vector
- 요청 시 layer별 feature map (1024, 32, 32)도 반환한다
- 모델은 시작 시 1회 load되어 상주한다
- Endpoint: `POST /features`, `GET /health`, `GET /ready`, `GET /logs`
- 구현 상태: 구현 완료, 서버 구축 완료 (host: 10.240.28.235, port: 24502)
- 사용처: Feature Vector 추출 Pipeline (적재), Milvus MCP 서버 (query 이미지 embedding)

Feature Vector 추출 Pipeline (Data Service)

- 이미 수집된 검사 기록을 읽어 처리하는 배치 파이프라인
- 처리 순서
  - MongoDB에서 time window + filter로 inspection document 조회
  - Object Storage에서 검사 이미지 다운로드
  - Feature API 호출
  - Milvus collection에 feature vector + 검사 metadata row 저장
- 이미 적재된 이미지 (동일 data_uri)는 skip한다
- dry run 지원

### 6.3 Task별 처리

| Task | 처리 |
|---|---|
| cls | main collection에 prediction당 row 1개 (이미지 전체) |
| det | main collection에 prediction당 row 1개 (이미지 전체) + `_object` collection에 유효한 detection당 row 1개 (bbox crop 이미지) |
| seg | 처리하지 않음 (skip) |

## 7. Agent Session 서비스

### 7.1 PostgreSQL DB - Agent 세션 및 State

- 세션, 세션 제목, 대화 이벤트, 세션 state 관리 방식: Database Session Service vs In Memory Session Service
  - 세션 제목은 별도 컬럼이 아니라 state delta로 반영된다
  - 세션 ID는 unique이고 백엔드에서 생성된다
  - In-Memory Session 서비스 설정은 DB Session 서비스 대비 straightforward이지만 production 환경에서 DB Session 서비스 사용이 더 stable이다 → Database Session 서비스 선택
- 세션 run lock (`session_run_locks` table)
  - 세션당 동시에 하나의 run만 허용한다: run 시작 시 lock을 획득하고 종료 시 해제한다
  - 이미 run이 진행 중인 세션에 대한 요청은 거절된다
  - Run 상태 (`idle` / `running`)는 세션 목록, 세션 상세, run-state endpoint에 포함된다 → Frontend가 이 값으로 답변 대기 상태를 표시한다
  - Backend 시작 시 `running`으로 남아 있는 lock은 `idle`로 reset된다
- 실패한 run은 error 이벤트로 세션 이력에 기록된다
- 사용자 관련 table: `user_accounts`, `user_access_log`, `user_admins` (9장 참조)
- 구현 상태: PostgreSQL 사용, DB 구축 완료 (host: 10.240.35.180, port: 5432)

### 7.2 Object Storage - Artifact

- ADK 연동: BaseArtifactService class
- Object key 구조: `{app_name}/{user_id}/{session_id}/{filename}/{version}`
  - 예시: `data_agent/m.alenova/9f2c.../defect_001.jpg/0`
- 버전 관리는 자동이다: 버전 목록 조회 후 기존 정수 suffix를 읽고 새 버전은 max+1이 된다
- 세션 삭제 시 해당 세션의 artifact도 함께 삭제된다
- Sampling 결과 zip 파일은 Milvus MCP 서버가 별도 prefix (`MilvusMCP/{collection}/`)에 업로드한다

## 8. Frontend

- Next.js 기반의 chat UI
  - 메시지 입력 및 이미지 1장 첨부, 답변은 Markdown으로 표시
  - 세션 sidebar: 세션 목록 조회, 열기, 삭제
  - Light / dark theme
- Browser는 Backend를 직접 호출하지 않는다: Frontend 서버가 모든 Backend 호출을 proxy한다
- DICE gateway가 `/data-agent` 경로를 Frontend로 전달한다 (base path: `/data-agent`)
- 답변 대기 상태는 Backend의 run-state 기반으로 표시한다
- 새 세션은 첫 대화 완료 후 제목이 자동 생성된다
- Admin page (관리자만 접근)
  - 사용자 목록 및 승인 (활성화 / 비활성화)
  - 관리자 추가 / 삭제
  - 접속 이력 조회
  - 전체 세션 목록 조회

## 9. 인증 및 사용자 관리

- 자체 login 기능은 없다: DICE 중앙 인증 서비스 (web-auth)의 SSO를 사용한다 (Defect Agent와 동일한 방식)
- 인증 flow
  - Frontend가 web-auth에 login 여부를 확인하고, 미login 상태이면 SSO login page로 이동한다
  - Login 후 web-auth에서 service JWT를 발급받는다 (유효 시간 최대 1시간, browser 메모리에만 보관)
  - 모든 Backend 호출에 `Authorization: Bearer <service JWT>`를 첨부한다
  - Backend가 service JWT를 검증하고 (HS256, issuer: web-auth, audience: dice-backend, type: service) login ID를 사용자로 mapping한다
- 접근 제어
  - 최초 접속 사용자는 승인 대기 상태이며, 관리자가 활성화한 후 사용할 수 있다
  - 관리자는 승인 상태와 무관하게 항상 접근할 수 있다
  - 세션 관련 endpoint는 본인의 것만 접근할 수 있다 (token의 사용자와 path의 user_id가 일치해야 함)
  - Admin endpoint와 로그 다운로드는 관리자만 접근할 수 있다
- 사용자 상태: waiting (승인 대기) / active / deactivated
- DB table

| Table | 내용 |
|---|---|
| `user_accounts` | 사용자 계정, 승인 상태, SSO 정보 (이름, 부서, email 등), 마지막 접속 시각 |
| `user_access_log` | 접속 이력 (접속 시각, IP, user agent) |
| `user_admins` | 관리자 목록 (마지막 관리자는 삭제 불가) |

## 10. 배포

- 현재: 10.240.35.180 서버에 Docker container로 배포
  - DICE gateway의 forwarding rule을 통해 Prod DICE 주소로 제공한다
  - 접속 링크: https://dice.gtrai.sec.samsung.net/data-agent

| Component | Host | Port |
|---|---|---|
| Data Agent Frontend | 10.240.35.180 | 13080 |
| Data Agent Backend | 10.240.35.180 | 18080 |
| MongoDB MCP Server | 10.240.35.180 | 10420 |
| Milvus MCP Server | 10.240.35.180 | 10422 |
| PostgreSQL | 10.240.35.180 | 5432 |
| Milvus | 10.240.35.180 | 19530 |
| VFM Feature Extractor API | 10.240.28.235 | 24502 |

- 진행 중: DICE Kubernetes cluster로 이전 (Argo CD 기반)
  - Helm chart 구성: Backend, Frontend, MongoDB MCP, Milvus MCP, PostgreSQL, Milvus (Attu 포함)
  - Stage 배포 후 Production 배포 예정

## 11. 모델 응답 성능 비교

(기존 8장 내용 유지)
