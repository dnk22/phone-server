import axios from 'axios'
import { apiClient } from '@/services/api/api-client'
import { API_ENDPOINTS } from '@/services/api/endpoints'
import { type DeviceScreenshot } from '../types/device-action.types'
import {
  type AutomationDevice,
  type AutomationDeviceListResponse,
} from '../types/device.types'
import { type StreamProfile, type StreamSession } from '../types/stream.types'
import { screenshotFilename } from '../utils/device-screenshot'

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

  async restart(deviceId: string): Promise<void> {
    await apiClient.post(API_ENDPOINTS.automation.restartDevice(deviceId))
  },

  async screenshot(
    deviceId: string,
    deviceName: string
  ): Promise<DeviceScreenshot> {
    try {
      const response = await apiClient.post<Blob>(
        API_ENDPOINTS.automation.screenshotDevice(deviceId),
        undefined,
        { responseType: 'blob' }
      )
      return {
        blob: response.data,
        filename: screenshotFilename(
          response.headers['content-disposition'],
          deviceName
        ),
      }
    } catch (error) {
      if (
        axios.isAxiosError(error) &&
        error.response?.data instanceof Blob &&
        error.response.data.type.includes('json')
      ) {
        try {
          error.response.data = JSON.parse(await error.response.data.text())
        } catch {
          // Preserve the original Blob when the downstream error is not JSON.
        }
      }
      throw error
    }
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
