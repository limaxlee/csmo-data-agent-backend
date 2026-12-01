# Data Agent 개발 - 과제 내용 및 추진 계획 (2026-12-01 기준)

각 Milestone 제목 뒤의 표시: `[변경 없음]`, `[수정]`, `[신규]`

## 과제 내용 [수정]

데이터 및 검사 결과 분석 기능 제공:

- 검사 환경 현황 monitoring 및 분석: 법인/공정/설비/모델 단위로 검사 환경 현황 및 검사 모델 성능 확인
- 유사 데이터 탐색: 데이터의 feature vector 기반 유사 데이터 검색
- 학습 데이터 선별: 데이터들의 feature vector를 이용하여 coreset sampling 수행
- 데이터셋 현황 조회: dataset family 및 version별 데이터 수, 라벨 분포, 사용 여부 확인
- Data drift 분석: 사전 집계된 검사 통계 기반으로 입력 데이터 및 모델 출력 분포의 변화 분석

## 추진 계획

### 1. 데이터 에이전트 구조 설계 [수정]

- Modular multi-agent 구조 설계: root orchestrator + specialist agent (MongoDB agent, Milvus agent) + session title 생성 agent
- Agent framework: Google ADK 사용
  - 초기에는 Fabrix ADK를 사용하였으나 tool calling 제약으로 Google ADK + Qwen 모델 기반 구조로 전환

상태: 진행 완료

### 2. [PoC] 유사 데이터 탐색 [변경 없음]

- 데이터의 feature vector 기반 유사 데이터 검색 기능의 실현 가능성 검증
- Epoxy 과제 대상 PoC 진행

상태: 진행 완료

### 3. [PoC] 학습 데이터 선별 [수정]

- 데이터들의 feature vector를 이용한 coreset (stratified) sampling으로 (재)학습 데이터 선별 검증
- 지원 범위: classification 및 detection task만 지원
- 세부 내용: Coreset Sampling Wiki Page

상태: 진행 완료

### 4. [Data Service] 검사 결과 Document 변환 [변경 없음]

- 배경: Data Agent가 현재 inspection document를 그대로 사용 시 두 가지 이슈 발생
- 솔루션: 각 inspection document에서 필요 정보만 추출하여 flat한 구조의 summary document를 별도 collection에 저장
- 구현 방안: on-ingest 및 on-demand 방식 기반으로 구현
- 세부 내용: 검사 결과 Document Conversion

상태: 진행 완료

### 5. [MongoDB MCP] 핵심 Toolset 구현 [수정]

- MongoDB 접근 core tool 구현
- MongoDB MCP 서버 Tool 목록
- 일반 tool: 20개, Special tool: 5개
- Special tool이 필요한 원인:
  - 검사 결과나 모델 정보는 일반 document 검색 tool로도 조회 가능
  - 발생 이슈: 언어 모델 (특히 성능이 average인 모델)이 document 검색 tool 사용 시 검색 query를 잘못 작성하는 경우가 있음
  - 솔루션: 조회 대상별 전용 tool 구현
- Special tool 목록:
  - 배포 모델 정보 조회 (`mongodb_find_inspection_models`)
  - 검사 결과 summary 조회 (`mongodb_find_inspection_summary_documents`)
  - Dataset family 조회 (`mongodb_find_dataset_families_documents`)
  - Dataset 조회 (`mongodb_find_dataset_documents`)
  - Data drift 분석 (`mongodb_analyze_data_drift`, Milestone 13 참조)
- 서버 구축 완료: host: 10.240.35.180, port: 10420

상태: 진행 완료

### 6. [Milvus MCP] 핵심 Toolset 구현 [수정]

- Milvus DB 접근 core tool 구현
- Milvus MCP 서버 Tool 목록
- 일반 tool: 12개, Special tool: 2개
- Special tool이 필요한 원인:
  - Data Agent의 Artifact Service가 Object Storage (OS) 기반으로 구현됨
