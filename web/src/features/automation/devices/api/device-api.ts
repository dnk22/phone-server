import { apiClient } from '@/services/api/api-client'
import { API_ENDPOINTS } from '@/services/api/endpoints'
import {
  type AutomationDevice,
  type AutomationDeviceListResponse,
} from '../types/device.types'
import { type StreamProfile, type StreamSession } from '../types/stream.types'

export const automationDeviceApi = {
  async list(): Promise<AutomationDeviceListResponse> {
    const response = await apiClient.get<AutomationDeviceListResponse>(
      API_ENDPOINTS.automation.devices
    )
    return response.data
  },

  async detail(deviceId: string): Promise<AutomationDevice> {
    const response = await apiClient.get<AutomationDevice>(
      API_ENDPOINTS.automation.device(deviceId)
    )
    return response.data
  },

  async createStream(
    deviceId: string,
    profile: StreamProfile
  ): Promise<StreamSession> {
    const response = await apiClient.post<StreamSession>(
      API_ENDPOINTS.automation.deviceStreams(deviceId),
      { profile }
    )
    return response.data
  },

  async getStream(deviceId: string, sessionId: string): Promise<StreamSession> {
    const response = await apiClient.get<StreamSession>(
      API_ENDPOINTS.automation.deviceStream(deviceId, sessionId)
    )
    return response.data
  },

  async stopStream(deviceId: string, sessionId: string): Promise<void> {
    await apiClient.delete(
      API_ENDPOINTS.automation.deviceStream(deviceId, sessionId)
    )
  },
}
