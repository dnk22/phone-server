import { apiClient } from '@/services/api/api-client'
import { API_ENDPOINTS } from '@/services/api/endpoints'
import {
  type ListProductsParams,
  type PaginatedProductsResponse,
  type Product,
  type ProductDetail,
  type ProductUpdateRequest,
} from '../types/product.types'

export const productApi = {
  async list(params: ListProductsParams): Promise<PaginatedProductsResponse> {
    const response = await apiClient.get<PaginatedProductsResponse>(
      API_ENDPOINTS.admin.products,
      { params }
    )
    return response.data
  },

  async detail(productId: string): Promise<ProductDetail> {
    const response = await apiClient.get<ProductDetail>(
      API_ENDPOINTS.admin.product(productId)
    )
    return response.data
  },

  async update(
    productId: string,
    payload: ProductUpdateRequest
  ): Promise<Product> {
    const response = await apiClient.patch<Product>(
      API_ENDPOINTS.admin.product(productId),
      payload
    )
    return response.data
  },
}
