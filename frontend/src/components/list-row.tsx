import type { ReactNode } from "react"

type ListRowProps = {
  icon?: ReactNode
  title: ReactNode
  description?: ReactNode
  trailing?: ReactNode
  onClick?: () => void
}

/** 목록 한 줄. onClick을 주면 누를 수 있는 버튼이 돼요. */
export function ListRow({
  icon,
  title,
  description,
  trailing,
  onClick,
}: ListRowProps) {
  const content = (
    <>
      {icon}
      <span className="min-w-0 flex-1">
        <span className="block truncate text-[1.0625rem] font-semibold">
          {title}
        </span>
        {description && (
          <span className="block truncate text-sm text-muted-foreground">
            {description}
          </span>
        )}
      </span>
      {trailing && <span className="shrink-0">{trailing}</span>}
    </>
  )
  const className =
    "flex min-h-16 w-full items-center gap-4 px-6 py-2.5 text-left"

  if (!onClick) {
    return <div className={className}>{content}</div>
  }

  return (
    <button
      type="button"
      onClick={onClick}
      className={`${className} transition-colors outline-none hover:bg-muted/60 focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:ring-inset active:bg-muted`}
    >
      {content}
    </button>
  )
}
