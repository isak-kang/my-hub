# 0003. PR 기반 작업 흐름과 릴리스 태그

- 날짜: 2027-01-01
- 상태: 채택
- 대체: [0002](0002-branch-strategy.md)의 합치는 방법(로컬 `git merge --no-ff`)을 대체한다. 브랜치 구성(`main`, `dev`, `feature/*`)은 그대로다.

## 결정

- `feature/*` → `dev`: PR로만, **squash merge**. 합치면 GitHub이 브랜치를 지운다.
- `dev` → `main`: PR로만, **merge commit**. `main`은 `dev`에서만 받는다.
- 버전은 루트 `VERSION` 파일(`x.y.z`)이 원본이다. `main`에 합쳐지면 `release` workflow가 `v<VERSION>` 태그를 단다.
- 필수 체크
  - `dev`: `backend gate`
  - `main`: `backend gate`, `release check`(출처가 `dev`, 아직 없는 버전)
- GitHub ruleset으로 강제한다: 직접 push·force push·삭제 금지, 브랜치별 허용 merge 방법 제한. `v*` 태그는 삭제·변경 금지.
- GitHub 기본 브랜치는 `dev`다. PR의 기본 대상과 clone 시 받는 브랜치가 `dev`가 된다. 릴리스 버전은 `v*` 태그로 찾는다.
- 승인(review approval)은 요구하지 않는다. 혼자 쓰는 레포라 자기 PR을 승인할 수 없다.

## 이유

- squash merge로 `dev` 기록이 PR 하나당 커밋 하나가 되어 읽기 쉽다.
- `dev` → `main`까지 squash하면 `main`에 `dev`에 없는 커밋이 생겨, 다음 릴리스마다 충돌이 난다. 그래서 여기는 merge commit이다.
- 태그를 `VERSION` 파일에서 만들면 버전 결정이 PR 리뷰 대상이 되고, 같은 버전을 두 번 릴리스하는 일을 PR 단계에서 막을 수 있다.
