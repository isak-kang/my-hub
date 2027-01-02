import { client, unwrap } from "@/api/client"

export const getToday = () => unwrap(client.GET("/api/schedule/today"))
