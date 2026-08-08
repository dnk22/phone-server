export type MenuGroupListItem = {
  group_code: string
  group_name: string
}

export type MenuGroup = MenuGroupListItem & {
  id: string
  created_at: string
  updated_at: string
}

export type CreateMenuGroupRequest = MenuGroupListItem
export type UpdateMenuGroupRequest = { group_name: string }

export type ListMenuGroupsParams = {
  page?: number
  page_size?: number
  search?: string
}

export type PageMeta = {
  page: number
  page_size: number
  total: number
  total_pages: number
}

export type PaginatedMenuGroupsResponse = {
  items: MenuGroupListItem[]
  meta: PageMeta
}
