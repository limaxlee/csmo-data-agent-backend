# Data Agent biweekly updates

Biweekly Confluence updates for the Data Agent project. Newest update first. Each update has the Korean text to paste into Confluence and its English translation.

## 2026-12-09

### Korean

```
- Data Agent
-DICE Kubernetes 클러스터 Stage/Prod 환경 배포 완료
   - 배포 구성: Frontend, Backend, MCP 서버(MongoDB·Milvus), Postgres, Milvus(Attu 포함)
   - Postgres, Milvus는 Stage/Prod 별도 구축
   - 180 서버 Milvus 특징 벡터 전량 → Prod Milvus 이관
-Presigned URL 이슈 해결
   - (기존) 프롬프트 엔지니어링 후에도 모델이 URL을 임의 변경
   - (개선) 별도 DB 테이블 활용 우회 방식 적용
-DICE 플랫폼 연계
   - DICE 메인 페이지 메뉴에 "Data" 추가 (상호님 지원)
-향후 계획
   - 사용자 정보 암호화/복호화 기능 개발 중 → 추후 적용 예정
```

### English

```
- Data Agent
-Deployed to Stage/Prod environments on the DICE Kubernetes cluster
   - Deployed components: Frontend, Backend, MCP servers (MongoDB, Milvus), Postgres, Milvus (incl. Attu)
   - Postgres and Milvus set up separately for Stage and Prod
   - All feature vectors from the 180 server Milvus → migrated to Prod Milvus
-Presigned URL issue resolved
   - (Before) Model kept changing the URL even after prompt engineering
   - (After) Workaround using a separate DB table applied
-DICE platform integration
   - "Data" added to the DICE main page menu (with Sangho-nim's support)
-Next steps
   - User info encryption/decryption in development → to be applied soon
```
