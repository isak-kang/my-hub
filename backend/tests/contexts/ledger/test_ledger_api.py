from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app.contexts.ledger.dependencies import (
    get_category_repository,
    get_clock,
    get_current_user,
    get_session_store,
    get_subscription_repository,
    get_transaction_repository,
    get_user_access_reader,
)
from app.shared.auth import CurrentUser
from main import create_app
from tests.fakes import (
    FakeSessionStore,
    FakeUserAccessReader,
    FixedClock,
    InMemoryCategoryRepository,
    InMemorySubscriptionRepository,
    InMemoryTransactionRepository,
)

pytestmark = pytest.mark.api

API = "/api/ledger"


class World:
    def __init__(self) -> None:
        self.user = CurrentUser("u1")
        self.clock = FixedClock(datetime(2027, 1, 2, 1, 30, tzinfo=UTC))
        categories, transactions = InMemoryCategoryRepository(), InMemoryTransactionRepository()
        subscriptions = InMemorySubscriptionRepository(transactions)
        app = create_app()
        app.dependency_overrides[get_current_user] = lambda: self.user
        app.dependency_overrides[get_category_repository] = lambda: categories
        app.dependency_overrides[get_transaction_repository] = lambda: transactions
        app.dependency_overrides[get_subscription_repository] = lambda: subscriptions
        app.dependency_overrides[get_clock] = lambda: self.clock
        self.client = TestClient(app)

    def category(self, name: str = "식비") -> str:
        found = self.client.get(f"{API}/categories").json()["data"]["categories"]
        return str(next(c["id"] for c in found if c["name"] == name))

    def transaction(self, **changes: object) -> dict[str, object]:
        body = {"kind": "expense", "amount": 12_000, "category_id": self.category(), "date": "2027-01-02"}
        return body | changes

    def subscription(self, **changes: object) -> dict[str, object]:
        body = {
            "name": "음악",
            "amount": 10_900,
            "category_id": self.category("구독"),
            "cycle": "monthly",
            "billing_day": 2,
        }
        return body | changes


@pytest.fixture
def world() -> World:
    return World()


def test_transaction_flow(world: World) -> None:
    defaults = world.client.get(f"{API}/transactions/defaults").json()["data"]
    created = world.client.post(f"{API}/transactions", json=world.transaction(memo="점심"))
    data = created.json()["data"]
    path = f"{API}/transactions/{data['id']}"
    form = world.client.get(path).json()["data"]
    updated = world.client.put(path, json=world.transaction(amount=9_000)).json()["data"]
    deleted = world.client.delete(path).json()["data"]

    assert (defaults["date"], defaults["kind"], len(defaults["categories"])) == ("2027-01-02", "expense", 13)
    assert created.status_code == 201
    assert (data["category_name"], data["memo"], data["is_automatic"]) == ("식비", "점심", False)
    assert form["transaction"] == data
    assert (updated["amount"], updated["memo"]) == (9_000, None)
    assert deleted["restorable_until"] == "2027-01-02T01:40:00Z"
    assert world.client.get(path).json()["code"] == "LEDGER_001"
    assert world.client.post(f"{path}/restore").json()["data"]["amount"] == 9_000
    assert world.client.post(f"{path}/restore").status_code == 200


def test_restore_after_ten_minutes_is_409(world: World) -> None:
    created = world.client.post(f"{API}/transactions", json=world.transaction()).json()["data"]
    path = f"{API}/transactions/{created['id']}"
    world.client.delete(path)
    world.clock.current += timedelta(minutes=10, seconds=1)

    response = world.client.post(f"{path}/restore")
    assert (response.status_code, response.json()["code"]) == (409, "LEDGER_007")


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        ({"amount": 0}, "LEDGER_002"),
        ({"amount": 10_000_000_001}, "LEDGER_003"),
        ({"category_id": None}, "LEDGER_004"),
        ({"kind": "income"}, "LEDGER_004"),
        ({"memo": "가" * 1001}, "LEDGER_005"),
        ({"date": "1999-12-31"}, "LEDGER_006"),
    ],
)
def test_transaction_rules_answer_with_their_own_codes(world: World, changes: dict[str, object], code: str) -> None:
    response = world.client.post(f"{API}/transactions", json=world.transaction(**changes))
    assert (response.status_code, response.json()["code"]) == (400, code)


