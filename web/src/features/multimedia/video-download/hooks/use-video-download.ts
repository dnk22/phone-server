import { useCallback, useEffect, useMemo, useState } from 'react'
import { useMutation, useQueries, useQueryClient } from '@tanstack/react-query'
import { getApiErrorMessage } from '@/services/api/api-error'
import { toast } from 'sonner'
import { videoDownloadApi } from '../api/video-download.api'
import {
  videoDownloadJobQueryOptions,
  videoDownloadKeys,
} from '../api/video-download.queries'
import {
  type DownloadJob,
  type FormatDownloadState,
  type FormatDownloadStateMap,
  type VideoDownloadInfo,
} from '../types/video-download.types'
import { downloadFile } from '../utils/download-file'

const ACTIVE_JOB_STATUSES = new Set(['queued', 'running', 'post_processing'])

function stateFromJob(job: DownloadJob): FormatDownloadState {
  return {
    status: job.status,
    jobId: job.job_id,
    progress: job.progress,
    speed: job.speed,
    eta: job.eta,
    downloadUrl: job.download_url,
    errorMessage: job.error_message,
    isCancelling: false,
  }
}

function statesMatch(
  current: FormatDownloadState | undefined,
  next: FormatDownloadState
): boolean {
  return (
    current?.status === next.status &&
    current.jobId === next.jobId &&
    current.progress === next.progress &&
    current.speed === next.speed &&
    current.eta === next.eta &&
    current.downloadUrl === next.downloadUrl &&
    current.errorMessage === next.errorMessage &&
    current.isCancelling === next.isCancelling
  )
}

export function useVideoDownload() {
  const queryClient = useQueryClient()
  const [inspectedUrl, setInspectedUrl] = useState<string | null>(null)
  const [inspectResult, setInspectResult] =
    useState<VideoDownloadInfo | null>(null)
  const [formatStates, setFormatStates] = useState<FormatDownloadStateMap>({})

  const { mutateAsync: inspectVideo, isPending: isInspecting } = useMutation({
    mutationFn: videoDownloadApi.inspect,
  })
  const { mutateAsync: createDownload } = useMutation({
    mutationFn: videoDownloadApi.create,
  })
  const { mutateAsync: cancelDownload } = useMutation({
    mutationFn: videoDownloadApi.cancelJob,
  })

  const activeJobs = useMemo(
    () =>
      Object.entries(formatStates).flatMap(([formatId, state]) =>
        state.jobId && ACTIVE_JOB_STATUSES.has(state.status)
          ? [{ formatId, jobId: state.jobId }]
          : []
      ),
    [formatStates]
  )

  const { jobData, jobErrors } = useQueries({
    queries: activeJobs.map(({ jobId }) => ({
      ...videoDownloadJobQueryOptions(jobId),
      retry: 1,
      refetchInterval: (query: { state: { data?: DownloadJob } }) => {
        const job = query.state.data
        return !job || ACTIVE_JOB_STATUSES.has(job.status) ? 1500 : false
      },
    })),
    combine: (results) => ({
      jobData: results.map((result) => result.data),
      jobErrors: results.map((result) => result.error),
    }),
  })

  useEffect(() => {
    activeJobs.forEach(({ formatId }, index) => {
      const job = jobData[index]
      const error = jobErrors[index]
      if (job) {
        const next = stateFromJob(job)
        setFormatStates((current) =>
          statesMatch(current[formatId], next)
            ? current
            : { ...current, [formatId]: next }
        )
      } else if (error) {
        const message = getApiErrorMessage(error)
        setFormatStates((current) => ({
          ...current,
          [formatId]: {
            ...current[formatId],
            status: 'failed',
            errorMessage: message,
          },
        }))
      }
    })
  }, [activeJobs, jobData, jobErrors])

  const inspect = useCallback(
    async (url: string) => {
      try {
        const result = await inspectVideo({ url })
        setInspectedUrl(url)
        setInspectResult(result)
        setFormatStates({})
      } catch (error) {
        toast.error(getApiErrorMessage(error))
      }
    },
    [inspectVideo]
  )

  const reset = useCallback(() => {
    setInspectedUrl(null)
    setInspectResult(null)
    setFormatStates({})
  }, [])

  const download = useCallback(
    async (formatId: string) => {
      if (!inspectedUrl || !inspectResult) return

      const format = [...inspectResult.videos, ...inspectResult.audios].find(
        (item) => item.format_id === formatId
      )
      if (!format) return

      const currentState = formatStates[formatId]
      if (currentState?.status === 'completed' && currentState.jobId) {
        try {
          const job = await queryClient.fetchQuery({
            ...videoDownloadJobQueryOptions(currentState.jobId),
            staleTime: 0,
          })
          if (!job.download_url) throw new Error('Download URL is unavailable')
          setFormatStates((current) => ({
            ...current,
            [formatId]: stateFromJob(job),
          }))
          downloadFile(job.download_url)
        } catch (error) {
          const message = getApiErrorMessage(error)
          setFormatStates((current) => ({
            ...current,
            [formatId]: {
              ...current[formatId],
              status: 'failed',
              errorMessage: message,
            },
          }))
          toast.error(message)
        }
        return
      }

      if (format.download.strategy === 'direct') {
        const expiresAt = format.download.expires_at
          ? Date.parse(format.download.expires_at)
          : null
        if (expiresAt !== null && expiresAt <= Date.now()) {
          const message = 'Liên kết tải đã hết hạn. Vui lòng kiểm tra lại video.'
          setFormatStates((current) => ({
            ...current,
            [formatId]: { status: 'failed', errorMessage: message },
          }))
          toast.error(message)
          return
        }
        downloadFile(format.download.url)
        return
      }

      setFormatStates((current) => ({
        ...current,
        [formatId]: { status: 'requesting' },
      }))
      try {
        const response = await createDownload({
          url: inspectedUrl,
          format_id: formatId,
        })
        setFormatStates((current) => ({
          ...current,
          [formatId]: {
            status: response.status,
            jobId: response.job_id,
            progress: 0,
          },
        }))
      } catch (error) {
        const message = getApiErrorMessage(error)
        setFormatStates((current) => ({
          ...current,
          [formatId]: { status: 'failed', errorMessage: message },
        }))
        toast.error(message)
      }
    },
    [createDownload, formatStates, inspectResult, inspectedUrl, queryClient]
  )

  const cancel = useCallback(
    async (formatId: string) => {
      const jobId = formatStates[formatId]?.jobId
      if (!jobId) return
      setFormatStates((current) => ({
        ...current,
        [formatId]: { ...current[formatId], isCancelling: true },
      }))
      try {
        const job = await cancelDownload(jobId)
        queryClient.setQueryData(videoDownloadKeys.job(jobId), job)
        setFormatStates((current) => ({
          ...current,
          [formatId]: stateFromJob(job),
        }))
        await queryClient.invalidateQueries({
          queryKey: videoDownloadKeys.job(jobId),
        })
      } catch (error) {
        const message = getApiErrorMessage(error)
        setFormatStates((current) => ({
          ...current,
          [formatId]: {
            ...current[formatId],
            isCancelling: false,
            errorMessage: message,
          },
        }))
        toast.error(message)
      }
    },
    [cancelDownload, formatStates, queryClient]
  )

  return {
    inspectedUrl,
    inspectResult,
    inspect,
    reset,
    download,
    cancel,
    formatStates,
    isInspecting,
  }
}
