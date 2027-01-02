import type { ReactNode } from "react"
import { useRouter } from "@tanstack/react-router"
import { ChevronLeftIcon } from "lucide-react"

import { Button } from "@/components/ui/button"

/** 화면 위쪽의 뒤로 가기 막대 */
export function TopBar() {
  const router = useRouter()

  const goBack = () => {
    if (router.history.canGoBack()) {
      router.history.back()
    } else {
      void router.navigate({ to: "/" })
    }
  }

  return (
    <header className="flex h-14 items-center px-2">
      <Button
        variant="ghost"
        size="icon"
        aria-label="뒤로 가기"
        onClick={goBack}
      >
        <ChevronLeftIcon className="size-6" />
      </Button>
    </header>
  )
}

/** 화면의 큰 제목. 사용자에게 말을 걸듯 한 문장으로 써요. */
export function PageTitle({
  children,
  description,
}: {
  children: ReactNode
  description?: ReactNode
}) {
  return (
    <div className="px-6 pt-4 pb-8">
      <h1 className="text-[1.625rem] leading-[1.35] font-bold tracking-tight">
        {children}
      </h1>
      {description && (
        <p className="mt-2 text-muted-foreground">{description}</p>
      )}
    </div>
  )
}

/** 화면 맨 아래에 붙는 가장 중요한 버튼 자리. 한 화면에 하나만 써요. */
export function BottomCta({ children }: { children: ReactNode }) {
  return (
    <div className="sticky bottom-0 mt-auto bg-background px-5 pt-3 pb-[max(20px,env(safe-area-inset-bottom))] *:w-full">
      {children}
    </div>
  )
}
