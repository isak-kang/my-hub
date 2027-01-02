# 프로젝트 안내

사용자는 프론트엔드와 디자인이 처음이에요. 설명은 쉬운 한국어로 하고, 전문 용어는 풀어 쓰세요.

## 명령어
- 패키지 관리자는 pnpm만 써요.
- 작업을 마치면 `pnpm check`와 `pnpm build`를 통과시키세요.
- 스킬 `shadcn`, `toss-tech-design-v2`가 `.claude/skills/`에 없으면 `pnpm skills:install`로 받으세요. 커밋하지 않는 파일이에요.

## FE가 하는 일의 범위
- 계산, 합계, 페이지네이션, 정렬, 필터, 검색, "오늘"·"이번 달" 같은 날짜 판단은 만들지 마세요. 모두 백엔드가 해요(`../docs/decisions/0005-fe-be-responsibility.md`).
- 필요한 값이 API에 없으면 FE에서 계산하지 말고, 백엔드 API에 필드를 추가하자고 사용자에게 말하세요.
- FE가 하는 일: localStorage에 화면 설정(테마, 마지막 탭, 입력 중인 값) 저장, 시트·토스트·로딩·빈 화면·에러 같은 화면 상태, 쉼표와 날짜 표기 같은 표시 형식, "필수 입력" 같은 즉시 안내.
- 로그인 토큰은 localStorage에 두지 않아요. 백엔드가 httpOnly 쿠키로 줘요.
- `src/features/expenses`의 가짜 서버(`api.ts`)는 예시일 뿐이에요. 그 안의 계산을 따라 하지 마세요.

## API
- 백엔드 API는 `src/api/schema.d.ts`의 타입으로만 불러요. 주소와 응답 모양을 추측해서 쓰지 마세요.
- 백엔드 API가 바뀌면 `pnpm api:types`로 다시 만들고 함께 커밋하세요. 이 파일은 직접 고치지 않아요.
- 요청 주소는 `/api/...`로 써요. 개발 중에는 Vite가 백엔드(8000번 포트)로 넘겨요.

## 라이선스
- 패키지를 추가하기 전에 라이선스를 확인하고, 사용자에게 이유와 함께 알려 주세요. 규칙은 `THIRD_PARTY_NOTICES.md`에 있어요.
- `pnpm license-check`가 실패하면 허용 목록을 고치지 말고 사용자에게 물어보세요.
- 외부 코드, 글꼴, 이미지, 아이콘을 복사해 넣을 때는 출처와 라이선스를 `THIRD_PARTY_NOTICES.md`에 적으세요.
- 토스의 이름, 로고, Toss Product Sans, 토스페이스, TDS 부품과 토스 화면을 그대로 베낀 화면은 넣지 않아요.

## 화면을 만들 때
- 먼저 `DESIGN.md`를 읽고, 화면 설계에는 `toss-tech-design-v2` 스킬을 쓰세요.
- 부품은 `src/components`에서 먼저 찾고, 없으면 shadcn에서 추가하세요.
- 불러오는 중, 빈 화면, 에러 상태를 항상 함께 만드세요.
- 모바일 너비 320px과 다크 모드에서도 확인하세요.

## 코드
- 기능은 `src/features/<기능>`에 화면, 데이터, 테스트를 함께 두세요.
- 한 기능만 쓰는 코드는 그 폴더 안에 두고, 둘 이상이 쓸 때 `src/components`나 `src/lib`로 옮기세요.
- 주소는 `src/app/router.tsx`에 추가하고, 데이터는 `loader`에서 불러오세요.
- 바텀시트는 `overlay-kit`, 짧은 알림은 `sonner`의 `toast`를 쓰세요.
- 색은 `bg-primary`, `text-muted-foreground` 같은 테마 이름으로 쓰세요. 분류 아이콘 색은 예외예요.
- `src/components/ui`는 이 템플릿에 맞게 고친 파일이에요. shadcn 명령으로 덮어쓰지 마세요.
- 서버 데이터를 여러 화면이 나눠 쓰게 되면 TanStack Query, 폼이 복잡해지면 React Hook Form과 Zod를 추가하세요. 그 전에는 넣지 마세요.
