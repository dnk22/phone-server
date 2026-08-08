import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useQueryErrorToast } from '@/hooks/use-query-error-toast'
import { featureApi } from '../api/feature-api'
import { featureQueryKeys } from '../api/feature-query-keys'
import { type ListFeaturesParams } from '../types/feature.types'

export function useFeatures(params: ListFeaturesParams) {
  const query = useQuery({
    queryKey: featureQueryKeys.list(params),
    queryFn: () => featureApi.list(params),
    placeholderData: keepPreviousData,
  })
  useQueryErrorToast(query.error, 'admin-features-list-error')
  return query
}
