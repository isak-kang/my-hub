import { getRouteApi, useNavigate, useRouter } from "@tanstack/react-router"
import { CheckIcon, ListTodoIcon } from "lucide-react"
import { useCallback, useEffect, useRef, useState } from "react"
import { toast } from "sonner"

import { isApiError, type Schemas } from "@/api/client"
import { Fab } from "@/components/fab"
import { StateView } from "@/components/states"
import { TabBar } from "@/components/tab-bar"
import { Skeleton } from "@/components/ui/skeleton"
import { setTodosTab, type TodosTab } from "@/lib/storage"
import { cn } from "@/lib/utils"

import { completeTodo, listTodos, reopenTodo } from "./api"
import { DueBadge } from "./due-badge"

const route = getRouteApi("/app/todos")

type Todo = Schemas["TodoItem"]

/**
 * SCR-05. 정렬, 개수, 다음 페이지는 BE(API-20)가 정해요.
 * 바꾼 뒤에는 첫 페이지부터 다시 불러요. FE가 개수를 직접 더하거나 빼지 않아요.
 */
export function TodosPage() {
  const { tab, page } = route.useLoaderData()
  const navigate = useNavigate()
  const router = useRouter()
  const [more, setMore] = useState<{ items: Todo[]; cursor: string | null }>({
    items: [],
    cursor: page.next_cursor ?? null,
  })
  const [hidden, setHidden] = useState<Set<string>>(new Set())
  const [loadingMore, setLoadingMore] = useState(false)

  // 첫 페이지가 새로 오면(탭 전환, 다시 불러오기) 이어 붙인 페이지와 숨김을 비워요.
  const [shownPage, setShownPage] = useState(page)
  if (shownPage !== page) {
    setShownPage(page)
    setMore({ items: [], cursor: page.next_cursor ?? null })
    setHidden(new Set())
  }

  const items = [...page.items, ...more.items].filter(
    (item) => !hidden.has(item.id)
  )

  const loadMore = useCallback(async () => {
    if (!more.cursor || loadingMore) return
    setLoadingMore(true)
    try {
      const next = await listTodos(tab, more.cursor)
      setMore((m) => ({
        items: [...m.items, ...next.items],
        cursor: next.next_cursor ?? null,
      }))
    } catch (error) {
      if (isApiError(error, "SCHEDULE_010")) await router.invalidate()
      else toast.error("할 일을 더 불러오지 못했어요.")
    } finally {
      setLoadingMore(false)
    }
  }, [more.cursor, loadingMore, tab, router])

  const changeTab = (next: TodosTab) => {
    setTodosTab(next)
    void navigate({ to: "/todos", search: { tab: next } })
  }

  const toggle = async (todo: Todo) => {
    setHidden((h) => new Set(h).add(todo.id))
    try {
      if (todo.is_done) {
        await reopenTodo(todo.id)
        toast.success("남은 할 일로 옮겼어요")
      } else {
        await completeTodo(todo.id)
        toast.success("할 일을 끝냈어요", {
          action: {
            label: "되돌리기",
            onClick: () =>
              void reopenTodo(todo.id).then(
                () => router.invalidate(),
                () => toast.error("되돌리지 못했어요. 다시 시도해 주세요")
              ),
          },
        })
      }
      await router.invalidate()
    } catch {
      setHidden((h) => {
        const copy = new Set(h)
        copy.delete(todo.id)
        return copy
      })
      toast.error("바꾸지 못했어요. 다시 시도해 주세요")
    }
  }

  return (
    <>
      <main className="flex flex-1 flex-col pb-6">
        <div
          role="tablist"
          aria-label="할 일 목록"
          className="mx-6 mt-10 mb-4 grid grid-cols-2 rounded-2xl bg-muted p-1"
        >
          {(["open", "done"] as const).map((option) => (
            <button
              key={option}
              role="tab"
              type="button"
              aria-selected={tab === option}
              onClick={() => changeTab(option)}
              className={cn(
                "h-10 rounded-xl text-sm font-semibold text-muted-foreground",
                tab === option && "bg-background text-foreground shadow-sm"
              )}
            >
              {option === "open"
                ? `남은 할 일 ${page.open_count}`
                : "끝낸 할 일"}
            </button>
          ))}
        </div>

        {items.length === 0 && !more.cursor ? (
          <StateView
            icon={<ListTodoIcon />}
            title={
              tab === "open"
                ? "남은 할 일이 없어요"
                : "아직 끝낸 할 일이 없어요"
            }
            description={
              tab === "open"
                ? "새 할 일을 적어 보세요."
                : "할 일을 끝내면 여기에 모여요."
            }
          />
        ) : (
          <ul>
            {items.map((todo) => (
              <li
                key={todo.id}
                className="flex min-h-16 items-center gap-1 pl-3"
              >
                <button
                  type="button"
                  role="checkbox"
                  aria-checked={todo.is_done}
                  aria-label={`${todo.title} ${todo.is_done ? "다시 남은 할 일로" : "끝내기"}`}
                  onClick={() => void toggle(todo)}
                  className="flex size-11 shrink-0 items-center justify-center rounded-full outline-none focus-visible:ring-3 focus-visible:ring-ring/50"
                >
                  <span
                    className={cn(
                      "flex size-6 items-center justify-center rounded-full border-2",
                      todo.is_done
                        ? "border-primary bg-primary text-primary-foreground"
                        : "border-muted-foreground/40"
                    )}
                  >
                    {todo.is_done && (
                      <CheckIcon className="size-4" aria-hidden />
                    )}
                  </span>
                </button>
                <button
                  type="button"
                  onClick={() =>
                    void navigate({
                      to: "/todos/$todoId",
                      params: { todoId: todo.id },
                    })
                  }
                  className="flex min-h-16 min-w-0 flex-1 flex-col justify-center pr-6 text-left outline-none focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:ring-inset"
                >
                  <span
                    className={cn(
                      "block truncate text-[1.0625rem] font-semibold",
                      todo.is_done && "text-muted-foreground line-through"
                    )}
                  >
                    {todo.title}
                  </span>
                  <span className="block truncate text-sm">
                    <DueBadge todo={todo} />
                  </span>
                </button>
              </li>
            ))}
          </ul>
        )}
        {more.cursor && <LoadMore onVisible={loadMore} loading={loadingMore} />}
      </main>
      <Fab to="/todos/new" label="할 일 만들기" />
      <TabBar />
    </>
  )
}

