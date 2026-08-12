import { ImageOff } from 'lucide-react'
import { Card } from '@/components/ui/card'
import { type VideoInspectResponse } from '../types/video-download.types'
import { MediaInfo } from './media-info'

type MediaPreviewCardProps = {
  media: VideoInspectResponse
}

export function MediaPreviewCard({ media }: MediaPreviewCardProps) {
  return (
    <Card className='gap-0 overflow-hidden py-0'>
      <div className='flex aspect-video max-h-[34rem] min-h-64 items-center justify-center bg-black'>
        {media.preview_url ? (
          <video
            src={media.preview_url}
            poster={media.thumbnail_url ?? undefined}
            controls
            preload='metadata'
            className='h-full max-h-[34rem] w-full object-contain'
          />
        ) : media.thumbnail_url ? (
          <img
            src={media.thumbnail_url}
            alt={media.title}
            className='h-full max-h-[34rem] w-full object-contain'
          />
        ) : (
          <ImageOff className='size-10 text-white/50' aria-hidden='true' />
        )}
      </div>
      <MediaInfo
        title={media.title}
        duration_seconds={media.duration_seconds}
        uploader={media.uploader}
        description={media.description}
      />
    </Card>
  )
}