- 데이터 유사도 검색 workflow:
  - 사용자가 이미지를 Data Agent에 업로드
  - Backend가 이미지를 OS에 업로드하고 object key를 사용자 prompt에 자동 첨부
  - Agent가 MCP tool 호출 시 해당 key를 전달
  - MCP 서버가 OS에서 실제 이미지를 retrieve → VFM Feature Extractor API로 feature 추출 (Milestone 10 참조) → vector 검색 수행
  - MCP 서버는 유사 이미지를 직접 반환하는 대신, 각 이미지에 대한 presigned URL을 생성 (유효 시간 2시간)
  - 사용자는 presigned URL을 통해 이미지를 직접 다운로드
- Coreset sampling workflow:
  - Sampling tool 호출 시 MCP 서버가 coreset sampling 수행 (k-center greedy)
  - MCP 서버가 OS에서 각 데이터를 retrieve하여 zip 파일 생성 후 OS에 업로드
  - MCP 서버가 zip 파일의 presigned URL을 생성
  - 사용자는 zip 파일을 직접 다운로드
- Download link 전달 방식:
  - MCP 서버는 presigned URL 대신 짧은 link ID와 link ID → URL mapping을 반환
  - Agent는 답변에 link ID만 사용하고, Backend가 최종 답변의 link ID를 실제 URL로 치환
  - 긴 URL을 언어 모델이 변형하거나 잘못 복사하는 문제 방지
- Collection 결정:
  - Agent는 모델 identity (`{process}_{modelName}_{modelVersion}`)만 전달
  - MCP 서버가 해당 이름의 collection이 없으면 VFM으로 추출한 `VFM_` prefix collection을 사용
- Note. Artifact 전달/반환 방안을 여러 방식으로 검토한 결과 상기 workflow가 가장 optimal 것으로 판단
- 서버 구축 완료: host: 10.240.35.180, port: 10422

상태: 진행 완료

### 7. [Data Agent] Backend - Session Service 구현 [수정]

- LLM의 Database 기반 Session 서비스 구현
- User별 대화 session/history 및 event history 관리 및 저장
- Session 생성/조회/삭제 등 기능 구현
- PostgreSQL 사용: 10.240.35.180 서버, port 5432에 구축 완료
- Session title 생성 등 부가 task 처리를 위한 별도 internal agent (title agent) 정의: root agent와 분리된 모델 설정 사용
- Session 동시 실행 방지: PostgreSQL 기반 session run lock 구현, run 상태 (idle / running) 조회 제공
- 실패한 run은 error event로 session 이력에 기록

상태: 진행 완료

### 8. [Data Agent] Backend - Artifact Service 구현 [수정]

- LLM의 Object Storage 기반 Artifact 서비스 구현
- Agent에 업로드되는 데이터 (이미지 등) OS에 저장 및 관리
  - Object key 구조: `{app_name}/{user_id}/{session_id}/{filename}/{version}`, version은 자동 증가
- MCP 서버와의 artifact 전달/반환 workflow의 기반 (Milestone 6 참조)
- Session 삭제 시 해당 session의 artifact도 함께 삭제 (Session Service 연동)
- Artifact 다운로드 endpoint 제공

상태: 진행 완료

### 9. [Data Agent] Frontend 구현 [수정]

- 자연어 기반 대화형 UI 구현 (Next.js)
- Chat 화면: 메시지 입력 및 이미지 1장 첨부, 답변 Markdown/table 표시, 추천 질문, light/dark theme
- Session sidebar: session 목록 조회/검색, rename, 삭제, 신규 session title 자동 생성
- 답변 대기 상태는 Backend의 run 상태 기반으로 표시
- SSO login 연동 (Milestone 12 참조)
- Admin page: 사용자 승인/비활성화, 관리자 추가/삭제, 접속 이력 조회, 전체 session 목록 조회
- Browser는 Backend를 직접 호출하지 않음: Frontend 서버가 모든 Backend 호출을 proxy

상태: 진행 완료

### 10. [Data Service] Feature vector 추출 Pipeline [수정]

- 배경: 유사 데이터 탐색 및 학습 데이터 선별을 위해 검사 이미지의 feature vector가 Milvus에 존재해야 함
- VFM Feature Extractor API 구현:
  - 이미지 1장을 입력 받아 DINOv3 모델로 2048차원 feature vector를 반환하는 FastAPI service
  - 모든 검사 모델의 데이터에 동일한 Vision Foundation Model (VFM)을 적용하여 vector 차원 통일
  - 서버 구축 완료: host: 10.240.28.235, port: 24502
