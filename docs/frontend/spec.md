# 프론트엔드 명세

- 최종 수정: 2027-01-02
- 상태: R1, R2
- 근거: [화면정의서](../03-screens.md), [API 명세](../backend/api.md), [에러 코드](../backend/error-codes.md), `frontend/CLAUDE.md`, `frontend/DESIGN.md`

FE는 BE가 준 값을 보여주고 입력을 보낸다. 계산과 판단은 하지 않는다([0005](../decisions/0005-fe-be-responsibility.md)). 이 문서는 화면마다 어느 주소에서 무엇을 부르고, 브라우저에 무엇을 남기는지 정한다.

## 1. 구조

```text
src/
  app/router.tsx          주소 목록, 로그인 확인
  api/schema.d.ts         BE OpenAPI에서 생성 (pnpm api:types, 직접 고치지 않음)
  api/client.ts           API 호출 한곳 (openapi-fetch), 에러 변환
  components/             여러 기능이 같이 쓰는 부품 (탭 바, 상태 화면, 목록 줄)
  lib/format.ts           날짜·시각 표기
  lib/storage.ts          localStorage 키와 읽기·쓰기
  features/
    auth/                 SCR-01, SCR-07
    dashboard/            SCR-02
    schedule/             SCR-03, SCR-04
    todos/                SCR-05, SCR-06
    ledger/               SCR-08 ~ SCR-12, 대시보드 돈 영역의 API
```

- 템플릿의 예시 기능 `features/expenses`, `features/preview`는 R1 구현을 시작할 때 지운다.
- 데이터는 TanStack Router의 `loader`에서 부른다. 저장·삭제 뒤에는 `router.invalidate()`로 다시 부른다.
- TanStack Query는 넣지 않는다. 대시보드의 두 영역은 loader에서 동시에 부르고 실패를 영역마다 따로 잡는다([0008](../decisions/0008-dashboard-area-apis.md)).

> 미정: API 호출에 openapi-fetch(MIT)를 쓸지. 생성된 타입을 주소·요청·응답에 그대로 연결해 주는 작은 라이브러리다. 쓰지 않으면 같은 일을 하는 `fetch` 감싸기 함수를 직접 만든다. 이 문서는 쓴다고 보고 적었다.

## 2. API 호출

- 모든 호출은 `api/client.ts`를 거친다. 주소는 `/api/...`, 쿠키를 보내도록 `credentials: "same-origin"`.
- 응답 envelope에서 `data`를 꺼내 돌려준다.
- 실패하면 `ApiError { status, code, message }`를 던진다. 화면은 `message`를 그대로 보여준다.
- 401 `UNAUTHORIZED`가 오면 어느 화면이든 `/login?next=<지금 주소>`로 보낸다.
- 403 `FORBIDDEN`은 토스트로 `message`를 보여준다.
- 네트워크 자체가 실패하면 공통 문구 "연결할 수 없어요. 잠시 뒤 다시 시도해 주세요"를 쓴다(BE가 답하지 못했으므로 FE 문구).

## 3. 주소와 로그인 확인

| 주소 | 화면 | 로그인 | loader가 부르는 API |
|---|---|---|---|
| `/login?next=&error=` | SCR-01 | X | API-03(이미 로그인했는지), `error`가 있으면 API-05 |
| `/` | SCR-02 | O | API-10, API-30 |
| `/schedule?date=&view=` | SCR-03 | O | API-11, `view=month`면 API-18 |
| `/schedule/new?date=` | SCR-04 | O | API-17 (`date`는 있으면 넘김) |
| `/schedule/$eventId` | SCR-04 | O | API-13 |
| `/todos?tab=` | SCR-05 | O | API-20 |
| `/todos/new` | SCR-06 | O | API-28 |
| `/todos/$todoId` | SCR-06 | O | API-22 (선택지 `due_options` 포함) |
| `/me` | SCR-07 | O | API-03 |
| `/ledger?month=&category=` | SCR-08 | O | API-31 |
| `/ledger/new?month=` | SCR-09 | O | API-32 |
| `/ledger/$transactionId` | SCR-09 | O | API-34 |
| `/ledger/categories` | SCR-10 | O | API-40 |
| `/ledger/subscriptions` | SCR-11 | O | API-50 |
| `/ledger/subscriptions/new` | SCR-12 | O | API-51 |
| `/ledger/subscriptions/$subscriptionId` | SCR-12 | O | API-53 |

