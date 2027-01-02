# My Hub

혼자 쓰는 돈 관리·일정 관리 앱. 레포 하나에 설계 문서, 백엔드, 프론트엔드를 둔다. Claude Code는 이 루트에서 실행한다.

## Claude와 Codex 협업

공통 역할과 Herdr 리뷰 절차는 아래 파일을 따른다. Claude는 구현·조율, Codex는 리뷰·재검토를 맡는다.

@AGENTS.md

## 구조

```text
docs/        제품·도메인·API 설계 (여기가 원본)
backend/     FastAPI + DDD, FastDDD 하네스 (규칙: backend/CLAUDE.md → backend/AGENTS.md)
frontend/    React + Vite + TypeScript + shadcn/ui, 모바일 우선 (규칙: frontend/CLAUDE.md, 디자인: frontend/DESIGN.md)
```

## 작업 순서

1. **설계**: 새 기능은 `docs/`에서 먼저 정한다. 화면 → 도메인(context) → API 순서. 결정은 `docs/decisions/`에 남긴다.
2. **백엔드**: `backend/`의 규칙을 따른다. context는 scaffold로 만들고, 완료 판정은 `cd backend && uv run python -m tools.gate` 종료 코드 0.
3. **프론트엔드**: 백엔드 OpenAPI 스펙에서 생성한 타입으로만 API를 호출한다. API 모양을 추측해서 쓰지 않는다.

설계와 구현이 어긋나면 코드를 맞추기 전에 사용자에게 알리고 `docs/`부터 고친다.

## 브랜치

| 브랜치 | 용도 | 합치는 방법 |
|---|---|---|
| `main` | 실제로 쓰는 안정 버전. 합치면 `v<VERSION>` 태그가 자동으로 붙는다 | `dev`에서 PR, **merge commit** |
| `dev` | 개발 통합 | `feature/*`에서 PR, **squash merge** |
| `feature/<작업명>` | 작업 하나 (예: `feature/schedule-context`) | 합치면 GitHub이 자동 삭제 |

GitHub 기본 브랜치는 `dev`다. GitHub ruleset이 강제한다: `main`·`dev`는 PR로만 바뀌고(직접 push·force push·삭제 불가), 필수 체크가 통과해야 합칠 수 있다.

### 기능 작업

1. `git switch dev && git pull` 후 `git switch -c feature/<작업명>`. 작업명은 kebab-case, 작업 하나에 브랜치 하나.
2. 커밋하고 `git push -u origin feature/<작업명>`, `gh pr create --base dev`.
   - PR 제목이 `dev`의 squash 커밋 제목이 된다. `feat: ...`, `fix: ...`, `docs: ...`, `chore: ...` 형식으로 쓴다.
3. 필수 체크 `backend gate`가 통과하면 squash merge: `gh pr merge --squash`. 합치기는 사용자가 요청했을 때만 한다.
4. 합친 뒤 `git switch dev && git pull`, 로컬 브랜치 삭제 `git branch -D feature/<작업명>`. squash라 `-d`로는 안 지워진다.

### 릴리스 (`dev` → `main`)

사용자가 요청할 때만 한다.

1. `feature/*` 브랜치에서 `VERSION`을 올려(`x.y.z`) `dev`에 합친다.
2. `gh pr create --base main --head dev`. 필수 체크는 `backend gate`, `release check`(출처가 `dev`인지, 태그가 없는 버전인지).
3. merge commit으로 합친다: `gh pr merge --merge`. squash하면 `main`과 `dev`의 기록이 갈라진다.
4. `release` workflow가 `main`에 `v<VERSION>` 태그를 단다.

### 커밋 작성자

이 레포는 공개 레포다. 커밋 작성자는 GitHub 계정의 개인 이메일(전역 git 설정)만 쓴다. 회사 이메일, 회사 프로젝트 이름, 사내 서버 주소를 파일·커밋 메시지·작성자 어디에도 넣지 않는다. 커밋 전에 `git config user.email`이 회사 주소가 아닌지 확인한다.

