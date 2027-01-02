# 0010. DB: SQLite 대신 PostgreSQL

- 날짜: 2027-01-02
- 상태: 채택
- 대체: [0001](0001-monorepo-and-stack.md)의 "DB는 SQLite로 시작한다", [0007](0007-db-access-async-sqlalchemy.md)의 SQLite 설정(WAL 모드, `busy_timeout`, `PRAGMA foreign_keys`)과 드라이버 aiosqlite

## 결정

- DB는 PostgreSQL을 쓴다.
- 접근 방식은 0007 그대로다: SQLAlchemy 2.0 async, Alembic. 드라이버만 aiosqlite에서 asyncpg(Apache-2.0)로 바꾼다.
- 마이그레이션 위치(`app/platform/persistence/migrations/`)와 손으로 쓰는 마이그레이션, context별 "테이블 정의가 마이그레이션 결과와 같다" 시험은 0007 보완 그대로 둔다.
- 외래 키는 PostgreSQL이 항상 검사한다. `PRAGMA` 같은 따로 켜는 설정은 없다.
- 로컬 개발은 Docker Compose로 공식 `postgres` 이미지를 띄운다. 메이저 버전은 고정한다. 데이터 볼륨은 레포 밖에 두거나 Docker 볼륨을 쓴다.
- 접속 정보는 `DATABASE_URL`(`postgresql+asyncpg://사용자:비밀번호@호스트:5432/DB이름`) 하나다. 비밀번호는 `.env`에만 둔다.

## 이유

- SQLite는 서버 한 대의 파일 하나다. 앱 서버를 한 대만 띄울 수 있고, 그 서버가 죽으면 서비스가 멈춘다. 나중에 다른 사람이 쓰면 가용성이 없다.
- PostgreSQL은 여러 앱 서버가 DB 하나를 같이 쓸 수 있다. 앱 서버를 늘리거나 바꿔도 데이터는 그대로다. 관리형 DB(백업, 복제)를 고를 수도 있다.
- 나중에 SQLite에서 옮기려면 데이터 이전과 SQL 차이 정리가 필요하다. 데이터가 없는 지금 바꾸는 것이 가장 싸다.
- 0007에서 async SQLAlchemy를 골랐기 때문에 드라이버와 설정만 바뀌고 repository 코드 모양은 같다.

## R1 구현에서 할 일

- 로컬 개발용 Docker Compose 파일(`postgres` 서비스 하나). 위치와 이름은 구현 때 정한다.
- CI의 `backend gate` 시험이 쓸 PostgreSQL 서비스 컨테이너. 지금은 CI를 바꾸지 않고, R1 구현 PR에서 workflow에 더한다.
- `DATABASE_URL` 설정 component, `.env.example`, `backend/docs/environment.md`.
- 시험은 가상 데이터만 쓰는 시험용 DB에서 돌린다. 실제 기록이 든 DB에 붙지 않는다.

## 대가

- 개발할 때 Docker가 있어야 한다. 파일 하나로 끝나던 SQLite보다 준비가 하나 늘어난다.
- 운영할 때 DB 서버를 따로 두어야 한다. 배포 위치와 백업은 아직 미정이다([사용 기술](../04-tech-stack.md)).
