import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useQueryErrorToast } from '@/hooks/use-query-error-toast'
import { menuGroupApi } from '../api/menu-group-api'
import { menuGroupQueryKeys } from '../api/menu-group-query-keys'
import { type ListMenuGroupsParams } from '../types/menu-group.types'

export function useMenuGroups(params: ListMenuGroupsParams) {
  const query = useQuery({
    queryKey: menuGroupQueryKeys.list(params),
    queryFn: () => menuGroupApi.list(params),
    placeholderData: keepPreviousData,
  })
  useQueryErrorToast(query.error, 'admin-menu-groups-list-error')
  return query
}
