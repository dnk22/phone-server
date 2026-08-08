import { useMutation, useQueryClient } from '@tanstack/react-query'
import { navigationQueryKeys } from '@/app/navigation'
import { getApiErrorMessage } from '@/services/api/api-error'
import { toast } from 'sonner'
import { menuApi } from '../api/menu-api'
import { menuQueryKeys } from '../api/menu-query-keys'
import {
  type CreateMenuRequest,
  type UpdateMenuRequest,
} from '../types/menu.types'

const invalidate = (
  client: ReturnType<typeof useQueryClient>,
  menuId?: string
) =>
  Promise.all([
    client.invalidateQueries({ queryKey: menuQueryKeys.lists() }),
    client.invalidateQueries({ queryKey: menuQueryKeys.rootOptions() }),
    client.invalidateQueries({ queryKey: navigationQueryKeys.menus() }),
    ...(menuId
      ? [client.invalidateQueries({ queryKey: menuQueryKeys.detail(menuId) })]
      : []),
  ])
export function useCreateMenu() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (payload: CreateMenuRequest) => menuApi.create(payload),
    onSuccess: async (menu) => {
      await invalidate(client)
      toast.success(`Đã tạo menu ${menu.name}.`)
    },
    onError: (error) => toast.error(getApiErrorMessage(error)),
  })
}
export function useUpdateMenu() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: ({
      menuId,
      payload,
    }: {
      menuId: string
      payload: UpdateMenuRequest
    }) => menuApi.update(menuId, payload),
    onSuccess: async (menu) => {
      await invalidate(client, menu.id)
      toast.success(`Đã cập nhật menu ${menu.name}.`)
    },
    onError: (error) => toast.error(getApiErrorMessage(error)),
  })
}
export function useDeleteMenu() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: menuApi.delete,
    onSuccess: async (_, menuId) => {
      client.removeQueries({ queryKey: menuQueryKeys.detail(menuId) })
      await invalidate(client)
      toast.success('Đã xóa menu.')
    },
    onError: (error) => toast.error(getApiErrorMessage(error)),
  })
}
