import { overlay } from "overlay-kit"

import { Button } from "@/components/ui/button"
import {
  Drawer,
  DrawerContent,
  DrawerDescription,
  DrawerFooter,
  DrawerHeader,
  DrawerTitle,
} from "@/components/ui/drawer"

type ConfirmOptions = {
  title: string
  description?: string
  confirmLabel: string
  cancelLabel?: string
  destructive?: boolean
}

/** 아래에서 올라오는 확인 시트. 확인하면 true, 닫으면 false예요. */
export function confirmSheet({
  title,
  description,
  confirmLabel,
  cancelLabel = "취소",
  destructive,
}: ConfirmOptions) {
  return overlay.openAsync<boolean>(({ isOpen, close, unmount }) => (
    <Drawer
      open={isOpen}
      onOpenChange={(open) => !open && close(false)}
      onAnimationEnd={(open) => !open && unmount()}
    >
      <DrawerContent>
        <DrawerHeader>
          <DrawerTitle>{title}</DrawerTitle>
          <DrawerDescription>{description ?? ""}</DrawerDescription>
        </DrawerHeader>
        <DrawerFooter className="grid grid-cols-2 gap-2">
          <Button variant="secondary" size="lg" onClick={() => close(false)}>
            {cancelLabel}
          </Button>
          <Button
            variant={destructive ? "destructive" : "default"}
            size="lg"
            onClick={() => close(true)}
          >
            {confirmLabel}
          </Button>
        </DrawerFooter>
      </DrawerContent>
    </Drawer>
  ))
}
