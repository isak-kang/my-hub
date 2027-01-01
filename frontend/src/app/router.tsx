import {
  createRootRoute,
  createRoute,
  createRouter,
  Outlet,
  type RouterHistory,
} from "@tanstack/react-router"

import { ErrorState, NotFoundState } from "@/components/states"
import { getExpense, getExpenses } from "@/features/expenses/api"
import { ExpenseDonePage } from "@/features/expenses/expense-done-page"
import {
  ExpenseListPage,
  ExpenseListSkeleton,
} from "@/features/expenses/expense-list-page"
import { ExpenseNewPage } from "@/features/expenses/expense-new-page"
import { PreviewPage } from "@/features/preview/preview-page"

const rootRoute = createRootRoute({
  component: () => (
    <div className="mx-auto flex min-h-dvh w-full max-w-[480px] flex-col bg-background">
      <Outlet />
    </div>
  ),
})

const listRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/",
  loader: () => getExpenses(),
  pendingComponent: ExpenseListSkeleton,
  component: ExpenseListPage,
})

const newRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/new",
  // 금액을 주소에 담아서, 뒤로 가기나 새로고침을 해도 입력이 남아요.
  validateSearch: (search): { amount?: number } => {
    const amount = Number(search.amount)
    return Number.isSafeInteger(amount) && amount > 0 ? { amount } : {}
  },
  component: ExpenseNewPage,
})

const doneRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/done/$expenseId",
  loader: ({ params }) => getExpense(params.expenseId),
  component: ExpenseDonePage,
})

const previewRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/preview",
  component: PreviewPage,
})

const routeTree = rootRoute.addChildren([
  listRoute,
  newRoute,
  doneRoute,
  previewRoute,
])

export function createAppRouter(history?: RouterHistory) {
  return createRouter({
    routeTree,
    history,
    defaultPendingMs: 100,
    defaultPendingMinMs: 300,
    defaultErrorComponent: ErrorState,
    defaultNotFoundComponent: NotFoundState,
    scrollRestoration: true,
  })
}

declare module "@tanstack/react-router" {
  interface Register {
    router: ReturnType<typeof createAppRouter>
  }
}
