export function formatWon(amount: number) {
  return `${amount.toLocaleString("ko-KR")}원`
}

/** "오늘", "어제", "1월 2일"처럼 읽기 쉬운 날짜로 바꿔요. */
export function formatDay(date: Date, now = new Date()) {
  const yesterday = new Date(now)
  yesterday.setDate(now.getDate() - 1)

  if (date.toDateString() === now.toDateString()) return "오늘"
  if (date.toDateString() === yesterday.toDateString()) return "어제"

  return date.toLocaleDateString("ko-KR", {
    year: date.getFullYear() === now.getFullYear() ? undefined : "numeric",
    month: "long",
    day: "numeric",
  })
}
