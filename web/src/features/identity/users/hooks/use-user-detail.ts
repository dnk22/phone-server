import { useQuery } from '@tanstack/react-query'
import { usersApi } from '../api/users.api'
import { usersQueryKeys } from '../api/users.query-keys'

export function useUserDetail(userId: string) {
  return useQuery({
    queryKey: usersQueryKeys.detail(userId),
    queryFn: () => usersApi.detail(userId),
    enabled: Boolean(userId),
  })
}
