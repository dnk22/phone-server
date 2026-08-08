import { apiClient } from '@/services/api/api-client'
import { API_ENDPOINTS } from '@/services/api/endpoints'
import {
  type CreateMenuRequest,
  type ListMenusParams,
  type MenuPublic,
  type MenuDetail,
  type PaginatedMenusResponse,
  type UpdateMenuRequest,
} from '../types/menu.types'

export const menuApi = {
  async list(params: ListMenusParams): Promise<PaginatedMenusResponse> {
    const response = await apiClient.get<PaginatedMenusResponse>(
      API_ENDPOINTS.admin.menus,
      { params }
    )
    return response.data
  },
  async detail(menuId: string): Promise<MenuDetail> {
    const response = await apiClient.get<MenuDetail>(
      API_ENDPOINTS.admin.menu(menuId)
    )
    return response.data
  },
  async create(payload: CreateMenuRequest): Promise<MenuPublic> {
    const response = await apiClient.post<MenuPublic>(
      API_ENDPOINTS.admin.menus,
      payload
    )
    return response.data
  },
  async update(
    menuId: string,
    payload: UpdateMenuRequest
  ): Promise<MenuPublic> {
    const response = await apiClient.patch<MenuPublic>(
      API_ENDPOINTS.admin.menu(menuId),
      payload
    )
    return response.data
  },
  async delete(menuId: string): Promise<void> {
    await apiClient.delete(API_ENDPOINTS.admin.menu(menuId))
  },
}
