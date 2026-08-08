import { useQuery } from '@tanstack/react-query'
import { useQueryErrorToast } from '@/hooks/use-query-error-toast'
import { planApi } from '../api/plan-api'
import { planQueryKeys } from '../api/plan-query-keys'

export function usePlan(planId: string) {
  const query = useQuery({
    queryKey: planQueryKeys.detail(planId),
    queryFn: () => planApi.detail(planId),
    enabled: Boolean(planId),
  })
  useQueryErrorToast(query.error, `admin-plan-${planId}-error`)
  return query
}
