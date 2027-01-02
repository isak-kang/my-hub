import { screen, waitFor, within } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { afterEach, beforeEach, expect, it, vi } from "vitest"

import {
  CATEGORIES,
  ME,
  event,
  fail,
  loggedInApi,
  moneySummary,
  monthView,
  ok,
  subscription,
  todayView,
  transaction,
} from "@/test/fake-api"
import { renderApp } from "@/test/render-app"

beforeEach(() => localStorage.clear())
afterEach(() => vi.unstubAllGlobals())

const defaults = { kind: "expense", date: "2027-01-02", categories: CATEGORIES }
const click = async (name: string | RegExp) =>
  userEvent.click(await screen.findByRole("button", { name }))

it("대시보드 돈 영역은 BE가 준 합계와 다가오는 결제를 보여 줘요", async () => {
  loggedInApi().on("GET", "/api/ledger/summary", () =>
    ok(
      moneySummary({
        income: 3000000,
        expense: 482300,
        net: 2517700,
        upcoming: [subscription()],
      })
    )
  )
  renderApp("/")
  expect(await screen.findByText("482,300원")).toBeInTheDocument()
  expect(screen.getByText("+2,517,700원")).toBeInTheDocument()
  expect(screen.getByText("3일 뒤")).toBeInTheDocument()
})

it.each([
  ["/api/schedule/today", "오늘", "지출"],
  ["/api/ledger/summary", "이번 달 돈", "치과"],
])("%s가 실패해도 다른 영역은 보여요", async (path, failed, visible) => {
  let failing = true
  const good = () =>
    path.endsWith("today")
      ? todayView({ events: [event()], event_count: 1 })
      : moneySummary()
  loggedInApi()
    .on("GET", "/api/schedule/today", () =>
      ok(todayView({ events: [event()], event_count: 1 }))
    )
    .on("GET", path, () =>
      failing ? fail(500, "X", "잠시 문제가 생겼어요.") : ok(good())
    )
  renderApp("/")
  const area = await screen.findByRole("region", { name: failed })
  expect(screen.getByText(visible)).toBeInTheDocument()
  expect(
    screen.getByRole("heading", { name: "1월 2일 토요일" })
  ).toBeInTheDocument()
  failing = false
  await userEvent.click(
    within(area).getByRole("button", { name: "다시 시도하기" })
  )
  await waitFor(() =>
    expect(screen.queryByRole("region", { name: failed })).toBeNull()
  )
})

it("가계부는 합계, 비율, 누적, 자동 기록 표시를 보여 주고 분류로 걸러요", async () => {
  const api = loggedInApi().on("GET", "/api/ledger/month", (request) =>
    ok(
      new URL(request.url).searchParams.get("category_id")
        ? monthView({ category_id: "c3" })
        : monthView({
            expense: 22900,
            net: -22900,
            category_expenses: [
              {
                category_id: "c1",
                category_name: "식비",
                amount: 12000,
                percent: 52,
              },
            ],
            days: [
              {
                date: "2027-01-02",
                is_today: true,
                cumulative_net: -22900,
                transactions: [
                  transaction(),
                  transaction({
                    id: "x2",
                    amount: 10900,
                    category_name: "구독",
                    memo: "음악 구독",
                    is_automatic: true,
                  }),
                ],
              },
            ],
          })
    )
  )
  const router = renderApp("/ledger")
  expect(await screen.findByText("22,900원")).toBeInTheDocument()
  expect(screen.getByText("52%")).toBeInTheDocument()
  expect(screen.getByText("누적 −22,900원")).toBeInTheDocument()
  expect(screen.getByText("정기 결제 · 음악 구독")).toBeInTheDocument()

  await click("급여")
  expect(await screen.findByText("이 분류의 기록이 없어요")).toBeInTheDocument()
  expect(api.calls.at(-1)?.path).toContain("category_id=c3")
  await click("이전")
  await waitFor(() =>
    expect(router.state.location.search).toEqual({ month: "2026-12" })
  )
})

