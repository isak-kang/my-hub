// localStorage에 두는 화면 설정과 작성 중인 값. 키는 여기에만 적어요(FE 명세 4장).
// 값이 망가져 있으면 버리고 기본값을 써요. 로그인 정보와 사용자 데이터 목록은 두지 않아요.

export const STORAGE_KEYS = {
  scheduleView: "myhub.schedule.view",
  todosTab: "myhub.todos.tab",
  eventDraft: "myhub.draft.event",
  todoDraft: "myhub.draft.todo",
  transactionDraft: "myhub.draft.transaction",
  subscriptionDraft: "myhub.draft.subscription",
} as const

export type ScheduleView = "day" | "week" | "month"
export type TodosTab = "open" | "done"

function read(key: string): string | null {
  try {
    return localStorage.getItem(key)
  } catch {
    return null
  }
}

function write(key: string, value: string | null) {
  try {
    if (value === null) localStorage.removeItem(key)
    else localStorage.setItem(key, value)
  } catch {
    // 저장소를 못 쓰는 브라우저(사생활 보호 모드 등)에서는 그냥 기억하지 않아요.
  }
}

function readChoice<T extends string>(
  key: string,
  choices: readonly T[],
  fallback: T
): T {
  const value = read(key)
  return choices.includes(value as T) ? (value as T) : fallback
}

export const getScheduleView = () =>
  readChoice(STORAGE_KEYS.scheduleView, ["day", "week", "month"], "day")
export const setScheduleView = (view: ScheduleView) =>
  write(STORAGE_KEYS.scheduleView, view)
export const getTodosTab = () =>
  readChoice(STORAGE_KEYS.todosTab, ["open", "done"], "open")
export const setTodosTab = (tab: TodosTab) => write(STORAGE_KEYS.todosTab, tab)

/** 작성 중인 값. `id`는 고치는 대상의 id, 만들기는 "new". 다른 대상이나 다른 사용자의 값은 쓰지 않아요. */
export type Draft<T> = { owner: string | null; id: string; values: T }

const DRAFT_KEYS = [
  STORAGE_KEYS.eventDraft,
  STORAGE_KEYS.todoDraft,
  STORAGE_KEYS.transactionDraft,
  STORAGE_KEYS.subscriptionDraft,
]
let draftOwner: string | null = null

function parseDraft(key: string): Partial<Draft<unknown>> | null {
  try {
    return JSON.parse(read(key) ?? "null")
  } catch {
    return null // 망가진 값
  }
}

/** 로그인한 사용자를 알려 줘요. 같은 브라우저에서 다른 사용자가 쓰던 값은 지워요. */
export function setDraftOwner(userId: string) {
  draftOwner = userId
  for (const key of DRAFT_KEYS) {
    if (parseDraft(key)?.owner !== userId) write(key, null)
  }
}

export function loadDraft<T extends object>(
  key: string,
  id: string
): T | undefined {
  const draft = parseDraft(key)
  const usable =
    draft?.owner === draftOwner &&
    draft.id === id &&
    draft.values &&
    typeof draft.values === "object"
  return usable ? (draft.values as T) : undefined
}

export function saveDraft<T>(key: string, id: string, values: T) {
  write(
    key,
    JSON.stringify({ owner: draftOwner, id, values } satisfies Draft<T>)
  )
}

export function clearDraft(key: string) {
  write(key, null)
}
