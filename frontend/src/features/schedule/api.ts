import { client, unwrap, type Schemas } from "@/api/client"
import type { ScheduleView } from "@/lib/storage"

export type EventRequest = Schemas["EventRequest"]

export const getEvents = (
  date: string | undefined,
  view: Exclude<ScheduleView, "month">
) =>
  unwrap(
    client.GET("/api/schedule/events", { params: { query: { date, view } } })
  )

export const getCalendar = (date: string | undefined) =>
  unwrap(client.GET("/api/schedule/calendar", { params: { query: { date } } }))

export const getEventDefaults = (date?: string) =>
  unwrap(
    client.GET("/api/schedule/events/defaults", { params: { query: { date } } })
  )

const eventPath = (eventId: string) => ({
  params: { path: { event_id: eventId } },
})

export const getEvent = (eventId: string) =>
  unwrap(client.GET("/api/schedule/events/{event_id}", eventPath(eventId)))

export const createEvent = (body: EventRequest) =>
  unwrap(client.POST("/api/schedule/events", { body }))

export const updateEvent = (eventId: string, body: EventRequest) =>
  unwrap(
    client.PUT("/api/schedule/events/{event_id}", {
      ...eventPath(eventId),
      body,
    })
  )

export const deleteEvent = (eventId: string) =>
  unwrap(client.DELETE("/api/schedule/events/{event_id}", eventPath(eventId)))

export const restoreEvent = (eventId: string) =>
  unwrap(
    client.POST("/api/schedule/events/{event_id}/restore", eventPath(eventId))
  )
