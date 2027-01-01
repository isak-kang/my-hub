# My Hub 프론트엔드

TypeScript, Vite, React, Tailwind CSS, shadcn/ui로 만든 모바일 우선 화면이에요.
토스가 공개한 디자인 글의 원칙을 참고했고, 토스와는 관계없어요. 디자인 기준은 [DESIGN.md](DESIGN.md)에 있어요.

## 시작하기

Node.js 24 이상과 pnpm이 필요해요. 백엔드 API 타입을 만들 때 `../backend`의 uv 환경도 써요.

```bash
pnpm install
pnpm skills:install   # Claude Code 스킬(shadcn, 토스 디자인) 받기. 처음 한 번
pnpm dev
```

터미널에 나온 주소를 브라우저에서 여세요. 부품을 모아 보려면 주소 뒤에 `/preview`를 붙이세요.
개발 중에는 `/api` 요청이 백엔드(`http://localhost:8000`)로 넘어가요. 백엔드는 `cd ../backend && uv run uvicorn main:app --reload`로 켜요.

## 명령어

| 명령 | 하는 일 |
| --- | --- |
| `pnpm dev` | 개발 서버 켜기 |
| `pnpm check` | 타입, 린트, 테스트, API 타입 최신 여부, 라이선스를 한 번에 검사 |
| `pnpm build` | 배포할 파일을 `dist`에 만들기. 외부 라이선스 모음 `dist/THIRD_PARTY_LICENSES.txt`도 함께 만들어요 |
| `pnpm api:types` | 백엔드 API가 바뀌면 `src/api/schema.d.ts`를 다시 만들기 |
| `pnpm format` | 코드 모양 정리 |
| `pnpm dlx shadcn@latest add dialog` | 부품 추가 (예: dialog) |

## API 타입

`src/api/schema.d.ts`는 백엔드 코드에서 바로 뽑은 OpenAPI 명세로 만든 파일이라 직접 고치지 않아요.
백엔드 API를 바꾼 뒤 `pnpm api:types`를 실행하고 함께 커밋해요. 잊으면 `pnpm check`와 CI가 알려 줘요.

```ts
import type { components } from "@/api/schema"

type Health = components["schemas"]["HealthResponse"]
```

## 라이선스

배포할 때는 `dist/THIRD_PARTY_LICENSES.txt`를 함께 올려요. 무엇을 왜 이렇게 하는지는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)에 있어요.

## Claude Code와 함께 쓰기

- 화면 만들기: "토스 디자인 스킬을 참고해서 설정 화면 만들어줘"
- 디자인 점검: `/impeccable critique 설정 화면`
- 코드 점검: 아래를 한 번 설치한 뒤 `/frontend-fundamentals:review`

```
/plugin marketplace add toss/frontend-fundamentals
/plugin install frontend-fundamentals@toss
```

## 폴더 구조

```
src/
├── api/schema.d.ts     백엔드 API 타입 (생성 파일)
├── app/router.tsx      주소와 화면 연결
├── components/         여러 화면이 함께 쓰는 부품
│   └── ui/             shadcn 부품
├── features/           기능별 폴더. 화면, 데이터, 테스트를 함께 둬요
│   ├── expenses/       예시: 목록, 입력, 완료 (실제 기능이 생기면 지워요)
│   └── preview/        부품 모아 보기
├── lib/                날짜, 금액 표시 같은 작은 함수
└── index.css           색, 글꼴, 둥글기
licenses/               패키지에 빠진 라이선스 원문
scripts/                API 타입 생성, 라이선스 검사
```

예시 데이터는 `src/features/expenses/api.ts`에 있는 가짜 서버에서 와요. 새로고침하면 처음으로 돌아가요.
