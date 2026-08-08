import { type ListProductsParams } from '../types/product.types'

export const productQueryKeys = {
  all: ['admin-products'] as const,
  lists: () => [...productQueryKeys.all, 'list'] as const,
  list: (params: ListProductsParams) =>
    [...productQueryKeys.lists(), params] as const,
  details: () => [...productQueryKeys.all, 'detail'] as const,
  detail: (productId: string) =>
    [...productQueryKeys.details(), productId] as const,
}
