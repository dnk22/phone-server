import { useQuery } from '@tanstack/react-query'
import { useQueryErrorToast } from '@/hooks/use-query-error-toast'
import { featureApi } from '../api/feature-api'
import { featureQueryKeys } from '../api/feature-query-keys'

export function useFeaturePermissions(featureCode: string, enabled = true) {
  const query = useQuery({
    queryKey: featureQueryKeys.permissions(featureCode),
    queryFn: () => featureApi.permissions(featureCode),
    enabled: enabled && Boolean(featureCode),
  })
  useQueryErrorToast(
    query.error,
    `admin-feature-${featureCode}-permissions-error`
  )
  return query
}
