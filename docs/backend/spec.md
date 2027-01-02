# 백엔드 명세

- 최종 수정: 2027-01-02
- 상태: R1, R2 (identity, schedule, ledger). 확정되지 않은 곳은 `> 미정:`
- 근거: [요구사항](../02-requirements.md), [화면정의서](../03-screens.md), [사용 기술](../04-tech-stack.md)
- 같이 보는 문서: [API](api.md), [ERD](erd.md), [에러 코드](error-codes.md)

context 하나가 `backend/app/contexts/<name>/` 하나가 된다. 레이어 규칙은 `backend/AGENTS.md`를 따르고 여기에 옮겨 적지 않는다.

## 1. context

| context | 담당 | URL prefix | 릴리스 |
|---|---|---|---|
| identity | 구글 로그인, 사용자, 세션 ([0006](../decisions/0006-auth-google-oauth-session.md), [0011](../decisions/0011-server-session-store-port.md)) | `/api/auth` | R1 |
| schedule | 일정, 할 일, 대시보드 오늘 영역 | `/api/schedule` | R1 |
| ledger | 수입·지출, 분류, 월별 집계, 정기 결제와 자동 기록, 대시보드 돈 영역 ([0012](../decisions/0012-subscription-in-ledger.md)) | `/api/ledger` | R2 |
| goal | 목표, 진행률 | 미정 | R3 |
| portfolio | 토스증권 조회, 보유 종목 | 미정 | R4 |

- identity의 prefix는 scaffold 기본값(`/identity`) 대신 `--prefix /auth`로 만든다. 0006에 적힌 `/api/me`는 `/api/auth/me`로 한다.
- 대시보드는 context가 아니다. 영역마다 그 context의 요약 API를 부른다([0008](../decisions/0008-dashboard-area-apis.md)).

### context 밖에 두는 것

| 무엇 | 어디 | 근거 |
|---|---|---|
| DB 엔진, 세션 팩토리, 트랜잭션 (PostgreSQL) | `app/platform/persistence/` | [0007](../decisions/0007-db-access-async-sqlalchemy.md), [0010](../decisions/0010-postgresql.md) |
| 요청의 로그인 확인 (`CurrentUser`) | `app/platform/auth/`, 값 객체는 `app/shared/auth.py` | [0009](../decisions/0009-auth-check-in-platform.md) |
| CSRF 확인 미들웨어 | `app/shared/middleware/` | 0009 |
| 지금 시각 (`Clock` 포트) | 각 context `domain`의 포트, 구현은 `dependencies.py`에서 주입 | 시험에서 날짜를 고정하기 위해 |
| 트랜잭션 | R1은 repository 메서드 하나가 트랜잭션 하나다. 여러 저장을 한 번에 묶어야 하는 기능이 생기면 그때 context `application`에 `UnitOfWork` 포트를 둔다 | R1의 쓰기는 모두 한 테이블씩이고, 로그인은 중간에 실패해도 다시 로그인하면 맞춰진다 |
| 세션 토큰 해시, 세션 유효 판단 (순수 함수) | `app/shared/auth.py` | identity와 platform이 같은 규칙을 쓰도록 |
| 세션 저장소 (`SessionStore` 포트) | 포트는 `app/shared/auth.py`, 구현 `SqlSessionStore`는 `app/platform/auth/` | [0011](../decisions/0011-server-session-store-port.md) |
| 마이그레이션 | `app/platform/persistence/migrations/` | [0007 보완](../decisions/0007-db-access-async-sqlalchemy.md) |

## 2. 공통 규칙

### 사용자에게 묶기 (NFR-01)

- 사용자 데이터 테이블은 모두 `user_id`를 가진다.
- repository의 모든 메서드는 `user_id`를 인자로 받고, 조회·변경 조건에 항상 넣는다. `user_id` 없이 id로만 찾는 메서드를 두지 않는다.
- 다른 사용자의 데이터 id로 요청하면 없는 것과 같게 404를 준다(있는지 알려주지 않는다).
- 되돌리기처럼 지운 행도 찾아야 하는 곳은 `get_including_deleted(user_id, id)`처럼 이름에 드러나는 메서드를 따로 둔다. 이것도 `user_id`를 받는다.
- context마다 "다른 사용자의 데이터에 접근할 수 없다" API 시험을 둔다.

