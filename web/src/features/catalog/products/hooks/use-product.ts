import { useQuery } from '@tanstack/react-query'
import { useQueryErrorToast } from '@/hooks/use-query-error-toast'
import { productApi } from '../api/product-api'
import { productQueryKeys } from '../api/product-query-keys'

export function useProduct(productId: string) {
  const query = useQuery({
    queryKey: productQueryKeys.detail(productId),
    queryFn: () => productApi.detail(productId),
    enabled: Boolean(productId),
  })

  useQueryErrorToast(query.error, 'admin-product-detail-error')

  return query
}
