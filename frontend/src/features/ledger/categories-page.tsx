import { getRouteApi, useRouter } from "@tanstack/react-router"
import { overlay } from "overlay-kit"
import { useState, type FormEvent } from "react"
import { toast } from "sonner"

import { FormField } from "@/components/form-field"
import { PageTitle, TopBar } from "@/components/layout"
import { ListRow } from "@/components/list-row"
import { Button } from "@/components/ui/button"
import {
  Drawer,
  DrawerContent,
  DrawerDescription,
  DrawerFooter,
  DrawerHeader,
  DrawerTitle,
} from "@/components/ui/drawer"
import { Input } from "@/components/ui/input"
import { toFieldErrors } from "@/lib/field-errors"

import { createCategory, renameCategory, type Category, type Kind } from "./api"

const route = getRouteApi("/app/ledger/categories")

const SECTIONS: { kind: Kind; title: string }[] = [
  { kind: "expense", title: "지출 분류" },
  { kind: "income", title: "수입 분류" },
]

const FIELDS_BY_CODE: Record<string, "name"[]> = {
  LEDGER_009: ["name"],
  LEDGER_010: ["name"],
  LEDGER_011: ["name"],
}

/** SCR-10. 추가와 이름 고치기는 바텀시트에서 해요. */
export function CategoriesPage() {
  const { categories } = route.useLoaderData()
  const router = useRouter()

  const edit = async (kind: Kind, category?: Category) => {
    const saved = await overlay.openAsync<boolean>(
      ({ isOpen, close, unmount }) => (
        <Drawer
          open={isOpen}
          onOpenChange={(open) => !open && close(false)}
          onAnimationEnd={(open) => !open && unmount()}
        >
          <DrawerContent>
            <CategoryForm
              kind={kind}
              category={category}
              onSaved={() => close(true)}
            />
          </DrawerContent>
        </Drawer>
      )
    )
    if (saved) {
      toast.success("분류를 저장했어요")
      await router.invalidate()
    }
  }

  return (
    <main className="flex flex-1 flex-col pb-10">
      <TopBar />
      <PageTitle description="분류를 누르면 이름을 고칠 수 있어요.">
        분류
      </PageTitle>
      {SECTIONS.map(({ kind, title }) => (
        <section key={kind} className="pb-6">
          <div className="flex items-center justify-between px-6">
            <h2 className="text-lg font-bold">{title}</h2>
            <Button
              variant="secondary"
              aria-label={`${title} 추가`}
              onClick={() => void edit(kind)}
            >
              추가
            </Button>
          </div>
          <ul className="pt-2">
            {categories
              .filter((category) => category.kind === kind)
              .map((category) => (
                <li key={category.id}>
                  <ListRow
                    title={category.name}
                    onClick={() => void edit(kind, category)}
                  />
                </li>
              ))}
          </ul>
        </section>
      ))}
    </main>
  )
}

function CategoryForm({
  kind,
  category,
  onSaved,
}: {
  kind: Kind
  category?: Category
  onSaved: () => void
}) {
  const [name, setName] = useState(category?.name ?? "")
  const [error, setError] = useState<string>()
  const [saving, setSaving] = useState(false)

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    if (!name.trim()) {
      setError("분류 이름을 입력해 주세요")
      return
    }
    setSaving(true)
    try {
      await (category
        ? renameCategory(category.id, name)
        : createCategory(kind, name))
      onSaved()
    } catch (e) {
      const errors = toFieldErrors(e, FIELDS_BY_CODE)
      setError(errors.name ?? errors.form)
    } finally {
      setSaving(false)
    }
  }

  return (
    <form onSubmit={(e) => void submit(e)} noValidate>
      <DrawerHeader>
        <DrawerTitle>{category ? "분류 이름 고치기" : "새 분류"}</DrawerTitle>
        <DrawerDescription>
          {kind === "expense"
            ? "지출을 적을 때 골라요."
            : "수입을 적을 때 골라요."}
        </DrawerDescription>
      </DrawerHeader>
      <FormField label="이름" error={error} className="px-6 pb-2">
        <Input
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="예: 반려동물"
        />
      </FormField>
      <DrawerFooter>
        <Button type="submit" size="lg" disabled={saving}>
          저장하기
        </Button>
      </DrawerFooter>
    </form>
  )
}
