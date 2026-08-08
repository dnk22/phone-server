export type FeaturePermission = {
  code: string
  name: string
  description: string | null
  is_active: boolean
}

export type Feature = {
  code: string
  product_code: string
  product_name: string
  name: string
  description: string | null
  is_active: boolean
  created_at: string
  updated_at: string
}

export type FeatureListItem = Feature & {
  permission_count: number
}

export type FeaturePermissionsResponse = {
  items: FeaturePermission[]
}

export type PermissionMetadataUpdate = {
  code: string
  name?: string
  description?: string | null
  is_active?: boolean
}

export type UpdateFeatureRequest = {
  name?: string
  description?: string | null
  is_active?: boolean
  permissions?: PermissionMetadataUpdate[]
}

export type ListFeaturesParams = {
  page?: number
  page_size?: number
  search?: string
  product_code?: string
  is_active?: boolean
  sort_by?: 'name' | 'created_at'
  sort_order?: 'asc' | 'desc'
}

export type PageMeta = {
  page: number
  page_size: number
  total: number
  total_pages: number
}

export type PaginatedFeaturesResponse = {
  items: FeatureListItem[]
  meta: PageMeta
}
