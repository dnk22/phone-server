import { useMutation, useQueryClient } from '@tanstack/react-query'
import { getApiErrorMessage } from '@/services/api/api-error'
import { toast } from 'sonner'
import { planApi } from '../api/plan-api'
import { planQueryKeys } from '../api/plan-query-keys'

export function useCreatePlan() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: planApi.create,
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: planQueryKeys.lists() }),
    onError: (error) => toast.error(getApiErrorMessage(error)),
  })
}
