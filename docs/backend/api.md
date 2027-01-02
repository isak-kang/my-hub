# API 명세

- 최종 수정: 2027-01-02
- 상태: R1, R2 (identity, schedule, ledger)
- 근거: [백엔드 명세](spec.md), [화면정의서](../03-screens.md), [에러 코드](error-codes.md)

## 원칙

- 구현 전에는 이 문서가, 구현 후에는 백엔드가 내보내는 OpenAPI(`/openapi.json`)가 원본이다. 구현이 끝나면 이 문서에는 목록과 설계 이유만 남긴다.
- FE는 OpenAPI에서 생성한 타입으로만 호출한다.
- 응답은 FastDDD envelope이다. 성공이든 실패든 `data` 키가 있다. 에러 문구(`message`)는 화면에 그대로 보여준다.
- 응답은 FE가 계산 없이 보여줄 수 있는 모양이다: 정렬, 개수, 날짜 판단, 마감 표시는 BE가 끝낸다([0005](../decisions/0005-fe-be-responsibility.md)). 날짜 표기(`2027-01-02` → "1월 2일 토요일")는 FE가 한다.
- 날짜는 `YYYY-MM-DD`, 시각(하루 안)은 `HH:MM`, 기록 시각은 UTC ISO 8601(`2027-01-02T01:30:00Z`).
- 필드 이름은 snake_case다. 금액은 원 단위 정수다(R2).

```json
{"status": 200, "code": "COMMON_SUCCESS", "message": "", "data": {}}
{"status": 404, "code": "SCHEDULE_001", "message": "일정을 찾을 수 없어요.", "data": null}
```

## 공통

| 항목 | 규칙 |
|---|---|
| 인증 | 표의 "로그인" 칸이 O면 세션 쿠키(`__Host-myhub_session`)가 필요하다. 없거나 끝났으면 401 `UNAUTHORIZED` |
| CSRF | 쿠키가 실린 POST, PUT, PATCH, DELETE는 `Origin`이 `APP_BASE_URL`과 같아야 한다. 아니면 403 `FORBIDDEN`. 브라우저가 자동으로 붙이므로 FE가 할 일은 없다 |
| 본문 형식 | `Content-Type: application/json` |
| 입력 형식 오류 | 필드 타입·날짜 형식이 틀리면 422 `VALIDATION_ERROR` |
| 없는 데이터, 남의 데이터 | 모두 404 (context별 코드) |
| 목록 나눠 받기 | 요청 `cursor`, `limit`(기본 30, 100을 넘으면 100) → 응답 `items`, `next_cursor`(`null`이면 끝) |
| 다시 부를 시각 | 날짜·진행 중 판단이 든 응답은 `refresh_at`(UTC)을 준다. 화면이 열려 있으면 그 시각에 다시 부른다 |

## 엔드포인트 목록

