# 사용 기술

- 상태: 작성 중 (확정되지 않은 곳은 `> 미정:`)
- 표의 "상태": **사용 중**은 이미 레포에 있는 것, **채택**은 정했지만 아직 넣지 않은 것, **제안**은 아직 확정하지 않은 것이다.
- 라이브러리를 넣을 때는 이 표와 라이선스를 함께 고친다. 배포되는 코드의 라이선스 규칙은 [결정 0004](decisions/0004-frontend-skeleton-and-licenses.md)를 따른다.

## 한눈에 보기

```mermaid
flowchart LR
  B[브라우저<br>React SPA] -->|/api, 세션 쿠키| A[FastAPI]
  A --> D[(PostgreSQL)]
  A -->|로그인| G[구글 OIDC]
  A -.->|R4, 읽기 전용| T[토스증권 API]
```

- FE와 BE는 같은 주소(도메인)에서 제공한다. 개발할 때는 Vite가 `/api`를 BE(`localhost:8000`)로 넘긴다. 그래서 CORS 없이 쿠키가 동작한다.
- 판단과 계산은 BE가 한다 ([결정 0005](decisions/0005-fe-be-responsibility.md)).

## 백엔드

| 영역 | 기술 | 라이선스 | 상태 | 비고 |
|---|---|---|---|---|
| 언어·실행 | Python 3.13, uv | PSF, MIT/Apache-2.0 | 사용 중 | 템플릿은 3.11–3.13 지원 |
| 웹 | FastAPI, Uvicorn | MIT, BSD-3 | 사용 중 | 모든 API는 `/api` 아래, 응답은 `ApiResponse` 봉투 |
| 검증·설정 | Pydantic v2, pydantic-settings | MIT | 사용 중 | 설정은 `app/config/components/` |
| 구조 | FastDDD ddd 템플릿 | MIT | 사용 중 | context별 domain/application/infrastructure/presentation ([결정 0001](decisions/0001-monorepo-and-stack.md)) |
| 검사 | ruff, pytest, pytest-cov, import-linter, `tools.gate` | MIT, MIT, MIT, BSD-2, - | 사용 중 | 완료 판정은 gate 종료 코드 0 |
| DB | PostgreSQL | PostgreSQL License | 채택 | 여러 앱 서버가 같이 쓴다. 배포하지 않고 따로 띄우는 서버다 ([결정 0010](decisions/0010-postgresql.md)) |
| DB 접근 | SQLAlchemy 2.0 (async) + asyncpg | MIT, Apache-2.0 | 채택 | repository 구현 `Sql{Aggregate}Repository`에서만 쓴다 ([결정 0007](decisions/0007-db-access-async-sqlalchemy.md), [0010](decisions/0010-postgresql.md)) |
| 마이그레이션 | Alembic | MIT | 채택 | 테이블 변경은 마이그레이션 파일로만 한다 ([결정 0007](decisions/0007-db-access-async-sqlalchemy.md)) |
| 구글 로그인 | Authlib | BSD-3 | 제안 | OIDC, state, PKCE, ID 토큰 검증 ([결정 0006](decisions/0006-auth-google-oauth-session.md)) |
| 세션 저장소 | `SessionStore` 포트 + PostgreSQL 구현 | - | 채택 | 나중에 Redis로 바꿀 수 있다 ([결정 0011](decisions/0011-server-session-store-port.md)) |
| 시간대 | `zoneinfo` + tzdata | 표준 라이브러리, Apache-2.0 | 제안 | 기본 Asia/Seoul (NFR-05) |
| 파일 가져오기 (R2) | `csv`, openpyxl | 표준 라이브러리, MIT | 제안 | 은행·카드사 엑셀·CSV |
| 정기 결제 자동 기록 (R2) | lifespan의 주기 작업 (라이브러리 없음) | - | 제안 | 시작할 때 밀린 회차를 기록하고, 이후 주기적으로 확인 (FR-SUB-05) |
| 외부 API (R4) | httpx | BSD-3 | 제안 | 토스증권 조회만, 주문 코드 없음 (FR-STK-04) |
| 비밀 값 암호화 (R4) | cryptography (Fernet) | Apache-2.0/BSD-3 | 제안 | 토스증권 API 키 (NFR-03) |

## 프론트엔드