### 날짜와 시각 (NFR-05)

- 사용자마다 시간대(`users.time_zone`, 기본 `Asia/Seoul`)가 있다. R1에서는 바꾸는 화면이 없다.
- "오늘", "지금", "이번 주", "어제까지"는 BE가 `Clock`의 현재 시각을 사용자 시간대로 바꿔 판단한다.
- 기록 시각(`created_at`, `updated_at`, `deleted_at`, `completed_at`)은 UTC로 저장한다.
- 일정의 날짜와 시간은 사용자가 고른 그대로(시간대 없는 날짜·시각)로 저장한다. 시간대를 바꿔도 "10시 치과"는 10시 치과로 남는다.
- 한 주는 월요일에 시작한다.
- 화면이 열려 있는 동안 "오늘"과 "진행 중"이 바뀔 수 있으므로, 오늘 요약과 일정 응답에 다음에 다시 불러야 할 시각(`refresh_at`, UTC)을 준다. 가장 가까운 일정 시작·끝 또는 자정이다.

### 지운 것 되돌리기

- 일정과 할 일은 지우면 `deleted_at`만 찍는다(soft delete). 목록과 조회에서 빠진다.
- 지운 지 10분 안에는 되돌릴 수 있다. 지난 뒤에는 409 `SCHEDULE_009`.
- 고치거나 끝내는 사이 다른 기기에서 지웠으면 404로 답하고 되살리지 않는다. 지우기·되돌리기는 `deleted_at`만 저장한다.
- 지운 데이터를 실제로 없애는 정리 작업은 나중에 정한다.

> 미정: 지운 데이터를 언제 실제로 없앨지. 탈퇴(FR-AUTH-08)를 만들 때 같이 정한다.

### 입력 값

- 제목은 앞뒤 공백을 지운 뒤 1~100자, 메모는 0~1,000자. 빈 메모는 `null`로 저장한다.
- 검증의 최종 판단은 domain이 한다. FE의 즉시 안내(제목 비어 있음)는 편의일 뿐이다.
- 요청 스키마(Pydantic)는 타입과 형식(날짜, `HH:MM`, enum)만 검사한다. 길이·필수·시간 순서는 스키마에 넣지 않고 domain이 `SCHEDULE_002`~`008`로 답한다. 스키마에 넣으면 422 공통 문구가 나가서 입력칸에 맞는 문구를 못 보여준다.
- 에러 문구는 사용자에게 그대로 보여준다. 한국어 "~해요"체로 쓴다([에러 코드](error-codes.md)).

## 3. identity

### 사용자 (User)

| 필드 | 규칙 |
|---|---|
| `id` | UUID |
| `google_sub` | 구글 계정 ID. 사람을 구분하는 값. 유니크 |
| `email`, `name`, `picture_url` | 표시용. 로그인할 때마다 구글 값으로 바꾼다 |
| `time_zone` | 기본 `Asia/Seoul` |
| `status` | `active`(기본) 또는 `blocked`. 막힌 사용자는 로그인할 수 없고, 쓰던 세션도 끊긴다 |
| `created_at`, `last_login_at` | UTC |

### 로그인 흐름 (FR-AUTH-01, 02, 07)

```mermaid
sequenceDiagram
  participant B as 브라우저
  participant A as BE (identity)
  participant G as 구글
  B->>A: GET /api/auth/google/login?next=/todos
  A->>A: state, PKCE verifier, nonce 만들고 oauth_states에 저장 (10분)
  A-->>B: 302 구글 로그인 주소 (Set-Cookie: myhub_login)
  B->>G: 로그인, 동의
  G-->>B: 302 /api/auth/google/callback?code&state
  B->>A: GET /api/auth/google/callback
  A->>A: state와 myhub_login 쿠키 확인 후 oauth_states 행 삭제
  A->>G: code + verifier로 토큰 교환
  A->>A: ID 토큰 검증 (서명, aud, iss, exp, nonce), email_verified 확인
  A->>A: 막힌 사용자인지 확인 → 사용자 만들기 또는 갱신 → 세션 만들기
  A-->>B: 302 next (Set-Cookie: 세션)
```

