import { useRef } from "react"
import { useBlocker } from "@tanstack/react-router"

import { confirmSheet } from "@/components/confirm-sheet"

/**
 * 입력이 바뀐 뒤 화면을 떠나려 하면 "저장하지 않고 나갈까요?"를 물어요.
 * 저장이나 삭제처럼 일부러 떠날 때는 `allowLeave()`를 먼저 불러요.
 */
export function useLeaveGuard(dirty: boolean, onDiscard: () => void) {
  const allowed = useRef(false)

  useBlocker({
    enableBeforeUnload: () => dirty && !allowed.current,
    shouldBlockFn: async () => {
      if (!dirty || allowed.current) return false
      const leave = await confirmSheet({
        title: "저장하지 않고 나갈까요?",
        description: "지금까지 입력한 내용은 사라져요.",
        confirmLabel: "나가기",
        cancelLabel: "계속 쓰기",
        destructive: true,
      })
      if (leave) onDiscard()
      return !leave
    },
  })

  return () => {
    allowed.current = true
  }
}
