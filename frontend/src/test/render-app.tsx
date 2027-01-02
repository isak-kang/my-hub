import { createMemoryHistory, RouterProvider } from "@tanstack/react-router"
import { render } from "@testing-library/react"
import { OverlayProvider } from "overlay-kit"

import { createAppRouter } from "@/app/router"
import { ThemeProvider } from "@/components/theme-provider"
import { Toaster } from "@/components/ui/sonner"

export function renderApp(path = "/") {
  const router = createAppRouter(
    createMemoryHistory({ initialEntries: [path] })
  )
  render(
    <ThemeProvider>
      <OverlayProvider>
        <RouterProvider router={router} />
        <Toaster />
      </OverlayProvider>
    </ThemeProvider>
  )
  return router
}
