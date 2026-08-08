export type ProductListItem = {
  id: string
  code: string
  name: string
  is_active: boolean
  is_registration_enabled: boolean
  sort_order: number
}

export type Product = ProductListItem & {
  description: string | null
  created_at: string
  updated_at: string
}

export type ProductDetail = Product & {
  feature_count: number
  plan_count: number
  default_plan_id: string | null
}

export type ProductUpdateRequest = {
  name?: string
  description?: string | null
  is_active?: boolean
  is_registration_enabled?: boolean
  sort_order?: number
}

export type ListProductsParams = {
  page?: number
  page_size?: number
  search?: string
  is_active?: boolean
  is_registration_enabled?: boolean
  sort_by?: 'sort_order' | 'name' | 'created_at'
  sort_order?: 'asc' | 'desc'
}

export type PageMeta = {
  page: number
  page_size: number
  total: number
  total_pages: number
}

export type PaginatedProductsResponse = {
  items: ProductListItem[]
  meta: PageMeta
}
