# 설계 문서

제품 차원의 설계 원본. 구현 세부(기능 kickoff, 리팩토링 기록)는 `backend/docs/`에 둔다.

## 문서

| 문서 | 내용 | 상태 |
|---|---|---|
| [01-plan.md](01-plan.md) 기획서 | 목적, 사용자, 기능 범위와 순서, 하지 않는 것 | 작성 중 |
| [02-requirements.md](02-requirements.md) 요구사항 정의서 | 기능(`FR-<영역>-<번호>`)·비기능(`NFR-<번호>`) 요구사항, 릴리스(R1~R4) | 작성 중 |
| [03-screens.md](03-screens.md) 화면정의서 | 화면(`SCR-xx`)별 구성, 동작, 상태, BE가 주는 값 | R1, R2 |
| [04-tech-stack.md](04-tech-stack.md) 사용 기술 | BE·FE·운영 기술, 라이선스, 쓰지 않는 것 | 초안 |
| [backend/spec.md](backend/spec.md) | context 구분, 도메인 규칙 | R1, R2 |
| [backend/api.md](backend/api.md) | API 원칙과 엔드포인트(`API-xx`) | R1, R2 |
| [backend/erd.md](backend/erd.md) | 테이블과 관계 (Mermaid) | R1, R2 |
| [backend/error-codes.md](backend/error-codes.md) | 에러 코드, 상황, 사용자 문구 | R1, R2 |
| [frontend/spec.md](frontend/spec.md) | 주소, 화면별 부품, localStorage 키, 화면과 API 연결 | R1, R2 |
| [decisions/](decisions/) | 되돌리기 어려운 결정 (번호순) | |

결정: 0001 모노레포·스택, 0002 브랜치 전략, 0003 PR 흐름·릴리스, 0004 FE 뼈대·라이선스, 0005 FE·BE 역할, 0006 로그인, 0007 DB 접근(async SQLAlchemy), 0008 대시보드 영역별 API, 0009 로그인 확인 위치, 0010 PostgreSQL, 0011 서버 세션과 세션 저장소 포트, 0012 정기 결제는 ledger 안에

## 쓰는 순서

1. **전체 (MVP 범위)**: 기획서 → 요구사항 → 화면정의서 → 사용 기술
2. **기능마다**: 기능 하나의 BE 명세(spec, api, erd, error-codes)와 FE 명세를 쓰고 → 구현하고 → 다음 기능으로 간다. 모든 명세를 먼저 다 쓰지 않는다.

## 규칙

- 요구사항(`FR-SCH-01` 등) → 화면(`SCR-xx`) → API(`API-xx`) → 에러 코드를 ID로 서로 연결한다.
- API 명세는 구현 전에는 문서가 원본이고, 구현 후에는 백엔드가 내보내는 OpenAPI가 원본이다. 문서에는 설계 이유와 목록만 남긴다.
- 다이어그램(ERD, 흐름)은 GitHub에서 바로 보이는 Mermaid로 그린다.
- 결정을 바꿀 때는 기존 결정 문서를 지우지 않고, 새 문서에서 어떤 결정을 대체하는지 적는다.
- 확정되지 않은 내용은 `> 미정:`으로 표시한다.
