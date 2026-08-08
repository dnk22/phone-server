import { useMutation, useQueryClient } from '@tanstack/react-query'
import { navigationQueryKeys } from '@/app/navigation'
import { getApiErrorMessage } from '@/services/api/api-error'
import { toast } from 'sonner'
import { planApi } from '../api/plan-api'
import { planQueryKeys } from '../api/plan-query-keys'

type Variables = { planId: string; permissionCodes: string[] }

export function useReplacePlanPermissions() {
  const queryClient = useQueryClient()
  const invalidate = (planId: string) =>
    Promise.all([
      queryClient.invalidateQueries({ queryKey: planQueryKeys.lists() }),
      queryClient.invalidateQueries({ queryKey: planQueryKeys.detail(planId) }),
      queryClient.invalidateQueries({ queryKey: navigationQueryKeys.menus() }),
    ])

  return useMutation({
    mutationFn: ({ planId, permissionCodes }: Variables) =>
      planApi.replacePermissions(planId, { permission_codes: permissionCodes }),
    onSuccess: (_, variables) => invalidate(variables.planId),
    onError: (error, variables) => {
      void invalidate(variables.planId)
      toast.error(getApiErrorMessage(error))
    },
  })
}
