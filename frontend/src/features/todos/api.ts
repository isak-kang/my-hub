import { client, unwrap, type Schemas } from "@/api/client"
import type { TodosTab } from "@/lib/storage"

export type TodoCreateRequest = Schemas["TodoCreateRequest"]
export type TodoUpdateRequest = Schemas["TodoUpdateRequest"]

export const listTodos = (status: TodosTab, cursor?: string) =>
  unwrap(
    client.GET("/api/schedule/todos", { params: { query: { status, cursor } } })
  )

export const getDueOptions = () =>
  unwrap(client.GET("/api/schedule/todos/due-options"))

const todoPath = (todoId: string) => ({ params: { path: { todo_id: todoId } } })

export const getTodo = (todoId: string) =>
  unwrap(client.GET("/api/schedule/todos/{todo_id}", todoPath(todoId)))

export const createTodo = (body: TodoCreateRequest) =>
  unwrap(client.POST("/api/schedule/todos", { body }))

export const updateTodo = (todoId: string, body: TodoUpdateRequest) =>
  unwrap(
    client.PUT("/api/schedule/todos/{todo_id}", { ...todoPath(todoId), body })
  )

export const deleteTodo = (todoId: string) =>
  unwrap(client.DELETE("/api/schedule/todos/{todo_id}", todoPath(todoId)))

export const restoreTodo = (todoId: string) =>
  unwrap(client.POST("/api/schedule/todos/{todo_id}/restore", todoPath(todoId)))

export const completeTodo = (todoId: string) =>
  unwrap(
    client.POST("/api/schedule/todos/{todo_id}/complete", todoPath(todoId))
  )

export const reopenTodo = (todoId: string) =>
  unwrap(client.POST("/api/schedule/todos/{todo_id}/reopen", todoPath(todoId)))
