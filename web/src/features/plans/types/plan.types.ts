export type DurationUnit = 'day' | 'week' | 'month' | 'year'

export type PlanListPermission = {
  name: string
  is_active: boolean
}

export type PlanPermission = {
  id: string
  code: string
  name: string
  description: string | null
  is_active: boolean
}

export type Plan = {
  id: string
  product_id: string
  code: string
  name: string
  description: string | null
  is_default: boolean
  is_paid: boolean
  duration_value: number | null
  duration_unit: DurationUnit | null
  price_amount: number
  currency: string
  is_active: boolean
  sort_order: number
  created_at: string
  updated_at: string
}

export type PlanListItem = Omit<Plan, 'created_at' | 'updated_at'> & {
  product_name: string
  permissions: PlanListPermission[]
}

export type PlanDetail = Plan & {
  permission_count: number
  permissions: PlanPermission[]
}

export type CreatePlanRequest = Omit<Plan, 'id' | 'created_at' | 'updated_at'>

export type UpdatePlanRequest = Partial<
  Omit<CreatePlanRequest, 'product_id' | 'code'>
>

export type ReplacePlanPermissionsRequest = {
  permission_ids: string[]
}

export type ListPlansParams = {
  page?: number
  page_size?: number
  search?: string
  product_id?: string
  is_active?: boolean
  is_default?: boolean
  is_paid?: boolean
  sort_by?: 'sort_order' | 'price_amount' | 'created_at' | 'name'
  sort_order?: 'asc' | 'desc'
}

export type PageMeta = {
  page: number
  page_size: number
  total: number
  total_pages: number
}

export type PaginatedPlansResponse = {
  items: PlanListItem[]
  meta: PageMeta
}