/** 목록 끝에 닿으면 다음 페이지를 불러요. 닿지 않는 환경을 위해 버튼도 둬요. */
function LoadMore({
  onVisible,
  loading,
}: {
  onVisible: () => void
  loading: boolean
}) {
  const ref = useRef<HTMLButtonElement>(null)
  useEffect(() => {
    const element = ref.current
    if (!element || typeof IntersectionObserver === "undefined") return
    const observer = new IntersectionObserver((entries) => {
      if (entries.some((entry) => entry.isIntersecting)) onVisible()
    })
    observer.observe(element)
    return () => observer.disconnect()
  }, [onVisible])
  return (
    <button
      ref={ref}
      type="button"
      onClick={onVisible}
      disabled={loading}
      className="mx-auto my-4 block text-sm text-muted-foreground"
    >
      {loading ? "불러오는 중…" : "더 보기"}
    </button>
  )
}

export function TodosSkeleton() {
  return (
    <div role="status" aria-label="불러오는 중" className="px-6 pt-10">
      <Skeleton className="mb-6 h-12 w-full rounded-2xl" />
      {[0, 1, 2, 3].map((row) => (
        <div key={row} className="flex items-center gap-4 py-3">
          <Skeleton className="size-6 rounded-full" />
          <div className="flex-1 space-y-2">
            <Skeleton className="h-4 w-40" />
            <Skeleton className="h-3 w-16" />
          </div>
        </div>
      ))}
    </div>
  )
}
