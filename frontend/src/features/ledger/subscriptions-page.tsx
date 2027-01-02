import { getRouteApi, useNavigate } from "@tanstack/react-router"
import { RepeatIcon } from "lucide-react"

import { Fab } from "@/components/fab"
import { PageTitle, TopBar } from "@/components/layout"
import { ListRow } from "@/components/list-row"
import { StateView } from "@/components/states"
import { formatWon } from "@/lib/format"
import { useAutoRefresh } from "@/lib/use-auto-refresh"

import type { Subscription } from "./api"

const route = getRouteApi("/app/ledger/subscriptions")

const cycleText = (s: Subscription) =>
  s.cycle === "monthly"
    ? `매월 ${s.billing_day}일`
    : `매년 ${s.billing_month}월 ${s.billing_day}일`

/** SCR-11. 순서와 "3일 뒤" 같은 문구는 API-50이 줘요. */
export function SubscriptionsPage() {
  const data = route.useLoaderData()
  const navigate = useNavigate()
  useAutoRefresh(data.refresh_at)

  return (
    <>
      <main className="flex flex-1 flex-col pb-6">
        <TopBar />
        <PageTitle description="납부일이 되면 가계부에 지출로 기록해요.">
          정기 결제
        </PageTitle>
        {data.subscriptions.length === 0 ? (
          <StateView
            icon={<RepeatIcon />}
            title="등록한 정기 결제가 없어요"
            description="구독료나 관리비처럼 정해진 날에 나가는 돈을 등록해 보세요."
          />
        ) : (
          <ul>
            {data.subscriptions.map((subscription) => (
              <li key={subscription.id}>
                <ListRow
                  title={subscription.name}
                  description={`${cycleText(subscription)} · ${subscription.due_label ?? "멈춤"}`}
                  trailing={
                    <span className="font-semibold tabular-nums">
                      {formatWon(subscription.amount)}
                    </span>
                  }
                  onClick={() =>
                    void navigate({
                      to: "/ledger/subscriptions/$subscriptionId",
                      params: { subscriptionId: subscription.id },
                    })
                  }
                />
              </li>
            ))}
          </ul>
        )}
      </main>
      <Fab to="/ledger/subscriptions/new" label="정기 결제 등록하기" />
    </>
  )
}
