import { type ListMenuGroupsParams } from '../types/menu-group.types'

export const menuGroupQueryKeys = {
  all: ['admin-menu-groups'] as const,
  lists: () => [...menuGroupQueryKeys.all, 'list'] as const,
  list: (params: ListMenuGroupsParams) =>
    [...menuGroupQueryKeys.lists(), params] as const,
  details: () => [...menuGroupQueryKeys.all, 'detail'] as const,
  detail: (groupCode: string) =>
    [...menuGroupQueryKeys.details(), groupCode] as const,
}
