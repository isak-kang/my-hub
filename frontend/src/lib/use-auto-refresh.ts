import { useEffect } from "react"
import { useRouter } from "@tanstack/react-router"

// setTimeout이 받을 수 있는 가장 긴 시간(약 24.8일)
const MAX_DELAY = 2_147_483_647

/**
 * 화면을 열어 둔 동안 "오늘"과 "진행 중"이 맞도록 다시 불러요.
 * 앱으로 돌아왔을 때와, BE가 준 `refresh_at`(다음 일정 시작·끝 또는 자정)에요.
 * 영역이 여럿이면 가장 이른 시각을 써요. 언제 다시 부를지는 BE가 정하고, FE는 그 시각을 기다리기만 해요.
 */
export function useAutoRefresh(...refreshTimes: (string | undefined)[]) {
  const router = useRouter()
  const refreshAt = refreshTimes
    .filter((time) => time !== undefined)
    .sort((a, b) => Date.parse(a) - Date.parse(b))[0]

  useEffect(() => {
    const onVisible = () => {
      if (document.visibilityState === "visible") void router.invalidate()
    }
    document.addEventListener("visibilitychange", onVisible)
    return () => document.removeEventListener("visibilitychange", onVisible)
  }, [router])

  useEffect(() => {
    if (!refreshAt) return
    const delay = Math.min(
      Math.max(Date.parse(refreshAt) - Date.now(), 0) + 1000,
      MAX_DELAY
    )
    const timer = window.setTimeout(() => void router.invalidate(), delay)
    return () => window.clearTimeout(timer)
  }, [refreshAt, router])
}
