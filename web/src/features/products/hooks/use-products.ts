import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useQueryErrorToast } from '@/hooks/use-query-error-toast'
import { productApi } from '../api/product-api'
import { productQueryKeys } from '../api/product-query-keys'
import { type ListProductsParams } from '../types/product.types'

export function useProducts(params: ListProductsParams) {
  const query = useQuery({
    queryKey: productQueryKeys.list(params),
    queryFn: () => productApi.list(params),
    placeholderData: keepPreviousData,
  })

  useQueryErrorToast(query.error, 'admin-products-list-error')

  return query
}
