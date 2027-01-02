import { screen, waitFor, within } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { afterEach, beforeEach, expect, it, vi } from "vitest"

import {
  DUE_OPTIONS,
  event,
  fail,
  FakeApi,
  loggedInApi,
  ME,
  ok,
  todayView,
  todo,
} from "@/test/fake-api"
import { renderApp } from "@/test/render-app"

beforeEach(() => localStorage.clear())
afterEach(() => vi.unstubAllGlobals())

// 로그인 ---------------------------------------------------------------------------------------------

it("로그인하지 않았으면 가려던 주소를 기억해 로그인 화면으로 보내요", async () => {
  new FakeApi()
    .on("GET", "/api/auth/me", () =>
      fail(401, "UNAUTHORIZED", "로그인이 필요해요.")
    )
    .install()
  const router = renderApp("/todos?tab=done")
  const link = await screen.findByRole("link", { name: "Google로 계속하기" })
  expect(router.state.location.pathname).toBe("/login")
  expect(link).toHaveAttribute(
    "href",
    `/api/auth/google/login?next=${encodeURIComponent("/todos?tab=done")}`
  )
})

it("로그인 실패 문구는 BE가 준 그대로 보여 줘요", async () => {
  new FakeApi()
    .on("GET", "/api/auth/me", () =>
      fail(401, "UNAUTHORIZED", "로그인이 필요해요.")
    )
    .on("GET", /^\/api\/auth\/login-errors\/(.+)$/, (_, m) =>
      ok({ code: m[1], message: "이용이 제한된 계정이에요." })
    )
    .install()
  renderApp("/login?error=IDENTITY_001&next=//evil.example")
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "이용이 제한된 계정이에요."
  )
  expect(
    screen.getByRole("link", { name: "Google로 계속하기" })
  ).toHaveAttribute("href", "/api/auth/google/login?next=%2F")
})

it("이미 로그인했으면 로그인 화면 대신 돌아갈 화면으로 가요", async () => {
  loggedInApi()
  const router = renderApp("/login?next=/todos")
  await waitFor(() => expect(router.state.location.pathname).toBe("/todos"))
})

// 대시보드 --------------------------------------------------------------------------------------------

it("대시보드는 BE가 준 날짜, 개수, 마감 문구를 보여 줘요", async () => {
  loggedInApi().on("GET", "/api/schedule/today", () =>
    ok(
      todayView({
        events: [
          event({ is_ongoing: true }),
          event({ id: "e2", title: "가족 행사", all_day: true }),
        ],
        event_count: 2,
        todos: [
          todo({ due_status: "overdue", due_label: "어제까지" }),
          todo({ id: "t2", title: "빨래" }),
        ],
        todo_count: 7,
        todo_more_count: 5,
      })
    )
  )
  renderApp("/")
  expect(
    await screen.findByRole("heading", { name: "1월 2일 토요일" })
  ).toBeInTheDocument()
  expect(
    screen.getByRole("link", { name: "오늘 일정 2개" })
  ).toBeInTheDocument()
  expect(
    screen.getByRole("link", { name: "오늘까지 할 일 7개" })
  ).toBeInTheDocument()
  expect(screen.getByText("진행 중")).toBeInTheDocument()
  expect(screen.getByText("종일")).toBeInTheDocument()
  expect(screen.getByText(/지남 · 어제까지/)).toBeInTheDocument()
  expect(
    screen.getByRole("link", { name: "할 일 5개 더 보기" })
  ).toBeInTheDocument()
})

it("대시보드가 비었으면 빈 문구를, 못 불러오면 다시 시도를 보여 줘요", async () => {
  vi.spyOn(console, "error").mockImplementation(() => {})
  let failing = true
  loggedInApi().on("GET", "/api/schedule/today", () =>
    failing
      ? fail(500, "INTERNAL_SERVER_ERROR", "잠시 문제가 생겼어요.")
      : ok(todayView())
  )
  renderApp("/")
  const retry = await screen.findByRole("button", { name: "다시 시도하기" })
  failing = false
  await userEvent.click(retry)
  expect(await screen.findByText("오늘은 일정이 없어요")).toBeInTheDocument()
  expect(screen.getByText("남은 할 일이 없어요")).toBeInTheDocument()
})

