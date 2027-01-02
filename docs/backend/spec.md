# 백엔드 명세

- 최종 수정: 2027-01-02
- 상태: R1 초안 (identity, schedule). 확정되지 않은 곳은 `> 미정:`
- 근거: [요구사항](../02-requirements.md), [화면정의서](../03-screens.md), [사용 기술](../04-tech-stack.md)
- 같이 보는 문서: [API](api.md), [ERD](erd.md), [에러 코드](error-codes.md)

context 하나가 `backend/app/contexts/<name>/` 하나가 된다. 레이어 규칙은 `backend/AGENTS.md`를 따르고 여기에 옮겨 적지 않는다.

## 1. context

| context | 담당 | URL prefix | 릴리스 |
|---|---|---|---|
| identity | 구글 로그인, 사용자, 세션 ([0006](../decisions/0006-auth-google-oauth-session.md)) | `/api/auth` | R1 |
| schedule | 일정, 할 일, 대시보드 오늘 영역 | `/api/schedule` | R1 |
| ledger | 수입·지출, 분류, 월별 집계, 파일 가져오기 | 미정 | R2 |
| subscription | 정기 결제, 납부일 계산 | 미정 | R2 |
| goal | 목표, 진행률 | 미정 | R3 |
| portfolio | 토스증권 조회, 보유 종목 | 미정 | R4 |

- identity의 prefix는 scaffold 기본값(`/identity`) 대신 `--prefix /auth`로 만든다. 0006에 적힌 `/api/me`는 `/api/auth/me`로 한다.
- 대시보드는 context가 아니다. 영역마다 그 context의 요약 API를 부른다([0008](../decisions/0008-dashboard-area-apis.md)).

### context 밖에 두는 것

| 무엇 | 어디 | 근거 |
|---|---|---|
| DB 엔진, 세션 팩토리, 트랜잭션 | `app/platform/persistence/` | [0007](../decisions/0007-db-access-async-sqlalchemy.md) |
| 요청의 로그인 확인 (`CurrentUser`) | `app/platform/auth/`, 값 객체는 `app/shared/auth.py` | [0009](../decisions/0009-auth-check-in-platform.md) |
| CSRF 확인 미들웨어 | `app/shared/middleware/` | 0009 |
| 지금 시각 (`Clock` 포트) | 각 context `domain`의 포트, 구현은 `dependencies.py`에서 주입 | 시험에서 날짜를 고정하기 위해 |

## 2. 공통 규칙

### 사용자에게 묶기 (NFR-01)

- 사용자 데이터 테이블은 모두 `user_id`를 가진다.
- repository의 모든 메서드는 `user_id`를 인자로 받고, 조회·변경 조건에 항상 넣는다. `user_id` 없이 id로만 찾는 메서드를 두지 않는다.
- 다른 사용자의 데이터 id로 요청하면 없는 것과 같게 404를 준다(있는지 알려주지 않는다).
- context마다 "다른 사용자의 데이터에 접근할 수 없다" API 시험을 둔다.

### 날짜와 시각 (NFR-05)

- 사용자마다 시간대(`users.time_zone`, 기본 `Asia/Seoul`)가 있다. R1에서는 바꾸는 화면이 없다.
- "오늘", "지금", "이번 주", "어제까지"는 BE가 `Clock`의 현재 시각을 사용자 시간대로 바꿔 판단한다.
- 기록 시각(`created_at`, `updated_at`, `deleted_at`, `completed_at`)은 UTC로 저장한다.
- 일정의 날짜와 시간은 사용자가 고른 그대로(시간대 없는 날짜·시각)로 저장한다. 시간대를 바꿔도 "10시 치과"는 10시 치과로 남는다.
- 한 주는 월요일에 시작한다.

### 지운 것 되돌리기

- 일정과 할 일은 지우면 `deleted_at`만 찍는다(soft delete). 목록과 조회에서 빠진다.
- 지운 지 10분 안에는 되돌릴 수 있다. 지난 뒤에는 409 `SCHEDULE_009`.
- 지운 데이터를 실제로 없애는 정리 작업은 나중에 정한다.

> 미정: 지운 데이터를 언제 실제로 없앨지. 탈퇴(FR-AUTH-08)를 만들 때 같이 정한다.

### 입력 값

- 제목은 앞뒤 공백을 지운 뒤 1~100자, 메모는 0~1,000자. 빈 메모는 `null`로 저장한다.
- 검증의 최종 판단은 domain이 한다. FE의 즉시 안내(제목 비어 있음)는 편의일 뿐이다.
- 에러 문구는 사용자에게 그대로 보여준다. 한국어 "~해요"체로 쓴다([에러 코드](error-codes.md)).

