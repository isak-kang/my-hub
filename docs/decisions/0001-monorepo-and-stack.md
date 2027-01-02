# 0001. 레포 하나, 백엔드는 FastDDD

- 날짜: 2027-01-01
- 상태: 채택

## 결정

- 설계 문서, 백엔드, 프론트엔드를 레포 하나에 둔다: `docs/`, `backend/`, `frontend/`.
- 백엔드는 FastDDD `ddd` 템플릿(FastAPI + DDD, Python 3.11–3.13, uv)으로 만든다. 공통 문서 스킬도 넣었다.
- 프론트엔드는 React + Vite + TypeScript로 단순하게 시작한다. API 타입은 백엔드 OpenAPI에서 생성한다. 구체적인 구성은 [0004](0004-frontend-skeleton-and-licenses.md).
- DB는 SQLite로 시작한다.
- Claude Code는 루트에서 실행하고, 루트 `.claude/settings.json`이 `backend/`의 FastDDD 훅을 부른다.

## 이유

- 혼자 쓰는 앱이라 레포를 나눠서 얻는 것(팀별 권한, 따로 배포)이 없다. 레포가 하나면 API 변경 시 FE와 BE를 한 커밋에서 고칠 수 있다.
- FastDDD는 구조를 생성기로 만들고 경계를 gate로 검사해서, 에이전트가 규칙을 지키게 한다.
- 사용자가 FE에 익숙하지 않으므로, 생성된 타입으로 API 호출 실수를 컴파일 단계에서 잡는다.

## 생성 정보

- 명령: `./scripts/create.sh ddd backend --with-shared-skills`
- `backend/`는 별도 git 저장소로 만들지 않았다(`git init` 생략).

## 보완 (2027-01-02)

- DB는 SQLite 대신 PostgreSQL을 쓴다([0010](0010-postgresql.md)).
