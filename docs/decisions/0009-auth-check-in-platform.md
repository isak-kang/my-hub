# 0009. 로그인 확인은 platform이, 로그인·세션 관리는 identity가

- 날짜: 2027-01-02
- 상태: 제안 (사용자 확인 전)
- 관련: [0006](0006-auth-google-oauth-session.md)

## 결정

- **identity context**가 로그인 흐름, 사용자, 세션의 생성·삭제를 맡는다. `users`, `oauth_states` 테이블의 주인이다. 세션은 `SessionStore` 포트로 만들고 지운다([0011](0011-server-session-store-port.md)).
- **요청마다 "누가 로그인했나"를 확인하는 일**은 `app/platform/auth/`의 세션 확인기가 한다.
  - 쿠키의 세션 토큰으로 `SessionStore`에서 세션을 찾고, `users`를 읽어 `CurrentUser(user_id, time_zone)`를 만든다. `users`는 읽기만 한다. 세션에 쓰는 것은 마지막 사용 시각 갱신과, 막힌 사용자(`users.status = blocked`)의 세션 삭제뿐이다. 막힌 사용자는 401 `UNAUTHORIZED`.
  - 토큰 해시와 만료 판단은 `app/shared/auth.py`의 순수 함수를 identity와 같이 쓴다. 규칙이 두 곳에 생기지 않는다.
  - `CurrentUser`는 `app/shared/auth.py`에 프레임워크 없는 값 객체로 둔다. 모든 context의 application이 이것을 인자로 받는다.
  - 각 context는 `dependencies.py`에서 세션 확인기를 `Depends`로 연결한다. 로그인이 안 됐으면 401 `UNAUTHORIZED`.
- CSRF 확인(상태를 바꾸는 요청의 `Origin` 검사)도 `app/shared/middleware/`의 미들웨어로 모든 요청에 한 번에 적용한다.

## 이유

- 모든 context가 로그인한 사용자를 알아야 하지만 identity를 import할 수 없다(context 독립 규칙). platform은 여러 context가 같이 쓰는 것을 두는 곳이고, `dependencies.py`는 platform에 닿을 수 있다.
- `users` 테이블을 platform이 읽는 것은 identity와 DB 수준으로 묶이는 일이다. 읽는 열을 `id`, `status`, `time_zone`으로 한정하고, identity가 이 열을 바꿀 때는 platform의 확인기와 시험을 같이 고친다.
- 세션은 포트 뒤에 있으므로 platform이 `sessions` 테이블의 열을 직접 알지 않는다. 저장소 구현(`app/platform/auth/`)만 안다.

## 보완 (2027-01-02)

- 허용 목록 재확인은 없앴다. 대신 요청마다 `users.status`를 본다([0006 보완](0006-auth-google-oauth-session.md)).
- 세션 읽기·쓰기는 `SessionStore` 포트를 거친다. 포트는 `app/shared/auth.py`, 구현은 `app/platform/auth/`다([0011](0011-server-session-store-port.md)).
