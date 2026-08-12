import { Badge } from '@/components/ui/badge'
import {
  type FormatDownloadState,
  type VideoFormat,
} from '../types/video-download.types'
import { FormatDownloadAction } from './format-download-action'

type VideoFormatItemProps = {
  format: VideoFormat
  state?: FormatDownloadState
  onDownload: (formatId: string) => Promise<void>
  onCancel: (formatId: string) => Promise<void>
}

export function VideoFormatItem({
  format,
  state,
  onDownload,
  onCancel,
}: VideoFormatItemProps) {
  return (
    <div className='flex min-w-0 flex-col gap-3 py-4 sm:flex-row sm:items-center sm:justify-between'>
      <div className='flex min-w-0 flex-wrap items-center gap-2'>
        <Badge className='bg-emerald-600 text-white'>{format.label}</Badge>
        <span className='text-sm font-medium'>{format.resolution}</span>
        <Badge variant='outline'>{format.ext}</Badge>
        <span className='text-xs text-muted-foreground'>{format.vcodec}</span>
        {format.size_text ? (
          <span className='text-xs text-muted-foreground'>
            {format.size_text}
          </span>
        ) : null}
      </div>
      <FormatDownloadAction
        formatId={format.format_id}
        state={state}
        onDownload={onDownload}
        onCancel={onCancel}
      />
    </div>
  )
}
