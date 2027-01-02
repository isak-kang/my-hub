from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.contexts.schedule.dependencies import (
    get_clock,
    get_current_user,
    get_event_repository,
    get_session_store,
    get_todo_repository,
    get_user_access_reader,
)
from app.shared.auth import CurrentUser
from main import create_app
from tests.fakes import (
    FakeSessionStore,
    FakeUserAccessReader,
    FixedClock,
    InMemoryEventRepository,
    InMemoryTodoRepository,
)

pytestmark = pytest.mark.api

EVENT = {"title": "치과 정기검진", "date": "2027-01-02", "all_day": False, "start_time": "10:00", "end_time": "11:00"}


class World:
    def __init__(self) -> None:
        self.user = CurrentUser("u1")
        self.events = InMemoryEventRepository()
        self.todos = InMemoryTodoRepository()
        self.app = create_app()
        self.app.dependency_overrides[get_current_user] = lambda: self.user
        self.app.dependency_overrides[get_event_repository] = lambda: self.events
        self.app.dependency_overrides[get_todo_repository] = lambda: self.todos
        self.app.dependency_overrides[get_clock] = lambda: FixedClock(datetime(2027, 1, 2, 1, 30, tzinfo=UTC))
        self.client = TestClient(self.app)

    def as_user(self, user_id: str) -> None:
        self.user = CurrentUser(user_id)


@pytest.fixture
def world() -> World:
    return World()


def test_create_and_read_an_event(world: World) -> None:
    created = world.client.post("/api/schedule/events", json=EVENT | {"memo": "보험증"})

    assert created.status_code == 201 and created.json()["status"] == 201
    data = created.json()["data"]
    assert data["memo"] == "보험증" and data["is_ongoing"] is True
    found = world.client.get(f"/api/schedule/events/{data['id']}").json()["data"]
    assert found == data


@pytest.mark.parametrize(
    ("body", "code"),
    [
        (EVENT | {"title": "  "}, "SCHEDULE_002"),
        (EVENT | {"title": "가" * 101}, "SCHEDULE_003"),
        (EVENT | {"start_time": None}, "SCHEDULE_004"),
        (EVENT | {"end_time": "09:00"}, "SCHEDULE_005"),
        (EVENT | {"memo": "가" * 1001}, "SCHEDULE_006"),
    ],
)
def test_event_rules_answer_with_their_own_codes(world: World, body: dict[str, object], code: str) -> None:
    response = world.client.post("/api/schedule/events", json=body)

    assert response.status_code == 400
    assert response.json()["code"] == code


@pytest.mark.parametrize("body", [EVENT | {"date": "2027-13-01"}, EVENT | {"start_time": "24:00"}, {"title": "x"}])
def test_malformed_input_is_422(world: World, body: dict[str, object]) -> None:
    response = world.client.post("/api/schedule/events", json=body)

    assert response.status_code == 422
    assert response.json()["message"] == "입력한 값을 확인해 주세요."


def test_event_ending_at_midnight_is_accepted(world: World) -> None:
    response = world.client.post("/api/schedule/events", json=EVENT | {"start_time": "23:00", "end_time": "24:00"})

    assert response.status_code == 201
    assert response.json()["data"]["end_time"] == "24:00"


def test_week_view_and_defaults_routes(world: World) -> None:
    world.client.post("/api/schedule/events", json=EVENT)

    week = world.client.get("/api/schedule/events", params={"view": "week"}).json()["data"]
    defaults = world.client.get("/api/schedule/events/defaults").json()["data"]

    assert (week["start_date"], week["end_date"], len(week["days"])) == ("2026-12-28", "2027-01-03", 7)
    assert week["refresh_at"] == "2027-01-02T02:00:00Z"
    assert "memo" not in week["days"][5]["events"][0]
    assert defaults == {"date": "2027-01-02", "all_day": False, "start_time": "11:00", "end_time": "12:00"}


def test_delete_then_restore(world: World) -> None:
    event_id = world.client.post("/api/schedule/events", json=EVENT).json()["data"]["id"]

    deleted = world.client.delete(f"/api/schedule/events/{event_id}").json()["data"]

    assert deleted == {"id": event_id, "restorable_until": "2027-01-02T01:40:00Z"}
    assert world.client.get(f"/api/schedule/events/{event_id}").json()["code"] == "SCHEDULE_001"
    assert world.client.post(f"/api/schedule/events/{event_id}/restore").status_code == 200


def test_todo_flow_with_presets(world: World) -> None:
    created = world.client.post("/api/schedule/todos", json={"title": "여권 사진", "due_preset": "today"})
    todo_id = created.json()["data"]["id"]

    detail = world.client.get(f"/api/schedule/todos/{todo_id}").json()["data"]
    kept = world.client.put(f"/api/schedule/todos/{todo_id}", json={"title": "여권 사진 찍기"}).json()["data"]
    done = world.client.post(f"/api/schedule/todos/{todo_id}/complete").json()["data"]

    assert created.status_code == 201
    assert (detail["due_preset"], detail["due_label"], len(detail["due_options"])) == ("today", "오늘까지", 4)
    assert kept["due_date"] == "2027-01-02"
    assert done["is_done"] and done["done_label"] == "오늘 끝냄" and done["due_status"] == "none"
    assert world.client.post(f"/api/schedule/todos/{todo_id}/reopen").json()["data"]["is_done"] is False