it("기록을 저장하면 정수 금액을 보내고 그달로 가요", async () => {
  const api = loggedInApi()
    .on("GET", "/api/ledger/transactions/defaults", () => ok(defaults))
    .on("POST", "/api/ledger/transactions", () =>
      ok(transaction({ date: "2026-12-31" }), 201)
    )
  const router = renderApp("/ledger/new")
  await click("저장하기")
  expect(screen.getByText("금액을 입력해 주세요")).toBeInTheDocument()
  expect(screen.getByText("분류를 골라 주세요")).toBeInTheDocument()
  expect(api.called("POST", "/api/ledger")).toHaveLength(0)

  await userEvent.type(screen.getByLabelText("금액 (원)"), "12000원")
  expect(screen.getByLabelText("금액 (원)")).toHaveValue("12,000")
  await click("식비")
  await click("저장하기")
  await waitFor(() =>
    expect(router.state.location.search).toEqual({ month: "2026-12" })
  )
  expect(api.called("POST", "/api/ledger/transactions")[0].body).toEqual({
    kind: "expense",
    amount: 12000,
    category_id: "c1",
    date: "2027-01-02",
    memo: null,
  })
})

it("수입으로 바꾸면 고른 분류를 비우고, BE 에러는 그 칸 아래에 보여 줘요", async () => {
  loggedInApi()
    .on("GET", "/api/ledger/transactions/defaults", () => ok(defaults))
    .on("POST", "/api/ledger/transactions", () =>
      fail(400, "LEDGER_003", "금액은 100억 원까지 쓸 수 있어요.")
    )
  renderApp("/ledger/new")
  await click("식비")
  await click("수입")
  expect(screen.queryByRole("button", { name: "식비" })).toBeNull()
  await userEvent.type(screen.getByLabelText("금액 (원)"), "99999999999")
  await click("급여")
  await click("저장하기")
  expect(
    await screen.findByText("금액은 100억 원까지 쓸 수 있어요.")
  ).toBeInTheDocument()
  expect(screen.getByLabelText("금액 (원)")).toBeInvalid()
})

it("기록을 지우면 되돌릴 수 있어요", async () => {
  const api = loggedInApi()
    .on("GET", "/api/ledger/transactions/x1", () =>
      ok({
        transaction: transaction({ is_automatic: true }),
        categories: CATEGORIES,
      })
    )
    .on("DELETE", "/api/ledger/transactions/x1", () =>
      ok({ id: "x1", restorable_until: "2027-01-02T01:40:00Z" })
    )
    .on("POST", "/api/ledger/transactions/x1/restore", () => ok(transaction()))
  renderApp("/ledger/x1")
  expect(
    await screen.findByText(/정기 결제로 자동 기록됐어요/)
  ).toBeInTheDocument()
  await click("기록 지우기")
  await click("되돌리기")
  await waitFor(() =>
    expect(
      api.called("POST", "/api/ledger/transactions/x1/restore")
    ).toHaveLength(1)
  )
})

it("분류 이름이 겹치면 시트 안에 BE 문구를 보여 줘요", async () => {
  const api = loggedInApi().on("POST", "/api/ledger/categories", () =>
    fail(409, "LEDGER_011", "이미 있는 분류 이름이에요.")
  )
  renderApp("/ledger/categories")
  await click("지출 분류 추가")
  await userEvent.type(await screen.findByLabelText("이름"), "식비")
  await click("저장하기")
  expect(
    await screen.findByText("이미 있는 분류 이름이에요.")
  ).toBeInTheDocument()
  expect(api.called("POST", "/api/ledger/categories")[0].body).toEqual({
    kind: "expense",
    name: "식비",
  })
})

it("정기 결제 목록은 다음 납부일과 멈춤을 보여 줘요", async () => {
  loggedInApi().on("GET", "/api/ledger/subscriptions", () =>
    ok({
      subscriptions: [
        subscription(),
        subscription({
          id: "s2",
          name: "도메인",
          cycle: "yearly",
          billing_month: 3,
          billing_day: 2,
          is_paused: true,
          next_due_date: null,
          due_label: null,
        }),
      ],
      refresh_at: "2027-01-03T00:00:00+09:00",
    })
  )
  renderApp("/ledger/subscriptions")
  expect(await screen.findByText("매월 5일 · 3일 뒤")).toBeInTheDocument()
  expect(screen.getByText("매년 3월 2일 · 멈춤")).toBeInTheDocument()
})

