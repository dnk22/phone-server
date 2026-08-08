import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useQueryErrorToast } from '@/hooks/use-query-error-toast'
import { menuApi } from '../api/menu-api'
import { menuQueryKeys } from '../api/menu-query-keys'
import { type ListMenusParams } from '../types/menu.types'

export function useMenus(params: ListMenusParams) {
  const query = useQuery({
    queryKey: menuQueryKeys.list(params),
    queryFn: () => menuApi.list(params),
    placeholderData: keepPreviousData,
  })
  useQueryErrorToast(query.error, 'admin-menus-list-error')
  return query
}
export function useRootMenus() {
  const params = { page: 1, page_size: 100, root_only: true } as const
  const query = useQuery({
    queryKey: menuQueryKeys.rootOptions(params),
    queryFn: () => menuApi.list(params),
  })
  useQueryErrorToast(query.error, 'admin-root-menus-error')
  return query
}
