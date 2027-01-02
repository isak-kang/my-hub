import { useNavigate, useRouter } from "@tanstack/react-router"
import { useEffect, useState, type FormEvent } from "react"
import { toast } from "sonner"

import { isApiError, type Schemas } from "@/api/client"
import { FormAlert, FormField } from "@/components/form-field"
import { BottomCta, TopBar } from "@/components/layout"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { toFieldErrors, type FieldErrors } from "@/lib/field-errors"
import { formatAmountInput, parseAmountInput } from "@/lib/format"
import { clearDraft, loadDraft, saveDraft, STORAGE_KEYS } from "@/lib/storage"
import { useLeaveGuard } from "@/lib/use-leave-guard"

import {
  createSubscription,
  deleteSubscription,
  restoreSubscription,
  updateSubscription,
  pauseSubscription,
  resumeSubscription,
  type Subscription,
} from "./api"
import { ChoiceGroup } from "./choice-group"

type Values = {
  name: string
  amount: string
  category_id: string
  cycle: Subscription["cycle"]
  billing_month: string
  billing_day: string
}
type Field = "name" | "amount" | "category" | "billing_month" | "billing_day"

const FIELDS_BY_CODE: Record<string, Field[]> = {
  LEDGER_002: ["amount"],
  LEDGER_003: ["amount"],
  LEDGER_004: ["category"],
  LEDGER_013: ["name"],
  LEDGER_014: ["name"],
  LEDGER_015: ["billing_day"],
  LEDGER_016: ["billing_month"],
}

export type SubscriptionFormData =
  | { mode: "new"; defaults: Schemas["SubscriptionDefaultsResponse"] }
  | { mode: "edit"; form: Schemas["SubscriptionFormResponse"] }

function initialValues(data: SubscriptionFormData): Values {
  if (data.mode === "new") {
    const { cycle, billing_month, billing_day } = data.defaults
    return {
      name: "",
      amount: "",
      category_id: "",
      cycle,
      billing_month: String(billing_month),
      billing_day: String(billing_day),
    }
  }
  const { name, amount, category_id, cycle, billing_month, billing_day } =
    data.form.subscription
  return {
    name,
    amount: formatAmountInput(String(amount)),
    category_id,
    cycle,
    billing_month: billing_month ? String(billing_month) : "",
    billing_day: String(billing_day),
  }
}

const digitsOnly = (text: string) => text.replace(/\D/g, "").slice(0, 2)

