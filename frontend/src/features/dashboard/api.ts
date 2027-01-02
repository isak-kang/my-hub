import { client, unwrap } from "@/api/client"
import { getSummary } from "@/features/ledger/api"

const getToday = () => unwrap(client.GET("/api/schedule/today"))

/** 영역마다 따로 불러요. 실패한 영역은 null이고, 그 영역에만 에러를 보여 줘요(FR-DASH-07). */
export async function getDashboard() {
  const [today, money] = await Promise.all([
    getToday().catch(() => null),
    getSummary().catch(() => null),
  ])
  return { today, money }
}
