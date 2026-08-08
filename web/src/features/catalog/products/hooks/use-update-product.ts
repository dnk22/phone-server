import { useMutation, useQueryClient } from '@tanstack/react-query'
import { navigationQueryKeys } from '@/app/navigation'
import { getApiErrorMessage } from '@/services/api/api-error'
import { toast } from 'sonner'
import { productApi } from '../api/product-api'
import { productQueryKeys } from '../api/product-query-keys'
import { type ProductUpdateRequest } from '../types/product.types'

type UpdateProductVariables = {
  productId: string
  payload: ProductUpdateRequest
}

export function useUpdateProduct() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ productId, payload }: UpdateProductVariables) =>
      productApi.update(productId, payload),
    onSuccess: async (product) => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: productQueryKeys.lists() }),
        queryClient.invalidateQueries({
          queryKey: productQueryKeys.detail(product.id),
        }),
        queryClient.invalidateQueries({
          queryKey: navigationQueryKeys.menus(),
        }),
      ])
      toast.success(`Đã cập nhật sản phẩm ${product.name}.`)
    },
    onError: (error) => {
      toast.error(getApiErrorMessage(error))
    },
  })
}
