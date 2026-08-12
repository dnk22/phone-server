export type DeliveryMode = 'direct' | 'processing'

export type VideoFormat = {
  format_id: string
  resolution: string
  label: string
  is_render: boolean
  delivery_mode: DeliveryMode
  direct_link: string
  size_bytes: number
  size_text: string
  vcodec: string
  ext: string
}

export type AudioFormat = {
  format_id: string
  ext: string
  quality: string
  is_render: boolean
  delivery_mode: DeliveryMode
  direct_link: string
  size_bytes: number
  size_text: string
}

export type VideoInspectResponse = {
  title: string
  thumbnail_url: string | null
  preview_url: string | null
  duration_seconds: number | null
  uploader: string | null
  description: string | null
  videos: VideoFormat[]
  audios: AudioFormat[]
  source: string
  is_tiktok: boolean
  affiliate_link: string | null
}

export type InspectVideoRequest = {
  url: string
}

export type CreateDownloadRequest = {
  url: string
  format_id: string
}

export type DirectDownloadResponse = {
  delivery_mode: 'direct'
  download_url: string
  expires_at: string
}

export type ProcessingDownloadResponse = {
  delivery_mode: 'processing'
  job_id: string
  status: 'queued'
}

export type CreateDownloadResponse =
  | DirectDownloadResponse
  | ProcessingDownloadResponse

export type DownloadJobStatus =
  | 'queued'
  | 'running'
  | 'post_processing'
  | 'completed'
  | 'failed'
  | 'cancelled'

export type DownloadJob = {
  job_id: string
  status: DownloadJobStatus
  progress: number
  downloaded_bytes: number
  total_bytes: number
  speed: number | null
  eta: number | null
  error_message: string | null
  download_url: string | null
  created_at: string
  updated_at: string
}

export type FormatDownloadStatus = 'idle' | 'requesting' | DownloadJobStatus

export type FormatDownloadState = {
  status: FormatDownloadStatus
  jobId?: string
  progress?: number
  speed?: number | null
  eta?: number | null
  downloadUrl?: string | null
  errorMessage?: string | null
  isCancelling?: boolean
}

export type FormatDownloadStateMap = Record<string, FormatDownloadState>
