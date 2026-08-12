import { Badge } from '@/components/ui/badge'
import {
  type AudioFormat,
  type FormatDownloadState,
} from '../types/video-download.types'
import { FormatDownloadAction } from './format-download-action'

type AudioFormatItemProps = {
  format: AudioFormat
  state?: FormatDownloadState
  onDownload: (formatId: string) => Promise<void>
  onCancel: (formatId: string) => Promise<void>
}

export function AudioFormatItem({
  format,
  state,
  onDownload,
  onCancel,
}: AudioFormatItemProps) {
  return (
    <div className='flex min-w-0 flex-col gap-3 py-4 sm:flex-row sm:items-center sm:justify-between'>
      <div className='flex min-w-0 flex-wrap items-center gap-2'>
        <Badge className='bg-emerald-600 text-white'>{format.ext}</Badge>
        <span className='text-sm font-medium'>Audio</span>
        <span className='text-xs text-muted-foreground'>{format.quality}</span>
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
