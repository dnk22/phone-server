import { apiClient } from '@/services/api/api-client'
import { API_ENDPOINTS } from '@/services/api/endpoints'
import {
  type Feature,
  type FeaturePermissionsResponse,
  type ListFeaturesParams,
  type PaginatedFeaturesResponse,
  type UpdateFeatureRequest,
} from '../types/feature.types'

export const featureApi = {
  async list(params: ListFeaturesParams): Promise<PaginatedFeaturesResponse> {
    const response = await apiClient.get<PaginatedFeaturesResponse>(
      API_ENDPOINTS.admin.features,
      { params }
    )
    return response.data
  },

  async detail(featureCode: string): Promise<Feature> {
    const response = await apiClient.get<Feature>(
      API_ENDPOINTS.admin.feature(featureCode)
    )
    return response.data
  },

  async permissions(featureCode: string): Promise<FeaturePermissionsResponse> {
    const response = await apiClient.get<FeaturePermissionsResponse>(
      API_ENDPOINTS.admin.featurePermissions(featureCode)
    )
    return response.data
  },

  async update(
    featureCode: string,
    payload: UpdateFeatureRequest
  ): Promise<Feature> {
    const response = await apiClient.patch<Feature>(
      API_ENDPOINTS.admin.feature(featureCode),
      payload
    )
    return response.data
  },
}
