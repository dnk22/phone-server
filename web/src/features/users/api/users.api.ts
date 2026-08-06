import { apiClient } from '@/services/api/api-client'
import { API_ENDPOINTS } from '@/services/api/endpoints'
import {
  type CreateUserRequest,
  type PaginatedUserSubscriptionsResponse,
  type ListUsersParams,
  type ListUserSubscriptionsParams,
  type PaginatedUsersResponse,
  type UpdateUserRequest,
  type UserDetail,
} from './users.types'

export const usersApi = {
  async list(params: ListUsersParams): Promise<PaginatedUsersResponse> {
    const response = await apiClient.get<PaginatedUsersResponse>(
      API_ENDPOINTS.admin.users,
      { params }
    )
    return response.data
  },

  async detail(userId: string): Promise<UserDetail> {
    const response = await apiClient.get<UserDetail>(
      API_ENDPOINTS.admin.user(userId)
    )
    return response.data
  },

  async subscriptions(
    params: ListUserSubscriptionsParams
  ): Promise<PaginatedUserSubscriptionsResponse> {
    const response = await apiClient.get<PaginatedUserSubscriptionsResponse>(
      API_ENDPOINTS.admin.subscriptions,
      { params }
    )
    return response.data
  },

  async create(payload: CreateUserRequest): Promise<UserDetail> {
    const response = await apiClient.post<UserDetail>(
      API_ENDPOINTS.admin.users,
      payload
    )
    return response.data
  },

  async update(
    userId: string,
    payload: UpdateUserRequest
  ): Promise<UserDetail> {
    const response = await apiClient.patch<UserDetail>(
      API_ENDPOINTS.admin.user(userId),
      payload
    )
    return response.data
  },

  async activate(userId: string): Promise<UserDetail> {
    const response = await apiClient.post<UserDetail>(
      API_ENDPOINTS.admin.activateUser(userId)
    )
    return response.data
  },

  async deactivate(userId: string): Promise<UserDetail> {
    const response = await apiClient.post<UserDetail>(
      API_ENDPOINTS.admin.deactivateUser(userId)
    )
    return response.data
  },
}
