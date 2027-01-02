import { toast } from "sonner"

import { isApiError } from "@/api/client"

export type FieldErrors<F extends string> = Partial<Record<F | "form", string>>

/**
 * BE 에러 코드를 입력칸에 연결해요(FE 명세 6장의 표). 문구는 BE가 준 그대로예요.
 * 칸에 붙일 수 없는 에러는 토스트로 보여 줘요.
 */
export function toFieldErrors<F extends string>(
  error: unknown,
  fieldsByCode: Record<string, F[]>
): FieldErrors<F> {
  if (!isApiError(error)) {
    toast.error("저장하지 못했어요. 다시 시도해 주세요.")
    return {}
  }
  const fields = fieldsByCode[error.code]
  if (fields)
    return Object.fromEntries(
      fields.map((field) => [field, error.message])
    ) as FieldErrors<F>
  if (error.code === "VALIDATION_ERROR")
    return { form: error.message } as FieldErrors<F>
  if (error.status !== 401) toast.error(error.message)
  return {}
}
