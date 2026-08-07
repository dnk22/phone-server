import { useQuery } from '@tanstack/react-query'
import { useQueryErrorToast } from '@/hooks/use-query-error-toast'
import { subscriptionApi } from '../api/subscription-api'
import { subscriptionQueryKeys } from '../api/subscription-query-keys'

export function useUserSubscriptions(userId: string) {
  const query = useQuery({
    queryKey: subscriptionQueryKeys.userDetail(userId),
    queryFn: () => subscriptionApi.userDetail(userId),
    enabled: Boolean(userId),
  })
  useQueryErrorToast(query.error, `admin-user-${userId}-subscriptions-error`)
  return query
}
