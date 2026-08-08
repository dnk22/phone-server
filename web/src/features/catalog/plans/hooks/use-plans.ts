import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useQueryErrorToast } from '@/hooks/use-query-error-toast'
import { planApi } from '../api/plan-api'
import { planQueryKeys } from '../api/plan-query-keys'
import { type ListPlansParams } from '../types/plan.types'

export function usePlans(params: ListPlansParams) {
  const query = useQuery({
    queryKey: planQueryKeys.list(params),
    queryFn: () => planApi.list(params),
    placeholderData: keepPreviousData,
  })
  useQueryErrorToast(query.error, 'admin-plans-list-error')
  return query
}
