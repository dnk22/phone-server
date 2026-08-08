import { useQuery } from '@tanstack/react-query'
import { useQueryErrorToast } from '@/hooks/use-query-error-toast'
import { menuGroupApi } from '../api/menu-group-api'
import { menuGroupQueryKeys } from '../api/menu-group-query-keys'

export function useMenuGroup(groupCode: string) {
  const query = useQuery({
    queryKey: menuGroupQueryKeys.detail(groupCode),
    queryFn: () => menuGroupApi.detail(groupCode),
    enabled: Boolean(groupCode),
  })
  useQueryErrorToast(query.error, `admin-menu-group-${groupCode}-error`)
  return query
}
