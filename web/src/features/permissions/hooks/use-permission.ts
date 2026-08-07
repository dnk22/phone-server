import { useQuery } from '@tanstack/react-query'
import { useQueryErrorToast } from '@/hooks/use-query-error-toast'
import { permissionApi } from '../api/permission-api'
import { permissionQueryKeys } from '../api/permission-query-keys'

export function usePermission(permissionId: string) {
  const query = useQuery({
    queryKey: permissionQueryKeys.detail(permissionId),
    queryFn: () => permissionApi.detail(permissionId),
    enabled: Boolean(permissionId),
  })

  useQueryErrorToast(query.error, 'admin-permission-detail-error')
  return query
}