/** SCR-12. 다음 납부일은 BE가 정해요. 만들기는 API-51, 고치기는 API-53의 값으로 그려요. */
export function SubscriptionFormPage(data: SubscriptionFormData) {
  const navigate = useNavigate()
  const router = useRouter()
  const existing = data.mode === "edit" ? data.form.subscription : undefined
  const categories = (data.mode === "new" ? data.defaults : data.form)
    .categories
  const draftId = existing?.id ?? "new"
  const [initial] = useState(() => initialValues(data))
  const [values, setValues] = useState<Values>(
    () => loadDraft<Values>(STORAGE_KEYS.subscriptionDraft, draftId) ?? initial
  )
  const [errors, setErrors] = useState<FieldErrors<Field>>({})
  const [saving, setSaving] = useState(false)
  const dirty = JSON.stringify(values) !== JSON.stringify(initial)
  const allowLeave = useLeaveGuard(dirty, () =>
    clearDraft(STORAGE_KEYS.subscriptionDraft)
  )

  useEffect(() => {
    if (dirty) saveDraft(STORAGE_KEYS.subscriptionDraft, draftId, values)
  }, [dirty, draftId, values])

  const set = <K extends keyof Values>(key: K, value: Values[K]) =>
    setValues((v) => ({ ...v, [key]: value }))

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    const missing: FieldErrors<Field> = {}
    if (!values.name.trim()) missing.name = "이름을 입력해 주세요"
    if (!values.amount) missing.amount = "금액을 입력해 주세요"
    if (!values.category_id) missing.category = "분류를 골라 주세요"
    if (!values.billing_day) missing.billing_day = "납부일을 입력해 주세요"
    if (values.cycle === "yearly" && !values.billing_month)
      missing.billing_month = "납부하는 달을 입력해 주세요"
    setErrors(missing)
    if (Object.keys(missing).length > 0) return
    setSaving(true)
    const body = {
      name: values.name,
      amount: parseAmountInput(values.amount),
      category_id: values.category_id,
      cycle: values.cycle,
      billing_month:
        values.cycle === "yearly" ? Number(values.billing_month) : null,
      billing_day: Number(values.billing_day),
    }
    try {
      await (existing
        ? updateSubscription(existing.id, body)
        : createSubscription(body))
      clearDraft(STORAGE_KEYS.subscriptionDraft)
      allowLeave()
      toast.success("정기 결제를 저장했어요")
      await navigate({ to: "/ledger/subscriptions" })
    } catch (error) {
      if (isApiError(error, "LEDGER_012")) {
        clearDraft(STORAGE_KEYS.subscriptionDraft)
        allowLeave()
        toast.error(error.message)
        await navigate({ to: "/ledger/subscriptions" })
        return
      }
      setErrors(toFieldErrors(error, FIELDS_BY_CODE))
    } finally {
      setSaving(false)
    }
  }

  const remove = async () => {
    if (!existing) return
    const { id } = existing
    try {
      await deleteSubscription(id)
    } catch (error) {
      toast.error(
        isApiError(error)
          ? error.message
          : "지우지 못했어요. 다시 시도해 주세요."
      )
      return
    }
    clearDraft(STORAGE_KEYS.subscriptionDraft)
    allowLeave()
    toast.success("정기 결제를 지웠어요", {
      action: {
        label: "되돌리기",
        onClick: () =>
          void restoreSubscription(id).then(
            () => router.invalidate(),
            (error: unknown) =>
              toast.error(
                isApiError(error) ? error.message : "되돌리지 못했어요."
              )
          ),
      },
    })
    await navigate({ to: "/ledger/subscriptions" })
  }

  const togglePause = async () => {
    if (!existing) return
    try {
      if (existing.is_paused) {
        await resumeSubscription(existing.id)
        toast.success("정기 결제를 다시 시작했어요")
      } else {
        await pauseSubscription(existing.id)
        toast.success("정기 결제를 멈췄어요")
      }
      await router.invalidate()
    } catch (error) {
      toast.error(
        isApiError(error)
          ? error.message
          : "바꾸지 못했어요. 다시 시도해 주세요."
      )
    }
  }

  return (
    <form
      onSubmit={(e) => void submit(e)}
      noValidate
      className="flex flex-1 flex-col"
    >
      <TopBar />
      <h1 className="px-6 pt-2 pb-6 text-[1.625rem] font-bold tracking-tight">
        {existing ? "정기 결제 고치기" : "새 정기 결제"}
      </h1>
      <FormAlert>{errors.form}</FormAlert>
      {existing?.is_paused && (
        <p className="mx-6 mb-6 rounded-2xl bg-muted px-4 py-3 text-sm">
          멈춘 정기 결제예요. 다시 시작할 때까지 기록하지 않아요.
        </p>
      )}
      <div className="space-y-6 px-6 pb-6">
        <FormField label="이름" error={errors.name}>
          <Input
            value={values.name}
            onChange={(e) => set("name", e.target.value)}
            placeholder="예: 음악 구독"
          />
        </FormField>
        <FormField label="금액 (원)" error={errors.amount}>
          <Input
            inputMode="numeric"
            autoComplete="off"
            value={values.amount}
            onChange={(e) => set("amount", formatAmountInput(e.target.value))}
            placeholder="0"
            className="text-xl font-bold tabular-nums"
          />
        </FormField>
        <ChoiceGroup
          label="분류"
          options={categories.map(({ id, name }) => ({
            value: id,
            label: name,
          }))}
          value={values.category_id}
          onChange={(id) => set("category_id", id)}
          error={errors.category}
        />
        <ChoiceGroup
          label="주기"
          columns={2}
          options={[
            { value: "monthly", label: "매월" },
            { value: "yearly", label: "매년" },
          ]}
          value={values.cycle}
          onChange={(cycle) => set("cycle", cycle)}
        />
        <div className="space-y-2">
          <div className="grid grid-cols-2 gap-3">
            {values.cycle === "yearly" && (
              <FormField label="납부 월" error={errors.billing_month}>
                <Input
                  inputMode="numeric"
                  value={values.billing_month}
                  onChange={(e) =>
                    set("billing_month", digitsOnly(e.target.value))
                  }
                />
              </FormField>
            )}
            <FormField label="납부일" error={errors.billing_day}>
              <Input
                inputMode="numeric"
                value={values.billing_day}
                onChange={(e) => set("billing_day", digitsOnly(e.target.value))}
              />
            </FormField>
          </div>
          <p className="text-sm text-muted-foreground">
            그달에 없는 날이면 마지막 날에 기록해요. 오늘이 납부일이면 바로
            기록해요.
          </p>
        </div>
        {existing && (
          <div className="flex flex-col items-start">
            <Button
              type="button"
              variant="link"
              className="px-0"
              onClick={() => void togglePause()}
            >
              {existing.is_paused ? "다시 시작하기" : "잠시 멈추기"}
            </Button>
            <Button
              type="button"
              variant="link"
              className="px-0 text-destructive"
              onClick={() => void remove()}
            >
              정기 결제 지우기
            </Button>
          </div>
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
