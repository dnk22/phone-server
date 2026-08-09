import { apiClient } from '@/services/api/api-client'
import { API_ENDPOINTS } from '@/services/api/endpoints'
import { type MultimediaWorkflowListResponse } from '../types/workflow.types'

export const multimediaWorkflowApi = {
  async list(): Promise<MultimediaWorkflowListResponse> {
    const response = await apiClient.get<MultimediaWorkflowListResponse>(
      API_ENDPOINTS.multimedia.workflows
    )
    return response.data
  },
}
