import { useQuery } from '@tanstack/react-query'
import { useQueryErrorToast } from '@/hooks/use-query-error-toast'
import { menuApi } from '../api/menu-api'
import { menuQueryKeys } from '../api/menu-query-keys'

export function useMenu(menuId: string) {
  const query = useQuery({
    queryKey: menuQueryKeys.detail(menuId),
    queryFn: () => menuApi.detail(menuId),
    enabled: Boolean(menuId),
  })
  useQueryErrorToast(query.error, `admin-menu-${menuId}-error`)
  return query
}
