import { useMutation, useQueryClient } from '@tanstack/react-query'
import { navigationQueryKeys } from '@/app/navigation'
import { getApiErrorMessage } from '@/services/api/api-error'
import { toast } from 'sonner'
import { menuQueryKeys } from '@/features/navigation-management/menus/api/menu-query-keys'
import { menuGroupApi } from '../api/menu-group-api'
import { menuGroupQueryKeys } from '../api/menu-group-query-keys'
import {
  type CreateMenuGroupRequest,
  type UpdateMenuGroupRequest,
} from '../types/menu-group.types'

export function useCreateMenuGroup() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (payload: CreateMenuGroupRequest) =>
      menuGroupApi.create(payload),
    onSuccess: async (group) => {
      await Promise.all([
        client.invalidateQueries({ queryKey: menuGroupQueryKeys.lists() }),
        client.invalidateQueries({ queryKey: navigationQueryKeys.menus() }),
      ])
      toast.success(`Đã tạo nhóm menu ${group.group_name}.`)
    },
    onError: (error) => toast.error(getApiErrorMessage(error)),
  })
}

export function useUpdateMenuGroup() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: ({
      groupCode,
      payload,
    }: {
      groupCode: string
      payload: UpdateMenuGroupRequest
    }) => menuGroupApi.update(groupCode, payload),
    onSuccess: async (group) => {
      await Promise.all([
        client.invalidateQueries({ queryKey: menuGroupQueryKeys.lists() }),
        client.invalidateQueries({
          queryKey: menuGroupQueryKeys.detail(group.group_code),
        }),
        client.invalidateQueries({ queryKey: menuQueryKeys.lists() }),
        client.invalidateQueries({ queryKey: navigationQueryKeys.menus() }),
      ])
      toast.success(`Đã cập nhật nhóm menu ${group.group_name}.`)
    },
    onError: (error) => toast.error(getApiErrorMessage(error)),
  })
}

export function useDeleteMenuGroup() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: menuGroupApi.delete,
    onSuccess: async (_, groupCode) => {
      await Promise.all([
        client.invalidateQueries({ queryKey: menuGroupQueryKeys.lists() }),
        client.removeQueries({
          queryKey: menuGroupQueryKeys.detail(groupCode),
        }),
        client.invalidateQueries({ queryKey: menuQueryKeys.lists() }),
        client.invalidateQueries({ queryKey: navigationQueryKeys.menus() }),
      ])
      toast.success('Đã xóa nhóm menu.')
    },
    onError: (error) => toast.error(getApiErrorMessage(error)),
  })
}