- 로그인이 필요한 주소는 공통 부모 route의 `beforeLoad`에서 API-03을 한 번 부른다. 결과(내 정보)는 router context에 두고 하위 화면이 쓴다. 401이면 `/login?next=...`로 보낸다.
- `/login`에서 이미 로그인돼 있으면(API-03 성공) `next` 또는 `/`로 보낸다.
- `next` 검사: BE와 같은 규칙이다. 앱 주소(`/`, `/schedule`, `/todos`, `/ledger`, `/me`와 그 아래)로 시작하는 경로만 쓰고, `\`, 제어 문자, `//`로 시작, `:`가 있으면 `/`로 바꾼다. 이동은 `window.location`이 아니라 router로 한다. 로그인 링크에 붙일 때는 URL 인코딩한다.
- 탭 바는 `/`, `/schedule`, `/todos`, `/ledger`, `/me`에만 보인다. 만들기·고치기 화면에서는 숨긴다.
- `view`, `tab`, `date`는 주소에 남겨 뒤로 가기와 새로고침에 유지한다. `view`, `tab`이 주소에 없으면 localStorage의 마지막 값, 그것도 없으면 기본값(`day`, `open`)을 쓴다. `date`가 없으면 빼고 부른다(BE가 오늘로).

## 4. 브라우저에 남기는 값 (localStorage)

| 키 | 값 | 쓰는 화면 | 지우는 때 |
|---|---|---|---|
| `theme` | `system`, `light`, `dark` | SCR-07, 모든 화면 | 없음 (템플릿 `ThemeProvider`의 키 그대로) |
| `myhub.schedule.view` | `day`, `week`, `month` | SCR-03 | 없음 |
| `myhub.todos.tab` | `open`, `done` | SCR-05 | 없음 |
| `myhub.draft.event` | 작성 중인 일정 JSON (`{id 또는 "new", 입력값}`) | SCR-04 | 저장 성공, "저장하지 않고 나가기" |
| `myhub.draft.todo` | 작성 중인 할 일 JSON | SCR-06 | 같음 |
| `myhub.draft.transaction` | 작성 중인 기록 JSON | SCR-09 | 같음 |
| `myhub.draft.subscription` | 작성 중인 정기 결제 JSON | SCR-12 | 같음 |

- 키 이름과 읽기·쓰기는 `lib/storage.ts` 한곳에 둔다. 값이 망가져 있으면 버리고 기본값을 쓴다.
- 작성 중인 값에는 사용자 id(`owner`)를 함께 둔다. 로그인을 확인할 때 다른 사용자의 값은 지운다(NFR-01).
- 로그인 정보, 사용자 데이터 목록은 localStorage에 두지 않는다.
- 작성 중인 값은 그 화면을 다시 열었을 때만 채운다. 다른 일정의 고치기 화면에는 쓰지 않는다(`id`가 다르면 버린다).

## 5. 표시 형식 (`lib/format.ts`)

BE는 `2027-01-02`, `10:00` 같은 값을 준다. FE는 모양만 바꾼다(`Intl.DateTimeFormat("ko-KR")`).

- 주의: `new Date("2027-01-02")`는 UTC 자정이라, 브라우저 시간대에 따라 하루 전 날짜가 나올 수 있다. `lib/format.ts`는 연·월·일을 직접 나눠 `timeZone: "UTC"`로 표기한다. 시험은 시간대를 바꿔 가며(예: `TZ=America/Los_Angeles`) 돌린다.

