import { client, unwrap } from "@/api/client"

export const getMe = () => unwrap(client.GET("/api/auth/me"))

export const getLoginError = (code: string) =>
  unwrap(
    client.GET("/api/auth/login-errors/{code}", { params: { path: { code } } })
  )

export const logout = () => unwrap(client.POST("/api/auth/logout"))

/** 구글 로그인 시작 주소. fetch가 아니라 페이지 이동으로 열어요. */
export const googleLoginHref = (next: string) =>
  `/api/auth/google/login?next=${encodeURIComponent(next)}`
