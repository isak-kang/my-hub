# 0011. 서버 세션 유지, 세션 저장소는 포트 뒤에

- 날짜: 2027-01-02
- 상태: 채택
- 관련: [0006](0006-auth-google-oauth-session.md), [0009](0009-auth-check-in-platform.md), [0010](0010-postgresql.md)

## 결정

- 로그인은 0006대로 서버 세션 + httpOnly 쿠키를 쓴다. JWT(access 5분 + refresh 30일)는 쓰지 않는다.
- 세션을 저장하고 찾는 일은 `SessionStore` 포트 뒤에 둔다. 지금은 PostgreSQL로 구현하고, 나중에 Redis로 바꿔도 identity와 platform의 로직은 바뀌지 않는다.
- 가입은 막지 않는다. 구글 계정이 있으면 누구나 가입한다. 대신 사용자를 막을 수 있다(`users.status`). 자세한 내용은 [백엔드 명세 3장](../backend/spec.md).

### 포트의 위치

| 무엇 | 어디 |
|---|---|
| `SessionStore` 포트, 세션 값(`SessionRecord`) | `app/shared/auth.py` |
| 같이 있는 순수 규칙: `CurrentUser`, `hash_session_token`, 세션 유효 판단 | `app/shared/auth.py` (0009에서 이미 정함) |
| PostgreSQL 구현 `SqlSessionStore` (나중에 `RedisSessionStore`) | `app/platform/auth/` |
| 구현 고르기와 주입 | 각 context의 `dependencies.py` |

- 포트가 하는 일: 세션 만들기, 토큰 해시로 찾기, 마지막 사용 시각 갱신, 세션 하나 지우기, 사용자의 세션 모두 지우기, 만료된 세션 지우기. Redis처럼 만료를 저장소가 알아서 하는 구현은 마지막 것을 비워 둔다.
- identity의 application(로그인, 로그아웃)과 platform의 세션 확인기가 같은 포트를 쓴다. 둘 다 구현을 모른다.
- `users`(상태, 시간대)는 세션 저장소에 넣지 않는다. 세션 확인기는 0009대로 `users`를 DB에서 읽는다. 그래서 저장소를 Redis로 바꿔도 막힌 사용자는 바로 막힌다.
- 로그인은 "사용자 저장 → 세션 만들기" 순서로 한다. 저장소가 DB 트랜잭션 밖(Redis)에 있어도, 세션 만들기가 실패하면 사용자 행만 남고 다시 로그인하면 된다.

### 이 위치를 고른 이유

- 포트는 identity(context)와 platform이 같이 쓴다. context끼리, 그리고 platform에서 context로는 import할 수 없으므로 포트를 identity에 둘 수 없다. 둘 다 import할 수 있는 곳은 `app/shared`뿐이다.
- 포트는 프레임워크와 DB를 모르는 인터페이스라서 `app/shared`에 둘 수 있다. 0009가 이미 같은 파일에 `CurrentUser`와 순수 함수를 두기로 했다.
- 구현은 DB 엔진(지금)이나 Redis 클라이언트(나중)를 쓴다. 이런 공용 기반은 `app/platform/`에 둔다(`backend/agent/rules/architecture.md`). platform은 context를 import하지 않으므로 규칙을 지킨다.
- identity의 application은 포트만 알고, 구현은 `dependencies.py`가 주입한다. `dependencies.py`는 platform에 닿을 수 있다(0009).

## 이유 (JWT 대신 세션)

- BE 하나, 같은 주소(도메인)의 웹 하나다. 토큰을 다른 서비스에 넘길 일이 없다.
- 로그아웃과 막기가 바로 된다. 세션 행을 지우면 다음 요청부터 401이다. JWT는 만료 전까지 막을 수 없다.
- refresh 토큰 교체(rotation)와 재사용 탐지, FE의 "401이면 refresh하고 다시 보내기" 로직이 필요 없다. FE는 401이면 로그인 화면으로 보내기만 한다.
- access 5분 + refresh 30일 JWT도 refresh 토큰을 DB에 저장해야 끊을 수 있다. 결국 "세션 + 5분짜리 캐시"가 된다. 그 5분 동안은 막은 사용자도 통과한다.
- 세션 확인은 요청마다 DB를 한 번 읽는다. 앱 서버를 여러 대 띄워도 DB(또는 나중에 Redis)를 같이 보므로 문제가 없다.

## 다시 볼 때

- 네이티브 앱이 생겨서 쿠키가 아닌 토큰이 필요할 때.
- 서비스가 여러 개가 되어 한 토큰을 여러 서비스가 믿어야 할 때.
- 그때도 로그인 확인은 0009대로 platform 한곳에 있으므로, 바꾸는 곳은 세션 확인기와 identity의 로그인·로그아웃뿐이다.