## FE와 BE의 역할

결정 [0005](docs/decisions/0005-fe-be-responsibility.md). 판단과 계산은 모두 BE, FE는 브라우저에서만 할 수 있는 일만 한다.

- BE: 계산·합계·집계, 페이지네이션·정렬·필터·검색, "오늘"·"이번 달" 같은 날짜 판단, 금액(원 단위 정수), 입력 검증의 최종 판단, 여러 정보를 모은 화면용 응답
- FE: localStorage의 화면 설정(테마, 마지막 탭, 임시 입력), 화면 상태(시트, 로딩·빈 화면·에러), 표시 형식(쉼표, 날짜 표기), 입력 편의용 즉시 안내
- FE 코드에 계산이나 판단이 필요해 보이면 FE에서 만들지 말고 BE API에 필드를 추가한다. 예외가 필요하면 먼저 사용자에게 묻고 0005에 적는다.
- 로그인이 생기면 토큰은 BE가 httpOnly 쿠키로 준다. localStorage에 두지 않는다.

## 백엔드 작업 시

- `backend/` 안의 명령은 `backend/`에서 실행한다: `cd backend && uv run ...`
- 스킬은 `backend/.claude/skills/<이름>/SKILL.md`에 있다. 기능 시작은 `start-feature`, 리팩토링은 `start-refactoring`, 리뷰는 `review-code`, 새 context는 `create-bounded-context`. 해당 작업 전에 그 파일을 읽고 따른다.
- 스킬·규칙 원본은 `backend/agent/`다. `backend/.claude/skills/`는 생성 파일이라 고치지 않는다.
- 훅은 루트 `.claude/settings.json`이 `backend/`의 FastDDD 훅을 대신 부른다.
  - Stop: `backend/`에 바뀐 `.py` 등이 있으면 `gate --quick`을 돌리고, 실패하면 종료를 막는다. `docs/`, `frontend/`만 바뀌면 돌지 않는다.
  - PreToolUse: `.env`와 키 파일 편집은 거절하고, `backend/`의 gate 설정·`tools/`·`agent/`·생성 파일 편집은 확인을 받는다.
  - `backend/.claude/settings.json`은 `backend/`에서 직접 실행할 때 쓰는 원본이다. 두 파일의 훅을 같이 맞춘다.

## 프론트엔드 작업 시

- `frontend/CLAUDE.md`와 `frontend/DESIGN.md`를 따른다. 명령은 `frontend/`에서 실행한다: `cd frontend && pnpm ...`
- 사용자는 FE에 익숙하지 않다. 라이브러리는 꼭 필요한 것만 쓰고, 추가하기 전에 이유와 라이선스를 설명한다.
- 구조를 복잡하게 만들지 않는다. 전역 상태 관리 라이브러리는 필요가 확인되기 전에 넣지 않는다.
- 완료 판정은 `pnpm check`와 `pnpm build` 통과다. CI의 `frontend check`도 같은 것을 돌린다.
- 백엔드 API를 바꿨으면 `cd frontend && pnpm api:types`로 FE 타입을 다시 만들어 같은 PR에 넣는다.
- 라이선스: 공개 레포이고 다른 곳에 배포할 수 있다. 외부 코드·글꼴·이미지를 넣을 때는 `frontend/THIRD_PARTY_NOTICES.md`의 규칙을 따른다.
- 스킬 `shadcn`, `toss-tech-design-v2`는 커밋하지 않는다. 없으면 `cd frontend && pnpm skills:install`.

## 데이터

- 실제 돈·일정 기록은 레포 밖에 둔다. 개발과 시험에는 가상 데이터만 쓴다.
- `data/`, `backups/`, `*.db`, `*.sqlite`, `.env*`는 커밋하지 않는다.
