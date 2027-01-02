import { getRouteApi, useNavigate } from "@tanstack/react-router"
import { FileTextIcon, UserRoundIcon } from "lucide-react"
import { toast } from "sonner"

import { isApiError } from "@/api/client"
import { confirmSheet } from "@/components/confirm-sheet"
import { TabBar } from "@/components/tab-bar"
import { useTheme } from "@/components/theme-provider"
import { Button } from "@/components/ui/button"
import { cn } from "@/lib/utils"

import { logout } from "./api"

const route = getRouteApi("/app/me")

const THEMES = [
  { value: "system", label: "시스템" },
  { value: "light", label: "밝게" },
  { value: "dark", label: "어둡게" },
] as const

/** SCR-07. 이름, 이메일, 사진은 API-03이 줘요. */
export function MePage() {
  const { me } = route.useRouteContext()
  const { theme, setTheme } = useTheme()
  const navigate = useNavigate()

  const signOut = async () => {
    const ok = await confirmSheet({
      title: "로그아웃할까요?",
      confirmLabel: "로그아웃",
    })
    if (!ok) return
    try {
      await logout()
    } catch (error) {
      if (!isApiError(error) || error.status !== 401) {
        toast.error("로그아웃하지 못했어요. 다시 시도해 주세요.")
        return
      }
    }
    await navigate({ to: "/login", search: {} })
  }

  return (
    <>
      <main className="flex flex-1 flex-col pb-6">
        <div className="flex items-center gap-4 px-6 pt-14 pb-8">
          {me.picture_url ? (
            <img
              src={me.picture_url}
              alt=""
              referrerPolicy="no-referrer"
              className="size-16 rounded-full bg-muted object-cover"
            />
          ) : (
            <span className="flex size-16 items-center justify-center rounded-full bg-muted text-muted-foreground">
              <UserRoundIcon className="size-8" aria-hidden />
            </span>
          )}
          <div className="min-w-0">
            <h1 className="truncate text-[1.625rem] font-bold tracking-tight">
              {me.name}
            </h1>
            <p className="truncate text-muted-foreground">{me.email}</p>
          </div>
        </div>

        <section className="px-6 pb-6">
          <h2 className="pb-2 text-sm font-medium text-muted-foreground">
            화면 모드
          </h2>
          <div
            role="radiogroup"
            aria-label="화면 모드"
            className="grid grid-cols-3 rounded-2xl bg-muted p-1"
          >
            {THEMES.map((option) => (
              <button
                key={option.value}
                type="button"
                role="radio"
                aria-checked={theme === option.value}
                onClick={() => setTheme(option.value)}
                className={cn(
                  "h-10 rounded-xl text-sm font-semibold text-muted-foreground",
                  theme === option.value &&
                    "bg-background text-foreground shadow-sm"
                )}
              >
                {option.label}
              </button>
            ))}
          </div>
        </section>

        <a
          href="/THIRD_PARTY_LICENSES.txt"
          target="_blank"
          rel="noreferrer"
          className="flex min-h-14 items-center gap-3 px-6 text-[1.0625rem] font-semibold"
        >
          <FileTextIcon className="size-5 text-muted-foreground" aria-hidden />
          오픈소스 라이선스
        </a>

        <div className="px-6 pt-4">
          <Button
            variant="link"
            className="px-0 text-muted-foreground"
            onClick={() => void signOut()}
          >
            로그아웃
          </Button>
        </div>
      </main>
      <TabBar />
    </>
  )
}