## 3. identity

### 사용자 (User)

| 필드 | 규칙 |
|---|---|
| `id` | UUID |
| `google_sub` | 구글 계정 ID. 사람을 구분하는 값. 유니크 |
| `email`, `name`, `picture_url` | 표시용. 로그인할 때마다 구글 값으로 바꾼다 |
| `time_zone` | 기본 `Asia/Seoul` |
| `created_at`, `last_login_at` | UTC |

### 로그인 흐름 (FR-AUTH-01, 02)

```mermaid
sequenceDiagram
  participant B as 브라우저
  participant A as BE (identity)
  participant G as 구글
  B->>A: GET /api/auth/google/login?next=/todos
  A->>A: state, PKCE verifier, nonce 만들고 oauth_states에 저장 (10분)
  A-->>B: 302 구글 로그인 주소
  B->>G: 로그인, 동의
  G-->>B: 302 /api/auth/google/callback?code&state
  B->>A: GET /api/auth/google/callback
  A->>A: state 확인 후 oauth_states 행 삭제
  A->>G: code + verifier로 토큰 교환
  A->>A: ID 토큰 검증 (서명, aud, iss, exp, nonce), email_verified 확인
  A->>A: 허용 목록 확인 → 사용자 만들기 또는 갱신 → 세션 만들기
  A-->>B: 302 next (Set-Cookie: 세션)
```

- 실패하면 `302 /login?error=<에러 코드>`로 보낸다. 로그인 화면은 `GET /api/auth/login-errors/{code}`로 문구를 받는다.
- `next`는 `/`로 시작하는 앱 안 경로만 받는다(`//`, `http`로 시작하면 무시하고 `/`). 열린 리다이렉트를 막는다.
- 허용 목록은 환경 변수 `AUTH_ALLOWED_EMAILS`(쉼표로 구분, 대소문자 무시)다. 목록에 없으면 사용자를 만들지 않는다(`IDENTITY_001`).
- 구글 토큰(ID, access, refresh)은 저장하지 않는다.
- 구글과의 통신은 Authlib를 쓴다. 제안 상태이므로 R1 구현 kickoff에서 확정한다.

### 세션 (FR-AUTH-03, 04)

- 로그인하면 무작위 토큰(32바이트)을 만들어 쿠키로 주고, DB에는 토큰의 SHA-256 해시만 저장한다. DB가 새어도 쿠키를 만들 수 없다.
- 쿠키: 이름 `myhub_session`, `HttpOnly`, `Secure`, `SameSite=Lax`, `Path=/`. 로컬 개발(http)에서만 `Secure`를 끈다(`SESSION_COOKIE_SECURE=false`).
- 만료: 마지막 사용 뒤 30일. 쓸 때마다 `last_used_at`을 갱신하되 하루에 한 번만 DB에 쓴다. 만든 지 90일이 지나면 쓰고 있어도 끝난다.
- 로그아웃하면 그 세션 행을 지우고 쿠키를 지운다.
- 만료된 세션과 `oauth_states`는 로그인할 때 그 사용자의 것을, 서버 시작 때 전체를 정리한다.

### CSRF (NFR-02)

0006에서 "로그인 명세에서 정한다"고 한 방식이다.

- 쿠키는 `SameSite=Lax`라서 다른 사이트의 POST에는 실리지 않는다.
- 추가로 POST, PUT, PATCH, DELETE 요청은 `Origin` 헤더가 `APP_BASE_URL`과 같아야 한다. 없거나 다르면 403 `FORBIDDEN`.
- 본문이 있는 요청은 `Content-Type: application/json`만 받는다. HTML 폼은 이 형식으로 보낼 수 없다.
- 그래서 CSRF 토큰은 두지 않는다. FE가 따로 할 일이 없다.

### 설정 (환경 변수)

| 이름 | 예 | 설명 |
|---|---|---|
| `DATABASE_URL` | `sqlite+aiosqlite:///../data/myhub.db` | 레포 밖 `data/` |
| `APP_BASE_URL` | `http://localhost:5173` | 로그인 뒤 돌아갈 주소, `Origin` 검사 |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | | 비밀 값은 `.env`에만 |
| `GOOGLE_REDIRECT_URI` | `http://localhost:5173/api/auth/google/callback` | 구글 콘솔에 등록한 값 |
| `AUTH_ALLOWED_EMAILS` | | 쉼표로 구분 |
| `SESSION_COOKIE_SECURE` | `true` | 로컬 http 개발에서만 `false` |

