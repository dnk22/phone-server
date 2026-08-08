import { useQuery } from '@tanstack/react-query'
import { useQueryErrorToast } from '@/hooks/use-query-error-toast'
import { featureApi } from '../api/feature-api'
import { featureQueryKeys } from '../api/feature-query-keys'

export function useFeature(featureCode: string) {
  const query = useQuery({
    queryKey: featureQueryKeys.detail(featureCode),
    queryFn: () => featureApi.detail(featureCode),
    enabled: Boolean(featureCode),
  })
  useQueryErrorToast(query.error, `admin-feature-${featureCode}-error`)
  return query
}