| ID | 메서드 | 경로 | 로그인 | 화면 | 요구사항 |
|---|---|---|---|---|---|
| API-01 | GET | `/api/auth/google/login` | X | SCR-01 | FR-AUTH-01 |
| API-02 | GET | `/api/auth/google/callback` | X | (구글이 부름) | FR-AUTH-01, 02, 07 |
| API-03 | GET | `/api/auth/me` | O | 모든 화면, SCR-07 | FR-AUTH-04, 05 |
| API-04 | POST | `/api/auth/logout` | 선택 | SCR-07 | FR-AUTH-03 |
| API-05 | GET | `/api/auth/login-errors/{code}` | X | SCR-01 | FR-AUTH-02 |
| API-10 | GET | `/api/schedule/today` | O | SCR-02 | FR-DASH-02 |
| API-11 | GET | `/api/schedule/events` | O | SCR-03 | FR-SCH-03 |
| API-12 | POST | `/api/schedule/events` | O | SCR-04 | FR-SCH-01 |
| API-13 | GET | `/api/schedule/events/{event_id}` | O | SCR-04 | FR-SCH-02 |
| API-14 | PUT | `/api/schedule/events/{event_id}` | O | SCR-04 | FR-SCH-02 |
| API-15 | DELETE | `/api/schedule/events/{event_id}` | O | SCR-04 | FR-SCH-02 |
| API-16 | POST | `/api/schedule/events/{event_id}/restore` | O | SCR-04 토스트 | FR-SCH-02 |
| API-17 | GET | `/api/schedule/events/defaults` | O | SCR-04 (만들기) | FR-SCH-01 |
| API-18 | GET | `/api/schedule/calendar` | O | SCR-03 | FR-SCH-09 |
| API-20 | GET | `/api/schedule/todos` | O | SCR-05 | FR-SCH-07 |
| API-21 | POST | `/api/schedule/todos` | O | SCR-06 | FR-SCH-04 |
| API-22 | GET | `/api/schedule/todos/{todo_id}` | O | SCR-06 | FR-SCH-06 |
| API-23 | PUT | `/api/schedule/todos/{todo_id}` | O | SCR-06 | FR-SCH-06 |
| API-24 | DELETE | `/api/schedule/todos/{todo_id}` | O | SCR-06 | FR-SCH-06 |
| API-25 | POST | `/api/schedule/todos/{todo_id}/restore` | O | SCR-06 토스트 | FR-SCH-06 |
| API-26 | POST | `/api/schedule/todos/{todo_id}/complete` | O | SCR-05 | FR-SCH-05 |
| API-27 | POST | `/api/schedule/todos/{todo_id}/reopen` | O | SCR-05 | FR-SCH-05 |
| API-28 | GET | `/api/schedule/todos/due-options` | O | SCR-06 (만들기) | FR-SCH-04 |
| API-30 | GET | `/api/ledger/summary` | O | SCR-02 | FR-DASH-03 |
| API-31 | GET | `/api/ledger/month` | O | SCR-08 | FR-LED-04, 05, 08 |
| API-32 | GET | `/api/ledger/transactions/defaults` | O | SCR-09 | FR-LED-01 |
| API-33 | POST | `/api/ledger/transactions` | O | SCR-09 | FR-LED-01 |
| API-34 | GET | `/api/ledger/transactions/{transaction_id}` | O | SCR-09 | FR-LED-02 |
| API-35 | PUT | `/api/ledger/transactions/{transaction_id}` | O | SCR-09 | FR-LED-02 |
| API-36 | DELETE | `/api/ledger/transactions/{transaction_id}` | O | SCR-09 | FR-LED-02 |
| API-37 | POST | `/api/ledger/transactions/{transaction_id}/restore` | O | SCR-09 토스트 | FR-LED-02 |
| API-40 | GET | `/api/ledger/categories` | O | SCR-10 | FR-LED-03 |
| API-41 | POST | `/api/ledger/categories` | O | SCR-10 | FR-LED-03 |
| API-42 | PUT | `/api/ledger/categories/{category_id}` | O | SCR-10 | FR-LED-03 |
| API-50 | GET | `/api/ledger/subscriptions` | O | SCR-11 | FR-SUB-07 |
| API-51 | GET | `/api/ledger/subscriptions/defaults` | O | SCR-12 | FR-SUB-01 |
| API-52 | POST | `/api/ledger/subscriptions` | O | SCR-12 | FR-SUB-01 |
| API-53 | GET | `/api/ledger/subscriptions/{subscription_id}` | O | SCR-12 | FR-SUB-02 |
| API-54 | PUT | `/api/ledger/subscriptions/{subscription_id}` | O | SCR-12 | FR-SUB-02 |
| API-55 | DELETE | `/api/ledger/subscriptions/{subscription_id}` | O | SCR-12 | FR-SUB-02 |
| API-56 | POST | `/api/ledger/subscriptions/{subscription_id}/restore` | O | SCR-12 토스트 | FR-SUB-02 |
| API-57 | POST | `/api/ledger/subscriptions/{subscription_id}/pause` | O | SCR-12 | FR-SUB-02 |
| API-58 | POST | `/api/ledger/subscriptions/{subscription_id}/resume` | O | SCR-12 | FR-SUB-02 |

## identity

### API-01 구글 로그인 시작

- 쿼리: `next` (선택, 로그인 뒤 갈 앱 안 경로. 예 `/todos`)
- 응답: `302` 구글 로그인 주소(`prompt=select_account`), `Set-Cookie: myhub_login=...`(10분). envelope이 아니다.
- FE는 `fetch`가 아니라 `window.location`으로 이동한다.

### API-02 구글 콜백

