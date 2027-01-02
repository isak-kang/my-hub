# 0004. 프론트엔드 뼈대와 라이선스 관리

- 날짜: 2027-01-02
- 상태: 채택

## 결정

- 프론트엔드는 직접 정리한 FE 템플릿(shadcn/ui 공식 Vite 템플릿 기반)으로 시작한다: React 19, TypeScript, Vite, Tailwind CSS, shadcn/ui, TanStack Router, Pretendard. 모바일 우선이다.
- 디자인 기준은 `frontend/DESIGN.md`에 둔다. 토스가 공개한 디자인 글의 원칙만 참고하고, 토스의 이름·로고·글꼴·TDS 부품은 쓰지 않는다.
- API 타입은 백엔드 코드에서 뽑은 OpenAPI 명세로 만든다(`pnpm api:types`, `openapi-typescript`). 생성한 `src/api/schema.d.ts`는 커밋하고, 최신인지 `pnpm check`와 CI가 검사한다.
- 라이선스
  - 배포되는 패키지는 허용 목록(MIT, ISC, Apache-2.0, BSD, 0BSD, Unlicense, CC0-1.0, BlueOak-1.0.0, OFL-1.1)의 라이선스만 쓴다. `pnpm check`가 검사한다.
  - `pnpm build`가 `dist/THIRD_PARTY_LICENSES.txt`를 만든다. 배포할 때 함께 올린다. 라이선스 원문이 없는 패키지가 있으면 빌드가 실패한다.
  - Claude Code 스킬 중 Impeccable(Apache-2.0)은 LICENSE·NOTICE와 함께 커밋한다. shadcn과 토스 디자인 스킬은 커밋하지 않고 `skills-lock.json`의 고정 버전을 `pnpm skills:install`로 받는다.
- CI에 `frontend check`(check + build)를 추가하고 `dev`, `main`의 필수 체크로 건다.

## 이유

- 사용자가 FE에 익숙하지 않아서, 검증된 부품(shadcn)과 디자인 판단 기준(스킬, DESIGN.md)을 처음부터 갖춘 구조가 필요하다.
- 공개 레포이고 나중에 다른 곳에 배포할 수 있다. 라이선스를 사람이 기억하는 대신 빌드와 CI가 검사하게 한다.
- 토스 디자인 스킬은 스킬 작성자의 글에만 MIT가 적용되고, 정리 대상인 toss.tech 글의 권리는 비바리퍼블리카에 있다. 공개 레포에서 다시 배포하지 않는다.
- 자세한 내용은 `frontend/THIRD_PARTY_NOTICES.md`에 있다.
