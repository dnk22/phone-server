import { type ListPermissionsParams } from '../types/permission.types'

export const permissionQueryKeys = {
  all: ['admin-permissions'] as const,
  lists: () => [...permissionQueryKeys.all, 'list'] as const,
  list: (params: ListPermissionsParams) =>
    [...permissionQueryKeys.lists(), params] as const,
  details: () => [...permissionQueryKeys.all, 'detail'] as const,
  detail: (permissionId: string) =>
    [...permissionQueryKeys.details(), permissionId] as const,
}
