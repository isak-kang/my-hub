import { getRouteApi, Link, useRouter } from "@tanstack/react-router"
import { groupBy, sumBy } from "es-toolkit"
import { ReceiptTextIcon } from "lucide-react"
import { toast } from "sonner"

import { BottomCta } from "@/components/layout"
import { ListRow } from "@/components/list-row"
import { StateView } from "@/components/states"
import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"
import { formatDay, formatWon } from "@/lib/format"

import { deleteExpense, restoreExpense } from "./api"
import { categories, CategoryIcon } from "./category"
import { openExpenseSheet } from "./sheets"
import type { Expense } from "./types"

const route = getRouteApi("/")

export function ExpenseListPage() {
  const expenses = route.useLoaderData()

  return (
    <>
      <main className="flex flex-1 flex-col">
        {expenses.length === 0 ? (
          <StateView
            icon={<ReceiptTextIcon />}
            title="아직 기록이 없어요"
            description="오늘 쓴 돈부터 가볍게 적어 보세요."
          />
        ) : (
          <>
            <div className="px-6 pt-14 pb-8">
              <h1 className="text-muted-foreground">최근에 쓴 돈</h1>
              <p className="mt-1 text-[2.125rem] leading-tight font-bold tracking-tight tabular-nums">
                {formatWon(sumBy(expenses, (item) => item.amount))}
              </p>
            </div>
            <ExpenseGroups expenses={expenses} />
          </>
        )}
      </main>
      <BottomCta>
        <Button size="lg" asChild>
          <Link to="/new">쓴 돈 적기</Link>
        </Button>
      </BottomCta>
    </>
  )
}

function ExpenseGroups({ expenses }: { expenses: Expense[] }) {
  const deleteWithUndo = useDeleteWithUndo()
  const groups = groupBy(expenses, (item) => formatDay(new Date(item.spentAt)))

  const openDetail = async (expense: Expense) => {
    const shouldDelete = await openExpenseSheet(expense)
    if (shouldDelete) await deleteWithUndo(expense)
  }

  return Object.entries(groups).map(([day, items]) => (
    <section key={day} className="pb-5">
      <h2 className="px-6 pb-1 text-sm font-medium text-muted-foreground">
        {day}
      </h2>
      <ul>
        {items.map((item) => (
          <li key={item.id}>
            <ListRow
              icon={<CategoryIcon id={item.category} />}
              title={item.place}
              description={categories[item.category].label}
              trailing={
                <span className="text-[1.0625rem] font-semibold tabular-nums">
                  {formatWon(item.amount)}
                </span>
              }
              onClick={() => void openDetail(item)}
            />
          </li>
        ))}
      </ul>
    </section>
  ))
}

function useDeleteWithUndo() {
  const router = useRouter()

  const restore = async (expense: Expense) => {
    try {
      await restoreExpense(expense)
      await router.invalidate()
    } catch {
      toast.error("되돌리지 못했어요. 다시 적어 주세요.")
    }
  }

  return async (expense: Expense) => {
    try {
      await deleteExpense(expense.id)
      await router.invalidate()
      toast.success("삭제했어요", {
        action: { label: "되돌리기", onClick: () => void restore(expense) },
      })
    } catch {
      toast.error("삭제하지 못했어요. 잠시 후 다시 시도해 주세요.")
    }
  }
}

export function ExpenseListSkeleton() {
  return (
    <div role="status" aria-label="불러오는 중" className="px-6 pt-14">
      <Skeleton className="h-5 w-24" />
      <Skeleton className="mt-3 mb-11 h-9 w-44" />
      {[0, 1, 2, 3].map((row) => (
        <div key={row} className="flex items-center gap-4 py-2.5">
          <Skeleton className="size-11 rounded-2xl" />
          <div className="flex-1 space-y-2">
            <Skeleton className="h-4 w-28" />
            <Skeleton className="h-3 w-14" />
          </div>
          <Skeleton className="h-4 w-16" />
        </div>
      ))}
    </div>
  )
}