def test_date_preset_needs_a_date(world: World) -> None:
    response = world.client.post("/api/schedule/todos", json={"title": "서류", "due_preset": "date"})

    assert response.status_code == 400 and response.json()["code"] == "SCHEDULE_008"


def test_todo_list_and_summary_and_due_options(world: World) -> None:
    for i in range(3):
        world.client.post("/api/schedule/todos", json={"title": f"할 일 {i}"})

    page = world.client.get("/api/schedule/todos", params={"limit": 2}).json()["data"]
    rest = world.client.get("/api/schedule/todos", params={"cursor": page["next_cursor"], "limit": 500}).json()["data"]
    summary = world.client.get("/api/schedule/today").json()["data"]
    options = world.client.get("/api/schedule/todos/due-options").json()["data"]["options"]

    assert (page["status"], page["open_count"], len(page["items"])) == ("open", 3, 2)
    assert len(rest["items"]) == 1 and rest["next_cursor"] is None
    assert (summary["todo_count"], summary["todo_more_count"], summary["today"]) == (3, 0, "2027-01-02")
    assert options[1] == {"preset": "today", "label": "오늘", "date": "2027-01-02", "description": "1월 2일 토요일까지"}


def test_bad_cursor_and_limit(world: World) -> None:
    assert world.client.get("/api/schedule/todos", params={"cursor": "x"}).json()["code"] == "SCHEDULE_010"
    assert world.client.get("/api/schedule/todos", params={"limit": 0}).status_code == 422


def test_other_users_cannot_touch_my_data(world: World) -> None:
    event_id = world.client.post("/api/schedule/events", json=EVENT).json()["data"]["id"]
    todo_id = world.client.post("/api/schedule/todos", json={"title": "빨래"}).json()["data"]["id"]
    world.as_user("intruder")

    calls = [
        world.client.get(f"/api/schedule/events/{event_id}"),
        world.client.put(f"/api/schedule/events/{event_id}", json=EVENT),
        world.client.delete(f"/api/schedule/events/{event_id}"),
        world.client.post(f"/api/schedule/events/{event_id}/restore"),
        world.client.get(f"/api/schedule/todos/{todo_id}"),
        world.client.put(f"/api/schedule/todos/{todo_id}", json={"title": "x"}),
        world.client.delete(f"/api/schedule/todos/{todo_id}"),
        world.client.post(f"/api/schedule/todos/{todo_id}/restore"),
        world.client.post(f"/api/schedule/todos/{todo_id}/complete"),
        world.client.post(f"/api/schedule/todos/{todo_id}/reopen"),
    ]

    assert [c.status_code for c in calls] == [404] * len(calls)
    assert world.client.get("/api/schedule/todos").json()["data"]["items"] == []
    world.as_user("u1")
    assert world.client.get(f"/api/schedule/todos/{todo_id}").json()["data"]["title"] == "빨래"


def test_without_a_session_everything_is_401() -> None:
    app = create_app()
    app.dependency_overrides[get_session_store] = FakeSessionStore
    app.dependency_overrides[get_user_access_reader] = FakeUserAccessReader
    client = TestClient(app)

    assert client.get("/api/schedule/today").status_code == 401
    assert client.post("/api/schedule/todos", json={"title": "x"}).json()["code"] == "UNAUTHORIZED"


def test_cookie_post_from_another_site_is_403(world: World) -> None:
    world.client.cookies.set("myhub_session", "anything")

    response = world.client.post("/api/schedule/todos", json={"title": "x"}, headers={"Origin": "https://evil.example"})
    same_site = world.client.post(
        "/api/schedule/todos", json={"title": "x"}, headers={"Origin": "http://localhost:5173/"}
    )

    assert response.status_code == 403 and world.todos.rows.keys() <= {same_site.json()["data"]["id"]}
    assert same_site.status_code == 201


def test_month_calendar_counts_events(world: World) -> None:
    for day in ("2027-01-02", "2027-01-02", "2027-02-01"):
        world.client.post("/api/schedule/events", json=EVENT | {"date": day})

    january = world.client.get("/api/schedule/calendar").json()["data"]
    february = world.client.get("/api/schedule/calendar", params={"date": "2027-02-15"}).json()["data"]
    days = {d["date"]: d for week in january["weeks"] for d in week}

    assert (january["start_date"], january["prev_date"], january["next_date"]) == (
        "2027-01-01",
        "2026-12-01",
        "2027-02-01",
    )
    assert [len(week) for week in january["weeks"]] == [7] * 5
    assert january["weeks"][0][0] == {"date": "2026-12-28", "in_month": False, "is_today": False, "event_count": 0}
    assert days["2027-01-02"] == {"date": "2027-01-02", "in_month": True, "is_today": True, "event_count": 2}
    assert (january["new_event_date"], february["new_event_date"]) == ("2027-01-02", "2027-02-01")
    assert len(february["weeks"]) == 4
    assert january["refresh_at"] == "2027-01-02T15:00:00Z"
    assert world.client.get("/api/schedule/calendar", params={"date": "1999-12-31"}).status_code == 422
