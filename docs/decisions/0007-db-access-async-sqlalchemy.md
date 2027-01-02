# 0007. DB 접근: async SQLAlchemy + Alembic

- 날짜: 2027-01-02
- 상태: 채택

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
