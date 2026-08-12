import { Main } from '@/components/layout/Main'
import { VideoDownloadForm } from '../components/video-download-form'
import { VideoDownloadResult } from '../components/video-download-result'
import { useVideoDownload } from '../hooks/use-video-download'

export function VideoDownloadPage() {
  const videoDownload = useVideoDownload()

  return (
    <Main className='flex flex-1 flex-col gap-7 sm:gap-8'>
      <h2 className='text-center text-2xl font-bold tracking-tight sm:text-3xl'>
        Tải video
      </h2>
      <VideoDownloadForm
        isInspecting={videoDownload.isInspecting}
        onInspect={videoDownload.inspect}
        onReset={videoDownload.reset}
      />
      {videoDownload.inspectResult ? (
        <VideoDownloadResult
          result={videoDownload.inspectResult}
          states={videoDownload.formatStates}
          onDownload={videoDownload.download}
          onCancel={videoDownload.cancel}
        />
      ) : null}
    </Main>
  )
}