- **브라우저에 묶기**: API-01은 무작위 값을 담은 짧은 쿠키 `myhub_login`(`HttpOnly`, `Secure`, `SameSite=Lax`, `Path=/api/auth/google`, 10분)을 주고, 그 해시를 `oauth_states`에 같이 저장한다. 콜백에서 쿠키와 해시가 맞지 않으면 `IDENTITY_003`. 남이 시작한 로그인의 콜백 주소를 내 브라우저에서 열어도 그 사람 계정으로 로그인되지 않는다.
- 구글 로그인 화면은 항상 계정 고르기를 보여준다(`prompt=select_account`). 거절된 계정 대신 다른 계정으로 다시 시도할 수 있다.
- 실패하면 `302 /login?error=<에러 코드>&next=<next>`로 보낸다. 로그인 화면은 `GET /api/auth/login-errors/{code}`로 문구를 받는다. 취소(`error`)로 돌아와도 `state` 행은 지운다.
- `next` 검사(열린 리다이렉트 방지): 앱의 주소(`/`, `/schedule`, `/todos`, `/ledger`, `/me`와 그 아래)로 시작하는 경로와 쿼리만 받는다. `\`, 제어 문자, `//`로 시작하는 값, 스킴(`:`)이 있으면 버리고 `/`로 보낸다. FE도 같은 규칙을 쓴다.
- **가입**: 구글 계정이 있으면 누구나 가입한다. 처음 로그인하면 사용자를 `active`로 만든다. 허용 목록은 없다([0006 보완](../decisions/0006-auth-google-oauth-session.md)).
- **막힌 사용자**: `google_sub`로 찾은 사용자가 `blocked`면 사용자 정보를 갱신하지 않고 세션을 만들지 않는다(`IDENTITY_001`).
- 로그인은 "사용자 저장 → 세션 만들기" 순서다. 세션 만들기가 실패해도 사용자 행만 남고, 다시 로그인하면 된다([0011](../decisions/0011-server-session-store-port.md)).
- 구글 토큰(ID, access, refresh)은 저장하지 않는다.
- 구글과의 통신은 Authlib를 쓴다. 제안 상태이므로 R1 구현 kickoff에서 확정한다.

### 세션 (FR-AUTH-03, 04)

- 로그인하면 무작위 토큰(32바이트)을 만들어 쿠키로 주고, DB에는 토큰의 SHA-256 해시만 저장한다. DB가 새어도 쿠키를 만들 수 없다.
- 쿠키: 이름 `__Host-myhub_session`, `HttpOnly`, `Secure`, `SameSite=Lax`, `Path=/`, `Max-Age` 30일. 로컬 개발(http)에서만 `Secure`를 끄고 이름의 `__Host-`를 뗀다(`SESSION_COOKIE_SECURE=false`).
- 만료: 마지막 사용 뒤 30일. 쓸 때마다 `last_used_at`을 갱신하되 하루에 한 번만 DB에 쓰고, 그때 쿠키도 다시 준다(`Max-Age` 30일). 만든 지 90일이 지나면 쓰고 있어도 끝난다.
- 해시 함수와 만료 판단은 `app/shared/auth.py`의 순수 함수 하나를 identity와 platform이 같이 쓴다.
- **저장소**: 세션은 `SessionStore` 포트로만 만들고, 찾고, 지운다. identity(로그인, 로그아웃)와 platform의 세션 확인기가 같은 포트를 쓴다. 지금 구현은 PostgreSQL의 `sessions` 테이블(`SqlSessionStore`)이고, 나중에 Redis로 바꿔도 포트를 쓰는 쪽은 그대로다([0011](../decisions/0011-server-session-store-port.md)).
    - 포트가 하는 일: 만들기, 토큰 해시로 찾기, `last_used_at` 갱신, 하나 지우기, 사용자의 세션 모두 지우기, 만료된 세션 지우기.
