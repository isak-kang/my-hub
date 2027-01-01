import { createMemoryHistory, RouterProvider } from "@tanstack/react-router"
import { render, screen, waitFor } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { OverlayProvider } from "overlay-kit"
import { beforeEach, expect, it, vi } from "vitest"

import { createAppRouter } from "@/app/router"
import { ThemeProvider } from "@/components/theme-provider"
import { Toaster } from "@/components/ui/sonner"

import * as api from "./api"

function renderApp(path = "/") {
  const router = createAppRouter(
    createMemoryHistory({ initialEntries: [path] })
  )
  render(
    <ThemeProvider>
      <OverlayProvider>
        <RouterProvider router={router} />
        <Toaster />
      </OverlayProvider>
    </ThemeProvider>
  )
  return router
}

beforeEach(() => {
  vi.restoreAllMocks()
  api.resetExpenses()
})

it("불러오는 동안 스켈레톤을 보여 주고, 합계를 보여 줘요", async () => {
  renderApp()
  expect(await screen.findByRole("status")).toBeInTheDocument()
  expect(await screen.findByText("136,250원")).toBeInTheDocument()
})

it("기록이 없으면 빈 화면을 보여 줘요", async () => {
  api.resetExpenses([])
  renderApp()
  expect(await screen.findByText("아직 기록이 없어요")).toBeInTheDocument()
})

it("불러오지 못하면 에러를 보여 주고, 다시 시도할 수 있어요", async () => {
  vi.spyOn(console, "error").mockImplementation(() => {})
  vi.spyOn(api, "getExpenses").mockRejectedValueOnce(new Error("offline"))
  renderApp()
  await userEvent.click(
    await screen.findByRole("button", { name: "다시 시도하기" })
  )
  expect(await screen.findByText("136,250원")).toBeInTheDocument()
})

it("금액, 쓴 곳, 분류를 적으면 저장돼요", async () => {
  const user = userEvent.setup()
  const router = renderApp("/new")

  const amount = await screen.findByLabelText("쓴 금액")
  expect(screen.getByRole("button", { name: "다음" })).toBeDisabled()
  await user.type(amount, "012000")
  expect(amount).toHaveValue("12,000")
  await user.click(screen.getByRole("button", { name: "다음" }))

  await user.type(await screen.findByLabelText("쓴 곳"), "서점")
  expect(screen.getByRole("button", { name: "저장하기" })).toBeDisabled()
  await user.click(screen.getByRole("button", { name: /분류/ }))
  await user.click(await screen.findByRole("button", { name: "쇼핑" }))
  const save = screen.getByText("저장하기")
  await waitFor(() => expect(save).toBeEnabled())
  await user.click(save)

  expect(await screen.findByText("서점 · 쇼핑")).toBeInTheDocument()
  expect(router.state.location.pathname).toMatch(/^\/done\//)
})

it("삭제한 기록을 되돌릴 수 있어요", async () => {
  const user = userEvent.setup()
  renderApp()

  await user.click(await screen.findByRole("button", { name: /운동화/ }))
  await user.click(await screen.findByRole("button", { name: "삭제하기" }))
  expect(await screen.findByText("47,250원")).toBeInTheDocument()

  await user.click(await screen.findByText("되돌리기"))
  expect(await screen.findByText("136,250원")).toBeInTheDocument()
})

it("없는 기록의 완료 화면은 안내를 보여 줘요", async () => {
  renderApp("/done/none")
  expect(await screen.findByText("찾는 화면이 없어요")).toBeInTheDocument()
})

it("같은 시각의 기록은 순서가 바뀌지 않아요", async () => {
  const places = (await api.getExpenses()).map((item) => item.place)
  expect(places).toEqual([
    "동네 김밥집",
    "지하철",
    "골목 카페",
    "운동화",
    "전기 요금",
  ])
})
