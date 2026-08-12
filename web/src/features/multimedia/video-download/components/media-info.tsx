import { Clock3, UserRound } from 'lucide-react'
import { type VideoInspectResponse } from '../types/video-download.types'
import { formatDuration } from '../utils/format-duration'

type MediaInfoProps = Pick<
  VideoInspectResponse,
  'title' | 'duration_seconds' | 'uploader' | 'description'
>

export function MediaInfo({
  title,
  duration_seconds,
  uploader,
  description,
}: MediaInfoProps) {
  return (
    <div className='space-y-3 p-5'>
      <h3 className='text-base leading-snug font-semibold break-words'>
        {title}
      </h3>
      <div className='flex flex-wrap items-center gap-x-4 gap-y-2 text-sm text-muted-foreground'>
        <span className='inline-flex items-center gap-1.5'>
          <Clock3 className='size-4' />
          {formatDuration(duration_seconds)}
        </span>
        {uploader ? (
          <span className='inline-flex min-w-0 items-center gap-1.5'>
            <UserRound className='size-4' />
            <span className='truncate'>{uploader}</span>
          </span>
        ) : null}
      </div>
      {description ? (
        <p className='line-clamp-6 text-sm leading-relaxed whitespace-pre-line text-muted-foreground'>
          {description}
        </p>
      ) : null}
    </div>
  )
}
