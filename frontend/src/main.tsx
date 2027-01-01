import { StrictMode } from "react"
import { createRoot } from "react-dom/client"
import { RouterProvider } from "@tanstack/react-router"
import { OverlayProvider } from "overlay-kit"

import "./index.css"
import { createAppRouter } from "@/app/router"
import { ThemeProvider } from "@/components/theme-provider"
import { Toaster } from "@/components/ui/sonner"

const router = createAppRouter()

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <ThemeProvider>
      <OverlayProvider>
        <RouterProvider router={router} />
        {/* 아래쪽 버튼을 가리지 않게 그 위에 띄워요. */}
        <Toaster
          position="bottom-center"
          offset={{ bottom: 100 }}
          mobileOffset={{ bottom: 100 }}
        />
      </OverlayProvider>
    </ThemeProvider>
  </StrictMode>
)