// 일정 -----------------------------------------------------------------------------------------------

it("일정 화면은 보기를 기억하고, BE가 준 이전 날짜로 이동해요", async () => {
  const api = loggedInApi()
  const router = renderApp("/schedule")
  expect(await screen.findByText("이날은 일정이 없어요")).toBeInTheDocument()
  await userEvent.click(screen.getByRole("button", { name: "이전" }))
  await waitFor(() =>
    expect(router.state.location.search).toMatchObject({ date: "2027-01-01" })
  )
  await userEvent.click(screen.getByRole("tab", { name: "한 주" }))
  await waitFor(() =>
    expect(api.called("GET", "/api/schedule/events?").at(-1)?.path).toContain(
      "view=week"
    )
  )
  expect(localStorage.getItem("myhub.schedule.view")).toBe("week")
})

it("일정 저장이 BE에서 막히면 그 문구를 입력칸 아래에 보여 줘요", async () => {
  const api = loggedInApi()
    .on("GET", "/api/schedule/events/defaults", () =>
      ok({
        date: "2027-01-02",
        all_day: false,
        start_time: "10:00",
        end_time: "11:00",
      })
    )
    .on("POST", "/api/schedule/events", () =>
      fail(400, "SCHEDULE_005", "끝 시간은 시작 시간보다 늦어야 해요.")
    )
  const user = userEvent.setup()
  renderApp("/schedule/new?date=2027-01-02")
  const save = await screen.findByRole("button", { name: "저장하기" })
  await user.click(save)
  expect(await screen.findByText("제목을 입력해 주세요")).toBeInTheDocument()
  expect(api.called("POST", "/api/schedule/events")).toHaveLength(0)

  await user.type(screen.getByLabelText("제목"), "치과")
  await user.click(save)
  expect(
    await screen.findByText("끝 시간은 시작 시간보다 늦어야 해요.")
  ).toBeInTheDocument()
  expect(screen.getByLabelText("끝 시간")).toHaveAttribute(
    "aria-invalid",
    "true"
  )
  expect(api.called("POST", "/api/schedule/events")[0].body).toMatchObject({
    title: "치과",
    date: "2027-01-02",
    all_day: false,
    start_time: "10:00",
    end_time: "11:00",
  })
  expect(
    JSON.parse(localStorage.getItem("myhub.draft.event") ?? "{}")
  ).toMatchObject({ id: "new" })
})

it("일정을 저장하면 그 날짜의 일정 화면으로 가고 작성 중 값을 지워요", async () => {
  loggedInApi()
    .on("GET", "/api/schedule/events/defaults", () =>
      ok({
        date: "2027-01-05",
        all_day: false,
        start_time: "09:00",
        end_time: "10:00",
      })
    )
    .on("POST", "/api/schedule/events", () =>
      ok({ ...event({ date: "2027-01-05" }), memo: null }, 201)
    )
  const user = userEvent.setup()
  const router = renderApp("/schedule/new?date=2027-01-05")
  await user.type(await screen.findByLabelText("제목"), "치과")
  await user.click(screen.getByRole("button", { name: "저장하기" }))
  expect(await screen.findByText("일정을 저장했어요")).toBeInTheDocument()
  await waitFor(() => expect(router.state.location.pathname).toBe("/schedule"))
  expect(router.state.location.search).toMatchObject({ date: "2027-01-05" })
  expect(localStorage.getItem("myhub.draft.event")).toBeNull()
})

// 할 일 ----------------------------------------------------------------------------------------------

