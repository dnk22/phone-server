import { useMutation, useQueryClient } from '@tanstack/react-query'
import { navigationQueryKeys } from '@/app/navigation'
import { getApiErrorMessage } from '@/services/api/api-error'
import { toast } from 'sonner'
import { permissionQueryKeys } from '@/features/catalog/permissions/api/permission-query-keys'
import { featureApi } from '../api/feature-api'
import { featureQueryKeys } from '../api/feature-query-keys'
import { type UpdateFeatureRequest } from '../types/feature.types'

type Variables = { featureCode: string; payload: UpdateFeatureRequest }

export function useUpdateFeature() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ featureCode, payload }: Variables) =>
      featureApi.update(featureCode, payload),
    onSuccess: async (feature) => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: featureQueryKeys.lists() }),
        queryClient.invalidateQueries({
          queryKey: featureQueryKeys.detail(feature.code),
        }),
        queryClient.invalidateQueries({
          queryKey: featureQueryKeys.permissions(feature.code),
        }),
        queryClient.invalidateQueries({
          queryKey: permissionQueryKeys.resolves(),
        }),
        queryClient.invalidateQueries({
          queryKey: navigationQueryKeys.menus(),
        }),
      ])
      toast.success(`Đã cập nhật tính năng ${feature.name}.`)
    },
    onError: (error) => toast.error(getApiErrorMessage(error)),
  })
}
