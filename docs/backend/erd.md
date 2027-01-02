# ERD

- 최종 수정: 2027-01-02
- 상태: R1, R2 (identity, schedule, ledger)
- 근거: [백엔드 명세](spec.md), [결정 0007](../decisions/0007-db-access-async-sqlalchemy.md), [결정 0010](../decisions/0010-postgresql.md), [결정 0011](../decisions/0011-server-session-store-port.md)

PostgreSQL([0010](../decisions/0010-postgresql.md)), 테이블 변경은 Alembic 마이그레이션으로만 한다. 마이그레이션은 `app/platform/persistence/migrations/`에 손으로 쓴다([0007 보완](../decisions/0007-db-access-async-sqlalchemy.md)). 테이블마다 주인이 있고, 주인만 쓴다. 주인은 context다. `sessions`만 platform의 세션 저장소 구현이 주인이다([0011](../decisions/0011-server-session-store-port.md)).

```mermaid
erDiagram
  users ||--o{ sessions : "로그인"
  users ||--o{ events : "가진다"
  users ||--o{ todos : "가진다"
  users ||--o{ categories : "가진다"
  users ||--o{ transactions : "가진다"
  users ||--o{ subscriptions : "가진다"
  categories ||--o{ transactions : "분류"
  categories ||--o{ subscriptions : "분류"
  subscriptions ||--o{ transactions : "자동 기록"

  users {
    text id PK "UUID"
    text google_sub UK "구글 계정 ID"
    text email
    text name
    text picture_url "nullable"
    text time_zone "기본 Asia/Seoul"
    text status "active | blocked, 기본 active"
    datetime created_at
    datetime last_login_at
  }
  sessions {
    text id PK "UUID"
    text user_id FK
    text token_hash UK "SHA-256, 원문은 저장하지 않음"
    text user_agent "nullable, 기기 목록용(나중)"
    datetime created_at
    datetime last_used_at
    datetime expires_at "만든 뒤 90일"
  }
  oauth_states {
    text state PK
    text code_verifier "PKCE"
    text nonce
    text next_path
    text browser_hash "myhub_login 쿠키 값의 해시"
    datetime expires_at "10분"
  }
  events {
    text id PK "UUID"
    text user_id FK
    text title
    date date
    bool all_day
    text start_time "HH:MM, nullable"
    text end_time "HH:MM, nullable"
    text memo "nullable"
    datetime created_at
    datetime updated_at
    datetime deleted_at "nullable"
  }
  todos {
    text id PK "UUID"
    text user_id FK
    text title
    date due_date "nullable"
    text memo "nullable"
    datetime completed_at "nullable"
    datetime created_at
    datetime updated_at
    datetime deleted_at "nullable"
  }
  categories {
    text id PK "UUID"
    text user_id FK
    text kind "expense | income"
    text name "user_id, kind, name 유니크"
    int position "보여주는 순서"
    datetime created_at
    datetime updated_at
  }
  subscriptions {
    text id PK "UUID"
    text user_id FK
    text category_id FK
    text name
    bigint amount
    text cycle "monthly | yearly"
    int billing_month "nullable, 매년만"
    int billing_day
    date next_due_date "nullable, 멈추면 null"
    date last_recorded_on "nullable, 마지막으로 기록한 회차"
    text last_recorded_cycle "nullable, 그 회차의 주기"
    bool is_paused
    int version "동시에 고치는 것을 막는다"
    datetime created_at
    datetime updated_at
    datetime deleted_at "nullable"
  }
  transactions {
    text id PK "UUID"
    text user_id FK
    text category_id FK
    text kind "expense | income"
    bigint amount "1 이상"
    date date
    text memo "nullable"
    text subscription_id FK "nullable"
    date due_date "nullable, 회차. subscription_id와 유니크"
    datetime created_at
    datetime updated_at
    datetime deleted_at "nullable"
  }
```

## 테이블

| 테이블 | 주인 | 다른 곳에서 읽음 | 비고 |
|---|---|---|---|
| `users` | identity | platform 세션 확인기 (`id`, `status`, `time_zone`) | [0009](../decisions/0009-auth-check-in-platform.md). `status`는 R1에서 운영자가 DB에서 직접 바꾼다 |
| `sessions` | `app/platform/auth/`의 `SqlSessionStore` (`SessionStore` 포트 구현) | 없음. identity와 세션 확인기는 포트로만 쓴다 | [0011](../decisions/0011-server-session-store-port.md). 저장소를 Redis로 바꾸면 이 테이블은 없어진다 |
| `oauth_states` | identity | 없음 | 로그인 중에만 있는 행. 쓰면 바로 지운다 |
| `events` | schedule | 없음 | |
| `todos` | schedule | 없음 | |
| `categories`, `subscriptions`, `transactions` | ledger | 없음 | [0012](../decisions/0012-subscription-in-ledger.md) |

- 기록 시각(`*_at`)은 UTC다. 일정의 `date`, `start_time`, `end_time`은 시간대 없는 값이다([백엔드 명세 2장](spec.md#날짜와-시각-nfr-05)).
- 외래 키를 건다(PostgreSQL은 항상 검사한다). `sessions.user_id`는 사용자를 지우면 함께 지운다(`ON DELETE CASCADE`). `events`, `todos`도 같다(탈퇴, FR-AUTH-08).
- `users.status`는 `active`, `blocked` 두 값만 받는다(CHECK 제약). 가입 제한 목록은 없다(FR-AUTH-07).

## 인덱스

| 테이블 | 인덱스 | 쓰는 곳 |
|---|---|---|
| `users` | `google_sub` 유니크 | 로그인 |
| `sessions` | `token_hash` 유니크, `user_id` | 요청마다 세션 확인, 사용자별 정리 |
| `oauth_states` | `expires_at` | 만료 정리 |
| `events` | `(user_id, date)` | 하루·한 주 조회, 오늘 요약 |
| `todos` | `(user_id, completed_at, due_date)` | 남은·끝낸 목록, 오늘 요약 |
| `categories` | `(user_id, kind, name)` 유니크 | 이름 겹침 방지 |
| `transactions` | `(user_id, date)`, `(subscription_id, due_date)` 유니크 | 한 달 조회, 회차 중복 방지 |
| `subscriptions` | `user_id`, `next_due_date` | 목록, 주기 작업 |

- 인덱스는 마이그레이션에만 둔다. 코드는 인덱스 이름을 쓰지 않는다.
- 테이블 정의는 각 context `infrastructure/tables.py`(`sessions`는 `app/platform/auth/tables.py`)에 있다. 마이그레이션은 context를 import하지 않으므로, `tests/test_migration_schema.py`가 DB 없이 마이그레이션의 `upgrade()`를 기록해 열의 이름·타입·null 여부·기본 키를 비교한다. 어긋나면 gate가 실패한다.
- 지운 행(`deleted_at`이 있음)은 모든 조회에서 뺀다. 행 수가 적어 인덱스에 넣지 않는다.

## 변경 기록

- 2027-01-02: R1 테이블 (users, sessions, oauth_states, events, todos)
- 2027-01-02: `oauth_states.browser_hash`, 마이그레이션 위치
- 2027-01-02: PostgreSQL(0010), `users.status`, `sessions`의 주인은 `SessionStore` 구현(0011), 허용 목록 없앰
- 2027-01-02: 구현 반영 (인덱스는 마이그레이션에만, 스키마 비교 시험은 DB 없이)
- 2027-01-03: R2 테이블 (categories, subscriptions, transactions)
