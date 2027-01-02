# 로컬에서 실행하기 (PostgreSQL, 구글 로그인)

gate와 시험은 실제 DB를 쓰지 않는다. 앱을 직접 띄워 보거나 SQL 구현을 확인할 때만 PostgreSQL이 필요하다.
개발용 DB에는 가상 데이터만 넣는다.

## 가장 쉬운 방법: docker compose

레포 루트에서 DB, 백엔드, 프론트엔드를 한 번에 띄운다. 아래 2(`.env`)와 4(구글 OAuth)만 해 두면 된다.

```bash
docker compose up -d        # 켜기. 백엔드는 시작할 때 alembic upgrade head를 한다
docker compose logs -f      # 로그
docker compose down         # 끄기. DB 데이터는 볼륨(pgdata)에 남는다
```

- 브라우저는 http://localhost:5173 만 쓴다.
- compose 안에서는 `DATABASE_URL`을 compose가 컨테이너용 주소로 바꿔 넣는다. `backend/.env`의 `DATABASE_URL`은 compose 밖에서 직접 실행할 때만 쓰인다.
- DB 비밀번호는 기본 `myhub-local`(이 PC에서만 열림)이다. 바꾸려면 루트 `.env`에 `MYHUB_DB_PASSWORD=...`를 둔다.
- 아래 1, 3, 5는 compose 없이 직접 실행할 때의 방법이다.

## 1. PostgreSQL 띄우기

Docker가 있으면:

```bash
docker run -d --name myhub-db -p 5432:5432 \
  -e POSTGRES_USER=myhub -e POSTGRES_PASSWORD=<비밀번호> -e POSTGRES_DB=myhub postgres:17
```

Docker도 sudo도 없으면 파이썬 패키지 `pgserver`로 임시 서버를 띄울 수 있다(Python 3.12 필요).

```bash
uv run --python 3.12 --with pgserver python -c \
  "import pgserver; s = pgserver.get_server('/tmp/myhub-pg', cleanup_mode=None); print(s.get_uri())"
# 주소의 postgresql:// 를 postgresql+asyncpg:// 로 바꿔 DATABASE_URL에 쓴다
```

## 2. `.env` 채우기

`backend/.env`에 적는다(커밋하지 않는다). 변수 설명은 [environment.md](environment.md).

```text
APP_BASE_URL=http://localhost:5173
DATABASE_URL=postgresql+asyncpg://myhub:<비밀번호>@localhost:5432/myhub
GOOGLE_CLIENT_ID=<구글 콘솔의 클라이언트 ID>
GOOGLE_CLIENT_SECRET=<구글 콘솔의 클라이언트 비밀 값>
GOOGLE_REDIRECT_URI=http://localhost:5173/api/auth/google/callback
SESSION_COOKIE_SECURE=false
```

## 3. 테이블 만들기

```bash
cd backend
uv run alembic upgrade head      # 되돌리기: uv run alembic downgrade base
```

## 4. 구글 OAuth 클라이언트

Google Cloud 콘솔 → API 및 서비스 → 사용자 인증 정보 → OAuth 클라이언트 ID(웹 애플리케이션).

- 승인된 리디렉션 URI: `http://localhost:5173/api/auth/google/callback`
- 동의 화면의 범위: `openid`, `email`, `profile`

FE 개발 서버(5173)가 `/api`를 BE(8000)로 넘기므로, 브라우저에서는 한 주소(5173)만 쓴다. 그래서 쿠키와 `Origin` 검사가 그대로 맞는다.

## 5. 실행

```bash
cd backend && uv run uvicorn main:app --reload     # http://localhost:8000/docs
cd frontend && pnpm dev                              # http://localhost:5173
```