- 요청마다 세션을 확인할 때 `users.status`도 본다. `blocked`면 401 `UNAUTHORIZED`이고 그 사용자의 세션을 모두 지운다. 막은 다음 요청부터 바로 끊긴다.
- **막기**: R1에는 관리 화면이 없다. 운영자가 DB에서 `users.status`를 `blocked`로 직접 바꾼다. 되돌릴 때는 `active`로 바꾼다.
- 로그아웃(API-04)은 로그인 확인을 거치지 않는다. identity가 쿠키를 직접 읽어 맞는 세션이 있으면 `SessionStore`로 지우고, 항상 쿠키를 지운다.
- 만료된 `oauth_states`는 API-01, API-02가 불릴 때마다, 만료된 세션은 그 사용자가 로그인할 때와 서버 시작 때 `SessionStore`로 지운다. 서버가 여러 대면 여러 번 돌아도 결과가 같다.

### CSRF (NFR-02)

0006에서 "로그인 명세에서 정한다"고 한 방식이다.

- 쿠키는 `SameSite=Lax`라서 다른 사이트의 POST에는 실리지 않는다.
- 추가로 쿠키가 실린 `/api`의 POST, PUT, PATCH, DELETE 요청은 `Origin` 헤더가 `APP_BASE_URL`과 같아야 한다(스킴·호스트·포트가 정확히 같음, 끝의 `/`는 없앤 뒤 비교, 대소문자 무시). 없거나 다르면 403 `FORBIDDEN`.
- 쿠키가 없는 요청은 검사하지 않는다. 로그인 정보가 없어 다른 사이트가 시켜도 얻을 것이 없고, 어차피 로그인 확인에서 401이 된다.
- GET은 상태를 바꾸지 않는다. 예외인 API-01(로그인 시작), API-02(콜백)는 위의 `myhub_login` 쿠키와 `state`로 막는다.
- 본문이 있는 요청은 `Content-Type: application/json`만 받는다. HTML 폼은 이 형식으로 보낼 수 없다.
- 그래서 CSRF 토큰은 두지 않는다. FE가 따로 할 일이 없다.

### 설정 (환경 변수)

| 이름 | 예 | 설명 |
|---|---|---|
| `DATABASE_URL` | `postgresql+asyncpg://myhub:비밀번호@localhost:5432/myhub` | 로컬은 Docker Compose의 PostgreSQL([0010](../decisions/0010-postgresql.md)). 비밀번호는 `.env`에만 |
| `APP_BASE_URL` | `http://localhost:5173` | 로그인 뒤 돌아갈 주소, `Origin` 검사 |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | | 비밀 값은 `.env`에만 |
| `GOOGLE_REDIRECT_URI` | `http://localhost:5173/api/auth/google/callback` | 구글 콘솔에 등록한 값 |
| `SESSION_COOKIE_SECURE` | `true` | 로컬 http 개발에서만 `false` |

- 추가할 때는 `add-config-component` 스킬대로 component, `.env.example`, `backend/docs/environment.md`를 함께 만든다.

### 운영 메모 (공개 가입)

- 구글 OAuth 동의 화면이 "테스트" 상태면 등록한 테스트 사용자(최대 100명)만 로그인할 수 있다. 누구나 쓰게 하려면 Google Cloud Console에서 앱을 게시(프로덕션)해야 한다.
- 받는 권한 `openid`, `email`, `profile`은 민감하지 않은 권한이라 게시할 때 검토가 가볍다.
- 누구나 가입하므로 사용자 데이터는 반드시 사용자에게 묶는다(NFR-01, 2장 "사용자에게 묶기"). context마다 다른 사용자 접근 시험을 둔다.

> 미정: 다른 사람이 쓰기 전에 개인정보 처리방침과 이용약관을 만든다. 동의 화면 게시에도 개인정보 처리방침 주소가 필요하다.

