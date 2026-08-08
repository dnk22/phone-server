import { apiClient } from '@/services/api/api-client'
import { API_ENDPOINTS } from '@/services/api/endpoints'
import {
  type ListSubscriptionUsersParams,
  type PaginatedSubscriptionUsersResponse,
  type UserSubscriptionsDetail,
} from '../types/subscription.types'

export const subscriptionApi = {
  async listUsers(
    params: ListSubscriptionUsersParams
  ): Promise<PaginatedSubscriptionUsersResponse> {
    const response = await apiClient.get<PaginatedSubscriptionUsersResponse>(
      API_ENDPOINTS.admin.subscriptions,
      { params }
    )
    return response.data
  },

  async userDetail(userId: string): Promise<UserSubscriptionsDetail> {
    const response = await apiClient.get<UserSubscriptionsDetail>(
      API_ENDPOINTS.admin.userSubscriptions(userId)
    )
    return response.data
  },

  async cancel(subscriptionId: string): Promise<void> {
    await apiClient.post(API_ENDPOINTS.admin.cancelSubscription(subscriptionId))
  },

  async suspend(subscriptionId: string): Promise<void> {
    await apiClient.post(
      API_ENDPOINTS.admin.suspendSubscription(subscriptionId)
    )
  },

  async resume(subscriptionId: string): Promise<void> {
    await apiClient.post(API_ENDPOINTS.admin.resumeSubscription(subscriptionId))
  },
}
