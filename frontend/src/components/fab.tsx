import { Link, type LinkProps } from "@tanstack/react-router"
import { PlusIcon } from "lucide-react"

/** 오른쪽 아래의 + 버튼(만들기). 탭 바 위에 떠 있어요. */
export function Fab({ label, ...link }: LinkProps & { label: string }) {
  return (
    <div className="pointer-events-none sticky bottom-20 z-10 flex justify-end px-5">
      <Link
        {...link}
        aria-label={label}
        className="pointer-events-auto flex size-14 items-center justify-center rounded-full bg-primary text-primary-foreground shadow-lg outline-none focus-visible:ring-3 focus-visible:ring-ring/50 active:scale-95"
      >
        <PlusIcon className="size-7" aria-hidden />
      </Link>
    </div>
  )
}
