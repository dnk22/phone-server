import { apiClient } from '@/services/api/api-client'
import { API_ENDPOINTS } from '@/services/api/endpoints'
import {
  type CreatePlanRequest,
  type ListPlansParams,
  type PaginatedPlansResponse,
  type Plan,
  type PlanDetail,
  type ReplacePlanPermissionsRequest,
  type UpdatePlanRequest,
} from '../types/plan.types'

export const planApi = {
  async list(params: ListPlansParams): Promise<PaginatedPlansResponse> {
    const response = await apiClient.get<PaginatedPlansResponse>(
      API_ENDPOINTS.admin.plans,
      { params }
    )
    return response.data
  },

  async detail(planId: string): Promise<PlanDetail> {
    const response = await apiClient.get<PlanDetail>(
      API_ENDPOINTS.admin.plan(planId)
    )
    return response.data
  },

  async create(payload: CreatePlanRequest): Promise<Plan> {
    const response = await apiClient.post<Plan>(
      API_ENDPOINTS.admin.plans,
      payload
    )
    return response.data
  },

  async update(planId: string, payload: UpdatePlanRequest): Promise<Plan> {
    const response = await apiClient.patch<Plan>(
      API_ENDPOINTS.admin.plan(planId),
      payload
    )
    return response.data
  },

  async replacePermissions(
    planId: string,
    payload: ReplacePlanPermissionsRequest
  ): Promise<void> {
    await apiClient.put(API_ENDPOINTS.admin.planPermissions(planId), payload)
  },
}