- Feature vector 추출 pipeline 구현 (batch 방식):
  - 검사 결과 document 조회 → OS에서 이미지 다운로드 → Feature Extractor API 호출 → Milvus에 feature vector 및 검사 metadata 적재
  - Collection: `VFM_{process}_{modelName}_{modelVersion}`
  - Detection은 bbox 단위 crop 이미지의 feature vector도 별도 collection (`_object`)에 적재
  - 이미 적재된 이미지는 skip
- 지원 범위: classification 및 detection task (segmentation은 미지원)
- Milvus collection 복사 tool 구현: 서버 간 collection을 동일하게 복사 및 검증 (Kubernetes 이전 시 사용 예정)

상태: 진행 완료

### 11. [Data Agent] Backend - API Endpoint 및 Agent Workflow 구현 [신규]

- API Endpoint 구현: agent run, session 생성/조회/삭제, artifact 다운로드, run 상태 조회, session title 생성/수정, health 확인, logs 다운로드
- Agent run: 사용자 prompt (+ 이미지 1장) → root orchestrator → specialist agent → MCP tool 호출 → 최종 답변 생성
- 지원 workflow 8개:
  - 검사 현황 조회
  - 성능 추이 / 비교
  - 배포 모델 목록 조회
  - 수집 데이터 현황 조회
  - 데이터 유사도 검색
  - Coreset sampling
  - 데이터셋 현황 조회
  - Drift detection

상태: 진행 완료

### 12. [Data Agent] SSO 인증 및 사용자 권한 관리 [신규]

- DICE 중앙 인증 서비스 (web-auth) 기반 SSO 연동: Defect Agent와 동일한 방식 (SSO login → service JWT 발급 → Backend에서 token 검증)
- 접근 제어:
  - 최초 접속 사용자는 관리자 승인 후 사용 가능 (사용자 상태: waiting / active / deactivated)
  - Session 관련 endpoint는 본인의 것만 접근 가능, admin endpoint는 관리자만 접근 가능
- 사용자/관리자 관리 및 접속 이력 (access log) 저장: PostgreSQL 기반
- Admin API Endpoint 구현: 사용자 목록 조회/활성화/비활성화, 관리자 추가/삭제, 접속 이력 조회, 전체 session 목록 조회
- Prod DICE로 배포 및 SSO login 동작 확인 완료

상태: 진행 완료

### 13. [Data Service / MongoDB MCP] Data Drift 분석 [신규]

- 검사 통계 사전 집계 (Data Service): 검사 결과를 model 및 기간 (hourly, shift, daily, weekly) 단위로 집계하여 `inspectionStatistics` collection에 저장
- Data drift 분석 tool (MongoDB MCP):
  - 사전 집계된 검사 통계 기반으로 class 분포, confidence 분포 등의 변화 분석 (PSI, JS divergence, chi-square)
  - 지정 기간 내 변화 시점 (change point) 탐색 및 두 기간 간 비교 지원
  - Tool은 규칙 기반으로 flag와 pre-verdict만 생성하며, 최종 판정은 언어 모델이 수행
- On-demand 방식: 사용자 요청 시 Data Agent가 분석 수행
- 지원 범위: classification 및 detection task만 지원

상태: 진행 완료

### 14. [배포] 서버 배포 및 DICE Kubernetes 이전 [신규]

- 현재: 10.240.35.180 서버에 Docker container로 배포
  - DICE gateway의 forwarding rule을 통해 Prod DICE 주소로 제공
  - 접속 링크: https://dice.gtrai.sec.samsung.net/data-agent
- DICE Kubernetes cluster로 이전 (Argo CD 기반):
  - Helm chart 작성 완료: Backend, Frontend, MongoDB MCP, Milvus MCP, PostgreSQL, Milvus (Attu 포함)
  - Stage/Production 환경별 설정 및 Argo CD Application 작성 완료, 배포 guide 문서 작성
  - 사전 점검 진행 중 (image registry login, storage class, 외부 서비스 port 접근 등)
  - Stage 배포 후 Production 배포 예정

상태: 진행 중
