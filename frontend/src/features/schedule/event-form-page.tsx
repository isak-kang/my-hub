import { useNavigate, useRouter } from "@tanstack/react-router"
import { useEffect, useState, type FormEvent } from "react"
import { toast } from "sonner"

import { isApiError, type Schemas } from "@/api/client"
import { FormAlert, FormField, Textarea } from "@/components/form-field"
import { BottomCta, TopBar } from "@/components/layout"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Switch } from "@/components/ui/switch"
import { toFieldErrors, type FieldErrors } from "@/lib/field-errors"
import { clearDraft, loadDraft, saveDraft, STORAGE_KEYS } from "@/lib/storage"
import { useLeaveGuard } from "@/lib/use-leave-guard"

import { createEvent, deleteEvent, restoreEvent, updateEvent } from "./api"

type Values = {
  title: string
  date: string
  all_day: boolean
  start_time: string
  end_time: string
  memo: string
}
// 시간 입력칸은 24:00을 고를 수 없어서, 자정까지인 일정은 따로 켜요.
const MIDNIGHT = "24:00"

type Field = "title" | "start_time" | "end_time" | "memo"

const FIELDS_BY_CODE: Record<string, Field[]> = {
  SCHEDULE_002: ["title"],
  SCHEDULE_003: ["title"],
  SCHEDULE_004: ["start_time", "end_time"],
  SCHEDULE_005: ["end_time"],
  SCHEDULE_006: ["memo"],
}

export type EventFormData =
  | { mode: "new"; defaults: Schemas["EventDefaultsResponse"] }
  | { mode: "edit"; event: Schemas["EventDetail"] }

function initialValues(data: EventFormData): Values {
  const source =
    data.mode === "new"
      ? { ...data.defaults, title: "", memo: null }
      : data.event
  return {
    title: source.title,
    date: source.date,
    all_day: source.all_day,
    start_time: source.start_time ?? "",
    end_time: source.end_time ?? "",
    memo: source.memo ?? "",
  }
}

/** SCR-04. 만들기는 API-17의 기본값, 고치기는 API-13의 값으로 채워요. */
export function EventFormPage(data: EventFormData) {
  const navigate = useNavigate()
  const router = useRouter()
  const draftId = data.mode === "new" ? "new" : data.event.id
  const [initial] = useState(() => initialValues(data))
  const [values, setValues] = useState<Values>(
    () => loadDraft<Values>(STORAGE_KEYS.eventDraft, draftId) ?? initial
  )
  const [errors, setErrors] = useState<FieldErrors<Field>>({})
  const [saving, setSaving] = useState(false)
  const dirty = JSON.stringify(values) !== JSON.stringify(initial)
  const allowLeave = useLeaveGuard(dirty, () =>
    clearDraft(STORAGE_KEYS.eventDraft)
  )

  useEffect(() => {
    if (dirty) saveDraft(STORAGE_KEYS.eventDraft, draftId, values)
  }, [dirty, draftId, values])

  const set = <K extends keyof Values>(key: K, value: Values[K]) =>
    setValues((v) => ({ ...v, [key]: value }))

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    if (!values.title.trim()) {
      setErrors({ title: "제목을 입력해 주세요" })
      return
    }
    setErrors({})
    setSaving(true)
    const body = {
      title: values.title,
      date: values.date,
      all_day: values.all_day,
      start_time: values.all_day ? null : values.start_time || null,
      end_time: values.all_day ? null : values.end_time || null,
      memo: values.memo || null,
    }
    try {
      const saved =
        data.mode === "new"
          ? await createEvent(body)
          : await updateEvent(data.event.id, body)
      clearDraft(STORAGE_KEYS.eventDraft)
      allowLeave()
      toast.success("일정을 저장했어요")
      await navigate({ to: "/schedule", search: { date: saved.date } })
    } catch (error) {
      if (isApiError(error, "SCHEDULE_001")) {
        allowLeave()
        toast.error(error.message)
        await navigate({ to: "/schedule" })
        return
      }
      setErrors(toFieldErrors(error, FIELDS_BY_CODE))
    } finally {
      setSaving(false)
    }
  }

  const remove = async () => {
    if (data.mode !== "edit") return
    const { id, date } = data.event
    try {
      await deleteEvent(id)
    } catch (error) {
      toast.error(
        isApiError(error)
          ? error.message
          : "지우지 못했어요. 다시 시도해 주세요."
      )
      return
    }
    clearDraft(STORAGE_KEYS.eventDraft)
    allowLeave()
    toast.success("일정을 지웠어요", {
      action: {
        label: "되돌리기",
        onClick: () =>
          void restoreEvent(id).then(
            () => router.invalidate(),
            (error: unknown) =>
              toast.error(
                isApiError(error) ? error.message : "되돌리지 못했어요."
              )
          ),
      },
    })
    await navigate({ to: "/schedule", search: { date } })
  }

  return (
    <form
      onSubmit={(e) => void submit(e)}
      noValidate
      className="flex flex-1 flex-col"
    >
      <TopBar />
      <h1 className="px-6 pt-2 pb-6 text-[1.625rem] font-bold tracking-tight">
        {data.mode === "new" ? "새 일정" : "일정 고치기"}
      </h1>
      <FormAlert>{errors.form}</FormAlert>
      <div className="space-y-6 px-6 pb-6">
        <FormField label="제목" error={errors.title}>
          <Input
            value={values.title}
            onChange={(e) => set("title", e.target.value)}
            placeholder="예: 치과 정기검진"
          />
        </FormField>
        <FormField label="날짜">
          <Input
            type="date"
            value={values.date}
            onChange={(e) => set("date", e.target.value)}
            required
          />
        </FormField>
        <div className="flex min-h-11 items-center justify-between">
          <Label htmlFor="all-day" className="text-[1.0625rem] font-semibold">
            종일
          </Label>
          <Switch
            id="all-day"
            checked={values.all_day}
            onCheckedChange={(checked) => set("all_day", checked)}
          />
        </div>
        {!values.all_day && (
          <div className="grid grid-cols-2 gap-3">
            <FormField label="시작 시간" error={errors.start_time}>
              <Input
                type="time"
                value={values.start_time}
                onChange={(e) => set("start_time", e.target.value)}
              />
            </FormField>
            <FormField label="끝 시간" error={errors.end_time}>
              {values.end_time === MIDNIGHT ? (
                <Input value="24:00" readOnly />
              ) : (
                <Input
                  type="time"
                  value={values.end_time}
                  onChange={(e) => set("end_time", e.target.value)}
                />
              )}
            </FormField>
            <div className="col-span-2 flex min-h-11 items-center justify-between">
              <Label htmlFor="until-midnight" className="text-muted-foreground">
                자정까지
              </Label>
              <Switch
                id="until-midnight"
                checked={values.end_time === MIDNIGHT}
                onCheckedChange={(checked) =>
                  set("end_time", checked ? MIDNIGHT : "")
                }
              />
            </div>
          </div>
        )}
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
            일정 지우기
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