## 4. schedule

### 일정 (Event)

| 필드 | 규칙 |
|---|---|
| `title` | 1~100자 |
| `date` | 날짜 하나. R1은 하루 안에서 끝나는 일정만 (여러 날 일정은 나중) |
| `all_day` | 참이면 시간이 없다 |
| `start_time`, `end_time` | 종일이 아니면 둘 다 필수, `end_time > start_time`, 분 단위 (`HH:MM`). 자정까지인 일정을 위해 `end_time`만 `24:00`을 받는다 |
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
| `overdue` | `due_date < 오늘` | 어제면 "어제까지", 그 전이면 "12월 30일까지"(오늘이 2027-01-02면 해가 달라서 "2026년 12월 30일까지") |
| `today` | `due_date == 오늘` | "오늘까지" |
| `upcoming` | `due_date > 오늘` | 내일이면 "내일까지", 그 뒤면 "1월 5일까지" |
| `none` | 마감일 없음 | `null` |

- 연도가 오늘과 다르면 연도를 붙인다("2026년 12월 20일까지").
- 끝낸 할 일의 마감 상태는 `none`으로 주고, 표시 문구는 끝낸 날 기준 "어제 끝냄", "12월 30일 끝냄"(`done_label`)으로 준다.
- **남은 할 일 정렬** (FR-SCH-07): 지남 → 오늘 → 이후 → 마감일 없음. 같은 묶음 안에서는 마감일 빠른 순, 그다음 만든 순서.
- **끝낸 할 일 정렬**: 끝낸 시각 최근 순.
- 완료와 되돌리기는 여러 번 눌러도 결과가 같다(이미 끝낸 것을 끝내도 에러가 아니다). 이미 끝낸 것을 다시 끝내도 `completed_at`은 처음 값 그대로다.
- **마감일 빠른 선택**: 요청은 `due_preset`(`none`, `today`, `tomorrow`, `date`, 고치기만 `keep`)와 `due_date`(`date`일 때만)로 보낸다. "오늘", "내일"이 어느 날짜인지는 BE가 저장하는 순간의 오늘로 정한다. 화면정의서 SCR-06의 미정을 이것으로 정한다.
    - `keep`: 마감일을 건드리지 않았을 때. 저장된 `due_date`를 그대로 둔다. 고치기 화면을 밤 11시 59분에 열고 0시 1분에 저장해도 마감일이 밀리지 않는다.
    - 한 건 조회의 `due_preset`(고치기 화면에서 고를 칸)은 저장된 `due_date`로 정한다: 없음 → `none`, 오늘 → `today`, 내일 → `tomorrow`, 그 밖 → `date`.

### 오늘 요약 (대시보드 오늘 영역, FR-DASH-02)

- 오늘 일정: 오늘 날짜의 일정 전부, 하루 안의 정렬 규칙대로, 진행 중 표시 포함.
- 할 일: 남은 할 일 중 `overdue`, `today`, `none`만, 남은 할 일 정렬대로 최대 5개. `upcoming`은 넣지 않는다.
- 개수: 오늘 일정 수, 위 조건의 할 일 전체 수(화면 문구 "오늘까지 할 일 N개"), 5개를 넘는 수. 할 일 화면의 "남은 할 일"(다가오는 것 포함)과는 다른 수라서 문구를 다르게 쓴다.

### 목록 나눠 받기 (페이지네이션)

- 할 일 목록은 커서(keyset) 방식이다. 응답의 `next_cursor`를 다음 요청에 넣는다. 없으면 끝이다.
- 남은 할 일의 실제 정렬 키는 `(due_date 오름차순, 마감일 없음은 맨 뒤, created_at, id)`다. 위의 묶음 순서(지남 → 오늘 → 이후 → 없음)와 같고, "오늘"에 기대지 않아서 자정이 지나도 커서가 어긋나지 않는다. 끝낸 할 일은 `(completed_at 내림차순, id 내림차순)`.
- 커서에는 마지막 행의 정렬 키를 담는다. 중간에 끝내거나 지워도 건너뛰거나 겹치지 않는다.
- 기본 30개, 최대 100개. 100을 넘으면 100으로 줄인다.
- 커서는 BE만 해석하는 문자열이다. 잘못된 커서는 400 `SCHEDULE_010`.
- 일정은 하루·한 주 단위로만 받으므로 나누지 않는다.

