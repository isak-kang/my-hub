# 에러 코드

- 최종 수정: 2027-01-02
- 상태: R1, R2 (identity, schedule, ledger)
- 근거: [API 명세](api.md), `backend/agent/rules/api-response.md`

## 규칙

- 형식은 `{CTX}_{NNN}`이다(FastDDD 규칙). 번호는 이어서 붙이고, 지운 번호는 다시 쓰지 않는다. 릴리스한 뒤에는 뜻을 바꾸지 않는다.
- 정의는 `app/contexts/{ctx}/domain/errors.py`의 `{Ctx}ErrorCode` enum에 `(HTTP status, code, 문구)`로 둔다.
- **문구는 사용자에게 그대로 보여준다.** 한국어 "~해요"체로, 무슨 일인지와 다음에 할 일을 쓴다(NFR-09). 템플릿 예시의 영어 문구는 쓰지 않는다.
- 문구에 개인 정보(이메일, 제목, 메모)를 넣지 않는다. 로그에도 남기지 않는다(NFR-04).
- 다른 사용자의 데이터는 "없음"과 같은 코드로 답한다.

## 공통 코드

`app/shared/exceptions/error_code.py`에 이미 있는 코드다. 문구만 정한다.

| HTTP | 코드 | 문구 | 언제 |
|---:|---|---|---|
| 401 | `UNAUTHORIZED` | 로그인이 필요해요. | 세션 쿠키가 없거나 끝났음, 막힌 사용자(`users.status = blocked`). FE는 SCR-01로 보낸다 |
| 403 | `FORBIDDEN` | 요청을 처리할 수 없어요. 앱을 새로고침해 주세요. | `Origin` 검사 실패 (CSRF) |
| 422 | `VALIDATION_ERROR` | 입력한 값을 확인해 주세요. | 필드 타입·날짜 형식 오류 (스키마 검증) |
| 500 | `COMMON_INTERNAL_SERVER_ERROR` | 잠시 문제가 생겼어요. 잠시 뒤 다시 시도해 주세요. | 예상하지 못한 오류 |

## identity

로그인 실패는 API 응답이 아니라 `302 /login?error={코드}`로 전해지고, 문구는 API-05로 받는다. 그래서 아래 HTTP 상태는 실제로 보내지 않고, 코드를 구분하는 데만 쓴다.

| HTTP | 코드 | 이름 | 문구 | 언제 |
|---:|---|---|---|---|
| 403 | `IDENTITY_001` | `USER_BLOCKED` | 이용이 제한된 계정이에요. | 로그인한 구글 계정의 사용자가 `blocked` (FR-AUTH-02) |
| 400 | `IDENTITY_002` | `LOGIN_FAILED` | 로그인하지 못했어요. 다시 시도해 주세요. | 사용자가 구글 화면에서 취소, 구글이 `error`를 돌려줌, 모르는 코드 |
| 400 | `IDENTITY_003` | `LOGIN_EXPIRED` | 로그인 시간이 지났어요. 다시 시도해 주세요. | `state`가 없거나 만료(10분), `myhub_login` 쿠키가 없거나 맞지 않음(다른 브라우저에서 연 콜백) |
| 502 | `IDENTITY_004` | `GOOGLE_UNAVAILABLE` | 구글에 연결하지 못했어요. 잠시 뒤 다시 시도해 주세요. | 토큰 교환 실패, ID 토큰 검증 실패 |
| 403 | `IDENTITY_005` | `EMAIL_NOT_VERIFIED` | 구글에서 확인된 이메일로만 로그인할 수 있어요. | `email_verified`가 거짓 |

## schedule

| HTTP | 코드 | 이름 | 문구 | 언제 |
|---:|---|---|---|---|
| 404 | `SCHEDULE_001` | `EVENT_NOT_FOUND` | 일정을 찾을 수 없어요. | 없거나, 지웠거나, 다른 사용자의 일정 |
| 400 | `SCHEDULE_002` | `TITLE_REQUIRED` | 제목을 입력해 주세요. | 공백을 지운 제목이 빈 값 |
| 400 | `SCHEDULE_003` | `TITLE_TOO_LONG` | 제목은 100자까지 쓸 수 있어요. | 제목 100자 초과 |
| 400 | `SCHEDULE_004` | `TIME_REQUIRED` | 시작 시간과 끝 시간을 골라 주세요. | 종일이 아닌데 시간이 빠짐 |
| 400 | `SCHEDULE_005` | `END_BEFORE_START` | 끝 시간은 시작 시간보다 늦어야 해요. 시간을 다시 골라 주세요. | `end_time <= start_time` |
| 400 | `SCHEDULE_006` | `MEMO_TOO_LONG` | 메모는 1,000자까지 쓸 수 있어요. | 메모 1,000자 초과 |
| 404 | `SCHEDULE_007` | `TODO_NOT_FOUND` | 할 일을 찾을 수 없어요. | 없거나, 지웠거나, 다른 사용자의 할 일 |
| 400 | `SCHEDULE_008` | `DUE_DATE_REQUIRED` | 마감일을 골라 주세요. | `due_preset`이 `date`인데 `due_date`가 없음 |
| 409 | `SCHEDULE_009` | `RESTORE_EXPIRED` | 되돌릴 수 있는 시간이 지났어요. | 지운 지 10분이 지난 뒤 되돌리기 |
| 400 | `SCHEDULE_010` | `INVALID_CURSOR` | 목록을 다시 불러와 주세요. | 해석할 수 없는 `cursor` |

