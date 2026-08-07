export type PermissionProductSummary = {
  id: string
  code: string
  name: string
}

export type Permission = {
  id: string
  product_id: string
  product: PermissionProductSummary
  code: string
  name: string
  description: string | null
  is_active: boolean
  created_at: string
  updated_at: string
}

export type UpdatePermissionPayload = {
  name?: string
  description?: string | null
  product_id?: string
  is_active?: boolean
}

export type ListPermissionsParams = {
  page?: number
  page_size?: number
  search?: string
  product_id?: string
  is_active?: boolean
}

export type PageMeta = {
  page: number
  page_size: number
  total: number
  total_pages: number
}

export type PaginatedPermissionsResponse = {
  items: Permission[]
  meta: PageMeta
}
