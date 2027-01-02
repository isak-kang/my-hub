import type { Schemas } from "@/api/client"
import { cn } from "@/lib/utils"

type Due = Pick<Schemas["TodoItem"], "due_status" | "due_label" | "done_label">

/**
 * 마감 표시. 글자(due_label, done_label)는 BE가 정해요.
 * 지난 할 일은 색만으로 알리지 않도록 "지남"을 함께 써요(BE의 due_status를 낱말로 바꾼 표시).
 */
export function DueBadge({ todo }: { todo: Due }) {
  if (todo.done_label)
    return <span className="text-muted-foreground">{todo.done_label}</span>
  if (!todo.due_label) return null
  const overdue = todo.due_status === "overdue"
  return (
    <span
      className={cn(
        overdue ? "font-medium text-destructive" : "text-muted-foreground"
      )}
    >
      {overdue && "지남 · "}
      {todo.due_label}
    </span>
  )
}
