import { CheckIcon } from "lucide-react"
import { overlay } from "overlay-kit"
import type { ReactNode } from "react"

import { ListRow } from "@/components/list-row"
import { Button } from "@/components/ui/button"
import {
  Drawer,
  DrawerContent,
  DrawerDescription,
  DrawerFooter,
  DrawerHeader,
  DrawerTitle,
} from "@/components/ui/drawer"
import { formatWon } from "@/lib/format"

import { categories, categoryIds, CategoryIcon } from "./category"
import type { CategoryId, Expense } from "./types"

type SheetProps = {
  isOpen: boolean
  onClose: () => void
  onExit: () => void
  title: string
  description: string
  children: ReactNode
}

function Sheet({
  isOpen,
  onClose,
  onExit,
  title,
  description,
  children,
}: SheetProps) {
  return (
    <Drawer
      open={isOpen}
      onOpenChange={(open) => !open && onClose()}
      onAnimationEnd={(open) => !open && onExit()}
    >
      <DrawerContent>
        <DrawerHeader>
          <DrawerTitle>{title}</DrawerTitle>
          <DrawerDescription>{description}</DrawerDescription>
        </DrawerHeader>
        {children}
      </DrawerContent>
    </Drawer>
  )
}

/** 분류를 고르면 그 값을, 그냥 닫으면 undefined를 돌려줘요. */
export function openCategorySheet(selected?: CategoryId) {
  return overlay.openAsync<CategoryId | undefined>(
    ({ isOpen, close, unmount }) => (
      <Sheet
        isOpen={isOpen}
        onClose={() => close(undefined)}
        onExit={unmount}
        title="어디에 쓴 돈인가요?"
        description="가장 가까운 분류를 골라 주세요."
      >
        <div className="overflow-y-auto pb-5">
          {categoryIds.map((id) => (
            <ListRow
              key={id}
              icon={<CategoryIcon id={id} />}
              title={categories[id].label}
              trailing={
                id === selected && (
                  <CheckIcon aria-label="선택됨" className="text-primary" />
                )
              }
              onClick={() => close(id)}
            />
          ))}
        </div>
      </Sheet>
    )
  )
}

/** 삭제하기를 누르면 true를 돌려줘요. */
export function openExpenseSheet(expense: Expense) {
  return overlay.openAsync<boolean>(({ isOpen, close, unmount }) => (
    <Sheet
      isOpen={isOpen}
      onClose={() => close(false)}
      onExit={unmount}
      title={expense.place}
      description={`${categories[expense.category].label} · ${formatWon(expense.amount)}`}
    >
      <DrawerFooter className="flex-row px-5 pb-5 *:flex-1">
        <Button size="lg" variant="secondary" onClick={() => close(false)}>
          닫기
        </Button>
        <Button size="lg" variant="destructive" onClick={() => close(true)}>
          삭제하기
        </Button>
      </DrawerFooter>
    </Sheet>
  ))
}
