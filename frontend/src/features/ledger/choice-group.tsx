import { cn } from "@/lib/utils"

/** 여러 개 중 하나를 고르는 버튼 묶음(지출/수입, 분류, 주기) */
export function ChoiceGroup<T extends string>({
  label,
  options,
  value,
  onChange,
  error,
  columns = 3,
}: {
  label: string
  options: { value: T; label: string }[]
  value: T | ""
  onChange: (value: T) => void
  error?: string
  columns?: 2 | 3
}) {
  return (
    <fieldset className="min-w-0 space-y-2">
      <legend className="text-sm font-medium text-muted-foreground">
        {label}
      </legend>
      <div
        className={cn(
          "grid gap-2",
          columns === 2 ? "grid-cols-2" : "grid-cols-3"
        )}
      >
        {options.map((option) => (
          <button
            key={option.value}
            type="button"
            aria-pressed={value === option.value}
            onClick={() => onChange(option.value)}
            className={cn(
              "min-h-11 rounded-xl bg-muted px-2 py-2 text-[0.95rem] leading-tight font-semibold break-all outline-none focus-visible:ring-3 focus-visible:ring-ring/50",
              value === option.value && "bg-primary text-primary-foreground"
            )}
          >
            {option.label}
          </button>
        ))}
      </div>
      {error && (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      )}
    </fieldset>
  )
}
