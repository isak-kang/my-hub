import { getRouteApi, Link } from "@tanstack/react-router"
import { CheckIcon } from "lucide-react"

import { BottomCta } from "@/components/layout"
import { Button } from "@/components/ui/button"
import { formatWon } from "@/lib/format"

import { categories } from "./category"

const route = getRouteApi("/done/$expenseId")

export function ExpenseDonePage() {
  const expense = route.useLoaderData()

  return (
    <>
      <main className="flex flex-1 flex-col items-center justify-center px-6 py-16 text-center">
        <div className="mb-6 flex size-20 animate-in items-center justify-center rounded-full bg-primary text-primary-foreground duration-300 zoom-in-50">
          <CheckIcon aria-hidden className="size-10" strokeWidth={3} />
        </div>
        <h1 className="text-[1.625rem] leading-[1.35] font-bold tracking-tight">
          {formatWon(expense.amount)}을
          <br />
          적어 뒀어요
        </h1>
        <p className="mt-3 max-w-full text-muted-foreground">
          {expense.place} · {categories[expense.category].label}
        </p>
      </main>
      <BottomCta>
        <Button size="lg" asChild>
          <Link to="/" replace>
            확인
          </Link>
        </Button>
      </BottomCta>
    </>
  )
}
