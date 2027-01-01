export type CategoryId = "food" | "transport" | "shopping" | "living"

export type Expense = {
  id: string
  place: string
  amount: number
  category: CategoryId
  /** ISO 문자열 */
  spentAt: string
}

export type NewExpense = Pick<Expense, "place" | "amount" | "category">