it("할 일을 체크하면 완료 API를 부르고 되돌리기를 줘요", async () => {
  let done = false
  const api = loggedInApi()
    .on("GET", "/api/schedule/todos", () =>
      ok({
        status: "open",
        open_count: done ? 0 : 1,
        items: done ? [] : [todo()],
        next_cursor: null,
      })
    )
    .on("POST", /^\/api\/schedule\/todos\/t1\/complete$/, () => {
      done = true
      return ok({ ...todo(), is_done: true })
    })
  renderApp("/todos")
  expect(
    await screen.findByRole("tab", { name: "남은 할 일 1" })
  ).toBeInTheDocument()
  await userEvent.click(screen.getByRole("checkbox", { name: "장보기 끝내기" }))
  expect(await screen.findByText("할 일을 끝냈어요")).toBeInTheDocument()
  expect(screen.getByRole("button", { name: "되돌리기" })).toBeInTheDocument()
  expect(api.called("POST", "/api/schedule/todos/t1/complete")).toHaveLength(1)
  expect(
    await screen.findByRole("tab", { name: "남은 할 일 0" })
  ).toBeInTheDocument()
})

it("체크에 실패하면 목록에 되돌려 놓고 알려 줘요", async () => {
  loggedInApi()
    .on("GET", "/api/schedule/todos", () =>
      ok({ status: "open", open_count: 1, items: [todo()], next_cursor: null })
    )
    .on("POST", /complete$/, () =>
      fail(500, "INTERNAL_SERVER_ERROR", "잠시 문제가 생겼어요.")
    )
  renderApp("/todos")
  await userEvent.click(
    await screen.findByRole("checkbox", { name: "장보기 끝내기" })
  )
  expect(
    await screen.findByText("바꾸지 못했어요. 다시 시도해 주세요")
  ).toBeInTheDocument()
  expect(
    screen.getByRole("checkbox", { name: "장보기 끝내기" })
  ).toBeInTheDocument()
})

it("다음 페이지는 BE가 준 cursor로 불러요", async () => {
  const api = loggedInApi().on("GET", "/api/schedule/todos", (request) => {
    const cursor = new URL(request.url).searchParams.get("cursor")
    return cursor
      ? ok({
          status: "open",
          open_count: 2,
          items: [todo({ id: "t2", title: "빨래" })],
          next_cursor: null,
        })
      : ok({
          status: "open",
          open_count: 2,
          items: [todo()],
          next_cursor: "CUR1",
        })
  })
  renderApp("/todos")
  await userEvent.click(await screen.findByRole("button", { name: "더 보기" }))
  expect(await screen.findByText("빨래")).toBeInTheDocument()
  expect(api.called("GET", "/api/schedule/todos?").at(-1)?.path).toContain(
    "cursor=CUR1"
  )
  expect(
    screen.queryByRole("button", { name: "더 보기" })
  ).not.toBeInTheDocument()
})

it("끝낸 할 일 탭은 비었을 때 문구가 달라요", async () => {
  loggedInApi()
  renderApp("/todos?tab=done")
  expect(
    await screen.findByText("아직 끝낸 할 일이 없어요")
  ).toBeInTheDocument()
})

it("할 일 고치기에서 마감일을 건드리지 않으면 keep을 보내요", async () => {
  const api = loggedInApi()
    .on("GET", /^\/api\/schedule\/todos\/t1$/, () =>
      ok({
        ...todo(),
        memo: null,
        due_preset: "today",
        due_options: DUE_OPTIONS,
      })
    )
    .on("PUT", /^\/api\/schedule\/todos\/t1$/, () =>
      ok({
        ...todo({ title: "장보기 2" }),
        memo: null,
        due_preset: "today",
        due_options: DUE_OPTIONS,
      })
    )
  const user = userEvent.setup()
  const router = renderApp("/todos/t1")
  const title = await screen.findByLabelText("제목")
  expect(screen.getByRole("button", { name: "오늘" })).toHaveAttribute(
    "aria-pressed",
    "true"
  )
  expect(screen.getByText("1월 2일까지")).toBeInTheDocument()
  await user.clear(title)
  await user.type(title, "장보기 2")
  await user.click(screen.getByRole("button", { name: "저장하기" }))
  await waitFor(() => expect(router.state.location.pathname).toBe("/todos"))
  expect(api.called("PUT", "/api/schedule/todos/t1")[0].body).toEqual({
    title: "장보기 2",
    due_preset: "keep",
    due_date: null,
    memo: null,
  })
})

