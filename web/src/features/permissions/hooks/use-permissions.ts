import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useQueryErrorToast } from '@/hooks/use-query-error-toast'
import { permissionApi } from '../api/permission-api'
import { permissionQueryKeys } from '../api/permission-query-keys'
import { type ListPermissionsParams } from '../types/permission.types'

export function usePermissions(params: ListPermissionsParams) {
  const query = useQuery({
    queryKey: permissionQueryKeys.list(params),
    queryFn: () => permissionApi.list(params),
    placeholderData: keepPreviousData,
  })

  useQueryErrorToast(query.error, 'admin-permissions-list-error')
  return query
}
