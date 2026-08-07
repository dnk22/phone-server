import { useQuery } from '@tanstack/react-query'
import { useQueryErrorToast } from '@/hooks/use-query-error-toast'
import { permissionApi } from '@/features/permissions/api/permission-api'
import { permissionQueryKeys } from '@/features/permissions/api/permission-query-keys'

export function useProductPermissions(productId: string) {
  const params = { page: 1, page_size: 100, product_id: productId }
  const query = useQuery({
    queryKey: permissionQueryKeys.list(params),
    queryFn: () => permissionApi.list(params),
    enabled: Boolean(productId),
  })
  useQueryErrorToast(query.error, `plan-product-${productId}-permissions-error`)
  return query
}
