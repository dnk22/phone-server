import { apiClient } from '@/services/api/api-client'
import { API_ENDPOINTS } from '@/services/api/endpoints'
import {
  type ListPermissionsParams,
  type PaginatedPermissionsResponse,
  type Permission,
  type UpdatePermissionPayload,
} from '../types/permission.types'

export const permissionApi = {
  async list(
    params: ListPermissionsParams
  ): Promise<PaginatedPermissionsResponse> {
    const response = await apiClient.get<PaginatedPermissionsResponse>(
      API_ENDPOINTS.admin.permissions,
      { params }
    )
    return response.data
  },

  async detail(permissionId: string): Promise<Permission> {
    const response = await apiClient.get<Permission>(
      API_ENDPOINTS.admin.permission(permissionId)
    )
    return response.data
  },

  async update(
    permissionId: string,
    payload: UpdatePermissionPayload
  ): Promise<Permission> {
    const response = await apiClient.patch<Permission>(
      API_ENDPOINTS.admin.permission(permissionId),
      payload
    )
    return response.data
  },
}