| 값 | 표기 | 쓰는 곳 |
|---|---|---|
| 날짜 | "1월 2일 토요일" | SCR-02 제목, SCR-03 날짜 이동, 한 주 보기 묶음 |
| 기간 | "12월 28일 – 1월 3일" | SCR-03 한 주 보기 |
| 시각 | "10:00" (그대로) | 일정 목록 |
| 시각 범위 | "10:00 – 11:00", 종일이면 "종일" | SCR-03 목록 |
| 금액 | "482,300원", 잔액 변화는 "+120,000원" | SCR-02, 08, 11 |
| 달 | "2027년 1월" | SCR-08, SCR-03 한 달 보기 |
| 종일 | "종일" | 시간 칸 |
| 끝 시각 `24:00` | "24:00" (그대로) | 일정 목록 |

- "오늘", "어제까지", "진행 중" 같은 판단은 FE가 하지 않는다. BE의 `is_today`, `is_ongoing`, `due_status`, `due_label`, `done_label`을 쓴다.
- BE가 준 판단 값을 정해진 낱말로 바꾸는 것은 표시다: `is_ongoing` → "진행 중", `due_status: overdue` → "지남", `is_today` → "· 오늘" ([0005 보완](../decisions/0005-fe-be-responsibility.md)).
- 날짜에서 요일을 붙이는 것, 연도를 생략하는 것은 표기라서 FE가 한다.

## 6. 화면별

### SCR-01 로그인 (`features/auth`)

- "Google로 계속하기"는 `<a href="/api/auth/google/login?next=...">`다. `fetch`로 부르지 않는다.
- `error`가 있으면 API-05의 문구를 버튼 위에 안내 상자로 보여준다. 코드별로 나누지 않고 받은 문구를 그대로 쓴다.
    - 예: 막힌 계정(`IDENTITY_001`)은 "이용이 제한된 계정이에요." 버튼은 그대로 두어 다른 계정으로 다시 시도할 수 있다.
- 쓰던 중 막히면 다음 요청이 401 `UNAUTHORIZED`라서 다른 401과 같이 SCR-01로 간다. FE가 따로 할 일은 없다.

> 미정: 구글 버튼은 구글 브랜드 가이드의 로고와 색을 따른다. 로고 파일은 구글이 배포한 것을 쓰고 출처를 `THIRD_PARTY_NOTICES.md`에 적는다.

### SCR-02 대시보드 (`features/dashboard`)

- API-10 하나로 그린다. 제목 날짜는 `today`를 표기한다.
- 오늘 일정: `events`, 제목에 `event_count`, `is_ongoing`이면 "진행 중" 표시.
- 할 일: `todos`, 제목에 `todo_count`, 마감 표시는 `due_label`, `due_status`가 `overdue`면 경고 색과 "지남"을 함께(색만으로 전하지 않음). `todo_more_count > 0`이면 "할 일 N개 더 보기".
- 할 일 영역 제목은 "오늘까지 할 일 {todo_count}개"다. 할 일 화면의 "남은 할 일"과 다른 수다.
- 영역을 누르면 `/schedule`(오늘), `/todos`로 간다.
- 다시 부르기: 앱으로 돌아왔을 때(`visibilitychange`)와 `refresh_at`에. 그래야 "진행 중"과 오늘이 맞는다.
- 실패하면 그 영역에만 에러와 다시 시도를 보여준다(FR-DASH-07). 제목 날짜는 오늘 영역이 실패하면 돈 영역의 `today`를 쓴다.
- 빈 화면: `events`가 비면 "오늘은 일정이 없어요", `todos`가 비면 "남은 할 일이 없어요".

### SCR-03 일정 (`features/schedule`)

