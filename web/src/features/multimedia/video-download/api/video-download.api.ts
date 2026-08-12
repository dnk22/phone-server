import { apiClient } from '@/services/api/api-client'
import { API_ENDPOINTS } from '@/services/api/endpoints'
import {
  type CreateDownloadRequest,
  type CreateDownloadResponse,
  type DownloadJob,
  type InspectVideoRequest,
  type VideoInspectResponse,
} from '../types/video-download.types'

export const videoDownloadApi = {
  async inspect(payload: InspectVideoRequest): Promise<VideoInspectResponse> {
    const response = await apiClient.post<VideoInspectResponse>(
      API_ENDPOINTS.multimedia.inspectVideoDownload,
      payload
    )
    return response.data
  },

  async create(
    payload: CreateDownloadRequest
  ): Promise<CreateDownloadResponse> {
    const response = await apiClient.post<CreateDownloadResponse>(
      API_ENDPOINTS.multimedia.videoDownloads,
      payload
    )
    return response.data
  },

  async getJob(jobId: string): Promise<DownloadJob> {
    const response = await apiClient.get<DownloadJob>(
      API_ENDPOINTS.multimedia.videoDownloadJob(jobId)
    )
    return response.data
  },

  async cancelJob(jobId: string): Promise<DownloadJob> {
    const response = await apiClient.post<DownloadJob>(
      API_ENDPOINTS.multimedia.cancelVideoDownloadJob(jobId)
    )
    return response.data
  },
}
