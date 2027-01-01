# My Hub

혼자 쓰는 돈 관리·일정 관리 앱. 레포 하나에 설계 문서, 백엔드, 프론트엔드를 둔다. Claude Code는 이 루트에서 실행한다.

## 구조

```text
docs/        제품·도메인·API 설계 (여기가 원본)
backend/     FastAPI + DDD, FastDDD 하네스 (규칙: backend/CLAUDE.md → backend/AGENTS.md)
frontend/    React + Vite + TypeScript (아직 없음, 단순하게 유지)
```

## 작업 순서

1. **설계**: 새 기능은 `docs/`에서 먼저 정한다. 화면 → 도메인(context) → API 순서. 결정은 `docs/decisions/`에 남긴다.
2. **백엔드**: `backend/`의 규칙을 따른다. context는 scaffold로 만들고, 완료 판정은 `cd backend && uv run python -m tools.gate` 종료 코드 0.
3. **프론트엔드**: 백엔드 OpenAPI 스펙에서 생성한 타입으로만 API를 호출한다. API 모양을 추측해서 쓰지 않는다.

설계와 구현이 어긋나면 코드를 맞추기 전에 사용자에게 알리고 `docs/`부터 고친다.

## 브랜치

| 브랜치 | 용도 | 합치는 곳 |
|---|---|---|
| `main` | 실제로 쓰는 안정 버전 | - (`dev`에서만 받는다) |
| `dev` | 개발 통합 | `main` (사용자가 요청할 때) |
| `feature/<작업명>` | 작업 하나 (예: `feature/schedule-context`, `feature/design-first-screen`) | `dev` |

- `main`과 `dev`에 직접 커밋하지 않는다. 작업을 시작할 때 `dev`에서 `feature/*`를 만든다: `git switch -c feature/<작업명> dev`
- 작업명은 kebab-case로, 무엇을 하는지 드러나게 짓는다. 작업 하나에 브랜치 하나.
- `dev`로 합치기 전에 backend를 건드렸다면 gate가 통과해야 한다. 합칠 때는 `git merge --no-ff`로 작업 단위를 남긴다.
- `dev` → `main`은 사용자가 요청할 때만 한다.
- 합친 `feature/*` 브랜치는 지운다.

## 백엔드 작업 시

- `backend/` 안의 명령은 `backend/`에서 실행한다: `cd backend && uv run ...`
- 스킬은 `backend/.claude/skills/<이름>/SKILL.md`에 있다. 기능 시작은 `start-feature`, 리팩토링은 `start-refactoring`, 리뷰는 `review-code`, 새 context는 `create-bounded-context`. 해당 작업 전에 그 파일을 읽고 따른다.
- 스킬·규칙 원본은 `backend/agent/`다. `backend/.claude/skills/`는 생성 파일이라 고치지 않는다.
- 훅은 루트 `.claude/settings.json`이 `backend/`의 FastDDD 훅을 대신 부른다.
  - Stop: `backend/`에 바뀐 `.py` 등이 있으면 `gate --quick`을 돌리고, 실패하면 종료를 막는다. `docs/`, `frontend/`만 바뀌면 돌지 않는다.
  - PreToolUse: `.env`와 키 파일 편집은 거절하고, `backend/`의 gate 설정·`tools/`·`agent/`·생성 파일 편집은 확인을 받는다.
  - `backend/.claude/settings.json`은 `backend/`에서 직접 실행할 때 쓰는 원본이다. 두 파일의 훅을 같이 맞춘다.

## 프론트엔드 작업 시

- 사용자는 FE에 익숙하지 않다. 라이브러리는 꼭 필요한 것만 쓰고, 추가하기 전에 이유를 설명한다.
- 구조를 복잡하게 만들지 않는다. 전역 상태 관리 라이브러리는 필요가 확인되기 전에 넣지 않는다.

## 데이터

- 실제 돈·일정 기록은 레포 밖에 둔다. 개발과 시험에는 가상 데이터만 쓴다.
- `data/`, `backups/`, `*.db`, `*.sqlite`, `.env*`는 커밋하지 않는다.