- 추가할 때는 `add-config-component` 스킬대로 component, `.env.example`, `backend/docs/environment.md`를 함께 만든다.

## 4. schedule

### 일정 (Event)

| 필드 | 규칙 |
|---|---|
| `title` | 1~100자 |
| `date` | 날짜 하나. R1은 하루 안에서 끝나는 일정만 (여러 날 일정은 나중) |
| `all_day` | 참이면 시간이 없다 |
| `start_time`, `end_time` | 종일이 아니면 둘 다 필수, `end_time > start_time`, 분 단위 (`HH:MM`) |
| `memo` | 0~1,000자, 선택 |

- 하루 안의 정렬: 종일 일정 → 시작 시간 → 만든 순서.
- **진행 중**: 날짜가 오늘이고, 종일이 아니고, `start_time <= 지금 < end_time`. 종일 일정은 진행 중으로 표시하지 않는다.
- 반복 일정(FR-SCH-08)은 나중이다.

### 할 일 (Todo)

| 필드 | 규칙 |
|---|---|
| `title` | 1~100자 |
| `due_date` | 선택. 날짜 하나 |
| `memo` | 0~1,000자, 선택 |
| `completed_at` | 끝냈으면 시각, 아니면 `null` |

- **마감 상태** (`due_status`, 오늘은 사용자 시간대 기준)

| 값 | 조건 | 표시 문구 (`due_label`) |
|---|---|---|
| `overdue` | `due_date < 오늘` | 어제면 "어제까지", 그 전이면 "1월 1일까지" |
| `today` | `due_date == 오늘` | "오늘까지" |
| `upcoming` | `due_date > 오늘` | 내일이면 "내일까지", 그 뒤면 "1월 5일까지" |
| `none` | 마감일 없음 | `null` |

- 끝낸 할 일의 마감 상태는 `none`으로 주고, 표시 문구는 끝낸 날 기준 "어제 끝냄", "12월 30일 끝냄"(`done_label`)으로 준다.
- **남은 할 일 정렬** (FR-SCH-07): 지남 → 오늘 → 이후 → 마감일 없음. 같은 묶음 안에서는 마감일 빠른 순, 그다음 만든 순서.
- **끝낸 할 일 정렬**: 끝낸 시각 최근 순.
- 완료와 되돌리기는 여러 번 눌러도 결과가 같다(이미 끝낸 것을 끝내도 에러가 아니다).
- **마감일 빠른 선택**: 요청은 `due_preset`(`none`, `today`, `tomorrow`, `date`)와 `due_date`(`date`일 때만)로 보낸다. "오늘", "내일"이 어느 날짜인지는 BE가 정한다. 화면정의서 SCR-06의 미정을 이것으로 정한다.

### 오늘 요약 (대시보드 오늘 영역, FR-DASH-02)

- 오늘 일정: 오늘 날짜의 일정 전부, 하루 안의 정렬 규칙대로, 진행 중 표시 포함.
- 할 일: 남은 할 일 중 `overdue`, `today`, `none`만, 남은 할 일 정렬대로 최대 5개. `upcoming`은 넣지 않는다.
- 개수: 오늘 일정 수, 위 조건의 할 일 전체 수, 5개를 넘는 수.

### 목록 나눠 받기 (페이지네이션)

- 할 일 목록은 커서 방식이다. 응답의 `next_cursor`를 다음 요청에 넣는다. 없으면 끝이다.
- 기본 30개, 최대 100개.
- 커서는 BE만 해석하는 문자열이다. 잘못된 커서는 400 `SCHEDULE_010`.
- 일정은 하루·한 주 단위로만 받으므로 나누지 않는다.

## 5. 시험에서 꼭 확인할 것

| 무엇 | 레이어 |
|---|---|
| 다른 사용자의 일정·할 일을 읽기·고치기·지우기·되돌리기할 수 없다 (404) | API |
| 허용 목록에 없는 이메일, `email_verified=false`는 사용자와 세션을 만들지 않는다 | service |
| state 불일치·만료, `next`의 바깥 주소 | service, API |
| 세션 만료(30일 미사용, 90일 최대), 로그아웃 뒤 같은 쿠키로 401 | service, API |
| `Origin`이 다른 POST는 403 | API |
| 진행 중 판단, 마감 상태와 문구 (어제·오늘·내일 경계, 시간대 경계: 한국 00:30) | domain |
| 남은 할 일 정렬, 오늘 요약의 5개 제한과 개수 | domain, service |
| 지운 지 10분 지난 되돌리기는 409 | service |

## 6. 변경 기록

- 2027-01-02: context 초안
- 2027-01-02: R1(identity, schedule) 명세
