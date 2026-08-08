import { apiClient } from '@/services/api/api-client'
import { API_ENDPOINTS } from '@/services/api/endpoints'
import {
  type CreateMenuGroupRequest,
  type ListMenuGroupsParams,
  type MenuGroup,
  type PaginatedMenuGroupsResponse,
  type UpdateMenuGroupRequest,
} from '../types/menu-group.types'

export const menuGroupApi = {
  async list(
    params: ListMenuGroupsParams
  ): Promise<PaginatedMenuGroupsResponse> {
    const response = await apiClient.get<PaginatedMenuGroupsResponse>(
      API_ENDPOINTS.admin.menuGroups,
      { params }
    )
    return response.data
  },
  async detail(groupCode: string): Promise<MenuGroup> {
    const response = await apiClient.get<MenuGroup>(
      API_ENDPOINTS.admin.menuGroup(groupCode)
    )
    return response.data
  },
  async create(payload: CreateMenuGroupRequest): Promise<MenuGroup> {
    const response = await apiClient.post<MenuGroup>(
      API_ENDPOINTS.admin.menuGroups,
      payload
    )
    return response.data
  },
  async update(
    groupCode: string,
    payload: UpdateMenuGroupRequest
  ): Promise<MenuGroup> {
    const response = await apiClient.patch<MenuGroup>(
      API_ENDPOINTS.admin.menuGroup(groupCode),
      payload
    )
    return response.data
  },
  async delete(groupCode: string): Promise<void> {
    await apiClient.delete(API_ENDPOINTS.admin.menuGroup(groupCode))
  },
}
