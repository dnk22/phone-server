import { type ListMenusParams } from '../types/menu.types'

export const menuQueryKeys = {
  all: ['admin-menus'] as const,
  lists: () => [...menuQueryKeys.all, 'list'] as const,
  list: (params: ListMenusParams) =>
    [...menuQueryKeys.lists(), params] as const,
  details: () => [...menuQueryKeys.all, 'detail'] as const,
  detail: (menuId: string) => [...menuQueryKeys.details(), menuId] as const,
  rootOptions: (params?: ListMenusParams) =>
    params
      ? ([...menuQueryKeys.all, 'root-options', params] as const)
      : ([...menuQueryKeys.all, 'root-options'] as const),
}
