import { useState, type FormEvent } from "react"
import { getRouteApi } from "@tanstack/react-router"
import { ChevronDownIcon } from "lucide-react"
import { toast } from "sonner"

import { BottomCta, PageTitle, TopBar } from "@/components/layout"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { formatWon } from "@/lib/format"

import { addExpense } from "./api"
import { categories } from "./category"
import { openCategorySheet } from "./sheets"
import type { CategoryId } from "./types"

const route = getRouteApi("/new")
const MAX_AMOUNT_DIGITS = 9

/** 한 화면에 한 가지씩 물어요. 금액을 먼저, 그다음에 쓴 곳을 물어요. */
export function ExpenseNewPage() {
  const { amount } = route.useSearch()

  return (
    <>
      <TopBar />
      {amount === undefined ? <AmountStep /> : <DetailStep amount={amount} />}
    </>
  )
}

function AmountStep() {
  const navigate = route.useNavigate()
  const [digits, setDigits] = useState("")
  const amount = Number(digits)

  const goNext = (event: FormEvent) => {
    event.preventDefault()
    if (amount > 0) void navigate({ search: { amount } })
  }

  return (
    <form onSubmit={goNext} className="flex flex-1 flex-col">
      <PageTitle>얼마를 썼나요?</PageTitle>
      <label className="mx-6 flex items-baseline gap-1 border-b-2 border-input pb-2 text-[2.125rem] font-bold focus-within:border-primary">
        <input
          autoFocus
          aria-label="쓴 금액"
          inputMode="numeric"
          autoComplete="off"
          placeholder="0"
          value={digits && amount.toLocaleString("ko-KR")}
          onChange={(event) =>
            setDigits(
              event.target.value
                .replace(/\D/g, "")
                .replace(/^0+/, "")
                .slice(0, MAX_AMOUNT_DIGITS)
            )
          }
          className="field-sizing-content max-w-full min-w-[1ch] bg-transparent tabular-nums outline-none placeholder:text-muted-foreground/60"
        />
        <span>원</span>
      </label>
      <BottomCta>
        <Button size="lg" type="submit" disabled={amount === 0}>
          다음
        </Button>
      </BottomCta>
    </form>
  )
}

function DetailStep({ amount }: { amount: number }) {
  const navigate = route.useNavigate()
  const [place, setPlace] = useState("")
  const [category, setCategory] = useState<CategoryId>()
  const [isSaving, setIsSaving] = useState(false)
  const canSave = place.trim() !== "" && category !== undefined && !isSaving

  const chooseCategory = async () => {
    const chosen = await openCategorySheet(category)
    if (chosen) setCategory(chosen)
  }

  const save = async (event: FormEvent) => {
    event.preventDefault()
    if (!canSave) return

    setIsSaving(true)
    try {
      const { id } = await addExpense({ place: place.trim(), amount, category })
      // 완료 화면에서 뒤로 가도 같은 내용을 또 저장하지 않게 기록을 바꿔치기해요.
      await navigate({
        to: "/done/$expenseId",
        params: { expenseId: id },
        replace: true,
      })
    } catch {
      toast.error("저장하지 못했어요. 잠시 후 다시 시도해 주세요.")
      setIsSaving(false)
    }
  }

  return (
    <form onSubmit={save} className="flex flex-1 flex-col">
      <PageTitle description={`${formatWon(amount)}을 적고 있어요.`}>
        어디에 썼나요?
      </PageTitle>
      <div className="space-y-6 px-6">
        <div className="space-y-2">
          <Label htmlFor="place">쓴 곳</Label>
          <Input
            id="place"
            autoFocus
            autoComplete="off"
            maxLength={30}
            placeholder="예: 동네 김밥집"
            value={place}
            onChange={(event) => setPlace(event.target.value)}
          />
        </div>
        <div className="space-y-2">
          <span id="category-label" className="block text-sm font-medium">
            분류
          </span>
          <button
            type="button"
            id="category"
            aria-haspopup="dialog"
            aria-labelledby="category-label category"
            onClick={() => void chooseCategory()}
            className="flex h-14 w-full items-center justify-between rounded-lg bg-muted px-4 text-[1.0625rem] outline-none focus-visible:ring-3 focus-visible:ring-ring/50"
          >
            <span className={category ? "" : "text-muted-foreground"}>
              {category ? categories[category].label : "골라 주세요"}
            </span>
            <ChevronDownIcon
              aria-hidden
              className="size-5 text-muted-foreground"
            />
          </button>
        </div>
      </div>
      <BottomCta>
        <Button size="lg" type="submit" disabled={!canSave}>
          {isSaving ? "저장하고 있어요" : "저장하기"}
        </Button>
      </BottomCta>
    </form>
  )
}
