import {
  createRootRoute,
  createRoute,
  createRouter,
  Outlet,
  redirect,
  type RouterHistory,
} from "@tanstack/react-router"

import { isApiError, setUnauthorizedHandler } from "@/api/client"
import { ErrorState, NotFoundState } from "@/components/states"
import { getLoginError, getMe } from "@/features/auth/api"
import { LoginPage } from "@/features/auth/login-page"
import { MePage } from "@/features/auth/me-page"
import { getDashboard } from "@/features/dashboard/api"
import {
  DashboardPage,
  DashboardSkeleton,
} from "@/features/dashboard/dashboard-page"
import {
  getCategories,
  getMonth,
  getSubscription,
  getSubscriptionDefaults,
  getSubscriptions,
  getTransaction,
  getTransactionDefaults,
} from "@/features/ledger/api"
import { CategoriesPage } from "@/features/ledger/categories-page"
import { LedgerPage, LedgerSkeleton } from "@/features/ledger/ledger-page"
import { SubscriptionFormPage } from "@/features/ledger/subscription-form-page"
import { SubscriptionsPage } from "@/features/ledger/subscriptions-page"
import { TransactionFormPage } from "@/features/ledger/transaction-form-page"
import {
  getCalendar,
  getEvent,
  getEventDefaults,
  getEvents,
} from "@/features/schedule/api"
import { EventFormPage } from "@/features/schedule/event-form-page"
import {
  SchedulePage,
  ScheduleSkeleton,
} from "@/features/schedule/schedule-page"
import { getDueOptions, getTodo, listTodos } from "@/features/todos/api"
import { TodoFormPage } from "@/features/todos/todo-form-page"
import { TodosPage, TodosSkeleton } from "@/features/todos/todos-page"
import { safeNextPath } from "@/lib/next-path"
import {
  getScheduleView,
  getTodosTab,
  setDraftOwner,
  type ScheduleView,
  type TodosTab,
} from "@/lib/storage"

const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/

function isoDate(value: unknown): string | undefined {
  return typeof value === "string" && ISO_DATE.test(value) ? value : undefined
}

const ISO_MONTH = /^\d{4}-\d{2}$/

function isoMonth(value: unknown): string | undefined {
  return typeof value === "string" && ISO_MONTH.test(value) ? value : undefined
}

const rootRoute = createRootRoute({
  component: () => (
    <div className="mx-auto flex min-h-dvh w-full max-w-[480px] flex-col bg-background">
      <Outlet />
    </div>
  ),
})

// SCR-01 ------------------------------------------------------------------------------------------

const loginRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/login",
  validateSearch: (search): { next?: string; error?: string } => ({
    next: typeof search.next === "string" ? search.next : undefined,
    error: typeof search.error === "string" ? search.error : undefined,
  }),
  loaderDeps: ({ search }) => search,
  loader: async ({ deps }) => {
    const next = safeNextPath(deps.next)
    const loggedIn = await getMe().then(
      () => true,
      () => false
    )
    if (loggedIn) throw redirect({ href: next })
    const error = deps.error
      ? await getLoginError(deps.error).catch(() => undefined)
      : undefined
    return { next, errorMessage: error?.message }
  },
  component: LoginPage,
})

// 로그인이 필요한 화면의 공통 부모 ------------------------------------------------------------------

const appRoute = createRoute({
  getParentRoute: () => rootRoute,
  id: "app",
  beforeLoad: async ({ location }) => {
    try {
      const me = await getMe()
      setDraftOwner(me.id)
      return { me }
    } catch (error) {
      if (isApiError(error) && error.status === 401) {
        throw redirect({ to: "/login", search: { next: location.href } })
      }
      throw error
    }
  },
  // 다른 탭에서 계정이 바뀌면 열려 있던 입력 화면도 새로 그려요.
  component: function AppLayout() {
    return <Outlet key={appRoute.useRouteContext().me.id} />
  },
})

// SCR-02 ------------------------------------------------------------------------------------------

const dashboardRoute = createRoute({
  getParentRoute: () => appRoute,
  path: "/",
  loader: () => getDashboard(),
  pendingComponent: DashboardSkeleton,
  component: DashboardPage,
})

// SCR-03, SCR-04 ----------------------------------------------------------------------------------

const scheduleRoute = createRoute({
  getParentRoute: () => appRoute,
  path: "/schedule",
  validateSearch: (search): { date?: string; view?: ScheduleView } => ({
    date: isoDate(search.date),
    view:
      search.view === "day" || search.view === "week" || search.view === "month"
        ? search.view
        : undefined,
  }),
  loaderDeps: ({ search }) => ({
    date: search.date,
    view: search.view ?? getScheduleView(),
  }),
  loader: async ({ deps }) =>
    deps.view === "month"
      ? { view: deps.view, calendar: await getCalendar(deps.date) }
      : { view: deps.view, list: await getEvents(deps.date, deps.view) },
  pendingComponent: ScheduleSkeleton,
  component: SchedulePage,
})

const newEventRoute = createRoute({
  getParentRoute: () => appRoute,
  path: "/schedule/new",
  validateSearch: (search): { date?: string } => ({
    date: isoDate(search.date),
  }),
  loaderDeps: ({ search }) => ({ date: search.date }),
  loader: async ({ deps }) => ({
    mode: "new" as const,
    defaults: await getEventDefaults(deps.date),
  }),
  component: function NewEvent() {
    return <EventFormPage {...newEventRoute.useLoaderData()} />
  },
})

const editEventRoute = createRoute({
  getParentRoute: () => appRoute,
  path: "/schedule/$eventId",
  loader: async ({ params }) => ({
    mode: "edit" as const,
    event: await getEvent(params.eventId),
  }),
  component: function EditEvent() {
    const data = editEventRoute.useLoaderData()
    return <EventFormPage key={data.event.id} {...data} />
  },
})

