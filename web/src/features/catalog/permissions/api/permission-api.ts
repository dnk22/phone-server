import { apiClient } from '@/services/api/api-client'
import { API_ENDPOINTS } from '@/services/api/endpoints'
import { type ResolvePermissionsResponse } from '../types/permission.types'

export const permissionApi = {
  async resolveByProduct(
    productCode: string
  ): Promise<ResolvePermissionsResponse> {
    const response = await apiClient.post<ResolvePermissionsResponse>(
      API_ENDPOINTS.admin.permissionResolve,
      { product_code: productCode }
    )
    return response.data
  },
}
