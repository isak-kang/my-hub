import { useNavigate, useRouter } from "@tanstack/react-router"
import { useEffect, useState, type FormEvent } from "react"
import { toast } from "sonner"

import { isApiError, type Schemas } from "@/api/client"
import { FormAlert, FormField, Textarea } from "@/components/form-field"
import { BottomCta, TopBar } from "@/components/layout"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { toFieldErrors, type FieldErrors } from "@/lib/field-errors"
import { clearDraft, loadDraft, saveDraft, STORAGE_KEYS } from "@/lib/storage"
import { useLeaveGuard } from "@/lib/use-leave-guard"
import { cn } from "@/lib/utils"

import { createTodo, deleteTodo, restoreTodo, updateTodo } from "./api"

type Preset = Schemas["TodoUpdateRequest"]["due_preset"]
type Values = {
  title: string
  /** 고른 선택지. 마감일 칸을 건드리지 않았으면 undefined(고치기에서는 "keep"으로 보내요). */
  preset?: Preset
  due_date: string
  memo: string
}
type Field = "title" | "due" | "memo"

const FIELDS_BY_CODE: Record<string, Field[]> = {
  SCHEDULE_002: ["title"],
  SCHEDULE_003: ["title"],
  SCHEDULE_006: ["memo"],
  SCHEDULE_008: ["due"],
}

export type TodoFormData =
  | { mode: "new"; options: Schemas["DueOptionResponse"][] }
  | {
      mode: "edit"
      todo: Schemas["TodoDetail"]
      options: Schemas["DueOptionResponse"][]
    }

/**
 * SCR-06. 마감일 선택지와 설명은 BE가 줘요(만들기 API-28, 고치기 API-22).
 * "오늘", "내일"이 며칠인지는 FE가 계산하지 않고, 고른 선택지를 그대로 보내요.
 */
export function TodoFormPage(data: TodoFormData) {
  const navigate = useNavigate()
  const router = useRouter()
  const draftId = data.mode === "new" ? "new" : data.todo.id
  const [initial] = useState<Values>(() =>
    data.mode === "new"
      ? { title: "", preset: undefined, due_date: "", memo: "" }
      : {
          title: data.todo.title,
          preset: undefined,
          due_date: data.todo.due_date ?? "",
          memo: data.todo.memo ?? "",
        }
  )
  const [values, setValues] = useState<Values>(
    () => loadDraft<Values>(STORAGE_KEYS.todoDraft, draftId) ?? initial
  )
  const [errors, setErrors] = useState<FieldErrors<Field>>({})
  const [saving, setSaving] = useState(false)
  const dirty = JSON.stringify(values) !== JSON.stringify(initial)
  const allowLeave = useLeaveGuard(dirty, () =>
    clearDraft(STORAGE_KEYS.todoDraft)
  )

  useEffect(() => {
    if (dirty) saveDraft(STORAGE_KEYS.todoDraft, draftId, values)
  }, [dirty, draftId, values])

  const set = <K extends keyof Values>(key: K, value: Values[K]) =>
    setValues((v) => ({ ...v, [key]: value }))
  // 화면에 골라 둘 칸: 사용자가 고른 것, 아니면 BE가 정한 처음 칸(고치기) 또는 "없음"(만들기).
  const shownPreset: Preset =
    values.preset ?? (data.mode === "edit" ? data.todo.due_preset : "none")
  const shownOption = data.options.find(
    (option) => option.preset === shownPreset
  )

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    if (!values.title.trim()) {
      setErrors({ title: "제목을 입력해 주세요" })
      return
    }
    setErrors({})
    setSaving(true)
    const preset = values.preset ?? (data.mode === "edit" ? "keep" : "none")
    const body = {
      title: values.title,
      due_preset: preset,
      due_date: preset === "date" ? values.due_date || null : null,
      memo: values.memo || null,
    }
    try {
      if (data.mode === "new") await createTodo(body)
      else await updateTodo(data.todo.id, body)
      clearDraft(STORAGE_KEYS.todoDraft)
      allowLeave()
      toast.success("할 일을 저장했어요")
      await navigate({ to: "/todos" })
    } catch (error) {
      if (isApiError(error, "SCHEDULE_007")) {
        allowLeave()
        toast.error(error.message)
        await navigate({ to: "/todos" })
        return
      }
      setErrors(toFieldErrors(error, FIELDS_BY_CODE))
    } finally {
      setSaving(false)
    }
  }

  const remove = async () => {
    if (data.mode !== "edit") return
    const { id } = data.todo
    try {
      await deleteTodo(id)
    } catch (error) {
      toast.error(
        isApiError(error)
          ? error.message
          : "지우지 못했어요. 다시 시도해 주세요."
      )
      return
    }
    clearDraft(STORAGE_KEYS.todoDraft)
    allowLeave()
    toast.success("할 일을 지웠어요", {
      action: {
        label: "되돌리기",
        onClick: () =>
          void restoreTodo(id).then(
            () => router.invalidate(),
            (error: unknown) =>
              toast.error(
                isApiError(error) ? error.message : "되돌리지 못했어요."
              )
          ),
      },
    })
    await navigate({ to: "/todos" })
  }

  return (
    <form
      onSubmit={(e) => void submit(e)}
      noValidate
      className="flex flex-1 flex-col"
    >
      <TopBar />
      <h1 className="px-6 pt-2 pb-6 text-[1.625rem] font-bold tracking-tight">
        {data.mode === "new" ? "새 할 일" : "할 일 고치기"}
      </h1>
      <FormAlert>{errors.form}</FormAlert>
      <div className="space-y-6 px-6 pb-6">
        <FormField label="제목" error={errors.title}>
          <Input
            value={values.title}
            onChange={(e) => set("title", e.target.value)}
            placeholder="예: 여권 사진 찍기"
          />
        </FormField>

        <fieldset className="space-y-2">
          <legend className="text-sm font-medium text-muted-foreground">
            마감일
          </legend>
          <div className="grid grid-cols-2 gap-2">
            {data.options.map((option) => (
              <button
                key={option.preset}
                type="button"
                aria-pressed={shownPreset === option.preset}
                onClick={() => set("preset", option.preset)}
                className={cn(
                  "min-h-11 rounded-xl bg-muted px-3 text-[0.95rem] font-semibold outline-none focus-visible:ring-3 focus-visible:ring-ring/50",
                  shownPreset === option.preset &&
                    "bg-primary text-primary-foreground"
                )}
              >
                {option.label}
              </button>
            ))}
          </div>
          {shownOption && (
            <p className="text-sm text-muted-foreground">
              {shownOption.description}
            </p>
          )}
          {shownPreset === "date" && (
            <FormField label="날짜" error={errors.due} className="pt-2">
              <Input
                type="date"
                value={values.due_date}
                onChange={(e) =>
                  setValues((v) => ({
                    ...v,
                    preset: "date",
                    due_date: e.target.value,
                  }))
                }
              />
            </FormField>
          )}
          {errors.due && shownPreset !== "date" && (
            <p className="text-sm text-destructive">{errors.due}</p>
          )}
        </fieldset>

        <FormField label="메모 (선택)" error={errors.memo}>
          <Textarea
            value={values.memo}
            onChange={(e) => set("memo", e.target.value)}
          />
        </FormField>
        {data.mode === "edit" && (
          <Button
            type="button"
            variant="link"
            className="px-0 text-destructive"
            onClick={() => void remove()}
          >
            할 일 지우기
          </Button>
        )}
      </div>
      <BottomCta>
        <Button type="submit" size="lg" disabled={saving}>
          저장하기
        </Button>
      </BottomCta>
    </form>
  )
}
