import { notFound } from "@tanstack/react-router"

import type { Expense, NewExpense } from "./types"

/*
 * 예시용 가짜 서버예요. 데이터는 새로고침하면 처음으로 돌아가요.
 * 실제 서버가 생기면 함수 이름은 그대로 두고 안쪽만 fetch로 바꾸세요.
 */
function daysAgo(days: number, now: Date) {
  const date = new Date(now)
  date.setDate(date.getDate() - days)
  return date.toISOString()
}

function createSamples(): Expense[] {
  const now = new Date()
  return [
    {
      id: "1",
      place: "동네 김밥집",
      amount: 8500,
      category: "food",
      spentAt: daysAgo(0, now),
    },
    {
      id: "2",
      place: "지하철",
      amount: 1550,
      category: "transport",
      spentAt: daysAgo(0, now),
    },
    {
      id: "3",
      place: "골목 카페",
      amount: 4800,
      category: "food",
      spentAt: daysAgo(1, now),
    },
    {
      id: "4",
      place: "운동화",
      amount: 89000,
      category: "shopping",
      spentAt: daysAgo(1, now),
    },
    {
      id: "5",
      place: "전기 요금",
      amount: 32400,
      category: "living",
      spentAt: daysAgo(3, now),
    },
  ]
}

let expenses = createSamples()

const wait = (ms = 400) => new Promise((resolve) => setTimeout(resolve, ms))

export async function getExpenses() {
  await wait()
  return expenses.toSorted((a, b) => b.spentAt.localeCompare(a.spentAt))
}

export async function getExpense(id: string) {
  await wait(50)
  const expense = expenses.find((item) => item.id === id)
  if (!expense) throw notFound()
  return expense
}

export async function addExpense(input: NewExpense) {
  await wait()
  const expense: Expense = {
    ...input,
    id: String(Date.now()),
    spentAt: new Date().toISOString(),
  }
  expenses = [...expenses, expense]
  return expense
}

export async function deleteExpense(id: string) {
  await wait(150)
  expenses = expenses.filter((item) => item.id !== id)
}

export async function restoreExpense(expense: Expense) {
  await wait(150)
  expenses = [...expenses, expense]
}

/** 테스트에서 데이터를 정해 둘 때만 써요. */
export function resetExpenses(next = createSamples()) {
  expenses = next
}