// SCR-05, SCR-06 ----------------------------------------------------------------------------------

const todosRoute = createRoute({
  getParentRoute: () => appRoute,
  path: "/todos",
  validateSearch: (search): { tab?: TodosTab } => ({
    tab:
      search.tab === "open" || search.tab === "done" ? search.tab : undefined,
  }),
  loaderDeps: ({ search }) => ({ tab: search.tab ?? getTodosTab() }),
  loader: async ({ deps }) => ({
    tab: deps.tab,
    page: await listTodos(deps.tab),
  }),
  pendingComponent: TodosSkeleton,
  component: TodosPage,
})

const newTodoRoute = createRoute({
  getParentRoute: () => appRoute,
  path: "/todos/new",
  loader: async () => ({
    mode: "new" as const,
    options: (await getDueOptions()).options,
  }),
  component: function NewTodo() {
    return <TodoFormPage {...newTodoRoute.useLoaderData()} />
  },
})

const editTodoRoute = createRoute({
  getParentRoute: () => appRoute,
  path: "/todos/$todoId",
  loader: async ({ params }) => {
    const todo = await getTodo(params.todoId)
    return { mode: "edit" as const, todo, options: todo.due_options }
  },
  component: function EditTodo() {
    const data = editTodoRoute.useLoaderData()
    return <TodoFormPage key={data.todo.id} {...data} />
  },
})

// SCR-08 ~ SCR-12 ---------------------------------------------------------------------------------

const ledgerRoute = createRoute({
  getParentRoute: () => appRoute,
  path: "/ledger",
  validateSearch: (search): { month?: string; category?: string } => ({
    month: isoMonth(search.month),
    category: typeof search.category === "string" ? search.category : undefined,
  }),
  loaderDeps: ({ search }) => search,
  loader: ({ deps }) => getMonth(deps.month, deps.category),
  pendingComponent: LedgerSkeleton,
  component: LedgerPage,
})

const newTransactionRoute = createRoute({
  getParentRoute: () => appRoute,
  path: "/ledger/new",
  validateSearch: (search): { month?: string } => ({
    month: isoMonth(search.month),
  }),
  loaderDeps: ({ search }) => search,
  loader: async ({ deps }) => ({
    mode: "new" as const,
    defaults: await getTransactionDefaults(deps.month),
  }),
  component: function NewTransaction() {
    return <TransactionFormPage {...newTransactionRoute.useLoaderData()} />
  },
})

const editTransactionRoute = createRoute({
  getParentRoute: () => appRoute,
  path: "/ledger/$transactionId",
  loader: async ({ params }) => ({
    mode: "edit" as const,
    form: await getTransaction(params.transactionId),
  }),
  component: function EditTransaction() {
    const data = editTransactionRoute.useLoaderData()
    return <TransactionFormPage key={data.form.transaction.id} {...data} />
  },
})

const categoriesRoute = createRoute({
  getParentRoute: () => appRoute,
  path: "/ledger/categories",
  loader: () => getCategories(),
  pendingComponent: LedgerSkeleton,
  component: CategoriesPage,
})

const subscriptionsRoute = createRoute({
  getParentRoute: () => appRoute,
  path: "/ledger/subscriptions",
  loader: () => getSubscriptions(),
  pendingComponent: LedgerSkeleton,
  component: SubscriptionsPage,
})

const newSubscriptionRoute = createRoute({
  getParentRoute: () => appRoute,
  path: "/ledger/subscriptions/new",
  loader: async () => ({
    mode: "new" as const,
    defaults: await getSubscriptionDefaults(),
  }),
  component: function NewSubscription() {
    return <SubscriptionFormPage {...newSubscriptionRoute.useLoaderData()} />
  },
})

const editSubscriptionRoute = createRoute({
  getParentRoute: () => appRoute,
  path: "/ledger/subscriptions/$subscriptionId",
  loader: async ({ params }) => ({
    mode: "edit" as const,
    form: await getSubscription(params.subscriptionId),
  }),
  component: function EditSubscription() {
    const data = editSubscriptionRoute.useLoaderData()
    return <SubscriptionFormPage key={data.form.subscription.id} {...data} />
  },
})

// SCR-07 ------------------------------------------------------------------------------------------

const meRoute = createRoute({
  getParentRoute: () => appRoute,
  path: "/me",
  component: MePage,
})

const routeTree = rootRoute.addChildren([
  loginRoute,
  appRoute.addChildren([
    dashboardRoute,
    scheduleRoute,
    newEventRoute,
    editEventRoute,
    todosRoute,
    newTodoRoute,
    editTodoRoute,
    ledgerRoute,
    newTransactionRoute,
    editTransactionRoute,
    categoriesRoute,
    subscriptionsRoute,
    newSubscriptionRoute,
    editSubscriptionRoute,
    meRoute,
  ]),
])

export function createAppRouter(history?: RouterHistory) {
  const router = createRouter({
    routeTree,
    history,
    defaultPendingMs: 100,
    defaultPendingMinMs: 300,
    defaultErrorComponent: ErrorState,
    defaultNotFoundComponent: NotFoundState,
    scrollRestoration: true,
  })
  // 쓰던 중 세션이 끝나면(401) 지금 주소를 기억해 로그인 화면으로 보내요.
  setUnauthorizedHandler(() => {
    const here = router.state.location
    if (here.pathname === "/login") return
    void router.navigate({ to: "/login", search: { next: here.href } })
  })
  return router
}

declare module "@tanstack/react-router" {
  interface Register {
    router: ReturnType<typeof createAppRouter>
  }
}
