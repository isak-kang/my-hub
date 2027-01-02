import { useId, type ReactElement, type ReactNode } from "react"
import { cloneElement } from "react"

import { Label } from "@/components/ui/label"
import { cn } from "@/lib/utils"

type FieldControlProps = {
  id?: string
  "aria-invalid"?: boolean
  "aria-describedby"?: string
}

/** 이름표 + 입력칸 + 입력칸 바로 아래의 에러 문장 */
export function FormField({
  label,
  error,
  children,
  className,
}: {
  label: ReactNode
  error?: string
  children: ReactElement<FieldControlProps>
  className?: string
}) {
  const id = useId()
  const errorId = `${id}-error`
  return (
    <div className={cn("space-y-2", className)}>
      <Label htmlFor={id} className="text-sm text-muted-foreground">
        {label}
      </Label>
      {cloneElement(children, {
        id,
        "aria-invalid": error ? true : undefined,
        "aria-describedby": error ? errorId : undefined,
      })}
      {error && (
        <p id={errorId} className="text-sm text-destructive">
          {error}
        </p>
      )}
    </div>
  )
}

export function Textarea({
  className,
  ...props
}: React.ComponentProps<"textarea">) {
  return (
    <textarea
      className={cn(
        "min-h-28 w-full rounded-lg border border-transparent bg-muted px-4 py-3 text-base outline-none placeholder:text-muted-foreground focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 aria-invalid:border-destructive aria-invalid:ring-3 aria-invalid:ring-destructive/20",
        className
      )}
      {...props}
    />
  )
}

/** 화면 위쪽에 보여 주는 안내 상자(입력칸에 붙일 수 없는 에러) */
export function FormAlert({ children }: { children?: ReactNode }) {
  if (!children) return null
  return (
    <div
      role="alert"
      className="mx-6 mb-4 rounded-2xl bg-destructive/10 px-4 py-3 text-sm text-destructive"
    >
      {children}
    </div>
  )
}
