import { describe, expect, it } from "vitest"

import { formatDay, formatWon } from "./format"

describe("formatWon", () => {
  it("천 단위마다 쉼표를 넣어요", () => {
    expect(formatWon(1234567)).toBe("1,234,567원")
  })
})

describe("formatDay", () => {
  const now = new Date(2027, 0, 1, 9)

  it("오늘과 어제는 말로 보여 줘요", () => {
    expect(formatDay(new Date(2027, 0, 1, 1), now)).toBe("오늘")
    expect(formatDay(new Date(2026, 11, 31, 23), now)).toBe("어제")
  })

  it("해가 다르면 연도를 붙여요", () => {
    expect(formatDay(new Date(2026, 11, 30), now)).toBe("2026년 12월 30일")
    expect(formatDay(new Date(2027, 0, 5), now)).toBe("1월 5일")
  })
})
