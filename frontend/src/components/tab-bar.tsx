import { Link } from "@tanstack/react-router"
import {
  CalendarDaysIcon,
  CircleCheckIcon,
  HouseIcon,
  UserRoundIcon,
  WalletIcon,
} from "lucide-react"

const TABS = [
  { to: "/", label: "홈", icon: HouseIcon },
  { to: "/schedule", label: "일정", icon: CalendarDaysIcon },
  { to: "/todos", label: "할 일", icon: CircleCheckIcon },
  { to: "/ledger", label: "가계부", icon: WalletIcon },
  { to: "/me", label: "내 정보", icon: UserRoundIcon },
] as const

/** 화면 아래의 탭 바. 만들기·고치기 화면에는 두지 않아요. */
export function TabBar() {
  return (
    <nav
      aria-label="주요 화면"
      className="sticky bottom-0 z-10 mt-auto grid grid-cols-5 border-t bg-background pb-[env(safe-area-inset-bottom)]"
    >
      {TABS.map(({ to, label, icon: Icon }) => (
        <Link
          key={to}
          to={to}
          activeOptions={{ exact: to === "/", includeSearch: false }}
          className="flex min-h-14 flex-col items-center justify-center gap-0.5 text-xs text-muted-foreground outline-none focus-visible:ring-3 focus-visible:ring-ring/50 data-[status=active]:font-semibold data-[status=active]:text-foreground"
        >
          <Icon className="size-6" aria-hidden />
          {label}
        </Link>
      ))}
    </nav>
  )
}
