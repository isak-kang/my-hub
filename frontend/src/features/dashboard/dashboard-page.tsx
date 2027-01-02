import { getRouteApi, Link } from "@tanstack/react-router"
import { ChevronRightIcon } from "lucide-react"
import type { ReactNode } from "react"

import { TabBar } from "@/components/tab-bar"
import { Skeleton } from "@/components/ui/skeleton"
import { EventRow } from "@/features/schedule/event-row"
import { DueBadge } from "@/features/todos/due-badge"
import { formatDateWithWeekday } from "@/lib/format"
import { useAutoRefresh } from "@/lib/use-auto-refresh"

const route = getRouteApi("/app/")

/** SCR-02. 보기만 하는 화면이에요. 값은 모두 API-10이 줘요. */
export function DashboardPage() {
  const today = route.useLoaderData()
  useAutoRefresh(today.refresh_at)

  return (
    <>
      <main className="flex flex-1 flex-col pb-6">
        <div className="px-6 pt-14 pb-6">
          <p className="text-muted-foreground">오늘도 좋은 하루예요</p>
          <h1 className="mt-1 text-[1.625rem] leading-[1.35] font-bold tracking-tight">
            {formatDateWithWeekday(today.today)}
          </h1>
        </div>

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
      </main>
      <TabBar />
    </>
  )
}

/** 대시보드의 한 영역. 누르면 그 화면으로 가요. */
function Area({
  title,
  to,
  children,
}: {
  title: string
  to: "/schedule" | "/todos"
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
      {[0, 1].map((area) => (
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