| 영역 | 기술 | 라이선스 | 상태 | 비고 |
|---|---|---|---|---|
| 실행·패키지 | Node 24, pnpm | MIT | 사용 중 | `frontend/.nvmrc`, `packageManager` |
| 화면 | React 19, TypeScript, Vite | MIT, Apache-2.0, MIT | 사용 중 | |
| 스타일·부품 | Tailwind CSS 4, shadcn/ui (Radix), lucide-react | MIT, MIT, ISC | 사용 중 | 기준은 `frontend/DESIGN.md` |
| 주소 | TanStack Router | MIT | 사용 중 | |
| 시트·토스트·오버레이 | vaul, sonner, overlay-kit | MIT | 사용 중 | |
| 글꼴 | Pretendard | OFL-1.1 | 사용 중 | |
| API 타입 | openapi-typescript | MIT | 사용 중 | BE OpenAPI → `src/api/schema.d.ts` |
| API 호출 | openapi-fetch | MIT | 제안 | 생성된 타입으로 주소·요청·응답을 검사한다. 쿠키는 `credentials: "same-origin"` |
| 서버 데이터 상태 | TanStack Router `loader` | MIT | 사용 중 | R1은 loader와 `router.invalidate()`로 충분하다. TanStack Query는 대시보드 영역이 여럿이 되는 R2에서 다시 본다 |
| 검사 | ESLint, Prettier, Vitest, Testing Library | MIT | 사용 중 | 완료 판정은 `pnpm check`, `pnpm build` |
| 라이선스 | `scripts/licenses.mjs` | - | 사용 중 | 허용 목록 검사, `THIRD_PARTY_LICENSES.txt` 생성 |

- 전역 상태 관리 라이브러리(Redux, Zustand 등)는 넣지 않는다. 서버 데이터는 router loader, 화면 설정은 localStorage로 충분하다.

> 미정: openapi-fetch를 넣을지. R1 FE 구현을 시작할 때 확정한다.

## 개발 도구와 운영

| 영역 | 기술 | 상태 | 비고 |
|---|---|---|---|
| 저장소 | GitHub (공개), `dev`·`main` + `feature/*` | 사용 중 | [결정 0002](decisions/0002-branch-strategy.md), [0003](decisions/0003-pr-workflow-and-release.md) |
| CI | GitHub Actions: `backend gate`, `frontend check`, `release check` | 사용 중 | `main` 병합 시 `v<VERSION>` 태그 |
| 에이전트 | Claude Code, FastDDD 훅·스킬, shadcn MCP | 사용 중 | 루트 `.claude/settings.json` |
| 로컬 DB | Docker Compose + 공식 `postgres` 이미지 | 채택 | 개발할 때만 쓴다. 메이저 버전 고정 ([결정 0010](decisions/0010-postgresql.md)) |
| CI DB | GitHub Actions의 PostgreSQL 서비스 컨테이너 | 채택 | `backend gate` 시험용. R1 구현 PR에서 넣는다 |
| 배포 | - | 미정 | |
| 백업 | PostgreSQL 백업 (`pg_dump` 또는 관리형 DB의 백업) | 미정 | NFR-11, 다른 사람이 쓰기 전 |

> 미정: 배포 위치(앱 서버와 PostgreSQL을 어디에 둘지)와 백업 방법. 다른 사람이 쓰기 전에 정한다. 앱 서버는 상태가 없어서 여러 대 띄울 수 있다(NFR-14).

## 쓰지 않는 것

| 기술 | 이유 |
|---|---|
| JWT, localStorage 토큰 | 서버 세션 + httpOnly 쿠키로 충분하다. 로그아웃·막기가 바로 되고 refresh 로직이 없다 ([결정 0006](decisions/0006-auth-google-oauth-session.md), [0011](decisions/0011-server-session-store-port.md)) |
| SQLite | 서버 한 대의 파일이라 앱 서버를 늘릴 수 없다 ([결정 0010](decisions/0010-postgresql.md)) |
| 오픈뱅킹·마이데이터 | 허가받은 기업만 쓸 수 있다. 거래내역 파일 가져오기로 대신한다 |
| 구글 캘린더 연동 | 하지 않기로 했다 ([기획서](01-plan.md)) |
| 토스증권 주문 API | 모의투자가 없어 실제 계좌로 주문된다. 조회만 한다 |
| 전역 상태 관리 라이브러리 | 필요가 확인되지 않았다 |

## 변경 기록

- 2027-01-02: 처음 작성
- 2027-01-02: TanStack Query는 R1에서 넣지 않음 (FE 명세)
- 2027-01-02: DB 접근을 async SQLAlchemy + Alembic으로 채택 (결정 0007)
- 2027-01-02: SQLite 대신 PostgreSQL + asyncpg, 로컬 Docker Compose, CI DB (결정 0010), 세션 저장소 포트 (결정 0011)
