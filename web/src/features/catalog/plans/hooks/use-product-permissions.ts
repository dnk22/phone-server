import { useQuery } from '@tanstack/react-query'
import { useQueryErrorToast } from '@/hooks/use-query-error-toast'
import { permissionApi } from '@/features/catalog/permissions/api/permission-api'
import { permissionQueryKeys } from '@/features/catalog/permissions/api/permission-query-keys'

export function useProductPermissions(productCode: string) {
  const query = useQuery({
    queryKey: permissionQueryKeys.resolveByProduct(productCode),
    queryFn: () => permissionApi.resolveByProduct(productCode),
    enabled: Boolean(productCode),
  })
  useQueryErrorToast(
    query.error,
    `plan-product-${productCode}-permissions-error`
  )
  return query
}
