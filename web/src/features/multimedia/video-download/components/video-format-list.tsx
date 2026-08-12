import {
  type FormatDownloadStateMap,
  type VideoFormat,
} from '../types/video-download.types'
import { VideoFormatItem } from './video-format-item'

type VideoFormatListProps = {
  formats: VideoFormat[]
  states: FormatDownloadStateMap
  onDownload: (formatId: string) => Promise<void>
  onCancel: (formatId: string) => Promise<void>
}

export function VideoFormatList({
  formats,
  states,
  onDownload,
  onCancel,
}: VideoFormatListProps) {
  if (!formats.length) {
    return (
      <p className='py-5 text-sm text-muted-foreground'>
        Không có định dạng video khả dụng.
      </p>
    )
  }

  return (
    <div className='divide-y'>
      {formats.map((format) => (
        <VideoFormatItem
          key={format.format_id}
          format={format}
          state={states[format.format_id]}
          onDownload={onDownload}
          onCancel={onCancel}
        />
      ))}
    </div>
  )
}
