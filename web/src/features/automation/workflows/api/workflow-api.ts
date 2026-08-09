import { apiClient } from '@/services/api/api-client'
import { API_ENDPOINTS } from '@/services/api/endpoints'
import { type AutomationWorkflowListResponse } from '../types/workflow.types'

export const automationWorkflowApi = {
  async list(): Promise<AutomationWorkflowListResponse> {
    const response = await apiClient.get<AutomationWorkflowListResponse>(
      API_ENDPOINTS.automation.workflows
    )
    return response.data
  },
}
