import { beforeEach, expect, it } from "vitest"

import {
  formatAmountInput,
  formatDateRange,
  formatDateWithWeekday,
  formatMonth,
  formatMonthDay,
  formatSignedWon,
  formatTimeRange,
  formatWon,
  parseAmountInput,
} from "./format"
import { safeNextPath } from "./next-path"
import {
  clearDraft,
  getScheduleView,
  loadDraft,
  saveDraft,
  setScheduleView,
  STORAGE_KEYS,
} from "./storage"

beforeEach(() => localStorage.clear())

it("날짜를 시간대와 상관없이 그대로 읽어요", () => {
  expect(formatMonthDay("2027-01-02")).toBe("1월 2일")
  expect(formatDateWithWeekday("2027-01-02")).toBe("1월 2일 토요일")
  expect(formatDateWithWeekday("2026-12-28")).toBe("12월 28일 월요일")
  expect(formatDateRange("2026-12-28", "2027-01-03")).toBe(
    "12월 28일 – 1월 3일"
  )
})

it("종일 일정은 '종일', 아니면 시간 범위를 보여 줘요", () => {
  expect(formatTimeRange({ all_day: true })).toBe("종일")
  expect(
    formatTimeRange({ all_day: false, start_time: "23:00", end_time: "24:00" })
  ).toBe("23:00 – 24:00")
})

it("앱 안의 주소만 돌아갈 곳으로 받아요", () => {
  expect(safeNextPath("/todos?tab=done#x")).toBe("/todos?tab=done")
  expect(safeNextPath("/schedule/abc")).toBe("/schedule/abc")
  expect(safeNextPath("/")).toBe("/")
  for (const bad of [
    "//evil.example",
    "https://evil.example",
    "/\\evil",
    "/login",
    "/todosx",
    "todos",
    null,
  ]) {
    expect(safeNextPath(bad)).toBe("/")
  }
})

it("화면 설정은 망가진 값이면 기본값을 써요", () => {
  expect(getScheduleView()).toBe("day")
  setScheduleView("week")
  expect(getScheduleView()).toBe("week")
  localStorage.setItem(STORAGE_KEYS.scheduleView, "year")
  expect(getScheduleView()).toBe("day")
})

it("작성 중인 값은 같은 대상에만 되살려요", () => {
  saveDraft(STORAGE_KEYS.todoDraft, "t1", { title: "a" })
  expect(loadDraft(STORAGE_KEYS.todoDraft, "t1")).toEqual({ title: "a" })
  expect(loadDraft(STORAGE_KEYS.todoDraft, "new")).toBeUndefined()
  localStorage.setItem(STORAGE_KEYS.todoDraft, "{broken")
  expect(loadDraft(STORAGE_KEYS.todoDraft, "t1")).toBeUndefined()
  clearDraft(STORAGE_KEYS.todoDraft)
  expect(localStorage.getItem(STORAGE_KEYS.todoDraft)).toBeNull()
})

it("금액은 쉼표와 부호를 붙이고, 입력칸에서는 숫자만 남겨요", () => {
  expect(formatWon(482300)).toBe("482,300원")
  expect([120000, -5, 0].map(formatSignedWon)).toEqual([
    "+120,000원",
    "−5원",
    "0원",
  ])
  expect(formatAmountInput("12a,000")).toBe("12,000")
  expect(formatAmountInput("")).toBe("")
  expect(parseAmountInput("12,000")).toBe(12000)
  expect(formatMonth("2027-01")).toBe("2027년 1월")
})
