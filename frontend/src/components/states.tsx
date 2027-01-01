import type { ReactNode } from "react"
import { useRouter } from "@tanstack/react-router"
import { CircleAlertIcon, SearchXIcon } from "lucide-react"

import { Button } from "@/components/ui/button"

type StateViewProps = {
  icon: ReactNode
  title: string
  description: string
  action?: ReactNode
}

/** 빈 화면, 에러처럼 보여 줄 내용이 없을 때 쓰는 공통 모양 */
export function StateView({
  icon,
  title,
  description,
  action,
}: StateViewProps) {
  return (
    <div className="flex flex-1 flex-col items-center justify-center px-6 py-16 text-center">
      <div className="mb-5 flex size-16 items-center justify-center rounded-3xl bg-muted text-muted-foreground [&_svg]:size-8">
        {icon}
      </div>
      <h2 className="text-xl font-bold">{title}</h2>
      <p className="mt-2 text-muted-foreground">{description}</p>
      {action && <div className="mt-6">{action}</div>}
    </div>
  )
}

export function ErrorState() {
  const router = useRouter()

  return (
    <StateView
      icon={<CircleAlertIcon />}
      title="내용을 불러오지 못했어요"
      description="인터넷 연결을 확인하고 다시 시도해 주세요."
      action={
        <Button variant="secondary" onClick={() => void router.invalidate()}>
          다시 시도하기
        </Button>
      }
    />
  )
}

export function NotFoundState() {
  const router = useRouter()

  return (
    <StateView
      icon={<SearchXIcon />}
      title="찾는 화면이 없어요"
      description="주소가 바뀌었거나 삭제된 화면이에요."
      action={
        <Button
          variant="secondary"
          onClick={() => void router.navigate({ to: "/" })}
        >
          처음으로 가기
        </Button>
      }
    />
  )
}