- 쿼리: `code`, `state` (구글이 붙임), 또는 `error` (사용자가 취소)
- 성공: `302 {next}`, `Set-Cookie: __Host-myhub_session=...`, `myhub_login` 쿠키 삭제
- 실패: `302 /login?error={code}&next={next}`. code는 `IDENTITY_001`~`IDENTITY_005`. 에러 코드표의 HTTP 상태는 이 경우 보내지 않는다(302로 전한다).

### API-03 내 정보

```json
{
  "status": 200, "code": "COMMON_SUCCESS", "message": "",
  "data": {
    "id": "7c1e...", "email": "me@example.com", "name": "홍길동",
    "picture_url": "https://lh3.googleusercontent.com/...",
    "time_zone": "Asia/Seoul"
  }
}
```

- FE는 앱을 열 때 이 API로 로그인 여부를 확인한다. 401이면 SCR-01로 간다.
- `time_zone`은 보여주기용이다. FE는 이것으로 날짜를 판단하지 않는다.
- `picture_url`은 없을 수 있다(`null`). 그러면 FE는 이름의 첫 글자를 동그라미에 보여준다.

### API-04 로그아웃

- 본문 없음. 성공: 200, `data: null`, 세션 쿠키 삭제.
- 로그인 확인(401)을 거치지 않는다. 쿠키가 없거나 세션이 이미 끝났어도 200이다(결과가 같으므로). `Origin` 검사는 한다.

### API-05 로그인 실패 문구

- 경로: `code` (API-02가 붙인 값)
- 성공: `{"code": "IDENTITY_001", "message": "이용이 제한된 계정이에요."}`
- 모르는 코드면 `IDENTITY_002`의 문구를 준다(404가 아니다).
- 문구를 URL에 직접 넣지 않는 이유: 누군가 만든 주소로 로그인 화면에 가짜 문구를 띄울 수 있다.

## schedule: 오늘 요약

### API-10 오늘 요약

```json
{
  "data": {
    "today": "2027-01-02",
    "events": [
      {"id": "e1", "title": "치과 정기검진", "all_day": false,
       "start_time": "10:00", "end_time": "11:00", "is_ongoing": true}
    ],
    "event_count": 3,
    "todos": [
      {"id": "t1", "title": "관리비 납부", "due_date": "2027-01-01",
       "due_status": "overdue", "due_label": "어제까지"}
    ],
    "todo_count": 7,
    "todo_more_count": 2,
    "refresh_at": "2027-01-02T02:00:00Z"
  }
}
```

| 필드 | 설명 |
|---|---|
| `today` | 사용자 시간대의 오늘 |
| `events` | 오늘 일정 전부, 정렬 완료 |
| `event_count` | 오늘 일정 수 |
| `todos` | 지남·오늘·마감 없음인 남은 할 일, 최대 5개, 정렬 완료 |
| `todo_count` | 위 조건의 할 일 전체 수 ("오늘까지 할 일 7개"). 할 일 화면의 `open_count`와 다른 수다 |
| `todo_more_count` | 5개를 넘는 수 ("할 일 2개 더 보기"). 0이면 버튼을 숨긴다 |
| `refresh_at` | 다음 일정 시작·끝 또는 자정 중 가장 가까운 시각. 이때 다시 부른다 |

## schedule: 일정

### 일정 한 건의 모양 (`Event`)

| 필드 | 타입 | 설명 |
|---|---|---|
| `id` | string | |
| `title` | string | |
| `date` | date | |
| `all_day` | bool | |
| `start_time`, `end_time` | `HH:MM` 또는 `null` | 종일이면 `null`. `end_time`은 `24:00`일 수 있다 |
| `memo` | string 또는 `null` | 목록 응답에는 없다 |
| `is_ongoing` | bool | 진행 중 |

### API-11 기간의 일정

- 쿼리: `date` (선택, 기본 오늘), `view` (`day` 기본, `week`)

```json
{
  "data": {
    "view": "week",
    "today": "2027-01-02",
    "start_date": "2026-12-28",
    "end_date": "2027-01-03",
    "prev_date": "2026-12-21",
    "next_date": "2027-01-04",
    "new_event_date": "2027-01-02",
    "refresh_at": "2027-01-02T02:00:00Z",
    "days": [
      {"date": "2026-12-28", "is_today": false, "events": []},
      {"date": "2027-01-02", "is_today": true, "events": [{"id": "e1", "title": "치과 정기검진", "all_day": false, "start_time": "10:00", "end_time": "11:00", "is_ongoing": true}]}
    ]
  }
}
```

