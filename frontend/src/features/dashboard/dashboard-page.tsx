import { getRouteApi, Link, useRouter } from "@tanstack/react-router"
import { ChevronRightIcon } from "lucide-react"
import type { ReactNode } from "react"

import type { Schemas } from "@/api/client"
import { ListRow } from "@/components/list-row"
import { TabBar } from "@/components/tab-bar"
import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"
import { EventRow } from "@/features/schedule/event-row"
import { DueBadge } from "@/features/todos/due-badge"
import { formatDateWithWeekday, formatSignedWon, formatWon } from "@/lib/format"
import { useAutoRefresh } from "@/lib/use-auto-refresh"

const route = getRouteApi("/app/")

/** SCR-02. 보기만 하는 화면이에요. 영역마다 API가 따로라서 하나가 실패해도 나머지는 보여요. */
export function DashboardPage() {
  const { today, money } = route.useLoaderData()
  useAutoRefresh(today?.refresh_at ?? money?.refresh_at)
  const date = today?.today ?? money?.today

  return (
    <>
      <main className="flex flex-1 flex-col pb-6">
        <div className="px-6 pt-14 pb-6">
          <p className="text-muted-foreground">오늘도 좋은 하루예요</p>
          {date && (
            <h1 className="mt-1 text-[1.625rem] leading-[1.35] font-bold tracking-tight">
              {formatDateWithWeekday(date)}
            </h1>
          )}
        </div>
        {today ? <TodayAreas today={today} /> : <FailedArea title="오늘" />}
        {money ? (
          <MoneyArea money={money} />
        ) : (
          <FailedArea title="이번 달 돈" />
        )}
      </main>
      <TabBar />
    </>
  )
}

/** 오늘 일정과 할 일 (API-10) */
function TodayAreas({ today }: { today: Schemas["TodaySummaryResponse"] }) {
  return (
    <>
      <Area title={`오늘 일정 ${today.event_count}개`} to="/schedule">
        {today.events.length === 0 ? (
          <Empty>오늘은 일정이 없어요</Empty>
        ) : (
          <ul>
            {today.events.map((event) => (
              <li key={event.id}>
                <EventRow event={event} />
              </li>
            ))}
          </ul>
        )}
      </Area>

      <Area title={`오늘까지 할 일 ${today.todo_count}개`} to="/todos">
        {today.todos.length === 0 ? (
          <Empty>남은 할 일이 없어요</Empty>
        ) : (
          <ul>
            {today.todos.map((todo) => (
              <li
                key={todo.id}
                className="flex min-h-14 items-center gap-4 px-6 py-2"
              >
                <span className="min-w-0 flex-1 truncate text-[1.0625rem] font-semibold">
                  {todo.title}
                </span>
                <span className="shrink-0 text-sm">
                  <DueBadge todo={todo} />
                </span>
              </li>
            ))}
          </ul>
        )}
        {today.todo_more_count > 0 && (
          <Link
            to="/todos"
            className="block px-6 pt-1 pb-2 text-sm font-medium text-primary"
          >
            할 일 {today.todo_more_count}개 더 보기
          </Link>
        )}
      </Area>
    </>
  )
}

/** 이번 달 돈 (API-30) */
function MoneyArea({ money }: { money: Schemas["LedgerSummaryResponse"] }) {
  return (
    <Area title="이번 달 돈" to="/ledger">
      <dl className="px-6 py-2">
        <MoneyLine label="지출" value={formatWon(money.expense)} strong />
        <MoneyLine label="수입" value={formatWon(money.income)} />
        <MoneyLine label="잔액 변화" value={formatSignedWon(money.net)} />
      </dl>
      <h3 className="px-6 pt-3 text-sm font-medium text-muted-foreground">
        7일 안에 나갈 정기 결제
      </h3>
      {money.upcoming.length === 0 ? (
        <Empty>7일 안에 나갈 정기 결제가 없어요</Empty>
      ) : (
        <ul>
          {money.upcoming.map((item) => (
            <li key={item.id}>
              <ListRow
                title={item.name}
                description={item.due_label}
                trailing={
                  <span className="tabular-nums">{formatWon(item.amount)}</span>
                }
              />
            </li>
          ))}
        </ul>
      )}
    </Area>
  )
}

function MoneyLine({
  label,
  value,
  strong,
}: {
  label: string
  value: string
  strong?: boolean
}) {
  return (
    <div className="flex min-h-9 items-center justify-between gap-4">
      <dt className="shrink-0 text-muted-foreground">{label}</dt>
      <dd
        className={
          strong
            ? "text-xl font-bold tabular-nums"
            : "font-semibold tabular-nums"
        }
      >
        {value}
      </dd>
    </div>
  )
}

function FailedArea({ title }: { title: string }) {
  const router = useRouter()
  return (
    <section
      aria-label={title}
      className="mx-4 mb-4 rounded-3xl bg-card px-6 py-5 ring-1 ring-border"
    >
      <h2 className="text-lg font-bold">{title}</h2>
      <p role="alert" className="mt-2 mb-4 text-muted-foreground">
        불러오지 못했어요. 인터넷 연결을 확인하고 다시 시도해 주세요.
      </p>
      <Button variant="secondary" onClick={() => void router.invalidate()}>
        다시 시도하기
      </Button>
    </section>
  )
}

/** 대시보드의 한 영역. 누르면 그 화면으로 가요. */
function Area({
  title,
  to,
  children,
}: {
  title: string
  to: "/schedule" | "/todos" | "/ledger"
  children: ReactNode
}) {
  return (
    <section className="mx-4 mb-4 overflow-hidden rounded-3xl bg-card pb-2 ring-1 ring-border">
      <Link
        to={to}
        className="flex min-h-14 items-center justify-between px-6 pt-3 text-lg font-bold outline-none focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:ring-inset"
      >
        {title}
        <ChevronRightIcon
          className="size-5 text-muted-foreground"
          aria-hidden
        />
      </Link>
      {children}
    </section>
  )
}

function Empty({ children }: { children: ReactNode }) {
  return <p className="px-6 py-4 text-muted-foreground">{children}</p>
}

export function DashboardSkeleton() {
  return (
    <div role="status" aria-label="불러오는 중" className="px-6 pt-14">
      <Skeleton className="h-5 w-32" />
      <Skeleton className="mt-3 mb-8 h-8 w-44" />
      {[0, 1, 2].map((area) => (
        <div
          key={area}
          className="mb-4 space-y-3 rounded-3xl p-5 ring-1 ring-border"
        >
          <Skeleton className="h-6 w-28" />
          <Skeleton className="h-5 w-full" />
          <Skeleton className="h-5 w-3/4" />
        </div>
      ))}
    </div>
  )
}