### 월 달력 (FR-SCH-09)

- 그 날이 속한 달을 월요일부터 시작하는 주 단위로 주고, 칸마다 일정 수를 센다. 앞뒤 달 날짜 칸도 수를 센다.

## 5. ledger (R2)

### 분류 (Category)

- 지출(`expense`) 또는 수입(`income`)에 속한다. 만든 뒤에는 바꿀 수 없다. 이름은 공백을 지운 뒤 1~20자이고, 같은 종류 안에서 겹치지 않는다.
- **기본 분류**: 사용자의 분류가 하나도 없을 때 처음 읽는 요청이 만든다. 지출은 식비, 카페·간식, 교통, 쇼핑, 주거·통신, 생활, 의료·건강, 문화·여가, 구독, 기타. 수입은 급여, 용돈, 기타. id는 사용자와 이름에서 정해지므로 요청이 겹쳐도 한 벌만 생긴다.
- 지우기는 없다(요구사항은 추가·수정).

### 기록 (Transaction)

| 필드 | 규칙 |
|---|---|
| `kind` | `expense`, `income` |
| `amount` | 원 단위 정수, 1~10,000,000,000 (NFR-06). 지출도 양수로 저장한다 |
| `category_id` | 같은 종류의 내 분류 |
| `date` | 2000~2100년. 앞으로의 날짜도 된다 |
| `memo` | 0~1,000자, 선택 |
| `subscription_id`, `due_date` | 자동 기록만. 어느 정기 결제의 어느 회차인지. 사용자가 날짜를 고치거나 지워도 바뀌지 않는다 |

- 정렬: 날짜 최근 순, 같은 날은 만든 순서의 최근 순.
- **잔액 변화**: 그달 1일부터 그 날짜까지의 수입−지출. 기록이 있는 날짜마다 준다. 마지막 값은 그달 `net`과 같다.
- 분류별 지출은 금액 큰 순, 비율은 전체 지출에서의 정수 퍼센트(반올림).
- 지우기와 10분 되돌리기는 2장과 같다. 고치는 사이 다른 기기에서 지웠으면 404로 답하고 되살리지 않는다.

### 정기 결제 (Subscription)

- 이름 1~50자, 금액, 지출 분류, 주기(`monthly`, `yearly`), 납부일 1~31, 매년이면 납부 월.
- **회차 날짜**: 그달에 납부일이 없으면 그달 마지막 날(FR-SUB-09). 다음 달에는 다시 원래 납부일로 계산한다.
- **다음 납부일** (`next_due_date`): 아직 기록하지 않은 가장 이른 회차. 멈췄으면 `null`.
    - 만들 때: 오늘이거나 오늘 뒤의 첫 회차. 지난 회차는 기록하지 않는다.
    - 주기·납부일을 고칠 때와 다시 시작할 때: 오늘이거나 오늘 뒤의 첫 회차. 이미 기록한 달(매월) 또는 해(매년)는 건너뛴다. 매월에서 매년으로 바꾼 경우는 새 결제로 본다: 매월일 때의 기록은 그 해를 쓴 것으로 치지 않는다. 마지막 기록의 주기(`last_recorded_cycle`)로 판단하므로 그 뒤에 다시 고치거나 멈췄다 시작해도 같다.
    - 이름·금액·분류만 고치면 그대로다. 이미 기록된 지출은 바뀌지 않는다.
