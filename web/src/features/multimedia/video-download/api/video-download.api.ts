import { apiClient } from '@/services/api/api-client'
import { API_ENDPOINTS } from '@/services/api/endpoints'
import {
  type CreateDownloadRequest,
  type DownloadJob,
  type InspectVideoRequest,
  type ProcessingDownloadResponse,
  type VideoDownloadInfo,
} from '../types/video-download.types'

export const videoDownloadApi = {
  async inspect(payload: InspectVideoRequest): Promise<VideoDownloadInfo> {
    const response = await apiClient.post<VideoDownloadInfo>(
      API_ENDPOINTS.multimedia.inspectVideoDownload,
      payload
    )
    return response.data
  },

  async create(
    payload: CreateDownloadRequest
  ): Promise<ProcessingDownloadResponse> {
    const response = await apiClient.post<ProcessingDownloadResponse>(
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
