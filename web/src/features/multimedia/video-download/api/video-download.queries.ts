import { queryOptions } from '@tanstack/react-query'
import { videoDownloadApi } from './video-download.api'

export const videoDownloadKeys = {
  all: ['video-download'] as const,
  jobs: () => [...videoDownloadKeys.all, 'jobs'] as const,
  job: (jobId: string) => [...videoDownloadKeys.jobs(), jobId] as const,
}

export function videoDownloadJobQueryOptions(jobId: string) {
  return queryOptions({
    queryKey: videoDownloadKeys.job(jobId),
    queryFn: () => videoDownloadApi.getJob(jobId),
  })
}
