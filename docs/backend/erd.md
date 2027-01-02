# ERD

- 최종 수정: 2027-01-02
- 상태: R1 초안 (identity, schedule)
- 근거: [백엔드 명세](spec.md), [결정 0007](../decisions/0007-db-access-async-sqlalchemy.md)

SQLite 파일 하나, 테이블 변경은 Alembic 마이그레이션으로만 한다. 마이그레이션은 `app/platform/persistence/migrations/`에 손으로 쓴다([0007 보완](../decisions/0007-db-access-async-sqlalchemy.md)). 테이블마다 주인 context가 있고, 주인만 쓴다.

```mermaid
erDiagram
  users ||--o{ sessions : "로그인"
  users ||--o{ events : "가진다"
  users ||--o{ todos : "가진다"

  users {
    text id PK "UUID"
    text google_sub UK "구글 계정 ID"
    text email
    text name
    text picture_url "nullable"
    text time_zone "기본 Asia/Seoul"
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
```

## 테이블

| 테이블 | 주인 context | 다른 곳에서 읽음 | 비고 |
|---|---|---|---|
| `users` | identity | platform 세션 확인기 (`id`, `email`, `time_zone`) | [0009](../decisions/0009-auth-check-in-platform.md) |
| `sessions` | identity | platform 세션 확인기 (`id`, `user_id`, `token_hash`, `created_at`, `expires_at`, `last_used_at`), `last_used_at` 갱신과 허용 목록에서 빠진 사용자의 세션 삭제만 | 0009 |
| `oauth_states` | identity | 없음 | 로그인 중에만 있는 행. 쓰면 바로 지운다 |
| `events` | schedule | 없음 | |
| `todos` | schedule | 없음 | |

- 기록 시각(`*_at`)은 UTC다. 일정의 `date`, `start_time`, `end_time`은 시간대 없는 값이다([백엔드 명세 2장](spec.md#날짜와-시각-nfr-05)).
- 외래 키는 켠다(`PRAGMA foreign_keys=ON`). `sessions.user_id`는 사용자를 지우면 함께 지운다(`ON DELETE CASCADE`). `events`, `todos`도 같다(탈퇴, FR-AUTH-08).
- 허용 이메일 목록은 테이블이 아니라 환경 변수다(`AUTH_ALLOWED_EMAILS`). 공개 가입(FR-AUTH-07)을 만들 때 다시 본다.

## 인덱스

| 테이블 | 인덱스 | 쓰는 곳 |
|---|---|---|
| `users` | `google_sub` 유니크 | 로그인 |
| `sessions` | `token_hash` 유니크, `user_id` | 요청마다 세션 확인, 사용자별 정리 |
| `oauth_states` | `expires_at` | 만료 정리 |
| `events` | `(user_id, date)` | 하루·한 주 조회, 오늘 요약 |
| `todos` | `(user_id, completed_at, due_date)` | 남은·끝낸 목록, 오늘 요약 |

- 인덱스 정의는 각 context `domain/`에 상수로 두고, 적용은 마이그레이션에서 한다(`backend/agent/rules/architecture.md`). 마이그레이션은 context를 import하지 않으므로, context마다 "도메인 상수·테이블 정의가 마이그레이션 결과와 같다"는 시험을 둔다.
- 지운 행(`deleted_at`이 있음)은 모든 조회에서 뺀다. 행 수가 적어 인덱스에 넣지 않는다.

## 변경 기록

- 2027-01-02: R1 테이블 (users, sessions, oauth_states, events, todos)
- 2027-01-02: `oauth_states.browser_hash`, 마이그레이션 위치