- 예시의 `days`는 줄여서 2개만 적었다.
- `day`: `days`가 1개, `prev_date`·`next_date`는 하루 전후.
- `week`: `days`가 월요일부터 7개(일정이 없는 날도 빈 `events`로 준다), `prev_date`·`next_date`는 전후 주의 월요일.
- `date`가 주 중간이어도 그 주 전체를 준다.
- `new_event_date`: 이 화면에서 + 를 눌렀을 때 만들기 화면의 기본 날짜. 하루 보기는 그 날짜, 한 주 보기는 오늘이 그 주에 있으면 오늘, 아니면 그 주 월요일.

### API-17 새 일정의 기본값

- 쿼리: `date` (선택, 없으면 오늘)
- 성공: `{"date": "2027-01-02", "all_day": false, "start_time": "11:00", "end_time": "12:00"}`
- 시간은 그 날짜가 오늘이면 지금 다음 정각부터 1시간, 아니면 09:00–10:00. 오늘 23시 이후면 23:00–24:00.
- 만들기 화면을 주소로 바로 열거나 새로고침해도 FE가 날짜를 정하지 않게 하려는 API다.

### API-12 일정 만들기 / API-14 일정 고치기

```json
{"title": "치과 정기검진", "date": "2027-01-02", "all_day": false,
 "start_time": "10:00", "end_time": "11:00", "memo": "보험증 챙기기"}
```

- 고치기(PUT)는 만들기와 같은 본문 전체를 보낸다.
- `all_day`가 참이면 `start_time`, `end_time`은 무시하고 `null`로 저장한다.
- 성공: 만들기 201, 고치기 200. `data`는 `memo`를 포함한 `Event`.
- 실패: `SCHEDULE_002`~`006`, 고치기는 `SCHEDULE_001`도.

### API-13 일정 한 건

- 성공: `Event`(`memo` 포함). 실패: 404 `SCHEDULE_001`.

### API-15 일정 지우기 / API-16 되돌리기

- 지우기 성공: 200, `data: {"id": "e1", "restorable_until": "2027-01-02T01:40:00Z"}`.
- 되돌리기 성공: 200, `Event`. 10분이 지났으면 409 `SCHEDULE_009`, 지우지 않은 일정이면 그대로 200.

## schedule: 할 일

### 할 일 한 건의 모양 (`Todo`)

