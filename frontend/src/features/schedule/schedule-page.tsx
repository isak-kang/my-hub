import { getRouteApi, useNavigate } from "@tanstack/react-router"
import {
  CalendarPlusIcon,
  ChevronLeftIcon,
  ChevronRightIcon,
} from "lucide-react"

import { Fab } from "@/components/fab"
import { StateView } from "@/components/states"
import { TabBar } from "@/components/tab-bar"
import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"
import { formatDateRange, formatDateWithWeekday } from "@/lib/format"
import { setScheduleView, type ScheduleView } from "@/lib/storage"
import { useAutoRefresh } from "@/lib/use-auto-refresh"
import { cn } from "@/lib/utils"

import { EventRow } from "./event-row"

const route = getRouteApi("/app/schedule")

/** SCR-03. 기간, 이전·다음 날짜, 묶음은 모두 API-11이 정해요. */
export function SchedulePage() {
  const data = route.useLoaderData()
  const navigate = useNavigate()
  useAutoRefresh(data.refresh_at)

  const view = data.view as ScheduleView
  const go = (search: { date?: string; view?: ScheduleView }) =>
    void navigate({ to: "/schedule", search: { view, ...search } })
  const changeView = (next: ScheduleView) => {
    setScheduleView(next)
    go({ view: next, date: data.start_date })
  }
  const openEvent = (eventId: string) =>
    void navigate({ to: "/schedule/$eventId", params: { eventId } })
  const isEmpty = data.days.every((day) => day.events.length === 0)

  return (
    <>
      <main className="flex flex-1 flex-col pb-6">
        <div className="px-6 pt-10">
          <div
            role="tablist"
            aria-label="보기"
            className="grid grid-cols-2 rounded-2xl bg-muted p-1"
          >
            {(["day", "week"] as const).map((option) => (
              <button
                key={option}
                role="tab"
                type="button"
                aria-selected={view === option}
                onClick={() => changeView(option)}
                className={cn(
                  "h-10 rounded-xl text-sm font-semibold text-muted-foreground",
                  view === option && "bg-background text-foreground shadow-sm"
                )}
              >
                {option === "day" ? "하루" : "한 주"}
              </button>
            ))}
          </div>
          <div className="mt-4 flex items-center gap-1">
            <Button
              variant="ghost"
              size="icon"
              aria-label="이전"
              onClick={() => go({ date: data.prev_date })}
            >
              <ChevronLeftIcon className="size-6" />
            </Button>
            <h1 className="flex-1 text-center text-xl font-bold">
              {view === "day"
                ? formatDateWithWeekday(data.start_date)
                : formatDateRange(data.start_date, data.end_date)}
            </h1>
            <Button
              variant="ghost"
              size="icon"
              aria-label="다음"
              onClick={() => go({ date: data.next_date })}
            >
              <ChevronRightIcon className="size-6" />
            </Button>
          </div>
          <div className="flex justify-center pb-2">
            <Button
              variant="secondary"
              size="sm"
              onClick={() => go({ date: undefined })}
            >
              오늘
            </Button>
          </div>
        </div>

        {view === "day" && isEmpty ? (
          <StateView
            icon={<CalendarPlusIcon />}
            title="이날은 일정이 없어요"
            description="새 일정을 만들어 보세요."
            action={
              <Button
                variant="secondary"
                onClick={() =>
                  void navigate({
                    to: "/schedule/new",
                    search: { date: data.new_event_date },
                  })
                }
              >
                일정 만들기
              </Button>
            }
          />
        ) : (
          data.days.map((day) => (
            <section key={day.date} className="pt-3">
              {view === "week" && (
                <h2
                  className={cn(
                    "px-6 pb-1 text-sm font-medium",
                    day.is_today ? "text-primary" : "text-muted-foreground",
                    day.events.length === 0 && !day.is_today && "opacity-60"
                  )}
                >
                  {formatDateWithWeekday(day.date)}
                  {day.is_today && " · 오늘"}
                </h2>
              )}
              <ul>
                {day.events.map((event) => (
                  <li key={event.id}>
                    <EventRow
                      event={event}
                      onClick={() => openEvent(event.id)}
                    />
                  </li>
                ))}
              </ul>
            </section>
          ))
        )}
      </main>
      <Fab
        to="/schedule/new"
        search={{ date: data.new_event_date }}
        label="일정 만들기"
      />
      <TabBar />
    </>
  )
}

export function ScheduleSkeleton() {
  return (
    <div role="status" aria-label="불러오는 중" className="px-6 pt-10">
      <Skeleton className="h-12 w-full rounded-2xl" />
      <Skeleton className="mx-auto mt-6 mb-8 h-6 w-40" />
      {[0, 1, 2].map((row) => (
        <div key={row} className="flex items-center gap-4 py-3">
          <Skeleton className="h-4 w-20" />
          <Skeleton className="h-5 flex-1" />
        </div>
      ))}
    </div>
  )
}
