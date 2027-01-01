import type { ReactNode } from "react"
import { MoonIcon, InboxIcon } from "lucide-react"
import { toast } from "sonner"

import { PageTitle, TopBar } from "@/components/layout"
import { ListRow } from "@/components/list-row"
import { StateView } from "@/components/states"
import { useTheme } from "@/components/theme-provider"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Skeleton } from "@/components/ui/skeleton"
import { Switch } from "@/components/ui/switch"
import { openCategorySheet } from "@/features/expenses/sheets"

/** 부품을 한눈에 보는 개발용 화면. 주소창에 /preview를 입력해서 열어요. */
export function PreviewPage() {
  return (
    <>
      <TopBar />
      <main className="pb-16">
        <PageTitle description="테마를 바꾼 뒤 여기서 한 번에 확인하세요.">
          부품 모아 보기
        </PageTitle>
        <ThemeRow />
        <Section title="버튼">
          <Button size="lg" className="w-full">
            가장 중요한 행동
          </Button>
          <div className="flex flex-wrap gap-2">
            <Button variant="secondary">보조</Button>
            <Button variant="outline">테두리</Button>
            <Button variant="destructive">삭제하기</Button>
            <Button disabled>비활성</Button>
          </div>
        </Section>
        <Section title="입력창">
          <Label htmlFor="preview-name">이름</Label>
          <Input id="preview-name" placeholder="이름을 적어 주세요" />
          <Label htmlFor="preview-error">에러가 있을 때</Label>
          <Input
            id="preview-error"
            defaultValue="010-12"
            aria-invalid
            aria-describedby="preview-error-message"
          />
          <p id="preview-error-message" className="text-sm text-destructive">
            전화번호를 끝까지 적어 주세요.
          </p>
        </Section>
        <Section title="바텀시트와 토스트">
          <div className="flex flex-wrap gap-2">
            <Button
              variant="secondary"
              onClick={() => void openCategorySheet("food")}
            >
              바텀시트 열기
            </Button>
            <Button
              variant="secondary"
              onClick={() => toast.success("저장했어요")}
            >
              토스트 띄우기
            </Button>
          </div>
        </Section>
        <Section title="불러오는 중">
          <Skeleton className="h-5 w-32" />
          <Skeleton className="h-5 w-full" />
        </Section>
        <StateView
          icon={<InboxIcon />}
          title="아직 알림이 없어요"
          description="새 소식이 생기면 여기에서 알려 드릴게요."
        />
      </main>
    </>
  )
}

function ThemeRow() {
  const { theme, setTheme } = useTheme()
  const isDark =
    theme === "dark" ||
    (theme === "system" &&
      window.matchMedia("(prefers-color-scheme: dark)").matches)

  return (
    <ListRow
      icon={<MoonIcon aria-hidden className="text-muted-foreground" />}
      title="다크 모드"
      trailing={
        <Switch
          aria-label="다크 모드"
          checked={isDark}
          onCheckedChange={(checked) => setTheme(checked ? "dark" : "light")}
        />
      }
    />
  )
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="space-y-3 px-6 py-6">
      <h2 className="text-lg font-bold">{title}</h2>
      {children}
    </section>
  )
}
