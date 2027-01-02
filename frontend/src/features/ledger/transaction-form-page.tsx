import { useNavigate, useRouter } from "@tanstack/react-router"
import { useEffect, useState, type FormEvent } from "react"
import { toast } from "sonner"

import { isApiError, type Schemas } from "@/api/client"
import { FormAlert, FormField, Textarea } from "@/components/form-field"
import { BottomCta, TopBar } from "@/components/layout"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { toFieldErrors, type FieldErrors } from "@/lib/field-errors"
import { formatAmountInput, parseAmountInput } from "@/lib/format"
import { clearDraft, loadDraft, saveDraft, STORAGE_KEYS } from "@/lib/storage"
import { useLeaveGuard } from "@/lib/use-leave-guard"

import {
  createTransaction,
  deleteTransaction,
  restoreTransaction,
  updateTransaction,
  type Kind,
} from "./api"
import { ChoiceGroup } from "./choice-group"

type Values = {
  kind: Kind
  amount: string
  category_id: string
  date: string
  memo: string
}
type Field = "amount" | "category" | "date" | "memo"

const FIELDS_BY_CODE: Record<string, Field[]> = {
  LEDGER_002: ["amount"],
  LEDGER_003: ["amount"],
  LEDGER_004: ["category"],
  LEDGER_005: ["memo"],
  LEDGER_006: ["date"],
}

export type TransactionFormData =
  | { mode: "new"; defaults: Schemas["TransactionDefaultsResponse"] }
  | { mode: "edit"; form: Schemas["TransactionFormResponse"] }

function initialValues(data: TransactionFormData): Values {
  if (data.mode === "new") {
    const { kind, date } = data.defaults
    return { kind, date, amount: "", category_id: "", memo: "" }
  }
  const { kind, date, amount, category_id, memo } = data.form.transaction
  return {
    kind,
    date,
    amount: formatAmountInput(String(amount)),
    category_id,
    memo: memo ?? "",
  }
}

const monthOf = (isoDate: string) => isoDate.slice(0, 7)

/** SCR-09. 만들기는 API-32, 고치기는 API-34의 값과 분류로 그려요. */
export function TransactionFormPage(data: TransactionFormData) {
  const navigate = useNavigate()
  const router = useRouter()
  const existing = data.mode === "edit" ? data.form.transaction : undefined
  const categories = (data.mode === "new" ? data.defaults : data.form)
    .categories
  const draftId = existing?.id ?? "new"
  const [initial] = useState(() => initialValues(data))
  const [values, setValues] = useState<Values>(
    () => loadDraft<Values>(STORAGE_KEYS.transactionDraft, draftId) ?? initial
  )
  const [errors, setErrors] = useState<FieldErrors<Field>>({})
  const [saving, setSaving] = useState(false)
  const dirty = JSON.stringify(values) !== JSON.stringify(initial)
  const allowLeave = useLeaveGuard(dirty, () =>
    clearDraft(STORAGE_KEYS.transactionDraft)
  )

  useEffect(() => {
    if (dirty) saveDraft(STORAGE_KEYS.transactionDraft, draftId, values)
  }, [dirty, draftId, values])

  const set = <K extends keyof Values>(key: K, value: Values[K]) =>
    setValues((v) => ({ ...v, [key]: value }))

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    const missing: FieldErrors<Field> = {}
    if (!values.amount) missing.amount = "금액을 입력해 주세요"
    if (!values.category_id) missing.category = "분류를 골라 주세요"
    if (!values.date) missing.date = "날짜를 골라 주세요"
    setErrors(missing)
    if (Object.keys(missing).length > 0) return
    setSaving(true)
    const body = {
      kind: values.kind,
      amount: parseAmountInput(values.amount),
      category_id: values.category_id,
      date: values.date,
      memo: values.memo || null,
    }
    try {
      const saved = existing
        ? await updateTransaction(existing.id, body)
        : await createTransaction(body)
      clearDraft(STORAGE_KEYS.transactionDraft)
      allowLeave()
      toast.success("기록을 저장했어요")
      await navigate({ to: "/ledger", search: { month: monthOf(saved.date) } })
    } catch (error) {
      if (isApiError(error, "LEDGER_001")) {
        clearDraft(STORAGE_KEYS.transactionDraft)
        allowLeave()
        toast.error(error.message)
        await navigate({ to: "/ledger" })
        return
      }
      setErrors(toFieldErrors(error, FIELDS_BY_CODE))
    } finally {
      setSaving(false)
    }
  }

  const remove = async () => {
    if (!existing) return
    const { id, date } = existing
    try {
      await deleteTransaction(id)
    } catch (error) {
      toast.error(
        isApiError(error)
          ? error.message
          : "지우지 못했어요. 다시 시도해 주세요."
      )
      return
    }
    clearDraft(STORAGE_KEYS.transactionDraft)
    allowLeave()
    toast.success("기록을 지웠어요", {
      action: {
        label: "되돌리기",
        onClick: () =>
          void restoreTransaction(id).then(
            () => router.invalidate(),
            (error: unknown) =>
              toast.error(
                isApiError(error) ? error.message : "되돌리지 못했어요."
              )
          ),
      },
    })
    await navigate({ to: "/ledger", search: { month: monthOf(date) } })
  }

  return (
    <form
      onSubmit={(e) => void submit(e)}
      noValidate
      className="flex flex-1 flex-col"
    >
      <TopBar />
      <h1 className="px-6 pt-2 pb-6 text-[1.625rem] font-bold tracking-tight">
        {existing ? "기록 고치기" : "새 기록"}
      </h1>
      <FormAlert>{errors.form}</FormAlert>
      {existing?.is_automatic && (
        <p className="mx-6 mb-6 rounded-2xl bg-muted px-4 py-3 text-sm">
          정기 결제로 자동 기록됐어요. 여기서 고쳐도 정기 결제는 바뀌지 않아요.
        </p>
      )}
      <div className="space-y-6 px-6 pb-6">
        <ChoiceGroup
          label="종류"
          columns={2}
          options={[
            { value: "expense", label: "지출" },
            { value: "income", label: "수입" },
          ]}
          value={values.kind}
          onChange={(kind) =>
            setValues((v) =>
              v.kind === kind ? v : { ...v, kind, category_id: "" }
            )
          }
        />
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
          options={categories
            .filter((category) => category.kind === values.kind)
            .map(({ id, name }) => ({ value: id, label: name }))}
          value={values.category_id}
          onChange={(id) => set("category_id", id)}
          error={errors.category}
        />
        <FormField label="날짜" error={errors.date}>
          <Input
            type="date"
            value={values.date}
            onChange={(e) => set("date", e.target.value)}
          />
        </FormField>
        <FormField label="메모 (선택)" error={errors.memo}>
          <Textarea
            value={values.memo}
            onChange={(e) => set("memo", e.target.value)}
          />
        </FormField>
        {existing && (
          <Button
            type="button"
            variant="link"
            className="px-0 text-destructive"
            onClick={() => void remove()}
          >
            기록 지우기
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