it("매년 결제는 납부 월도 보내고, 멈추기를 부를 수 있어요", async () => {
  const api = loggedInApi()
    .on("GET", "/api/ledger/subscriptions/s1", () =>
      ok({ subscription: subscription(), categories: CATEGORIES.slice(0, 2) })
    )
    .on("POST", "/api/ledger/subscriptions/s1/pause", () =>
      ok(subscription({ is_paused: true }))
    )
    .on("PUT", "/api/ledger/subscriptions/s1", () => ok(subscription()))
    .on("GET", "/api/ledger/subscriptions", () =>
      ok({ subscriptions: [], refresh_at: "2027-01-03T00:00:00+09:00" })
    )
  renderApp("/ledger/subscriptions/s1")
  await click("잠시 멈추기")
  expect(await screen.findByText("정기 결제를 멈췄어요")).toBeInTheDocument()
  await click("매년")
  await userEvent.type(screen.getByLabelText("납부 월"), "3")
  await click("저장하기")
  expect(
    await screen.findByText("등록한 정기 결제가 없어요")
  ).toBeInTheDocument()
  expect(api.called("PUT", "/api/ledger/subscriptions/s1")[0].body).toEqual({
    name: "음악 구독",
    amount: 10900,
    category_id: "c2",
    cycle: "yearly",
    billing_month: 3,
    billing_day: 5,
  })
})

it("한 달 달력은 일정 수를 보여 주고, 날짜를 누르면 하루 보기로 가요", async () => {
  const week = [28, 29, 30, 31, 1, 2, 3].map((day) => ({
    date: day > 20 ? `2026-12-${day}` : `2027-01-0${day}`,
    in_month: day < 20,
    is_today: day === 2,
    event_count: day === 1 ? 2 : 0,
  }))
  loggedInApi().on("GET", "/api/schedule/calendar", () =>
    ok({
      today: "2027-01-02",
      start_date: "2027-01-01",
      prev_date: "2026-12-01",
      next_date: "2027-02-01",
      new_event_date: "2027-01-02",
      refresh_at: "2027-01-03T00:00:00+09:00",
      weeks: [week],
    })
  )
  const router = renderApp("/schedule")
  await userEvent.click(await screen.findByRole("tab", { name: "한 달" }))
  expect(
    await screen.findByRole("heading", { name: "2027년 1월" })
  ).toBeInTheDocument()
  await userEvent.click(
    screen.getByRole("link", { name: "1월 1일 금요일, 일정 2개" })
  )
  await waitFor(() =>
    expect(router.state.location.search).toEqual({
      view: "day",
      date: "2027-01-01",
    })
  )
})

it("같은 브라우저에서 계정을 바꾸면 앞 사용자가 쓰던 값이 보이지 않아요", async () => {
  let me = ME
  loggedInApi()
    .on("GET", "/api/auth/me", () => ok(me))
    .on("GET", "/api/ledger/transactions/defaults", () => ok(defaults))
  const first = renderApp("/ledger/new")
  await userEvent.type(await screen.findByLabelText("메모 (선택)"), "비밀")
  // 쓰던 사람이 다시 열면 이어서 쓸 수 있어요.
  await first.invalidate()
  expect(screen.getByLabelText("메모 (선택)")).toHaveValue("비밀")

  me = { ...ME, id: "other" }
  await first.invalidate()
  await waitFor(() =>
    expect(screen.getByLabelText("메모 (선택)")).toHaveValue("")
  )
  expect(localStorage.getItem("myhub.draft.transaction")).toBeNull()
})

it("돈 영역의 갱신 시각이 더 이르면 그때 다시 불러요", async () => {
  const soon = new Date(Date.now() + 100).toISOString()
  const late = new Date(Date.now() + 3_600_000).toISOString()
  const api = loggedInApi()
    .on("GET", "/api/schedule/today", () => ok(todayView({ refresh_at: late })))
    .on("GET", "/api/ledger/summary", () =>
      ok(
        api.called("GET", "/api/ledger/summary").length > 1
          ? moneySummary({ expense: 10900, refresh_at: late })
          : moneySummary({ refresh_at: soon })
      )
    )
  renderApp("/")
  await screen.findByText("이번 달 돈")
  expect(
    await screen.findByText("10,900원", {}, { timeout: 3000 })
  ).toBeInTheDocument()
})