- API-11(`date`, `view`). 이전·다음은 응답의 `prev_date`, `next_date`로 주소를 바꾼다. "오늘"은 `date`를 빼고 부른다(BE가 오늘로).
- 다시 부르기는 SCR-02와 같다(`refresh_at`, 앱으로 돌아왔을 때).
- 한 주 보기: `days` 7개를 차례로, `is_today`인 날은 "· 오늘"과 강조. 일정이 없는 날은 날짜만 흐리게 보여준다.
- 빈 화면(하루 보기에서 `events`가 빔): "이날은 일정이 없어요" + 일정 만들기.
- + 버튼: `/schedule/new?date=<new_event_date>`. 기본 날짜는 BE가 정한다(API-11의 `new_event_date`).

### SCR-04 일정 만들기·고치기 (`features/schedule`)

- 고치기: API-13의 값으로 채운다. 만들기: API-17의 기본값(날짜, 종일, 시작·끝 시간)으로 채운다. 주소에 `date`가 없어도 FE가 날짜를 정하지 않는다.
- 저장: 만들기 API-12, 고치기 API-14. 성공하면 토스트 "일정을 저장했어요", `/schedule?date=<저장한 날짜>`로.
- 지우기: API-15 → 토스트 "일정을 지웠어요" + "되돌리기"(API-16) → 목록으로.
- 즉시 안내: 제목이 비면 "제목을 입력해 주세요"(저장 버튼을 눌렀을 때). 나머지 검증은 BE 응답을 입력칸 아래에 보여준다.
- 브라우저의 시간 입력칸은 `24:00`을 고를 수 없다. 그래서 끝 시간 아래에 "자정까지" 켜기를 두고, 켜면 `end_time`을 `"24:00"`으로 보낸다.

| 에러 코드 | 보여줄 칸 |
|---|---|
| `SCHEDULE_002`, `003` | 제목 |
| `SCHEDULE_004` | 시작 시간, 끝 시간 |
| `SCHEDULE_005` | 끝 시간 |
| `SCHEDULE_006` | 메모 |
| `VALIDATION_ERROR` | 화면 위 안내 |

- 입력이 바뀐 뒤 나가려 하면 "저장하지 않고 나갈까요?"를 시트로 묻는다(overlay-kit).

### SCR-05 할 일 (`features/todos`)

- API-20(`status` = 탭). 탭 제목 "남은 할 일 {open_count}".
- 아래로 내려 끝에 닿으면 `next_cursor`로 다음을 부른다. `next_cursor`가 `null`이면 더 부르지 않는다.
- 끝내기·되돌리기·삭제·되돌리기 뒤에는 목록을 첫 페이지부터 다시 부른다(`open_count`도 함께 바뀐다). FE가 수를 직접 빼거나 더하지 않는다. 여러 페이지를 이어 붙인 상태를 맞추기가 번거로워지면 TanStack Query를 다시 검토한다.
- 체크: 남은 할 일은 API-26, 끝낸 할 일은 API-27. 누르면 바로 목록에서 빼고(화면 상태), 실패하면 되돌리고 토스트 "바꾸지 못했어요. 다시 시도해 주세요". 성공하면 토스트 "할 일을 끝냈어요" + "되돌리기"(API-27).
- 마감 표시: `due_label`, `overdue`면 경고 색과 글자. 끝낸 탭은 `done_label`.
- 빈 화면: "남은 할 일이 없어요", "아직 끝낸 할 일이 없어요".

### SCR-06 할 일 만들기·고치기 (`features/todos`)

- 마감일 칸은 만들기는 API-28의 `options`, 고치기는 API-22의 `due_options`를 순서대로 버튼으로 그린다. 고른 버튼 아래에 그 `description`을 보여준다. "날짜 고르기"를 고르면 날짜 입력이 나온다.
- 고치기: API-22의 `due_preset`으로 버튼을 골라 둔다. 마감일 칸을 건드리지 않고 저장하면 `due_preset: "keep"`을 보낸다.
- 저장: API-21, API-23에 `due_preset`(+ `date`면 `due_date`). 성공하면 `/todos`로.
- 작성 중인 값(`myhub.draft.todo`)에는 고른 선택지(`today` 등)를 남긴다. 다음 날 이어서 저장하면 그날 기준의 "오늘"이 된다.
- 지우기·되돌리기·나가기 확인은 SCR-04와 같다(API-24, API-25).