## ledger

| HTTP | 코드 | 이름 | 문구 | 언제 |
|---:|---|---|---|---|
| 404 | `LEDGER_001` | `TRANSACTION_NOT_FOUND` | 기록을 찾을 수 없어요. | 없거나, 지웠거나, 다른 사용자의 기록 |
| 400 | `LEDGER_002` | `AMOUNT_REQUIRED` | 금액을 1원 이상 입력해 주세요. | 0 이하 |
| 400 | `LEDGER_003` | `AMOUNT_TOO_LARGE` | 금액은 100억 원까지 쓸 수 있어요. | 100억 초과 |
| 400 | `LEDGER_004` | `CATEGORY_REQUIRED` | 분류를 골라 주세요. | 없거나, 다른 사용자의 분류이거나, 지출·수입이 맞지 않음 |
| 400 | `LEDGER_005` | `MEMO_TOO_LONG` | 메모는 1,000자까지 쓸 수 있어요. | |
| 400 | `LEDGER_006` | `DATE_OUT_OF_RANGE` | 날짜는 2000년부터 2100년까지 쓸 수 있어요. | |
| 409 | `LEDGER_007` | `RESTORE_EXPIRED` | 되돌릴 수 있는 시간이 지났어요. | 지운 지 10분이 지남 |
| 404 | `LEDGER_008` | `CATEGORY_NOT_FOUND` | 분류를 찾을 수 없어요. | 고치거나 거를 분류가 없음 |
| 400 | `LEDGER_009` | `CATEGORY_NAME_REQUIRED` | 분류 이름을 입력해 주세요. | |
| 400 | `LEDGER_010` | `CATEGORY_NAME_TOO_LONG` | 분류 이름은 20자까지 쓸 수 있어요. | |
| 409 | `LEDGER_011` | `CATEGORY_NAME_TAKEN` | 이미 있는 분류 이름이에요. | 지출끼리, 수입끼리 같은 이름 |
| 404 | `LEDGER_012` | `SUBSCRIPTION_NOT_FOUND` | 정기 결제를 찾을 수 없어요. | |
| 400 | `LEDGER_013` | `SUBSCRIPTION_NAME_REQUIRED` | 이름을 입력해 주세요. | |
| 400 | `LEDGER_014` | `SUBSCRIPTION_NAME_TOO_LONG` | 이름은 50자까지 쓸 수 있어요. | |
| 400 | `LEDGER_015` | `BILLING_DAY_INVALID` | 납부일은 1일부터 31일까지 고를 수 있어요. | |
| 400 | `LEDGER_016` | `BILLING_MONTH_INVALID` | 납부하는 달을 골라 주세요. | 매년인데 달이 없거나 1~12가 아님 |
| 409 | `LEDGER_017` | `SUBSCRIPTION_CHANGED` | 방금 다른 곳에서 바뀌었어요. 다시 시도해 주세요. | 동시에 고쳐서 3번 다시 해도 저장하지 못함 |

## FE가 따로 다루는 코드

| 코드 | FE 동작 |
|---|---|
| `UNAUTHORIZED` | 문구 없이 SCR-01로 이동 (`next`에 지금 주소) |
| `IDENTITY_001`~`005` | SCR-01의 버튼 위 안내 상자에 API-05의 문구. 다른 계정으로 다시 시도할 수 있다 |
| `FORBIDDEN` | 토스트로 문구 |
| `SCHEDULE_002`~`006`, `008` | 해당 입력칸 아래에 문구 (`004`는 시작·끝 시간 칸 모두) |
| `SCHEDULE_001`, `007` | 고치기 화면이면 토스트 후 목록으로 |
| `SCHEDULE_009` | 토스트로 문구 |
| `SCHEDULE_010` | 목록을 처음부터 다시 불러온다 |
| `LEDGER_002`~`006`, `009`~`011`, `013`~`016` | 해당 입력칸 아래에 문구 |
| `LEDGER_001`, `012` | 고치기 화면이면 토스트 후 목록으로 |
| 그 밖 | 화면의 에러 상태에 문구 + 다시 시도 |

- 입력칸과 코드의 연결(`SCHEDULE_002` → 제목 칸)은 FE 명세에 적는다.
- `IDENTITY_001`은 릴리스 전이라 뜻을 바꿨다(`NOT_ALLOWED` → `USER_BLOCKED`). 허용 목록을 없앴기 때문이다.

## 변경 기록

- 2027-01-02: R1 코드 (IDENTITY_001~005, SCHEDULE_001~010), 공통 코드 문구
- 2027-01-02: `IDENTITY_001`을 `USER_BLOCKED`로, `UNAUTHORIZED`에 막힌 사용자
- 2027-01-03: R2 코드 (LEDGER_001~017)
