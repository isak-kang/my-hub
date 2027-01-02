// 로그인 뒤 돌아갈 주소 검사. BE의 safe_next_path와 같은 규칙이에요(BE 명세 3장).
// 앱 주소만 받고, 앱 밖으로 나갈 수 있는 값은 "/"로 바꿔요.

const APP_PATH_PREFIXES = ["/schedule", "/todos", "/ledger", "/me"]

export function safeNextPath(raw: string | null | undefined): string {
  if (!raw) return "/"
  for (const char of raw) {
    const code = char.charCodeAt(0)
    if (char === "\\" || char === ":" || code < 0x20 || code === 0x7f)
      return "/"
  }
  if (!raw.startsWith("/") || raw.startsWith("//")) return "/"
  const withoutHash = raw.split("#")[0]
  const path = withoutHash.split("?")[0]
  const isAppPath =
    path === "/" ||
    APP_PATH_PREFIXES.some(
      (prefix) => path === prefix || path.startsWith(`${prefix}/`)
    )
  return isAppPath ? withoutHash : "/"
}
