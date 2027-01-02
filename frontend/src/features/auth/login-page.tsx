import { getRouteApi } from "@tanstack/react-router"

import { BottomCta } from "@/components/layout"
import { Button } from "@/components/ui/button"

import { googleLoginHref } from "./api"

const route = getRouteApi("/login")

/** SCR-01. 실패 문구는 BE가 준 그대로 보여 줘요(API-05). */
export function LoginPage() {
  const { next, errorMessage } = route.useLoaderData()

  return (
    <>
      <main className="flex flex-1 flex-col justify-center px-6 pb-16">
        <h1 className="text-[2.125rem] leading-tight font-bold tracking-tight">
          My Hub
        </h1>
        <p className="mt-2 text-lg text-muted-foreground">
          오늘 할 일과 돈 상황을 한 화면에서
        </p>
        {errorMessage && (
          <p
            role="alert"
            className="mt-8 rounded-2xl bg-destructive/10 px-4 py-3 text-destructive"
          >
            {errorMessage}
          </p>
        )}
      </main>
      <BottomCta>
        <Button size="lg" variant="outline" asChild>
          <a href={googleLoginHref(next)}>Google로 계속하기</a>
        </Button>
      </BottomCta>
    </>
  )
}