| 에러 코드 | 보여줄 칸 |
|---|---|
| `SCHEDULE_002`, `003` | 제목 |
| `SCHEDULE_008` | 마감일 |
| `SCHEDULE_006` | 메모 |
| `VALIDATION_ERROR` | 화면 위 안내 |

### SCR-07 내 정보 (`features/auth`)

- router context의 내 정보(API-03)를 쓴다. `picture_url`이 없으면 이름의 첫 글자를 보여준다.
- 다크 모드: 템플릿의 `ThemeProvider`(`theme` 키).
- 오픈소스 라이선스: 배포된 `/THIRD_PARTY_LICENSES.txt`를 새 탭으로 연다.
- 로그아웃: 확인 시트 → API-04 → `/login`.

### SCR-08 ~ SCR-12 가계부 (`features/ledger`)

- 합계, 비율, 누적, 정렬은 BE 값을 그대로 쓴다. 비율 막대의 너비는 `percent`다.
- 금액 입력칸은 숫자만 남기고 쉼표를 붙여 보여준다. 보낼 때는 정수다.
- 분류 추가·이름 고치기는 바텀시트에서 한다. 성공하면 목록을 다시 부른다.

| 에러 코드 | 보여줄 칸 |
|---|---|
| `LEDGER_002`, `003` | 금액 |
| `LEDGER_004` | 분류 |
| `LEDGER_005` | 메모 |
| `LEDGER_006` | 날짜 |
| `LEDGER_009`~`011` | 분류 이름 |
| `LEDGER_013`, `014` | 정기 결제 이름 |
| `LEDGER_015` | 납부일 |
| `LEDGER_016` | 납부 월 |

## 7. 공통 부품

| 부품 | 위치 | 쓰는 화면 |
|---|---|---|
| 탭 바 | `components/tab-bar.tsx` | SCR-02, 03, 05, 07 |
| 상태 화면 (빈 화면, 에러) | `components/states.tsx` (있음) | 모든 화면 |
| 뼈대 (불러오는 중) | `components/ui/skeleton.tsx` (있음) | 모든 목록 |
| 목록 줄 | `components/list-row.tsx` (있음) | 일정, 할 일 |
| 확인 시트 | overlay-kit + `components/ui/drawer.tsx` | SCR-04, 06, 07 |
| 토스트 | sonner | 저장, 삭제, 되돌리기 |
| + 버튼 | `components/fab.tsx` | SCR-03, 05 |

- 새 shadcn 부품이 필요하면(예: 날짜 입력, 체크박스, 탭) 추가하기 전에 라이선스와 이유를 사용자에게 알린다.

## 8. 시험

| 무엇 | 방법 |
|---|---|
| 401이면 로그인 화면으로, 로그인 뒤 `next`로 돌아온다 | 화면 시험 (가짜 API) |
| 에러 코드가 맞는 입력칸 아래에 보인다 | 화면 시험 |
| localStorage 값이 망가져도 기본값으로 연다 | `lib/storage` 단위 시험 |
| 날짜 표기 | `lib/format` 단위 시험 |
| 할 일 체크 실패 시 되돌아간다 | 화면 시험 |

- 시험에서 API는 가짜로 바꾼다. 실제 BE를 부르지 않는다.

## 9. 변경 기록

- 2027-01-02: R1 명세
- 2027-01-02: 검토 반영 (`next` 검사, 날짜 표기 시간대, API-17, `due_options`, `keep`, 다시 부르기, 목록 새로고침)
- 2027-01-02: 막힌 계정 안내(`IDENTITY_001`), 막힌 뒤의 401
- 2027-01-03: R2 (가계부, 정기 결제, 대시보드 돈 영역, 월 달력)
