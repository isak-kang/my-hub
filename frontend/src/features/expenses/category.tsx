import {
  BusIcon,
  HouseIcon,
  ShoppingBagIcon,
  UtensilsIcon,
  type LucideIcon,
} from "lucide-react"

import type { CategoryId } from "./types"

type Category = { label: string; icon: LucideIcon; color: string }

export const categories: Record<CategoryId, Category> = {
  food: {
    label: "식비",
    icon: UtensilsIcon,
    color:
      "bg-orange-100 text-orange-600 dark:bg-orange-400/15 dark:text-orange-300",
  },
  transport: {
    label: "교통",
    icon: BusIcon,
    color: "bg-blue-100 text-blue-600 dark:bg-blue-400/15 dark:text-blue-300",
  },
  shopping: {
    label: "쇼핑",
    icon: ShoppingBagIcon,
    color: "bg-pink-100 text-pink-600 dark:bg-pink-400/15 dark:text-pink-300",
  },
  living: {
    label: "생활",
    icon: HouseIcon,
    color: "bg-teal-100 text-teal-700 dark:bg-teal-400/15 dark:text-teal-300",
  },
}

export const categoryIds = Object.keys(categories) as CategoryId[]

export function CategoryIcon({ id }: { id: CategoryId }) {
  const { icon: Icon, color } = categories[id]

  return (
    <span
      aria-hidden
      className={`flex size-11 shrink-0 items-center justify-center rounded-2xl ${color}`}
    >
      <Icon className="size-[22px]" />
    </span>
  )
}
