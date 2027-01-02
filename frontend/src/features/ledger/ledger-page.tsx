import { getRouteApi, Link, useNavigate } from "@tanstack/react-router"
import { ReceiptTextIcon } from "lucide-react"

import type { Schemas } from "@/api/client"
import { Fab } from "@/components/fab"
import { ListRow } from "@/components/list-row"
import { PeriodNav } from "@/components/period-nav"
import { StateView } from "@/components/states"
import { TabBar } from "@/components/tab-bar"
import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"
import {
  formatDateWithWeekday,
  formatMonth,
  formatSignedWon,
  formatWon,
} from "@/lib/format"
import { useAutoRefresh } from "@/lib/use-auto-refresh"
import { cn } from "@/lib/utils"

import type { Transaction } from "./api"

const route = getRouteApi("/app/ledger")

/** SCR-08. 합계, 비율, 누적, 정렬은 모두 API-31이 줘요. */
export function LedgerPage() {
  const data = route.useLoaderData()
  const navigate = useNavigate()
  useAutoRefresh(data.refresh_at)
  const go = (search: { month?: string; category?: string }) =>
    void navigate({ to: "/ledger", search })

  return (
    <>
      <main className="flex flex-1 flex-col pb-6">
        <div className="px-6 pt-6">
          <PeriodNav
            title={formatMonth(data.month)}
            onPrev={() => go({ month: data.prev_month })}
            onNext={() => go({ month: data.next_month })}
          />
          {!data.is_current && (
            <div className="flex justify-center">
              <Button variant="secondary" onClick={() => go({})}>
                이번 달
              </Button>
            </div>
          )}
        </div>

        <section aria-label="합계" className="px-6 pt-6 pb-4">
          <p className="text-muted-foreground">지출</p>
          <p className="text-[2.125rem] leading-tight font-bold tracking-tight break-all tabular-nums">
            {formatWon(data.expense)}
          </p>
          <dl className="mt-4 space-y-2">
            <div className="flex justify-between gap-4">
              <dt className="shrink-0 text-muted-foreground">수입</dt>
              <dd className="font-semibold tabular-nums">
                {formatWon(data.income)}
              </dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="shrink-0 text-muted-foreground">잔액 변화</dt>
              <dd className="font-semibold tabular-nums">
                {formatSignedWon(data.net)}
              </dd>
            </div>
          </dl>
          <div className="mt-5 grid grid-cols-2 gap-2">
            <Button asChild variant="secondary">
              <Link to="/ledger/subscriptions">정기 결제</Link>
            </Button>
            <Button asChild variant="secondary">
              <Link to="/ledger/categories">분류</Link>
            </Button>
          </div>
        </section>

        {data.category_expenses.length > 0 && (
          <CategoryExpenses rows={data.category_expenses} />
        )}

        <div
          role="group"
          aria-label="분류로 거르기"
          className="flex shrink-0 gap-2 overflow-x-auto px-6 py-3"
        >
          {[{ id: undefined, name: "전체" }, ...data.categories].map(
            ({ id, name }) => {
              const selected = (data.category_id ?? undefined) === id
              return (
                <button
                  key={id ?? "all"}
                  type="button"
                  aria-pressed={selected}
                  onClick={() => go({ month: data.month, category: id })}
                  className={cn(
                    "h-11 shrink-0 rounded-full bg-muted px-4 text-sm font-semibold outline-none focus-visible:ring-3 focus-visible:ring-ring/50",
                    selected && "bg-foreground text-background"
                  )}
                >
                  {name}
                </button>
              )
            }
          )}
        </div>

        {data.days.length === 0 ? (
          <StateView
            icon={<ReceiptTextIcon />}
            title={
              data.category_id
                ? "이 분류의 기록이 없어요"
                : "이달은 기록이 없어요"
            }
            description="수입이나 지출을 적어 보세요."
          />
        ) : (
          data.days.map((day) => (
            <section key={day.date} className="pt-3">
              <div className="flex items-center justify-between gap-3 px-6 pb-1 text-sm text-muted-foreground">
                <h2
                  className={cn("font-medium", day.is_today && "text-primary")}
                >
                  {formatDateWithWeekday(day.date)}
                  {day.is_today && " · 오늘"}
                </h2>
                {day.cumulative_net !== null && (
                  <span className="tabular-nums">
                    누적 {formatSignedWon(day.cumulative_net)}
                  </span>
                )}
              </div>
              <ul>
                {day.transactions.map((transaction) => (
                  <li key={transaction.id}>
                    <TransactionRow
                      transaction={transaction}
                      onClick={() =>
                        void navigate({
                          to: "/ledger/$transactionId",
                          params: { transactionId: transaction.id },
                        })
                      }
                    />
                  </li>
                ))}
              </ul>
            </section>
          ))
        )}
      </main>
      <Fab to="/ledger/new" search={{ month: data.month }} label="기록하기" />
      <TabBar />
    </>
  )
}

function TransactionRow({
  transaction,
  onClick,
}: {
  transaction: Transaction
  onClick: () => void
}) {
  const details = [
    transaction.is_automatic && "정기 결제",
    transaction.memo,
  ].filter(Boolean)
  const isIncome = transaction.kind === "income"
  return (
    <ListRow
      onClick={onClick}
      title={transaction.category_name}
      description={details.length > 0 ? details.join(" · ") : undefined}
      trailing={
        <span
          className={cn(
            "font-semibold tabular-nums",
            isIncome && "text-primary"
          )}
        >
          {isIncome ? "+" : "−"}
          {formatWon(transaction.amount)}
        </span>
      }
    />
  )
}

function CategoryExpenses({
  rows,
}: {
  rows: Schemas["CategoryExpenseResponse"][]
}) {
  return (
    <section className="px-6 py-4">
      <h2 className="pb-3 text-lg font-bold">분류별 지출</h2>
      <ul className="space-y-4">
        {rows.map((row) => (
          <li key={row.category_id}>
            <div className="flex justify-between gap-4">
              <span className="truncate">
                {row.category_name}{" "}
                <span className="text-sm text-muted-foreground">
                  {row.percent}%
                </span>
              </span>
              <span className="shrink-0 font-semibold tabular-nums">
                {formatWon(row.amount)}
              </span>
            </div>
            <div className="mt-1.5 h-2 rounded-full bg-muted" aria-hidden>
              <div
                className="h-full rounded-full bg-primary"
                style={{ width: `${row.percent}%` }}
              />
            </div>
          </li>
        ))}
      </ul>
    </section>
  )
}

export function LedgerSkeleton() {
  return (
    <div role="status" aria-label="불러오는 중" className="px-6 pt-10">
      <Skeleton className="mx-auto h-7 w-36" />
      <Skeleton className="mt-8 h-10 w-52" />
      <Skeleton className="mt-4 mb-8 h-5 w-full" />
      {[0, 1, 2].map((row) => (
        <div key={row} className="flex items-center justify-between py-4">
          <Skeleton className="h-5 w-28" />
          <Skeleton className="h-5 w-20" />
        </div>
      ))}
    </div>
  )
}
