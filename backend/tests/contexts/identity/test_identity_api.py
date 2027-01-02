from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi.testclient import TestClient

from app.contexts.identity.dependencies import (
    get_clock,
    get_google,
    get_login_state_repository,
    get_session_store,
    get_user_access_reader,
    get_user_repository,
)
from main import create_app
from tests.fakes import (
    FakeGoogle,
    FakeSessionStore,
    FakeUserAccessReader,
    FixedClock,
    InMemoryLoginStateRepository,
    InMemoryUserRepository,
)

pytestmark = pytest.mark.api

APP = "http://localhost:5173"
SESSION = "__Host-myhub_session"


class World:
    def __init__(self) -> None:
        self.access = FakeUserAccessReader()
        self.users = InMemoryUserRepository(self.access)
        self.states = InMemoryLoginStateRepository()
        self.sessions = FakeSessionStore()
        self.google = FakeGoogle()
        app = create_app()
        app.dependency_overrides[get_user_repository] = lambda: self.users
        app.dependency_overrides[get_login_state_repository] = lambda: self.states
        app.dependency_overrides[get_session_store] = lambda: self.sessions
        app.dependency_overrides[get_user_access_reader] = lambda: self.access
        app.dependency_overrides[get_google] = lambda: self.google
        app.dependency_overrides[get_clock] = lambda: FixedClock()
        # https so the Secure cookies are sent back, as a browser would.
        self.client = TestClient(app, base_url="https://testserver", follow_redirects=False)

    def login(self, next_path: str = "/todos") -> str:
        start = self.client.get("/api/auth/google/login", params={"next": next_path})
        state = parse_qs(urlsplit(start.headers["location"]).query)["state"][0]
        return self.client.get("/api/auth/google/callback", params={"code": "c", "state": state}).headers["location"]


@pytest.fixture
def world() -> World:
    return World()


def test_login_start_redirects_to_google_with_a_browser_cookie(world: World) -> None:
    response = world.client.get("/api/auth/google/login", params={"next": "/todos"})

    assert response.status_code == 302
    assert response.headers["location"].startswith("https://accounts.example/auth")
    cookie = response.headers["set-cookie"]
    assert "myhub_login=" in cookie and "HttpOnly" in cookie and "Path=/api/auth/google" in cookie
    assert "samesite=lax" in cookie.lower()


def test_full_login_sets_the_session_cookie_and_me_works(world: World) -> None:
    location = world.login("/todos")

    assert location == f"{APP}/todos"
    assert world.client.cookies.get(SESSION)
    me = world.client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["data"]["email"] == "tester@example.com"
    assert me.json()["data"]["picture_url"] is None


def test_session_cookie_attributes(world: World) -> None:
    start = world.client.get("/api/auth/google/login")
    state = parse_qs(urlsplit(start.headers["location"]).query)["state"][0]

    response = world.client.get("/api/auth/google/callback", params={"code": "c", "state": state})

    cookies = response.headers.get_list("set-cookie")
    session_cookie = next(c for c in cookies if c.startswith(SESSION))
    for part in ("HttpOnly", "Secure", "Path=/", "Max-Age=2592000"):
        assert part in session_cookie
    assert any(c.startswith("myhub_login=") and "Max-Age=0" in c for c in cookies)


def test_callback_from_another_browser_does_not_log_in(world: World) -> None:
    start = world.client.get("/api/auth/google/login", params={"next": "/me"})
    state = parse_qs(urlsplit(start.headers["location"]).query)["state"][0]
    victim = TestClient(world.client.app, base_url="https://testserver", follow_redirects=False)

    response = victim.get("/api/auth/google/callback", params={"code": "c", "state": state})

    assert response.headers["location"] == f"{APP}/login?error=IDENTITY_003&next=%2Fme"
    assert SESSION not in victim.cookies
    assert world.sessions.records == {}


def test_cancelled_login_redirects_with_the_error_code(world: World) -> None:
    start = world.client.get("/api/auth/google/login", params={"next": "/todos"})
    state = parse_qs(urlsplit(start.headers["location"]).query)["state"][0]

    response = world.client.get("/api/auth/google/callback", params={"error": "access_denied", "state": state})

    assert response.headers["location"] == f"{APP}/login?error=IDENTITY_002&next=%2Ftodos"


def test_open_redirect_is_refused(world: World) -> None:
    assert world.login("//evil.com") == f"{APP}/"


def test_me_without_a_session_is_401(world: World) -> None:
    response = world.client.get("/api/auth/me")

    assert response.status_code == 401
    assert response.json() == {"status": 401, "code": "UNAUTHORIZED", "message": "로그인이 필요해요.", "data": None}


def test_logout_ends_the_session_for_the_same_cookie(world: World) -> None:
    world.login()
    token = world.client.cookies.get(SESSION)

    response = world.client.post("/api/auth/logout", headers={"Origin": APP})

    assert response.status_code == 200 and response.json()["data"] is None
    assert any(c.startswith(SESSION) and "Max-Age=0" in c for c in response.headers.get_list("set-cookie"))
    again = TestClient(world.client.app, base_url="https://testserver", cookies={SESSION: token})
    assert again.get("/api/auth/me").status_code == 401


def test_logout_without_a_session_is_still_200(world: World) -> None:
    assert world.client.post("/api/auth/logout").status_code == 200


def test_blocked_user_is_cut_off_on_the_next_request(world: World) -> None:
    world.login()
    [user] = world.users.users.values()
    world.access.put(user.id, status="blocked")

    assert world.client.get("/api/auth/me").status_code == 401
    assert world.sessions.records == {}


def test_post_with_cookies_from_another_origin_is_403(world: World) -> None:
    world.login()

    response = world.client.post("/api/auth/logout", headers={"Origin": "https://evil.example"})

    assert response.status_code == 403
    assert response.json()["code"] == "FORBIDDEN"
    assert response.json()["message"] == "요청을 처리할 수 없어요. 앱을 새로고침해 주세요."
    assert len(world.sessions.records) == 1


def test_post_with_cookies_and_no_origin_is_403(world: World) -> None:
    world.login()

    assert world.client.post("/api/auth/logout").status_code == 403


def test_login_error_messages(world: World) -> None:
    blocked = world.client.get("/api/auth/login-errors/IDENTITY_001").json()["data"]
    unknown = world.client.get("/api/auth/login-errors/whatever").json()["data"]

    assert blocked == {"code": "IDENTITY_001", "message": "이용이 제한된 계정이에요."}
    assert unknown["code"] == "IDENTITY_002"


def test_database_missing_is_a_clean_503() -> None:
    client = TestClient(create_app(), base_url="https://testserver", cookies={SESSION: "x"})

    response = client.get("/api/auth/me")

    assert response.status_code == 503
    assert response.json()["code"] == "COMMON_INTERNAL_SERVER_ERROR"
