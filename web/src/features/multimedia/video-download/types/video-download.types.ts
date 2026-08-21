export type DownloadStrategy = 'direct' | 'backend'

export type DirectDownloadTarget = {
  strategy: 'direct'
  url: string
  expires_at: string | null
}

export type BackendDownloadTarget = {
  strategy: 'backend'
}

export type DownloadTarget = DirectDownloadTarget | BackendDownloadTarget

export type VideoFormat = {
  format_id: string
  resolution: string
  label: string
  ext: string
  vcodec: string
  acodec: string
  size_bytes: number | null
  size_text: string | null
  download: DownloadTarget
}

export type AudioFormat = {
  format_id: string
  ext: string
  quality: string
  size_bytes: number | null
  size_text: string | null
  download: DownloadTarget
}

export type VideoDownloadInfo = {
  title: string
  thumbnail_url: string | null
  preview_url: string | null
  duration_seconds: number | null
  uploader: string | null
  description: string | null
  videos: VideoFormat[]
  audios: AudioFormat[]
  source: string
}

export type InspectVideoRequest = {
  url: string
}

export type CreateDownloadRequest = {
  url: string
  format_id: string
}

export type ProcessingDownloadResponse = {
  job_id: string
  status: 'queued'
}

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