- **자동 기록** (FR-SUB-03~05): `next_due_date`가 사용자의 오늘이거나 지났으면 그 날짜로 지출을 남기고 다음 회차로 넘긴다. 밀린 회차가 여럿이면 모두 기록한다. 메모는 정기 결제 이름이다.
    - 서버 시작 때와 10분마다 돈다. 만들기·고치기·다시 시작 뒤에는 바로, 고치기·멈추기·지우기 전에는 밀린 회차를 먼저 기록한다.
    - 한 정기 결제가 실패해도 나머지는 계속한다. 로그에는 에러 종류만 남긴다(NFR-04).
    - 막힌 사용자의 것도 기록한다(풀렸을 때 빠진 달이 없도록).
- **화면 갱신**: 납부일이 됐는데 아직 기록 전이면 `refresh_at`을 1분 뒤로 준다. 아니면 다음 자정이다.
- 멈춘 동안과 지운 동안의 회차는 기록하지 않는다. 지우고 10분 안에 되돌리면 이어서 기록한다.

## 6. 시험에서 꼭 확인할 것

| 무엇 | 레이어 |
|---|---|
| 다른 사용자의 일정·할 일을 읽기·고치기·지우기·되돌리기할 수 없다 (404) | API |
| 막힌 사용자(`blocked`)는 세션을 만들지 않는다, `email_verified=false`는 사용자와 세션을 만들지 않는다, 처음 로그인하면 `active` 사용자가 생긴다 | service |
| state 불일치·만료, `next`의 바깥 주소 | service, API |
| 세션 만료(30일 미사용, 90일 최대), 로그아웃 뒤 같은 쿠키로 401, `blocked`로 바꾼 사용자는 다음 요청부터 401이고 세션이 지워진다 | service, API |
| `SessionStore` 포트의 약속(만들기, 찾기, 갱신, 지우기)은 가짜 저장소로 시험한다. gate는 실제 DB를 쓰지 않으므로 `SqlSessionStore`와 SQL repository는 로컬 PostgreSQL에서 손으로 확인한다(`backend/docs/local-db.md`) | platform |
| 코드의 테이블 정의가 마이그레이션과 같다 (DB 없이 비교) | platform |
| 다른 브라우저에서 연 콜백(`myhub_login` 쿠키 없음·불일치)은 로그인되지 않는다 | API |
| `next`에 `//evil.com`, `/\evil.com`, 제어 문자, `https:` → `/` | domain |
| `due_preset=keep`은 마감일을 바꾸지 않는다, 자정 전후 저장 | service |
| 커서로 넘기는 중에 끝내기·지우기를 해도 겹치거나 빠지지 않는다 | service |
| 쿠키가 실린 POST의 `Origin`이 다르거나 없으면 403 | API |
| 진행 중 판단, 마감 상태와 문구 (어제·오늘·내일 경계, 시간대 경계: 한국 00:30) | domain |
| 남은 할 일 정렬, 오늘 요약의 5개 제한과 개수 | domain, service |
| 지운 지 10분 지난 되돌리기는 409 | service |

| 다른 사용자의 기록·분류·정기 결제에 접근할 수 없다, 남의 분류로 저장할 수 없다 | API |
| 말일 처리(31일, 2월 29일), 밀린 회차 모두 기록, 같은 회차 두 번 기록 안 함(지운 뒤에도) | domain, service |
| 주기 작업과 고치기가 겹칠 때 `version`으로 다시 처리 | service |
| 합계·비율·누적, 분류로 거르기, 시간대 경계의 "이번 달" | domain, service |

## 7. 변경 기록

- 2027-01-02: context 초안
- 2027-01-02: R1(identity, schedule) 명세
- 2027-01-02: 검토 반영 (로그인 브라우저 묶기, `next` 검사, 쿠키 수명, 로그아웃, 허용 목록 재확인, `keep`, keyset 커서, `24:00`, `refresh_at`, UnitOfWork)
- 2027-01-02: PostgreSQL(0010), `SessionStore` 포트(0011), 허용 목록 대신 공개 가입과 `users.status`, 운영 메모
- 2027-01-02: 구현 반영 (`Origin` 검사는 쿠키가 실린 요청만, R1은 `UnitOfWork` 없음, DB 시험은 gate 밖에서 손으로)
- 2027-01-03: R2(ledger, 월 달력). 정기 결제는 ledger 안에(0012)
