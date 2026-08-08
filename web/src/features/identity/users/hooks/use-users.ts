import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { usersApi } from '../api/users.api'
import { usersQueryKeys } from '../api/users.query-keys'
import { type ListUsersParams } from '../api/users.types'

export function useUsers(params: ListUsersParams) {
  return useQuery({
    queryKey: usersQueryKeys.list(params),
    queryFn: () => usersApi.list(params),
    placeholderData: keepPreviousData,
  })
}
