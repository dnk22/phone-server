import { useQuery } from '@tanstack/react-query'
import { usersApi } from '../api/users.api'
import { usersQueryKeys } from '../api/users.query-keys'

export function useUserSubscriptions(userId: string) {
  return useQuery({
    queryKey: usersQueryKeys.subscriptions(userId),
    queryFn: () =>
      usersApi.subscriptions({
        page: 1,
        page_size: 100,
        user_id: userId,
        sort_by: 'starts_at',
        sort_order: 'desc',
      }),
    enabled: Boolean(userId),
  })
}
