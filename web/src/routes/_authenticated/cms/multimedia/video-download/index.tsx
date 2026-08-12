import { createFileRoute } from '@tanstack/react-router'
import { requireFeature } from '@/app/navigation'
import { VideoDownloadPage } from '@/features/multimedia/video-download'

export const Route = createFileRoute(
  '/_authenticated/cms/multimedia/video-download/'
)({
  beforeLoad: ({ context, location }) =>
    requireFeature(context, 'media.video.download', location.href),
  staticData: { menuCode: 'multimedia.video.download' },
  component: VideoDownloadPage,
})
