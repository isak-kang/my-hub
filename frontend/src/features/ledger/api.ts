import { client, unwrap, type Schemas } from "@/api/client"

export type Transaction = Schemas["TransactionResponse"]
export type Category = Schemas["CategoryResponse"]
export type Subscription = Schemas["SubscriptionResponse"]
export type Kind = Category["kind"]

export const getSummary = () => unwrap(client.GET("/api/ledger/summary"))

export const getMonth = (month?: string, category_id?: string) =>
  unwrap(
    client.GET("/api/ledger/month", {
      params: { query: { month, category_id } },
    })
  )

// 기록 ------------------------------------------------------------------------------------------------

const TRANSACTION = "/api/ledger/transactions/{transaction_id}" as const
const transactionPath = (transaction_id: string) => ({
  params: { path: { transaction_id } },
})

export const getTransactionDefaults = (month?: string) =>
  unwrap(
    client.GET("/api/ledger/transactions/defaults", {
      params: { query: { month } },
    })
  )

export const getTransaction = (id: string) =>
  unwrap(client.GET(TRANSACTION, transactionPath(id)))

export const createTransaction = (body: Schemas["TransactionRequest"]) =>
  unwrap(client.POST("/api/ledger/transactions", { body }))

export const updateTransaction = (
  id: string,
  body: Schemas["TransactionRequest"]
) => unwrap(client.PUT(TRANSACTION, { ...transactionPath(id), body }))

export const deleteTransaction = (id: string) =>
  unwrap(client.DELETE(TRANSACTION, transactionPath(id)))

export const restoreTransaction = (id: string) =>
  unwrap(
    client.POST(
      "/api/ledger/transactions/{transaction_id}/restore",
      transactionPath(id)
    )
  )

// 분류 ------------------------------------------------------------------------------------------------

export const getCategories = () => unwrap(client.GET("/api/ledger/categories"))

export const createCategory = (kind: Kind, name: string) =>
  unwrap(client.POST("/api/ledger/categories", { body: { kind, name } }))

export const renameCategory = (category_id: string, name: string) =>
  unwrap(
    client.PUT("/api/ledger/categories/{category_id}", {
      params: { path: { category_id } },
      body: { name },
    })
  )

// 정기 결제 -------------------------------------------------------------------------------------------

const SUBSCRIPTION = "/api/ledger/subscriptions/{subscription_id}" as const
const subscriptionPath = (subscription_id: string) => ({
  params: { path: { subscription_id } },
})

export const getSubscriptions = () =>
  unwrap(client.GET("/api/ledger/subscriptions"))

export const getSubscriptionDefaults = () =>
  unwrap(client.GET("/api/ledger/subscriptions/defaults"))

export const getSubscription = (id: string) =>
  unwrap(client.GET(SUBSCRIPTION, subscriptionPath(id)))

export const createSubscription = (body: Schemas["SubscriptionRequest"]) =>
  unwrap(client.POST("/api/ledger/subscriptions", { body }))

export const updateSubscription = (
  id: string,
  body: Schemas["SubscriptionRequest"]
) => unwrap(client.PUT(SUBSCRIPTION, { ...subscriptionPath(id), body }))

export const deleteSubscription = (id: string) =>
  unwrap(client.DELETE(SUBSCRIPTION, subscriptionPath(id)))

export const restoreSubscription = (id: string) =>
  unwrap(
    client.POST(
      "/api/ledger/subscriptions/{subscription_id}/restore",
      subscriptionPath(id)
    )
  )

export const pauseSubscription = (id: string) =>
  unwrap(
    client.POST(
      "/api/ledger/subscriptions/{subscription_id}/pause",
      subscriptionPath(id)
    )
  )

export const resumeSubscription = (id: string) =>
  unwrap(
    client.POST(
      "/api/ledger/subscriptions/{subscription_id}/resume",
      subscriptionPath(id)
    )
  )