| 필드 | 타입 | 설명 |
|---|---|---|
| `id` | string | |
| `title` | string | |
| `due_date` | date 또는 `null` | |
| `due_status` | `overdue`, `today`, `upcoming`, `none` | 끝낸 할 일은 `none` |
| `due_label` | string 또는 `null` | "어제까지", "오늘까지", "1월 5일까지" |
| `is_done` | bool | |
| `completed_at` | datetime 또는 `null` | |
| `done_label` | string 또는 `null` | "어제 끝냄" (끝낸 할 일만) |
| `memo` | string 또는 `null` | 한 건 조회에만 있다 |
| `due_preset` | `none`, `today`, `tomorrow`, `date` | 한 건 조회에만 있다. 고치기 화면에서 처음 골라 둘 칸 ([규칙](spec.md#할-일-todo)) |
| `due_options` | 배열 | 한 건 조회에만 있다. API-28의 `options`와 같다 |

### API-20 할 일 목록

- 쿼리: `status` (`open` 기본, `done`), `cursor`, `limit`

```json
{
  "data": {
    "status": "open",
    "open_count": 7,
    "items": [
      {"id": "t1", "title": "관리비 납부", "due_date": "2027-01-01", "due_status": "overdue",
       "due_label": "어제까지", "is_done": false, "completed_at": null, "done_label": null}
    ],
    "next_cursor": "eyJ..."
  }
}
```

- `open_count`는 탭 제목("남은 할 일 7")에 쓴다. `status=done`일 때도 준다.

### API-21 할 일 만들기 / API-23 할 일 고치기

```json
{"title": "여권 사진 찍기", "due_preset": "today", "due_date": null, "memo": null}
```

| `due_preset` | 저장되는 마감일 |
|---|---|
| `none` | 없음 (`due_date` 무시) |
| `today` | 사용자 시간대의 오늘 |
| `tomorrow` | 내일 |
| `date` | `due_date` (없으면 400 `SCHEDULE_008`) |
| `keep` | 고치기만. 저장된 마감일 그대로 (만들기에 보내면 `none`과 같다) |

- 성공: 만들기 201, 고치기 200. `data`는 한 건 조회와 같은 `Todo`.
- 실패: `SCHEDULE_002`, `003`, `006`, `008`, 고치기는 `SCHEDULE_007`도.

### API-22 할 일 한 건

- 성공: `Todo`(`memo`, `due_preset`, `due_options` 포함). 실패: 404 `SCHEDULE_007`.
- 고치기 화면은 이 API 하나로 그린다.

### API-24 할 일 지우기 / API-25 되돌리기

- API-15, API-16과 같다. 코드만 `SCHEDULE_007`(없음), `SCHEDULE_009`(시간 지남).

### API-26 끝내기 / API-27 다시 남은 할 일로

- 본문 없음. 성공: 200, 바뀐 `Todo`. 이미 그 상태여도 200이고, 이미 끝낸 할 일의 `completed_at`은 바뀌지 않는다.
- 끝내기 토스트의 "되돌리기"는 API-27을 부른다.

### API-28 마감일 선택지

```json
{
  "data": {
    "options": [
      {"preset": "none", "label": "없음", "date": null, "description": "마감일 없이 저장해요"},
      {"preset": "today", "label": "오늘", "date": "2027-01-02", "description": "1월 2일 토요일까지"},
      {"preset": "tomorrow", "label": "내일", "date": "2027-01-03", "description": "1월 3일 일요일까지"},
      {"preset": "date", "label": "날짜 고르기", "date": null, "description": "달력에서 날짜를 골라요"}
    ]
  }
}
```

- SCR-06 만들기 화면의 마감일 칸을 이 순서대로 그린다. FE가 "내일"이 며칠인지 계산하지 않게 하려는 API다. 고치기 화면은 API-22의 `due_options`를 쓴다.

## schedule: 월 달력

### API-18 한 달 달력

- 쿼리: `date` (선택, 그 날이 속한 달. 기본 오늘, 2000~2100년)
- `weeks`는 월요일부터 7칸씩, 앞뒤 달 날짜로 채운다. 칸은 `date`, `in_month`, `is_today`, `event_count`.
- `prev_date`, `next_date`는 앞뒤 달의 1일. `new_event_date`는 이번 달이면 오늘, 아니면 그달 1일. `refresh_at`은 다음 자정.

## ledger

응답 필드는 OpenAPI가 원본이다. 여기에는 설계 이유만 적는다.

- 달은 `YYYY-MM`(2000-01~2100-12)으로 주고받는다. 없으면 이번 달.
- **API-30**: 이번 달 `income`, `expense`, `net`과 7일 안(오늘부터 7일 뒤까지)의 정기 결제. `due_label`("오늘", "내일", "3일 뒤")은 BE가 만든다.
- **API-31**: SCR-08을 이것 하나로 그린다. `category_id`로 거르면 `days`만 바뀌고 합계는 그달 전체다. 이때 `cumulative_net`은 `null`이다. 한 달 단위라 나눠 받지 않는다.
- **API-32, 34, 51, 53**: 고를 분류 목록을 함께 준다. FE가 API를 조합하지 않는다.
- **API-33, 35** 본문: `{"kind": "expense", "amount": 12000, "category_id": "...", "date": "2027-01-03", "memo": null}`
- **API-52, 54** 본문: `{"name": "...", "amount": 17000, "category_id": "...", "cycle": "monthly", "billing_month": null, "billing_day": 25}`
- 지우기·되돌리기는 API-15, 16과 같다. 시간이 지나면 409 `LEDGER_007`.
- 멈추기·다시 시작은 여러 번 불러도 결과가 같다.

## 변경 기록

- 2027-01-03: R2 (API-18, 30~37, 40~42, 50~58)

- 2027-01-02: 원칙
- 2027-01-02: R1 엔드포인트 (API-01~05, 10~17, 20~28)
- 2027-01-02: 검토 반영 (로그아웃 로그인 선택, API-17, `refresh_at`, `keep`, `due_options`, `24:00`)
- 2027-01-02: `IDENTITY_001` 문구를 막힌 계정으로, API-02에 공개 가입(FR-AUTH-07)
