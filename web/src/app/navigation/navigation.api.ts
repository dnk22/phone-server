import { apiClient } from '@/services/api/api-client'
import { API_ENDPOINTS } from '@/services/api/endpoints'
import { type NavigationResponse } from './navigation.types'

export const navigationApi = {
  async getMenus(): Promise<NavigationResponse> {
    const response = await apiClient.get<NavigationResponse>(
      API_ENDPOINTS.navigation.menus
    )
    return response.data
  },
}
