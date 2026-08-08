import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useQueryErrorToast } from '@/hooks/use-query-error-toast'
import { subscriptionApi } from '../api/subscription-api'
import { subscriptionQueryKeys } from '../api/subscription-query-keys'
import { type ListSubscriptionUsersParams } from '../types/subscription.types'

export function useSubscriptionUsers(params: ListSubscriptionUsersParams) {
  const query = useQuery({
    queryKey: subscriptionQueryKeys.usersList(params),
    queryFn: () => subscriptionApi.listUsers(params),
    placeholderData: keepPreviousData,
  })
  useQueryErrorToast(query.error, 'admin-subscription-users-list-error')
  return query
}
