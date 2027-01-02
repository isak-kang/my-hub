# 0007. DB 접근: async SQLAlchemy + Alembic

- 날짜: 2027-01-02
- 상태: 채택 (SQLite 부분은 [0010](0010-postgresql.md)이 대체)

## 결정

- DB는 SQLite([결정 0001](0001-monorepo-and-stack.md)), 접근은 SQLAlchemy 2.0의 **async** 방식(`AsyncEngine`, `AsyncSession`)과 드라이버 aiosqlite로 한다.
- SQLAlchemy는 infrastructure의 repository 구현(`Sql{Aggregate}Repository`)에서만 쓴다. domain과 application은 SQLAlchemy를 모른다.
- 엔진과 세션 팩토리는 `app/platform/persistence/`에 두고, lifespan에서 열고 닫는다. repository는 `dependencies.py`에서 주입한다.
- 테이블 변경은 Alembic 마이그레이션 파일로만 한다.
- SQLite는 WAL 모드로 연다. 외래 키 검사를 켠다.

## 이유

- 템플릿의 라우터가 `async def`라서, DB 호출도 async여야 이벤트 루프를 막지 않는다. sync 호출을 섞으면 스레드로 돌려야 해서 규칙이 복잡해진다.
- R4의 토스증권 API(httpx)처럼 외부 호출도 async라서 방식이 하나로 맞는다.
- Alembic을 쓰면 테이블 변경이 파일로 남아 PR에서 검토할 수 있고, 운영 DB에도 같은 순서로 적용된다.

## 주의

- async 세션은 요청(작업) 하나에 하나씩 쓰고, 여러 작업이 나눠 쓰지 않는다.
- 관계를 나중에 불러오는(lazy loading) 방식은 async에서 에러가 난다. 필요한 값은 조회할 때 함께 불러온다.

## 보완 (2027-01-02): 마이그레이션 위치와 SQLite 설정

- gate는 `backend/` 바로 아래에 `app/`, `tests/`, `tools/` 말고 파이썬 폴더를 두지 못하게 한다. 그래서 Alembic의 마이그레이션은 `app/platform/persistence/migrations/`에 둔다. `alembic.ini`는 `backend/` 바로 아래에 둔다(파이썬 파일이 아니다).
- platform은 context를 import할 수 없으므로, 마이그레이션은 context의 모델을 읽어 자동 생성(autogenerate)하지 않고 테이블 정의를 손으로 쓴다.
- 대신 "코드의 테이블 정의가 마이그레이션과 같다"는 시험을 둔다. 어긋나면 gate가 실패한다. gate는 실제 DB를 쓰지 않으므로, 시험은 마이그레이션의 `upgrade()`를 기록해 열을 비교한다(2027-01-02 구현 때 정함).
- SQLite는 WAL 모드와 함께 `busy_timeout`(5초)을 켠다. async로 동시에 쓸 때 "database is locked"를 줄인다.

## 보완 (2027-01-02): PostgreSQL

- 이 결정은 [0010](0010-postgresql.md)이 일부 대체한다. DB는 PostgreSQL, 드라이버는 asyncpg다. 위의 SQLite 설정(WAL 모드, `busy_timeout`, 외래 키 켜기)은 쓰지 않는다.
- async SQLAlchemy, Alembic, 마이그레이션 위치, 손으로 쓰는 마이그레이션과 시험은 그대로다.
