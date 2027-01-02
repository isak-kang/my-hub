import { vi } from "vitest"

import type { Schemas } from "@/api/client"

// 시험용 가짜 BE. 실제 네트워크는 쓰지 않아요. 값은 모두 가상 데이터예요.

type Handler = (
  request: Request,
  match: RegExpMatchArray
) => Response | Promise<Response>
type Route = { method: string; pattern: RegExp; handler: Handler }

export function ok(data: unknown, status = 200) {
  return Response.json(
    { status, code: "SUCCESS", message: "ok", data },
    { status }
  )
}

export function fail(status: number, code: string, message: string) {
  return Response.json({ status, code, message, data: null }, { status })
}

export class FakeApi {
  routes: Route[] = []
  calls: { method: string; path: string; body?: unknown }[] = []

  on(method: string, path: string | RegExp, handler: Handler) {
    const pattern =
      typeof path === "string"
        ? new RegExp(`^${path.replace(/[?]/g, "\\?")}$`)
        : path
    this.routes.unshift({ method, pattern, handler })
    return this
  }

  install() {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: Request) => {
        const url = new URL(input.url)
        const body =
          input.method === "GET" ? undefined : await input.clone().text()
        this.calls.push({
          method: input.method,
          path: url.pathname + url.search,
          body: body ? JSON.parse(body) : undefined,
        })
        for (const route of this.routes) {
          const match = url.pathname.match(route.pattern)
          if (route.method === input.method && match)
            return route.handler(input, match)
        }
        return fail(404, "NOT_FOUND", "없어요")
      })
    )
    return this
  }

  called(method: string, path: string) {
    return this.calls.filter(
      (call) => call.method === method && call.path.startsWith(path)
    )
  }
}

export const ME: Schemas["MeResponse"] = {
  id: "u1",
  email: "tester@example.com",
  name: "테스터",
  picture_url: null,
  time_zone: "Asia/Seoul",
}

export function todo(
  overrides: Partial<Schemas["TodoItem"]> = {}
): Schemas["TodoItem"] {
  return {
    id: "t1",
    title: "장보기",
    due_date: "2027-01-02",
    due_status: "today",
    due_label: "오늘까지",
    is_done: false,
    completed_at: null,
    done_label: null,
    ...overrides,
  }
}

export function event(
  overrides: Partial<Schemas["EventItem"]> = {}
): Schemas["EventItem"] {
  return {
    id: "e1",
    title: "치과",
    date: "2027-01-02",
    all_day: false,
    start_time: "10:00",
    end_time: "11:00",
    is_ongoing: false,
    ...overrides,
  }
}

export const DUE_OPTIONS: Schemas["DueOptionResponse"][] = [
  {
    preset: "none",
    label: "없음",
    date: null,
    description: "마감일 없이 둬요",
  },
  {
    preset: "today",
    label: "오늘",
    date: "2027-01-02",
    description: "1월 2일까지",
  },
  {
    preset: "tomorrow",
    label: "내일",
    date: "2027-01-03",
    description: "1월 3일까지",
  },
  {
    preset: "date",
    label: "날짜 고르기",
    date: null,
    description: "날짜를 골라요",
  },
]

export function todayView(
  overrides: Partial<Schemas["TodaySummaryResponse"]> = {}
) {
  return {
    today: "2027-01-02",
    events: [],
    event_count: 0,
    todos: [],
    todo_count: 0,
    todo_more_count: 0,
    refresh_at: "2027-01-03T00:00:00+09:00",
    ...overrides,
  } satisfies Schemas["TodaySummaryResponse"]
}

export function dayView(
  overrides: Partial<Schemas["EventsViewResponse"]> = {}
) {
  return {
    view: "day",
    today: "2027-01-02",
    start_date: "2027-01-02",
    end_date: "2027-01-02",
    prev_date: "2027-01-01",
    next_date: "2027-01-03",
    new_event_date: "2027-01-02",
    refresh_at: "2027-01-03T00:00:00+09:00",
    days: [{ date: "2027-01-02", is_today: true, events: [] }],
    ...overrides,
  } satisfies Schemas["EventsViewResponse"]
}

export const CATEGORIES: Schemas["CategoryResponse"][] = [
  { id: "c1", kind: "expense", name: "식비" },
  { id: "c2", kind: "expense", name: "구독" },
  { id: "c3", kind: "income", name: "급여" },
]

export function transaction(
  overrides: Partial<Schemas["TransactionResponse"]> = {}
): Schemas["TransactionResponse"] {
  return {
    id: "x1",
    kind: "expense",
    amount: 12000,
    category_id: "c1",
    category_name: "식비",
    date: "2027-01-02",
    memo: "점심",
    is_automatic: false,
    ...overrides,
  }
}

export function subscription(
  overrides: Partial<Schemas["SubscriptionResponse"]> = {}
): Schemas["SubscriptionResponse"] {
  return {
    id: "s1",
    name: "음악 구독",
    amount: 10900,
    category_id: "c2",
    category_name: "구독",
    cycle: "monthly",
    billing_month: null,
    billing_day: 5,
    is_paused: false,
    next_due_date: "2027-01-05",
    due_label: "3일 뒤",
    ...overrides,
  }
}

export function moneySummary(
  overrides: Partial<Schemas["LedgerSummaryResponse"]> = {}
) {
  return {
    today: "2027-01-02",
    month: "2027-01",
    income: 0,
    expense: 0,
    net: 0,
    upcoming: [],
    refresh_at: "2027-01-03T00:00:00+09:00",
    ...overrides,
  } satisfies Schemas["LedgerSummaryResponse"]
}

export function monthView(overrides: Partial<Schemas["MonthResponse"]> = {}) {
  return {
    month: "2027-01",
    is_current: true,
    prev_month: "2026-12",
    next_month: "2027-02",
    income: 0,
    expense: 0,
    net: 0,
    category_expenses: [],
    category_id: null,
    categories: CATEGORIES,
    days: [],
    refresh_at: "2027-01-03T00:00:00+09:00",
    ...overrides,
  } satisfies Schemas["MonthResponse"]
}

/** 로그인된 사용자와 기본 응답을 갖춘 가짜 BE */
export function loggedInApi() {
  return new FakeApi()
    .on("GET", "/api/auth/me", () => ok(ME))
    .on("GET", "/api/schedule/today", () => ok(todayView()))
    .on("GET", "/api/schedule/events", () => ok(dayView()))
    .on("GET", "/api/schedule/todos", () =>
      ok({ status: "open", open_count: 0, items: [], next_cursor: null })
    )
    .on("GET", "/api/schedule/todos/due-options", () =>
      ok({ options: DUE_OPTIONS })
    )
    .on("GET", "/api/ledger/summary", () => ok(moneySummary()))
    .on("GET", "/api/ledger/month", () => ok(monthView()))
    .on("GET", "/api/ledger/categories", () => ok({ categories: CATEGORIES }))
    .install()
}
