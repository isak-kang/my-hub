import { getRouteApi, Link, useNavigate } from "@tanstack/react-router"
import { CalendarPlusIcon } from "lucide-react"

import type { Schemas } from "@/api/client"
import { Fab } from "@/components/fab"
import { PeriodNav } from "@/components/period-nav"
import { StateView } from "@/components/states"
import { TabBar } from "@/components/tab-bar"
import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"
import {
  formatDateRange,
  formatDateWithWeekday,
  formatMonth,
} from "@/lib/format"
import { setScheduleView, type ScheduleView } from "@/lib/storage"
import { useAutoRefresh } from "@/lib/use-auto-refresh"
import { cn } from "@/lib/utils"

import { EventRow } from "./event-row"

const route = getRouteApi("/app/schedule")

type Search = { date?: string; view?: ScheduleView }

const VIEW_LABELS = { day: "하루", week: "한 주", month: "한 달" } as const

/** SCR-03. 기간, 이전·다음 날짜, 묶음은 모두 BE(API-11, 한 달은 API-18)가 정해요. */
export function SchedulePage() {
  const data = route.useLoaderData()
  return data.view === "month" ? (
    <MonthView data={data.calendar} />
  ) : (
    <ListView data={data.list} />
  )
}

/** 보기를 바꿀 때는 BE가 준 기준 날짜(`date`)를 그대로 넘겨요. */
function ViewTabs({ view, date }: { view: ScheduleView; date: string }) {
  const navigate = useNavigate()
  return (
    <div
      role="tablist"
      aria-label="보기"
      className="grid grid-cols-3 rounded-2xl bg-muted p-1"
    >
      {(["day", "week", "month"] as const).map((option) => (
        <button
          key={option}
          role="tab"
          type="button"
          aria-selected={view === option}
          onClick={() => {
            setScheduleView(option)
            void navigate({ to: "/schedule", search: { view: option, date } })
          }}
          className={cn(
            "h-11 rounded-xl text-sm font-semibold text-muted-foreground",
            view === option && "bg-background text-foreground shadow-sm"
          )}
        >
          {VIEW_LABELS[option]}
        </button>
      ))}
    </div>
  )
}

function MonthView({ data }: { data: Schemas["CalendarResponse"] }) {
  const navigate = useNavigate()
  useAutoRefresh(data.refresh_at)
  const go = (date?: string) =>
    void navigate({ to: "/schedule", search: { view: "month", date } })

  return (
    <>
      <main className="flex flex-1 flex-col pb-6">
        <div className="px-6 pt-10">
          <ViewTabs view="month" date={data.new_event_date} />
          <PeriodNav
            title={formatMonth(data.start_date)}
            onPrev={() => go(data.prev_date)}
            onNext={() => go(data.next_date)}
          />
          <div className="flex justify-center pb-2">
            <Button variant="secondary" onClick={() => go()}>
              이번 달
            </Button>
          </div>
        </div>
        <table className="mx-2 table-fixed border-separate border-spacing-y-1">
          <thead>
            <tr className="text-sm text-muted-foreground">
              {["월", "화", "수", "목", "금", "토", "일"].map((day) => (
                <th key={day} scope="col" className="pb-1 font-medium">
                  {day}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.weeks.map((week) => (
              <tr key={week[0].date}>
                {week.map((day) => (
                  <td key={day.date} className="p-0">
                    <Link
                      to="/schedule"
                      search={{ view: "day", date: day.date }}
                      aria-current={day.is_today ? "date" : undefined}
                      aria-label={`${formatDateWithWeekday(day.date)}${day.is_today ? ", 오늘" : ""}, 일정 ${day.event_count}개`}
                      className="flex h-14 flex-col items-center gap-0.5 rounded-xl pt-1 outline-none hover:bg-muted/60 focus-visible:ring-3 focus-visible:ring-ring/50"
                    >
                      <span
                        className={cn(
                          "flex size-7 items-center justify-center rounded-full tabular-nums",
                          !day.in_month && "text-muted-foreground opacity-60",
                          day.is_today &&
                            "bg-primary font-bold text-primary-foreground"
                        )}
                      >
                        {Number(day.date.slice(8))}
                      </span>
                      {day.event_count > 0 && (
                        <span className="text-xs font-semibold text-primary">
                          {day.event_count}개
                        </span>
                      )}
                    </Link>
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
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

function ListView({ data }: { data: Schemas["EventsViewResponse"] }) {
  const navigate = useNavigate()
  useAutoRefresh(data.refresh_at)

  const view = data.view
  const go = (search: Search) =>
    void navigate({ to: "/schedule", search: { view, ...search } })
  const openEvent = (eventId: string) =>
    void navigate({ to: "/schedule/$eventId", params: { eventId } })
  const isEmpty = data.days.every((day) => day.events.length === 0)

  return (
    <>
      <main className="flex flex-1 flex-col pb-6">
        <div className="px-6 pt-10">
          <ViewTabs view={view} date={data.new_event_date} />
          <PeriodNav
            title={
              view === "day"
                ? formatDateWithWeekday(data.start_date)
                : formatDateRange(data.start_date, data.end_date)
            }
            onPrev={() => go({ date: data.prev_date })}
            onNext={() => go({ date: data.next_date })}
          />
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