it("할 일 만들기에서 '내일'을 고르면 선택지 그대로 보내요", async () => {
  const api = loggedInApi().on("POST", "/api/schedule/todos", () =>
    ok(
      {
        ...todo(),
        memo: null,
        due_preset: "tomorrow",
        due_options: DUE_OPTIONS,
      },
      201
    )
  )
  const user = userEvent.setup()
  renderApp("/todos/new")
  await user.type(await screen.findByLabelText("제목"), "우유 사기")
  await user.click(screen.getByRole("button", { name: "내일" }))
  await user.click(screen.getByRole("button", { name: "저장하기" }))
  await waitFor(() =>
    expect(api.called("POST", "/api/schedule/todos")).toHaveLength(1)
  )
  expect(api.called("POST", "/api/schedule/todos")[0].body).toMatchObject({
    due_preset: "tomorrow",
    due_date: null,
  })
})

// 내 정보 --------------------------------------------------------------------------------------------

it("내 정보에서 확인을 받고 로그아웃해요", async () => {
  const api = loggedInApi().on("POST", "/api/auth/logout", () => ok(null))
  const user = userEvent.setup()
  const router = renderApp("/me")
  expect(await screen.findByText(ME.email)).toBeInTheDocument()
  await user.click(screen.getByRole("button", { name: "로그아웃" }))
  const sheet = await screen.findByRole("dialog")
  expect(within(sheet).getByText("로그아웃할까요?")).toBeInTheDocument()
  api.on("GET", "/api/auth/me", () =>
    fail(401, "UNAUTHORIZED", "로그인이 필요해요.")
  )
  await user.click(within(sheet).getByRole("button", { name: "로그아웃" }))
  await waitFor(() => expect(router.state.location.pathname).toBe("/login"))
  expect(api.called("POST", "/api/auth/logout")).toHaveLength(1)
})

it("화면 모드를 바꾸면 기억해요", async () => {
  loggedInApi()
  renderApp("/me")
  await userEvent.click(await screen.findByRole("radio", { name: "어둡게" }))
  expect(localStorage.getItem("theme")).toBe("dark")
})

it("쓰던 중 세션이 끝나면 로그인 화면으로 보내요", async () => {
  let expired = false
  loggedInApi()
    .on("GET", "/api/auth/me", () =>
      expired ? fail(401, "UNAUTHORIZED", "로그인이 필요해요.") : ok(ME)
    )
    .on("GET", "/api/schedule/todos", () =>
      ok({ status: "open", open_count: 1, items: [todo()], next_cursor: null })
    )
    .on("POST", /complete$/, () => {
      expired = true
      return fail(401, "UNAUTHORIZED", "로그인이 필요해요.")
    })
  const router = renderApp("/todos")
  await userEvent.click(
    await screen.findByRole("checkbox", { name: "장보기 끝내기" })
  )
  await waitFor(() => expect(router.state.location.pathname).toBe("/login"))
  expect(router.state.location.search).toMatchObject({ next: "/todos" })
})

it("입력 중에 나가려 하면 묻고, 나가면 작성 중 값을 지워요", async () => {
  loggedInApi()
  const user = userEvent.setup()
  const router = renderApp("/todos/new")
  await user.type(await screen.findByLabelText("제목"), "우유")
  expect(localStorage.getItem("myhub.draft.todo")).not.toBeNull()
  await user.click(screen.getByRole("button", { name: "뒤로 가기" }))
  const sheet = await screen.findByRole("dialog")
  expect(within(sheet).getByText("저장하지 않고 나갈까요?")).toBeInTheDocument()
  await user.click(within(sheet).getByRole("button", { name: "나가기" }))
  await waitFor(() => expect(router.state.location.pathname).toBe("/"))
  expect(localStorage.getItem("myhub.draft.todo")).toBeNull()
})
