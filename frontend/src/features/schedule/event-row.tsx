import type { Schemas } from "@/api/client"
import { ListRow } from "@/components/list-row"
import { formatTimeRange } from "@/lib/format"
import { cn } from "@/lib/utils"

/** 일정 한 줄: 시간(또는 "종일")과 제목. 진행 중이면 강조해요(판단은 BE의 is_ongoing). */
export function EventRow({
  event,
  onClick,
}: {
  event: Schemas["EventItem"]
  onClick?: () => void
}) {
  return (
    <ListRow
      onClick={onClick}
      icon={
        <span
          className={cn(
            "w-24 shrink-0 text-sm tabular-nums",
            event.is_ongoing
              ? "font-semibold text-primary"
              : "text-muted-foreground"
          )}
        >
          {formatTimeRange(event)}
        </span>
      }
      title={event.title}
      trailing={
        event.is_ongoing ? (
          <span className="rounded-full bg-primary/10 px-2.5 py-1 text-xs font-semibold text-primary">
            진행 중
          </span>
        ) : undefined
      }
    />
  )
}
