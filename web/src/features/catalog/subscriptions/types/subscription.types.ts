export type SubscriptionStatus =
  | 'pending'
  | 'active'
  | 'expired'
  | 'cancelled'
  | 'suspended'

export type SubscriptionUserListItem = {
  user_id: string
  email: string
  username: string | null
  full_name: string | null
  product_count: number
  active_subscription_count: number
  paid_subscription_count: number
}

export type SubscriptionUserSummary = {
  id: string
  email: string
  username: string | null
  full_name: string | null
}

export type UserSubscription = {
  id: string
  user_id: string
  product_id: string
  plan_id: string
  status: SubscriptionStatus
  starts_at: string
  expires_at: string | null
  auto_renew: boolean
  cancelled_at: string | null
  created_by: string | null
  created_at: string
  updated_at: string
  product_name: string
  plan_name: string
  is_paid: boolean
  effective_now: boolean
}

export type UserSubscriptionsDetail = {
  user: SubscriptionUserSummary
  subscriptions: UserSubscription[]
}

export type ListSubscriptionUsersParams = {
  page?: number
  page_size?: number
  search?: string
  sort_by?: 'full_name' | 'email'
  sort_order?: 'asc' | 'desc'
}

export type PageMeta = {
  page: number
  page_size: number
  total: number
  total_pages: number
}

export type PaginatedSubscriptionUsersResponse = {
  items: SubscriptionUserListItem[]
  meta: PageMeta
}
