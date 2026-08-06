export type UserListItem = {
  id: string
  email: string
  username: string | null
  full_name: string | null
  is_active: boolean
  last_login_at: string | null
  created_at: string
}

export type UserDetail = UserListItem & {
  email_verified_at: string | null
  updated_at: string
}

export type UserSubscriptionStatus =
  | 'active'
  | 'canceled'
  | 'expired'
  | 'past_due'
  | 'suspended'
  | 'trialing'

export type UserProductSubscription = {
  id: string
  user_id: string
  product_id: string
  plan_id: string
  status: UserSubscriptionStatus | string
  starts_at: string
  expires_at: string | null
  auto_renew: boolean
}

export type ListUserSubscriptionsParams = {
  page?: number
  page_size?: number
  user_id?: string
  sort_by?: 'created_at' | 'starts_at' | 'expires_at'
  sort_order?: 'asc' | 'desc'
}

export type PaginatedUserSubscriptionsResponse = {
  items: UserProductSubscription[]
  meta: PageMeta
}

export type ListUsersParams = {
  page?: number
  page_size?: number
  search?: string
  is_active?: boolean
  role_code?: string
  sort_by?: 'created_at' | 'email' | 'full_name' | 'last_login_at' | 'username'
  sort_order?: 'asc' | 'desc'
}

export type PageMeta = {
  page: number
  page_size: number
  total: number
  total_pages: number
}

export type PaginatedUsersResponse = {
  items: UserListItem[]
  meta: PageMeta
}

export type CreateUserRequest = {
  email: string
  password: string
  username?: string | null
  full_name?: string | null
  is_active?: boolean
}

export type UpdateUserRequest = {
  username?: string | null
  full_name?: string | null
  is_active?: boolean | null
}
