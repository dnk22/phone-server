import { useMutation, useQueryClient } from '@tanstack/react-query'
import { getApiErrorMessage } from '@/services/api/api-error'
import { toast } from 'sonner'
import { planApi } from '../api/plan-api'
import { planQueryKeys } from '../api/plan-query-keys'
import { type UpdatePlanRequest } from '../types/plan.types'

type Variables = { planId: string; payload: UpdatePlanRequest }

export function useUpdatePlan() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ planId, payload }: Variables) =>
      planApi.update(planId, payload),
    onSuccess: (plan) =>
      Promise.all([
        queryClient.invalidateQueries({ queryKey: planQueryKeys.lists() }),
        queryClient.invalidateQueries({
          queryKey: planQueryKeys.detail(plan.id),
        }),
      ]),
    onError: (error) => toast.error(getApiErrorMessage(error)),
  })
}
