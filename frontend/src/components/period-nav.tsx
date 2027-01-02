import { ChevronLeftIcon, ChevronRightIcon } from "lucide-react"

import { Button } from "@/components/ui/button"

/** ◀ 기간 ▶. 앞뒤가 언제인지는 BE가 줘요. */
export function PeriodNav({
  title,
  onPrev,
  onNext,
}: {
  title: string
  onPrev: () => void
  onNext: () => void
}) {
  return (
    <div className="mt-4 flex items-center gap-1">
      <Button variant="ghost" size="icon" aria-label="이전" onClick={onPrev}>
        <ChevronLeftIcon className="size-6" />
      </Button>
      <h1 className="flex-1 text-center text-xl font-bold">{title}</h1>
      <Button variant="ghost" size="icon" aria-label="다음" onClick={onNext}>
        <ChevronRightIcon className="size-6" />
      </Button>
    </div>
  )
}
