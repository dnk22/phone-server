import { useMutation, useQueryClient } from '@tanstack/react-query'
import { getApiErrorMessage } from '@/services/api/api-error'
import { toast } from 'sonner'
import { permissionApi } from '../api/permission-api'
import { permissionQueryKeys } from '../api/permission-query-keys'
import { type UpdatePermissionPayload } from '../types/permission.types'

type UpdatePermissionVariables = {
  permissionId: string
  payload: UpdatePermissionPayload
}

export function useUpdatePermission() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ permissionId, payload }: UpdatePermissionVariables) =>
      permissionApi.update(permissionId, payload),
    onSuccess: async (permission) => {
      await Promise.all([
        queryClient.invalidateQueries({
          queryKey: permissionQueryKeys.lists(),
        }),
        queryClient.invalidateQueries({
          queryKey: permissionQueryKeys.detail(permission.id),
        }),
      ])
      toast.success(`Đã cập nhật quyền ${permission.name}.`)
    },
    onError: (error) => {
      toast.error(getApiErrorMessage(error))
    },
  })
}
