export type MenuListItem = {
  id: string
  group_code: string | null
  group_name: string | null
  product_code: string | null
  product_name: string | null
  feature_code: string | null
  feature_name: string | null
  parent_id: string | null
  code: string
  name: string
  path: string | null
  icon: string | null
  sort_order: number
  is_visible: boolean
  is_active: boolean
}

export type MenuPublic = Omit<
  MenuListItem,
  'group_name' | 'product_name' | 'feature_name'
> & {
  created_at: string
  updated_at: string
}

export type MenuDetail = MenuPublic & {
  group_name: string | null
  product_name: string | null
  feature_name: string | null
  child_count: number
}

export type CreateMenuRequest = Omit<
  MenuPublic,
  'id' | 'created_at' | 'updated_at'
>
export type UpdateMenuRequest = Partial<Omit<CreateMenuRequest, 'code'>>

export type ListMenusParams = {
  page?: number
  page_size?: number
  search?: string
  group_code?: string
  product_code?: string
  parent_id?: string
  root_only?: boolean
  is_active?: boolean
  is_visible?: boolean
  sort_by?: 'sort_order' | 'name' | 'created_at'
  sort_order?: 'asc' | 'desc'
}

export type PageMeta = {
  page: number
  page_size: number
  total: number
  total_pages: number
}
export type PaginatedMenusResponse = { items: MenuListItem[]; meta: PageMeta }

export type MenuTableRow =
  | { kind: 'group'; id: string; groupName: string; groupCode: string | null }
  | { kind: 'menu'; id: string; menu: MenuListItem; depth: 0 | 1 }