def test_month_and_defaults_for_another_month(world: World) -> None:
    world.client.post(f"{API}/transactions", json=world.transaction(date="2026-12-31"))
    month = world.client.get(f"{API}/month", params={"month": "2026-12"}).json()["data"]
    defaults = world.client.get(f"{API}/transactions/defaults", params={"month": "2026-12"}).json()["data"]

    assert (month["prev_month"], month["next_month"], month["is_current"]) == ("2026-11", "2027-01", False)
    assert month["category_expenses"][0]["percent"] == 100
    assert month["days"][0]["cumulative_net"] == -12_000
    assert defaults["date"] == "2026-12-01"
    assert world.client.get(f"{API}/month", params={"month": "2026-13"}).status_code == 422


def test_categories(world: World) -> None:
    def post(name: str, kind: str = "expense") -> tuple[int, str]:
        response = world.client.post(f"{API}/categories", json={"kind": kind, "name": name})
        return response.status_code, response.json()["code"]

    assert post(" ")[1] == "LEDGER_009"
    assert post("가" * 21)[1] == "LEDGER_010"
    assert post("식비") == (409, "LEDGER_011")
    assert post("식비", "income")[0] == 201
    assert post("반려동물")[0] == 201

    path = f"{API}/categories/{world.category('반려동물')}"
    assert world.client.put(path, json={"name": "교통"}).json()["code"] == "LEDGER_011"
    assert world.client.put(path, json={"name": "고양이"}).json()["data"]["name"] == "고양이"
    assert world.client.put(f"{API}/categories/nope", json={"name": "x"}).json()["code"] == "LEDGER_008"


def test_subscription_flow(world: World) -> None:
    defaults = world.client.get(f"{API}/subscriptions/defaults").json()["data"]
    created = world.client.post(f"{API}/subscriptions", json=world.subscription())
    data = created.json()["data"]
    path = f"{API}/subscriptions/{data['id']}"
    month = world.client.get(f"{API}/month").json()["data"]

    assert (defaults["billing_month"], defaults["billing_day"]) == (1, 2)
    assert {c["kind"] for c in defaults["categories"]} == {"expense"}
    assert created.status_code == 201 and data["next_due_date"] == "2027-02-02"
    assert month["days"][0]["transactions"][0]["is_automatic"] is True
    assert world.client.get(path).json()["data"]["subscription"] == data
    assert world.client.put(path, json=world.subscription(name="영상")).json()["data"]["name"] == "영상"
    assert world.client.post(f"{path}/pause").json()["data"]["is_paused"] is True
    assert world.client.post(f"{path}/resume").json()["data"]["next_due_date"] == "2027-02-02"
    assert world.client.delete(path).status_code == 200
    assert world.client.get(path).json()["code"] == "LEDGER_012"
    assert world.client.post(f"{path}/restore").status_code == 200
    assert len(world.client.get(f"{API}/subscriptions").json()["data"]["subscriptions"]) == 1
    assert world.client.get(f"{API}/summary").json()["data"]["expense"] == 10_900


def test_other_users_cannot_touch_my_data(world: World) -> None:
    category_id = world.category()
    transaction_id = world.client.post(f"{API}/transactions", json=world.transaction()).json()["data"]["id"]
    subscription_id = world.client.post(f"{API}/subscriptions", json=world.subscription()).json()["data"]["id"]
    world.user = CurrentUser("intruder")
    t, s = f"{API}/transactions/{transaction_id}", f"{API}/subscriptions/{subscription_id}"

    calls = [
        world.client.get(t),
        world.client.put(t, json=world.transaction()),
        world.client.delete(t),
        world.client.post(f"{t}/restore"),
        world.client.put(f"{API}/categories/{category_id}", json={"name": "x"}),
        world.client.get(f"{API}/month", params={"category_id": category_id}),
        world.client.get(s),
        world.client.put(s, json=world.subscription()),
        world.client.delete(s),
        world.client.post(f"{s}/restore"),
        world.client.post(f"{s}/pause"),
        world.client.post(f"{s}/resume"),
    ]

    assert [c.status_code for c in calls] == [404] * len(calls)
    stolen = world.client.post(f"{API}/transactions", json=world.transaction(category_id=category_id))
    assert stolen.json()["code"] == "LEDGER_004"
    assert world.client.get(f"{API}/month").json()["data"]["days"] == []
    assert world.client.get(f"{API}/subscriptions").json()["data"]["subscriptions"] == []


def test_without_a_session_everything_is_401() -> None:
    app = create_app()
    app.dependency_overrides[get_session_store] = FakeSessionStore
    app.dependency_overrides[get_user_access_reader] = FakeUserAccessReader
    for repository in (get_category_repository, get_transaction_repository, get_subscription_repository):
        app.dependency_overrides[repository] = lambda: None
    client = TestClient(app)

    for path in ("summary", "month", "categories", "subscriptions", "transactions/x"):
        assert client.get(f"{API}/{path}").status_code == 401
