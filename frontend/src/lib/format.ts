// 날짜 표기. BE가 준 "2027-01-02"를 모양만 바꿔요. 오늘·어제 같은 판단은 하지 않아요(BE가 해요).
//
// new Date("2027-01-02")는 UTC 자정이라 브라우저 시간대에 따라 하루 전 날짜가 나올 수 있어요.
// 그래서 연·월·일을 직접 나누고, 요일도 UTC 기준으로 구해요.

const WEEKDAYS = [
  "일요일",
  "월요일",
  "화요일",
  "수요일",
  "목요일",
  "금요일",
  "토요일",
]

function parts(isoDate: string) {
  const [year, month, day] = isoDate.split("-").map(Number)
  return { year, month, day }
}

/** "2027-01-02" → "1월 2일" */
export function formatMonthDay(isoDate: string) {
  const { month, day } = parts(isoDate)
  return `${month}월 ${day}일`
}

/** "2027-01-02" → "1월 2일 토요일" */
export function formatDateWithWeekday(isoDate: string) {
  const { year, month, day } = parts(isoDate)
  const weekday = WEEKDAYS[new Date(Date.UTC(year, month - 1, day)).getUTCDay()]
  return `${month}월 ${day}일 ${weekday}`
}

/** "2026-12-28", "2027-01-03" → "12월 28일 – 1월 3일" */
export function formatDateRange(start: string, end: string) {
  return `${formatMonthDay(start)} – ${formatMonthDay(end)}`
}

/** 종일이면 "종일", 아니면 "10:00 – 11:00" */
export function formatTimeRange(event: {
  all_day: boolean
  start_time?: string | null
  end_time?: string | null
}) {
  if (event.all_day || !event.start_time || !event.end_time) return "종일"
  return `${event.start_time} – ${event.end_time}`
}

/** "2027-01" 또는 "2027-01-02" → "2027년 1월" */
export function formatMonth(isoMonth: string) {
  const [year, month] = isoMonth.split("-").map(Number)
  return `${year}년 ${month}월`
}

/** 482300 → "482,300원" */
export function formatWon(amount: number) {
  return `${amount.toLocaleString("ko-KR")}원`
}

/** 늘었으면 +, 줄었으면 −를 붙여요. 120000 → "+120,000원" */
export function formatSignedWon(amount: number) {
  if (amount === 0) return "0원"
  return `${amount > 0 ? "+" : "−"}${formatWon(Math.abs(amount))}`
}

/** 금액 입력칸: 숫자만 남기고 쉼표를 붙여요. "12a000" → "12,000" */
export function formatAmountInput(text: string) {
  const digits = text.replace(/\D/g, "").slice(0, 12)
  return digits ? Number(digits).toLocaleString("ko-KR") : ""
}

/** 금액 입력칸의 글자를 BE에 보낼 정수로 바꿔요. 비어 있으면 0이에요. */
export function parseAmountInput(text: string) {
  return Number(text.replace(/\D/g, ""))
}
