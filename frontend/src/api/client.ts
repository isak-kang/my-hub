import createClient from "openapi-fetch"

import type { components, paths } from "./schema"

export type Schemas = components["schemas"]

/** BE가 돌려준 에러. 화면은 `message`를 그대로 보여 줘요. */
export class ApiError extends Error {
  readonly status: number
  readonly code: string

  constructor(status: number, code: string, message: string) {
    super(message)
    this.name = "ApiError"
    this.status = status
    this.code = code
  }
}

export const NETWORK_ERROR_MESSAGE =
  "연결할 수 없어요. 잠시 뒤 다시 시도해 주세요."

/** 401이 오면 부를 함수. 라우터가 정해요(로그인 화면으로 보내기). */
let onUnauthorized: (() => void) | undefined
export function setUnauthorizedHandler(handler: (() => void) | undefined) {
  onUnauthorized = handler
}

export const client = createClient<paths>({
  // 같은 주소(origin)로만 불러요. 쿠키는 브라우저가 알아서 붙여요.
  baseUrl: typeof window === "undefined" ? "" : window.location.origin,
  credentials: "same-origin",
  // 시험에서 바꿔 끼울 수 있게, 부를 때마다 지금의 fetch를 써요.
  fetch: (request) => globalThis.fetch(request),
})

type Envelope<T> = {
  status: number
  code: string
  message: string
  data?: T | null
}
type Result<T> = { data?: Envelope<T>; error?: unknown; response: Response }

/** openapi-fetch 결과에서 `data`를 꺼내요. 실패하면 ApiError를 던져요. */
export async function unwrap<T>(call: Promise<Result<T>>): Promise<T> {
  let result: Result<T>
  try {
    result = await call
  } catch {
    throw new ApiError(0, "NETWORK_ERROR", NETWORK_ERROR_MESSAGE)
  }
  const { data, error, response } = result
  if (response.ok && data) return data.data as T
  const body = (error ?? {}) as Partial<Envelope<unknown>>
  const apiError = new ApiError(
    response.status,
    body.code ?? "UNKNOWN",
    body.message ?? NETWORK_ERROR_MESSAGE
  )
  if (response.status === 401) onUnauthorized?.()
  throw apiError
}

export function isApiError(error: unknown, code?: string): error is ApiError {
  return (
    error instanceof ApiError && (code === undefined || error.code === code)
  )
}
